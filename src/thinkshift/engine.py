"""Core ThinkShift execution engine: tiered DAG stages, isolated review gate, and targeted rework."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable, Sequence
from typing import Any, Literal, get_args, get_origin

from pydantic import BaseModel, Field, create_model

from thinkshift.contracts import (
    BenchmarkReport,
    BenchmarkRow,
    ChecklistRule,
    ReviewIssue,
    ReviewSpec,
    ReviewVerdict,
    RunResult,
    StageSpec,
    StepRecord,
    StrategyName,
    UsageStats,
)
from thinkshift.effort import EFFORT_THOUGHT_MULTIPLIER, Effort, EffortLadder
from thinkshift.providers.base import ModelProvider, ProviderRequest
from thinkshift.telemetry import estimate_cost_usd

HitlCallback = Callable[[BaseModel, ReviewVerdict], BaseModel | None]


def _extract_item_model(schema: type[BaseModel], item_field: str) -> type[BaseModel] | None:
    field_info = schema.model_fields.get(item_field)
    if field_info is None or field_info.annotation is None:
        return None
    origin = get_origin(field_info.annotation)
    if origin not in (list, tuple):
        return None
    args = get_args(field_info.annotation)
    if len(args) == 1 and isinstance(args[0], type) and issubclass(args[0], BaseModel):
        return args[0]
    return None


def _topological_sort(stages: Sequence[StageSpec]) -> list[StageSpec]:
    by_id: dict[str, StageSpec] = {}
    for stage in stages:
        if stage.id in by_id:
            raise ValueError(f"Duplicate stage id: '{stage.id}'")
        by_id[stage.id] = stage

    for stage in stages:
        for dep in stage.depends_on:
            if dep not in by_id:
                raise ValueError(f"Stage '{stage.id}' depends on unknown stage '{dep}'")

    visited: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    ordered: list[StageSpec] = []

    def dfs(stage_id: str) -> None:
        state = visited.get(stage_id, 0)
        if state == 1:
            raise ValueError(f"Dependency cycle detected involving stage '{stage_id}'")
        if state == 2:
            return
        visited[stage_id] = 1
        for dep in by_id[stage_id].depends_on:
            dfs(dep)
        visited[stage_id] = 2
        ordered.append(by_id[stage_id])

    for stage in stages:
        dfs(stage.id)
    return ordered


def _estimate_all_high_baseline(
    stage_steps: Sequence[StepRecord],
    review_steps: Sequence[StepRecord],
    *,
    provider: ModelProvider,
    stages_by_id: dict[str, StageSpec],
) -> tuple[float, float]:
    """Estimate what running every generation stage at Effort.HIGH would cost & take.

    Re-prices each initial stage call using the provider's Effort.HIGH model and
    scales thought tokens/latency from the observed tier up to Effort.HIGH.
    """
    est_cost = 0.0
    est_latency = 0.0
    high_mult = EFFORT_THOUGHT_MULTIPLIER[Effort.HIGH]

    for step in stage_steps:
        if step.effort >= Effort.HIGH:
            est_cost += step.usage.cost_usd
            est_latency += step.usage.latency_ms
            continue

        stage_spec = stages_by_id.get(step.stage_id)
        high_model = provider.resolve_model(
            Effort.HIGH,
            stage_spec.model if stage_spec else None,
        )
        cur_mult = max(0.18, EFFORT_THOUGHT_MULTIPLIER[step.effort])
        thought_ratio = high_mult / cur_mult
        est_high_thoughts = max(
            int(step.usage.thought_tokens * thought_ratio),
            int(step.usage.output_tokens * 3.2),
        )
        est_cost += estimate_cost_usd(
            high_model,
            input_tokens=step.usage.input_tokens,
            output_tokens=step.usage.output_tokens,
            thought_tokens=est_high_thoughts,
        )
        effort_gap = max(0.0, high_mult - EFFORT_THOUGHT_MULTIPLIER[step.effort])
        est_latency += step.usage.latency_ms * (1.0 + effort_gap * 2.1)

    if review_steps:
        first_review = review_steps[0]
        est_cost += first_review.usage.cost_usd
        est_latency += first_review.usage.latency_ms

    return est_cost, est_latency


class Pipeline:
    """Declarative multi-agent pipeline with tiered effort, isolated review, and auto-escalation."""

    def __init__(
        self,
        *,
        name: str,
        stages: Sequence[StageSpec],
        review: ReviewSpec | None = None,
        on_hitl: HitlCallback | None = None,
    ) -> None:
        if not stages:
            raise ValueError("Pipeline requires at least one stage.")
        self.name = name
        self.stages = _topological_sort(stages)
        self._stages_by_id = {s.id: s for s in self.stages}
        self.review = review
        self.on_hitl = on_hitl

        if self.review is not None:
            target = self.review.target_stage or self.stages[-1].id
            if target not in self._stages_by_id:
                raise ValueError(f"Review target_stage '{target}' does not exist in pipeline.")
            self._review_target_id: str | None = target
            if self.review.extra_context_stages is not None:
                for sid in self.review.extra_context_stages:
                    if sid not in self._stages_by_id:
                        raise ValueError(
                            f"Review extra_context_stages references unknown stage '{sid}'."
                        )
        else:
            self._review_target_id = None

    @property
    def review_target_stage(self) -> StageSpec | None:
        if self._review_target_id is None:
            return None
        return self._stages_by_id[self._review_target_id]

    def _build_stage_prompts(
        self,
        stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        rework_issues: Sequence[ReviewIssue] | None = None,
    ) -> tuple[str, str]:
        system_prompt = (
            f"You are {stage.role} executing stage '{stage.id}' in pipeline '{self.name}'. "
            f"Return valid JSON strictly conforming to schema '{stage.output_schema.__name__}'."
        )
        sections = [
            f"## Task\n{task_input}",
            f"## Stage Objective\n{stage.prompt}",
        ]
        if stage.depends_on:
            dep_payload = {
                dep_id: artifacts[dep_id].model_dump() for dep_id in stage.depends_on
            }
            sections.append(
                "## Upstream Contracts (JSON)\n" + json.dumps(dep_payload, indent=2, ensure_ascii=False)
            )
        if rework_issues:
            issues_json = json.dumps(
                [issue.model_dump() for issue in rework_issues],
                indent=2,
                ensure_ascii=False,
            )
            sections.append(
                "## Mandatory Reviewer Fixes\n"
                "The previous artifact was rejected by the Lead Reviewer. Resolve every blocker:\n"
                + issues_json
            )
        return system_prompt, "\n\n".join(sections)

    def _build_isolated_review_prompts(
        self,
        review: ReviewSpec,
        target_stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
    ) -> tuple[str, str]:
        """Build a zero-leak review prompt containing ONLY contracts, checklist, and final JSON."""
        target_instruction = (
            f"When a defect belongs to a specific element of '{target_stage.item_field}', "
            f"set issue.target to '{target_stage.item_field}[<0-based-index>]' (e.g. '{target_stage.item_field}[2]'). "
            "Otherwise set issue.target to 'stage'."
            if target_stage.item_field
            else "Set issue.target to 'stage'."
        )
        system_prompt = (
            f"You are {review.role}, an independent skeptical Lead Reviewer. "
            "You have ZERO access to how the author reasoned or drafted this artifact. "
            "Default to skeptical inspection against the checklist; flag concrete blockers "
            f"and only approve when score >= {review.min_score:.1f} with zero blockers. "
            f"{target_instruction}"
        )

        # Explicitly choose upstream context artifacts (never conversation logs)
        if review.extra_context_stages is not None:
            ctx_ids = [sid for sid in review.extra_context_stages if sid != target_stage.id]
        else:
            ctx_ids = [s.id for s in self.stages if s.id != target_stage.id]

        checklist_lines = "\n".join(
            f"- [{r.id}] ({'required' if r.required else 'advisory'}): {r.description}"
            for r in review.checklist
        ) or "- [quality] (required): Artifact must be complete, consistent, and faithful to the task."

        sections = [
            f"## Original Task\n{task_input}",
            f"## Review Checklist\n{checklist_lines}",
        ]
        if ctx_ids:
            upstream = {sid: artifacts[sid].model_dump() for sid in ctx_ids if sid in artifacts}
            sections.append(
                "## Upstream Reference Artifacts\n" + json.dumps(upstream, indent=2, ensure_ascii=False)
            )
        sections.append(
            f"## Artifact Under Review ({target_stage.id})\n"
            + json.dumps(artifacts[target_stage.id].model_dump(), indent=2, ensure_ascii=False)
        )
        return system_prompt, "\n\n".join(sections)

    def _build_item_patch_prompts(
        self,
        stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        target_indices: list[int],
        issues: Sequence[ReviewIssue],
    ) -> tuple[str, str]:
        assert stage.item_field is not None
        artifact_dict = artifacts[stage.id].model_dump()
        all_items: list[Any] = artifact_dict[stage.item_field]

        # Build compact neighborhood view around failing indices for continuity without full regen
        window_indices: set[int] = set()
        for idx in target_indices:
            for offset in range(-stage.context_window, stage.context_window + 1):
                neighbor = idx + offset
                if 0 <= neighbor < len(all_items):
                    window_indices.add(neighbor)

        context_slice = [
            {
                "index": i,
                "status": "REWRITE_REQUIRED" if i in target_indices else "READ_ONLY_NEIGHBOR",
                "item": all_items[i],
            }
            for i in sorted(window_indices)
        ]

        system_prompt = (
            f"You are {stage.role} performing surgical item-level rework on '{stage.id}.{stage.item_field}'. "
            f"Rewrite ONLY indices {target_indices} to fix every blocker while keeping continuity "
            "with read-only neighboring items. Do not modify untouched items."
        )
        dep_payload = {dep_id: artifacts[dep_id].model_dump() for dep_id in stage.depends_on}
        sections = [
            f"## Original Task\n{task_input}",
            f"## Upstream Contracts\n{json.dumps(dep_payload, indent=2, ensure_ascii=False)}",
            f"## Reviewer Blockers to Fix\n{json.dumps([i.model_dump() for i in issues], indent=2, ensure_ascii=False)}",
            f"## Local Context Window ({stage.item_field})\n{json.dumps(context_slice, indent=2, ensure_ascii=False)}",
        ]
        return system_prompt, "\n\n".join(sections)

    def _run_targeted_item_patch(
        self,
        *,
        provider: ModelProvider,
        stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        target_indices: list[int],
        issues: Sequence[ReviewIssue],
        escalated_effort: Effort,
        previous_effort: Effort,
        round_index: int,
        step_index: int,
    ) -> tuple[BaseModel, StepRecord]:
        assert stage.item_field is not None
        item_model = _extract_item_model(stage.output_schema, stage.item_field)
        if item_model is None:
            raise TypeError(
                f"Cannot run item-level patch on '{stage.id}.{stage.item_field}': "
                "field must be typed as list[BaseModel]."
            )

        patch_entry_cls: type[BaseModel] = create_model(
            f"{item_model.__name__}PatchEntry",
            index=(int, Field(ge=0)),
            item=(item_model, ...),
            rationale=(str, Field(default="")),
        )
        patch_batch_cls: type[BaseModel] = create_model(
            f"{stage.output_schema.__name__}PatchBatch",
            patches=(list[patch_entry_cls], ...),  # type: ignore[valid-type]
        )

        system_prompt, user_prompt = self._build_item_patch_prompts(
            stage, task_input, artifacts, target_indices, issues
        )
        req = ProviderRequest(
            stage_id=stage.id,
            kind="patch",
            role=stage.role,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            effort=escalated_effort,
            model=stage.model,
            round_index=round_index,
            target_indices=tuple(target_indices),
            metadata={
                "pipeline": self.name,
                "item_field": stage.item_field,
                "current_artifact": artifacts[stage.id].model_dump(),
                "issues": [i.model_dump() for i in issues],
            },
        )
        resp = provider.generate_structured(req, patch_batch_cls)

        # Merge verified patches back into a copy of the artifact
        updated_dict = artifacts[stage.id].model_dump()
        updated_items = list(updated_dict[stage.item_field])
        applied_targets: list[str] = []
        target_set = set(target_indices)
        patches_list: list[Any] = getattr(resp.data, "patches", [])
        for entry in patches_list:
            idx = int(entry.index)
            if idx in target_set and 0 <= idx < len(updated_items):
                updated_items[idx] = entry.item.model_dump()
                applied_targets.append(f"{stage.item_field}[{idx}]")

        updated_dict[stage.item_field] = updated_items
        merged_artifact = stage.output_schema.model_validate(updated_dict)

        record = StepRecord(
            step_index=step_index,
            stage_id=stage.id,
            kind="patch",
            role=stage.role,
            model=resp.model,
            effort=escalated_effort,
            escalated_from=previous_effort if escalated_effort != previous_effort else None,
            round_index=round_index,
            context_isolated=False,
            patched_targets=applied_targets or [f"{stage.item_field}[{i}]" for i in target_indices],
            status="patched",
            detail=f"fixed {len(applied_targets)}/{len(updated_items)} {stage.item_field}",
            usage=resp.usage,
        )
        return merged_artifact, record

    def run(
        self,
        task_input: str,
        *,
        provider: ModelProvider,
        effort_override: Effort | None = None,
        skip_review: bool = False,
        strategy_label: str = "thinkshift",
    ) -> RunResult:
        """Execute the pipeline and return typed artifacts plus full cost/savings telemetry."""
        run_id = uuid.uuid4().hex[:6]
        artifacts: dict[str, BaseModel] = {}
        steps: list[StepRecord] = []
        initial_stage_steps: list[StepRecord] = []
        review_steps: list[StepRecord] = []
        total_usage = UsageStats()
        step_counter = 1

        # 1. Execute all stages in topological DAG order
        for stage in self.stages:
            active_effort = effort_override or stage.effort
            system_prompt, user_prompt = self._build_stage_prompts(stage, task_input, artifacts)
            req = ProviderRequest(
                stage_id=stage.id,
                kind="stage",
                role=stage.role,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                effort=active_effort,
                model=stage.model,
                round_index=0,
                metadata={"pipeline": self.name, "strategy": strategy_label},
            )
            resp = provider.generate_structured(req, stage.output_schema)
            artifacts[stage.id] = resp.data

            detail = "ok"
            if stage.item_field:
                items = getattr(resp.data, stage.item_field, None)
                if isinstance(items, list):
                    detail = f"{len(items)} {stage.item_field}"

            record = StepRecord(
                step_index=step_counter,
                stage_id=stage.id,
                kind="stage",
                role=stage.role,
                model=resp.model,
                effort=active_effort,
                round_index=0,
                status="ok",
                detail=detail,
                usage=resp.usage,
            )
            steps.append(record)
            initial_stage_steps.append(record)
            total_usage = total_usage + resp.usage
            step_counter += 1

        # Preserve pre-rework snapshot for before/after inspection
        initial_artifacts = {k: v.model_copy(deep=True) for k, v in artifacts.items()}

        if self.review is None or skip_review:
            base_cost, base_latency = _estimate_all_high_baseline(
                initial_stage_steps,
                [],
                provider=provider,
                stages_by_id=self._stages_by_id,
            )
            return RunResult(
                pipeline_name=self.name,
                run_id=run_id,
                strategy=strategy_label,
                status="completed",
                artifacts=artifacts,
                initial_artifacts=initial_artifacts,
                steps=steps,
                final_verdict=None,
                rework_rounds=0,
                total_usage=total_usage,
                baseline_all_high_cost_usd=base_cost,
                baseline_all_high_latency_ms=base_latency,
            )

        # 2. Context-isolated Lead Reviewer Gate + Bounded Targeted Rework with Escalation
        review = self.review
        target_stage = self.review_target_stage
        assert target_stage is not None

        ladder = EffortLadder.from_sequence(
            effort_override or target_stage.effort,
            target_stage.escalate_to,
        )
        current_stage_effort = effort_override or target_stage.effort
        final_verdict: ReviewVerdict | None = None
        rework_rounds = 0
        final_status: Literal["approved", "escalated_to_human", "completed"] = "escalated_to_human"

        for round_idx in range(review.max_reworks + 1):
            rev_sys, rev_user = self._build_isolated_review_prompts(
                review, target_stage, task_input, artifacts
            )
            rev_req = ProviderRequest(
                stage_id=review.id,
                kind="review",
                role=review.role,
                system_prompt=rev_sys,
                user_prompt=rev_user,
                effort=review.effort,
                model=review.model,
                round_index=round_idx,
                metadata={
                    "pipeline": self.name,
                    "target_stage": target_stage.id,
                    "isolate_context": review.isolate_context,
                    "artifact": artifacts[target_stage.id].model_dump(),
                    "checklist": [r.id for r in review.checklist],
                },
            )
            rev_resp = provider.generate_structured(rev_req, ReviewVerdict)
            verdict = rev_resp.data
            final_verdict = verdict

            passed = (
                verdict.decision == "approve"
                and not verdict.blockers
                and verdict.score >= review.min_score
            )
            rev_record = StepRecord(
                step_index=step_counter,
                stage_id=review.id,
                kind="review",
                role=review.role,
                model=rev_resp.model,
                effort=review.effort,
                round_index=round_idx,
                context_isolated=review.isolate_context,
                status="approved" if passed else "rejected",
                detail=(
                    f"PASS ({verdict.score:.1f})"
                    if passed
                    else f"{len(verdict.blockers)} blockers ({verdict.score:.1f})"
                ),
                usage=rev_resp.usage,
                verdict=verdict,
            )
            steps.append(rev_record)
            review_steps.append(rev_record)
            total_usage = total_usage + rev_resp.usage
            step_counter += 1

            if passed:
                final_status = "approved"
                break

            if round_idx >= review.max_reworks:
                if self.on_hitl is not None:
                    human_override = self.on_hitl(artifacts[target_stage.id], verdict)
                    if human_override is not None:
                        artifacts[target_stage.id] = human_override
                final_status = "escalated_to_human"
                break

            # Escalate effort tier for this rework round
            rework_rounds += 1
            next_effort = ladder.effort_for_rework(rework_rounds)

            # Determine whether surgical item-level rework applies
            failing_indices: list[int] = []
            if target_stage.item_field:
                current_items = getattr(artifacts[target_stage.id], target_stage.item_field, None)
                max_len = len(current_items) if isinstance(current_items, list) else 0
                raw_indices = [
                    issue.parse_item_index(target_stage.item_field) for issue in verdict.blockers
                ]
                if raw_indices and all(
                    idx is not None and 0 <= idx < max_len for idx in raw_indices
                ):
                    failing_indices = sorted({idx for idx in raw_indices if idx is not None})

            if failing_indices and target_stage.item_field:
                merged_artifact, patch_record = self._run_targeted_item_patch(
                    provider=provider,
                    stage=target_stage,
                    task_input=task_input,
                    artifacts=artifacts,
                    target_indices=failing_indices,
                    issues=verdict.blockers,
                    escalated_effort=next_effort,
                    previous_effort=current_stage_effort,
                    round_index=rework_rounds,
                    step_index=step_counter,
                )
                artifacts[target_stage.id] = merged_artifact
                steps.append(patch_record)
                total_usage = total_usage + patch_record.usage
                step_counter += 1
            else:
                # Full-stage escalated rework fallback
                rw_sys, rw_user = self._build_stage_prompts(
                    target_stage, task_input, artifacts, rework_issues=verdict.blockers
                )
                rw_req = ProviderRequest(
                    stage_id=target_stage.id,
                    kind="stage",
                    role=target_stage.role,
                    system_prompt=rw_sys,
                    user_prompt=rw_user,
                    effort=next_effort,
                    model=target_stage.model,
                    round_index=rework_rounds,
                    metadata={
                        "pipeline": self.name,
                        "rework": True,
                        "issues": [i.model_dump() for i in verdict.blockers],
                    },
                )
                rw_resp = provider.generate_structured(rw_req, target_stage.output_schema)
                artifacts[target_stage.id] = rw_resp.data
                rw_record = StepRecord(
                    step_index=step_counter,
                    stage_id=target_stage.id,
                    kind="patch",
                    role=target_stage.role,
                    model=rw_resp.model,
                    effort=next_effort,
                    escalated_from=(
                        current_stage_effort if next_effort != current_stage_effort else None
                    ),
                    round_index=rework_rounds,
                    patched_targets=["stage"],
                    status="patched",
                    detail="rebuilt stage",
                    usage=rw_resp.usage,
                )
                steps.append(rw_record)
                total_usage = total_usage + rw_resp.usage
                step_counter += 1

            current_stage_effort = next_effort

        base_cost, base_latency = _estimate_all_high_baseline(
            initial_stage_steps,
            review_steps,
            provider=provider,
            stages_by_id=self._stages_by_id,
        )
        return RunResult(
            pipeline_name=self.name,
            run_id=run_id,
            strategy=strategy_label,
            status=final_status,
            artifacts=artifacts,
            initial_artifacts=initial_artifacts,
            steps=steps,
            final_verdict=final_verdict,
            rework_rounds=rework_rounds,
            total_usage=total_usage,
            baseline_all_high_cost_usd=base_cost,
            baseline_all_high_latency_ms=base_latency,
        )

    def benchmark(self, task_input: str, *, provider: ModelProvider) -> BenchmarkReport:
        """Compare all-low, all-high, and thinkshift on the exact same task & isolated judge."""
        rows: list[BenchmarkRow] = []

        strategies: tuple[StrategyName, ...] = ("all-low", "all-high", "thinkshift")
        for strategy in strategies:
            if strategy == "all-low":
                result = self.run(
                    task_input,
                    provider=provider,
                    effort_override=Effort.LOW,
                    skip_review=True,
                    strategy_label="all-low",
                )
                verdict = self._evaluate_with_isolated_judge(task_input, result.artifacts, provider)
            elif strategy == "all-high":
                result = self.run(
                    task_input,
                    provider=provider,
                    effort_override=Effort.HIGH,
                    skip_review=True,
                    strategy_label="all-high",
                )
                verdict = self._evaluate_with_isolated_judge(task_input, result.artifacts, provider)
            else:
                result = self.run(
                    task_input,
                    provider=provider,
                    effort_override=None,
                    skip_review=False,
                    strategy_label="thinkshift",
                )
                verdict = result.final_verdict or self._evaluate_with_isolated_judge(
                    task_input, result.artifacts, provider
                )

            min_score = self.review.min_score if self.review else 8.0
            passed = (
                verdict.decision == "approve"
                and not verdict.blockers
                and verdict.score >= min_score
            )
            rows.append(
                BenchmarkRow(
                    strategy=strategy,
                    status="PASS" if passed else "FAIL",
                    eval_score=verdict.score,
                    blockers_remaining=len(verdict.blockers),
                    rework_rounds=result.rework_rounds,
                    input_tokens=result.total_usage.input_tokens,
                    output_tokens=result.total_usage.output_tokens,
                    thought_tokens=result.total_usage.thought_tokens,
                    latency_ms=result.total_usage.latency_ms,
                    cost_usd=result.total_usage.cost_usd,
                )
            )

        preview = " ".join(task_input.split())
        if len(preview) > 96:
            preview = preview[:95].rstrip() + "…"
        return BenchmarkReport(pipeline_name=self.name, task_preview=preview, rows=rows)

    def _evaluate_with_isolated_judge(
        self,
        task_input: str,
        artifacts: dict[str, BaseModel],
        provider: ModelProvider,
    ) -> ReviewVerdict:
        target_stage = self.review_target_stage or self.stages[-1]
        review = self.review or ReviewSpec(
            id="benchmark_judge",
            role="Independent Benchmark Judge",
            effort=Effort.HIGH,
            isolate_context=True,
            checklist=[
                ChecklistRule(
                    id="completeness",
                    description="Artifact satisfies the prompt with internal consistency.",
                )
            ],
        )
        rev_sys, rev_user = self._build_isolated_review_prompts(
            review, target_stage, task_input, artifacts
        )
        req = ProviderRequest(
            stage_id=review.id,
            kind="review",
            role=review.role,
            system_prompt=rev_sys,
            user_prompt=rev_user,
            effort=review.effort,
            model=review.model,
            round_index=0,
            metadata={
                "pipeline": self.name,
                "target_stage": target_stage.id,
                "isolate_context": True,
                "artifact": artifacts[target_stage.id].model_dump(),
                "benchmark_eval": True,
            },
        )
        return provider.generate_structured(req, ReviewVerdict).data
