"""Core ThinkShift execution engine: tiered DAG stages, isolated review gate, global invariants, and async/sync surgical rework."""

from __future__ import annotations

import asyncio
import dataclasses
import json
import uuid
from collections.abc import Callable, Sequence
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Literal, TypeVar, get_args, get_origin

from pydantic import BaseModel, Field, create_model

from thinkshift.contracts import (
    BenchmarkReport,
    BenchmarkRow,
    ChecklistRule,
    ReviewIssue,
    ReviewSeverity,
    ReviewSpec,
    ReviewVerdict,
    RunResult,
    StageSpec,
    StepRecord,
    StrategyName,
    UsageStats,
)
from thinkshift.effort import EFFORT_THOUGHT_MULTIPLIER, Effort, EffortLadder
from thinkshift.providers.base import ModelProvider, ProviderRequest, ProviderResponse
from thinkshift.resilience import RetryPolicy, acall_structured, call_structured
from thinkshift.telemetry import estimate_cost_usd

HitlCallback = Callable[[BaseModel, ReviewVerdict], BaseModel | None]

T = TypeVar("T", bound=BaseModel)

DEFAULT_MAX_CONCURRENCY = 8

# Per-arun() concurrency limiter. A ContextVar (rather than an attribute)
# keeps concurrent arun() calls on the same Pipeline from sharing or
# clobbering each other's semaphore; asyncio tasks inherit it via gather().
_ACTIVE_SEMAPHORE: ContextVar[asyncio.Semaphore | None] = ContextVar(
    "thinkshift_active_semaphore", default=None
)


def _group_adjacent(indices: Sequence[int], window: int) -> list[list[int]]:
    """Group sorted indices so targets within ``window`` of each other share a group.

    Targets inside each other's read-only context window must be rewritten in
    the same call; patched in parallel, each would see a stale neighbour.
    """
    groups: list[list[int]] = []
    for idx in sorted(set(indices)):
        if groups and idx - groups[-1][-1] <= window:
            groups[-1].append(idx)
        else:
            groups.append([idx])
    return groups


@dataclass(frozen=True)
class PipelineEvent:
    """Metadata-only progress notification emitted before a wave, stage, or rework starts.

    A synchronous wave can emit one event per stage; an async wave lists all
    stages scheduled together. Review and rework events have no wave index.
    """

    phase: Literal["stage", "review", "rework"]
    active: tuple[tuple[str, Effort], ...]
    wave_index: int | None
    wave_count: int
    round_index: int


EventCallback = Callable[[PipelineEvent], None]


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


def _topological_waves(stages: Sequence[StageSpec]) -> list[list[StageSpec]]:
    """Group stages into dependency waves so independent DAG branches can run in parallel."""
    by_id: dict[str, StageSpec] = {}
    for stage in stages:
        if stage.id in by_id:
            raise ValueError(f"Duplicate stage id: '{stage.id}'")
        by_id[stage.id] = stage

    for stage in stages:
        for dep in stage.depends_on:
            if dep not in by_id:
                raise ValueError(f"Stage '{stage.id}' depends on unknown stage '{dep}'")

    remaining: dict[str, set[str]] = {s.id: set(s.depends_on) for s in stages}
    waves: list[list[StageSpec]] = []

    while remaining:
        ready_ids = [s.id for s in stages if s.id in remaining and not remaining[s.id]]
        if not ready_ids:
            cycle_nodes = sorted(remaining.keys())
            raise ValueError(f"Dependency cycle detected involving stage '{cycle_nodes[0]}'")
        waves.append([by_id[sid] for sid in ready_ids])
        for sid in ready_ids:
            del remaining[sid]
        for deps in remaining.values():
            deps.difference_update(ready_ids)

    return waves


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


def _build_patch_batch_schema(stage: StageSpec) -> type[BaseModel]:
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
    return create_model(
        f"{stage.output_schema.__name__}PatchBatch",
        patches=(list[patch_entry_cls], ...),  # type: ignore[valid-type]
    )


class Pipeline:
    """Declarative multi-agent pipeline with tiered effort, global invariants, isolated review, and auto-escalation."""

    def __init__(
        self,
        *,
        name: str,
        stages: Sequence[StageSpec],
        review: ReviewSpec | None = None,
        global_invariants: Sequence[str] = (),
        on_hitl: HitlCallback | None = None,
        retry_policy: RetryPolicy | None = None,
        max_concurrency: int | None = DEFAULT_MAX_CONCURRENCY,
    ) -> None:
        if not stages:
            raise ValueError("Pipeline requires at least one stage.")
        if max_concurrency is not None and max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1 or None (unbounded).")
        self.name = name
        self.retry_policy = retry_policy or RetryPolicy()
        self.max_concurrency = max_concurrency
        self._waves = _topological_waves(stages)
        self.stages = [stage for wave in self._waves for stage in wave]
        self._stages_by_id = {s.id: s for s in self.stages}
        self.review = review
        self.global_invariants: tuple[str, ...] = tuple(
            inv.strip() for inv in global_invariants if inv and inv.strip()
        )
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

    def _upstream_stage_ids(self, stage_id: str) -> list[str]:
        """Transitive depends_on closure of a stage, in pipeline (topological) order."""
        seen: set[str] = set()
        stack = list(self._stages_by_id[stage_id].depends_on)
        while stack:
            dep = stack.pop()
            if dep in seen:
                continue
            seen.add(dep)
            stack.extend(self._stages_by_id[dep].depends_on)
        return [s.id for s in self.stages if s.id in seen]

    def _downstream_stages(self, stage_id: str) -> list[StageSpec]:
        """Stages that (transitively) depend on ``stage_id``, in topological order."""
        dependents: dict[str, list[str]] = {s.id: [] for s in self.stages}
        for stage in self.stages:
            for dep in stage.depends_on:
                dependents[dep].append(stage.id)
        seen: set[str] = set()
        stack = list(dependents[stage_id])
        while stack:
            sid = stack.pop()
            if sid in seen:
                continue
            seen.add(sid)
            stack.extend(dependents[sid])
        return [s for s in self.stages if s.id in seen]

    def _downstream_rerun_request(
        self,
        stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        *,
        effort: Effort,
        round_index: int,
        target_stage_id: str,
    ) -> ProviderRequest:
        system_prompt, user_prompt = self._build_stage_prompts(stage, task_input, artifacts)
        return ProviderRequest(
            stage_id=stage.id,
            kind="stage",
            role=stage.role,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            effort=effort,
            model=stage.model,
            round_index=round_index,
            metadata={
                "pipeline": self.name,
                "downstream_rerun": True,
                "rerun_after_rework_of": target_stage_id,
                "global_invariants": list(self.global_invariants),
            },
        )

    def _rerun_downstream(
        self,
        *,
        provider: ModelProvider,
        target_stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        effort_override: Effort | None,
        round_index: int,
        step_counter: int,
        on_event: EventCallback | None,
    ) -> tuple[list[StepRecord], UsageStats, int]:
        """Re-run every stage downstream of a reworked review target.

        Without this, a non-terminal review target could be reworked to a new
        version while downstream artifacts still derive from the old one, yet
        the run would report ``approved``.
        """
        records: list[StepRecord] = []
        usage = UsageStats()
        wave_indices = {
            stage.id: index for index, wave in enumerate(self._waves, 1) for stage in wave
        }
        for stage in self._downstream_stages(target_stage.id):
            active_effort = effort_override or stage.effort
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "stage",
                        ((stage.id, active_effort),),
                        wave_indices[stage.id],
                        len(self._waves),
                        round_index,
                    )
                )
            req = self._downstream_rerun_request(
                stage,
                task_input,
                artifacts,
                effort=active_effort,
                round_index=round_index,
                target_stage_id=target_stage.id,
            )
            resp = self._call(provider, req, stage.output_schema)
            artifacts[stage.id] = resp.data
            record = self._make_stage_record(
                step_index=step_counter, stage=stage, effort=active_effort, resp=resp
            )
            record.round_index = round_index
            record.detail = f"re-run after upstream rework of '{target_stage.id}'"
            records.append(record)
            usage = usage + resp.usage
            step_counter += 1
        return records, usage, step_counter

    async def _arerun_downstream(
        self,
        *,
        provider: ModelProvider,
        target_stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        effort_override: Effort | None,
        round_index: int,
        step_counter: int,
        on_event: EventCallback | None,
    ) -> tuple[list[StepRecord], UsageStats, int]:
        """Async twin of _rerun_downstream (sequential in topological order)."""
        records: list[StepRecord] = []
        usage = UsageStats()
        wave_indices = {
            stage.id: index for index, wave in enumerate(self._waves, 1) for stage in wave
        }
        for stage in self._downstream_stages(target_stage.id):
            active_effort = effort_override or stage.effort
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "stage",
                        ((stage.id, active_effort),),
                        wave_indices[stage.id],
                        len(self._waves),
                        round_index,
                    )
                )
            req = self._downstream_rerun_request(
                stage,
                task_input,
                artifacts,
                effort=active_effort,
                round_index=round_index,
                target_stage_id=target_stage.id,
            )
            resp = await self._acall(provider, req, stage.output_schema)
            artifacts[stage.id] = resp.data
            record = self._make_stage_record(
                step_index=step_counter, stage=stage, effort=active_effort, resp=resp
            )
            record.round_index = round_index
            record.detail = f"re-run after upstream rework of '{target_stage.id}'"
            records.append(record)
            usage = usage + resp.usage
            step_counter += 1
        return records, usage, step_counter

    def _call(
        self, provider: ModelProvider, request: ProviderRequest, schema: type[T]
    ) -> ProviderResponse[T]:
        return call_structured(provider, request, schema, policy=self.retry_policy)

    async def _acall(
        self, provider: ModelProvider, request: ProviderRequest, schema: type[T]
    ) -> ProviderResponse[T]:
        return await acall_structured(
            provider,
            request,
            schema,
            policy=self.retry_policy,
            semaphore=_ACTIVE_SEMAPHORE.get(),
        )

    @staticmethod
    def _build_clarify_review_request(
        base_req: ProviderRequest,
        review: ReviewSpec,
        target_stage: StageSpec,
        verdict: ReviewVerdict,
    ) -> ProviderRequest:
        """Ask the isolated reviewer once to itemize findings behind an empty rejection."""
        target_hint = (
            f"'{target_stage.item_field}[<0-based-index>]' (for item-level defects) or 'stage'"
            if target_stage.item_field
            else "'stage'"
        )
        clarification = (
            "## Clarification Required (Missing Findings)\n"
            f"Your previous verdict had decision='{verdict.decision}' and score={verdict.score:.1f} "
            f"(min_score={review.min_score:.1f}), which did not approve the artifact, yet "
            "'issues' was empty. Re-inspect the artifact and either:\n"
            f"- List every concrete issue with target set to {target_hint}, OR\n"
            f"- Approve if the artifact genuinely meets all rules at score >= {review.min_score:.1f}."
        )
        return dataclasses.replace(
            base_req,
            user_prompt=f"{base_req.user_prompt}\n\n{clarification}",
            metadata={**base_req.metadata, "clarify_empty_issues": True},
        )

    @staticmethod
    def _rework_issues(verdict: ReviewVerdict, review: ReviewSpec) -> list[ReviewIssue]:
        """Actionable findings that drive a rework round.

        Blockers come first. A rejection backed only by warn-level findings
        still reworks exactly those findings (keeping item targets, so item
        patches stay surgical). A bare score-only rejection gets one explicit
        stage-level issue instead of an empty fix list.
        """
        if verdict.blockers:
            return list(verdict.blockers)
        if verdict.issues:
            return list(verdict.issues)
        summary = f" Reviewer summary: {verdict.summary}" if verdict.summary.strip() else ""
        return [
            ReviewIssue(
                target="stage",
                rule="min_score",
                severity=ReviewSeverity.BLOCKER,
                reason=(
                    f"Lead review scored {verdict.score:.1f}, below the required "
                    f"{review.min_score:.1f}, without itemized findings.{summary}"
                ),
                fix_hint=(
                    "Strengthen the artifact against every checklist rule and global "
                    "invariant; keep parts that are already sound unchanged."
                ),
            )
        ]

    def _invariants_block(self) -> str | None:
        if not self.global_invariants:
            return None
        lines = "\n".join(f"- {inv}" for inv in self.global_invariants)
        return f"## Global Invariants (Must Never Be Violated)\n{lines}"

    def _build_stage_prompts(
        self,
        stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        rework_issues: Sequence[ReviewIssue] | None = None,
        previous_artifact: BaseModel | None = None,
    ) -> tuple[str, str]:
        mode_guidance = {
            "divergent": (
                " Cognitive mode: DIVERGENT — prioritize original, non-cliché ideas, vivid visual or "
                "architectural angles, and bold creative choices without over-constraining into safe clichés; "
                "downstream lead review will enforce final polish."
            ),
            "convergent": (
                " Cognitive mode: CONVERGENT — prioritize strict logical precision, internal consistency, "
                "and exact adherence to every upstream contract."
            ),
            "balanced": "",
        }[stage.mode]
        system_prompt = (
            f"You are {stage.role} executing stage '{stage.id}' in pipeline '{self.name}'. "
            f"Return valid JSON strictly conforming to schema '{stage.output_schema.__name__}'."
            f"{mode_guidance}"
        )
        sections = [
            f"## Task\n{task_input}",
            f"## Stage Objective\n{stage.prompt}",
        ]
        inv_block = self._invariants_block()
        if inv_block:
            sections.append(inv_block)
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
            if previous_artifact is not None:
                sections.append(
                    "## Previous Artifact (Rejected)\n"
                    "Revise this artifact to resolve the fixes above. Keep every part that "
                    "is not implicated by a fix unchanged.\n"
                    + json.dumps(previous_artifact.model_dump(), indent=2, ensure_ascii=False)
                )
        return system_prompt, "\n\n".join(sections)

    def _build_isolated_review_prompts(
        self,
        review: ReviewSpec,
        target_stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
    ) -> tuple[str, str]:
        """Build a zero-leak review prompt containing ONLY contracts, invariants, checklist, and final JSON."""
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
            "Default to skeptical inspection against the checklist and global invariants; "
            f"flag concrete blockers and only approve when score >= {review.min_score:.1f} "
            f"with zero blockers. Whenever you reject or score below {review.min_score:.1f}, "
            "list every concrete finding as an issue; a rejection without issues gives the "
            f"author nothing to fix. {target_instruction}"
        )

        if review.extra_context_stages is not None:
            ctx_ids = [sid for sid in review.extra_context_stages if sid != target_stage.id]
        else:
            # Default per ReviewSpec docs: all upstream (transitive) dependencies
            # of the target — never downstream artifacts derived from it.
            ctx_ids = self._upstream_stage_ids(target_stage.id)

        checklist_lines = "\n".join(
            f"- [{r.id}] ({'required' if r.required else 'advisory'}): {r.description}"
            for r in review.checklist
        ) or "- [quality] (required): Artifact must be complete, consistent, and faithful to the task."

        sections = [
            f"## Original Task\n{task_input}",
            f"## Review Checklist\n{checklist_lines}",
        ]
        inv_block = self._invariants_block()
        if inv_block:
            sections.append(inv_block)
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
        *,
        retry_missing: bool = False,
    ) -> tuple[str, str]:
        assert stage.item_field is not None
        artifact_dict = artifacts[stage.id].model_dump()
        all_items: list[Any] = artifact_dict[stage.item_field]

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
            f"Rewrite ONLY indices {target_indices} to fix every blocker while obeying all global invariants "
            "and maintaining continuity with read-only neighboring items. Do not modify untouched items. "
            "Return exactly one patch entry per rewritten item, with 'index' set to that item's "
            "exact 0-based index."
        )
        dep_payload = {dep_id: artifacts[dep_id].model_dump() for dep_id in stage.depends_on}
        sections = [f"## Original Task\n{task_input}"]
        inv_block = self._invariants_block()
        if inv_block:
            sections.append(inv_block)
        if dep_payload:
            sections.append(
                f"## Upstream Contracts\n{json.dumps(dep_payload, indent=2, ensure_ascii=False)}"
            )
        sections.append(
            f"## Reviewer Blockers to Fix\n{json.dumps([i.model_dump() for i in issues], indent=2, ensure_ascii=False)}"
        )
        sections.append(
            f"## Local Context Window ({stage.item_field})\n{json.dumps(context_slice, indent=2, ensure_ascii=False)}"
        )
        if retry_missing:
            sections.append(
                "## Correction Required\n"
                f"A previous patch response contained no valid entry for indices {target_indices}. "
                "Return exactly one entry per listed index, using those exact 'index' values."
            )
        return system_prompt, "\n\n".join(sections)

    def _merge_patches(
        self,
        *,
        stage: StageSpec,
        current_artifact: BaseModel,
        target_indices: list[int],
        responses: Sequence[ProviderResponse[BaseModel]],
    ) -> tuple[BaseModel, list[str]]:
        assert stage.item_field is not None
        updated_dict = current_artifact.model_dump()
        updated_items = list(updated_dict[stage.item_field])
        applied_targets: list[str] = []
        target_set = set(target_indices)
        for resp in responses:
            patches_list: list[Any] = getattr(resp.data, "patches", [])
            for entry in patches_list:
                idx = int(entry.index)
                if idx in target_set and 0 <= idx < len(updated_items):
                    updated_items[idx] = entry.item.model_dump()
                    label = f"{stage.item_field}[{idx}]"
                    if label not in applied_targets:
                        applied_targets.append(label)
        updated_dict[stage.item_field] = updated_items
        merged = stage.output_schema.model_validate(updated_dict)
        return merged, applied_targets

    def _find_failing_indices(
        self,
        target_stage: StageSpec,
        artifact: BaseModel,
        blockers: Sequence[ReviewIssue],
    ) -> list[int]:
        if not target_stage.item_field:
            return []
        current_items = getattr(artifact, target_stage.item_field, None)
        max_len = len(current_items) if isinstance(current_items, list) else 0
        raw_indices = [issue.parse_item_index(target_stage.item_field) for issue in blockers]
        if raw_indices and all(idx is not None and 0 <= idx < max_len for idx in raw_indices):
            return sorted({idx for idx in raw_indices if idx is not None})
        return []

    def _make_stage_record(
        self,
        *,
        step_index: int,
        stage: StageSpec,
        effort: Effort,
        resp: ProviderResponse[BaseModel],
    ) -> StepRecord:
        detail = "ok"
        if stage.item_field:
            items = getattr(resp.data, stage.item_field, None)
            if isinstance(items, list):
                detail = f"{len(items)} {stage.item_field}"
        return StepRecord(
            step_index=step_index,
            stage_id=stage.id,
            kind="stage",
            role=stage.role,
            model=resp.model,
            effort=effort,
            round_index=0,
            status="ok",
            detail=detail,
            usage=resp.usage,
            attempts=resp.attempts,
        )

    def _patch_request(
        self,
        *,
        stage: StageSpec,
        task_input: str,
        artifacts: dict[str, BaseModel],
        target_indices: Sequence[int],
        issues: Sequence[ReviewIssue],
        effort: Effort,
        round_index: int,
        parallel: bool = False,
        retry_missing: bool = False,
    ) -> ProviderRequest:
        assert stage.item_field is not None
        indices = sorted(set(target_indices))
        system_prompt, user_prompt = self._build_item_patch_prompts(
            stage, task_input, artifacts, indices, issues, retry_missing=retry_missing
        )
        metadata: dict[str, Any] = {
            "pipeline": self.name,
            "item_field": stage.item_field,
            "current_artifact": artifacts[stage.id].model_dump(),
            "issues": [i.model_dump() for i in issues],
            "global_invariants": list(self.global_invariants),
        }
        if parallel:
            metadata["parallel_patch"] = True
        if retry_missing:
            metadata["retry_missing_targets"] = True
        return ProviderRequest(
            stage_id=stage.id,
            kind="patch",
            role=stage.role,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            effort=effort,
            model=stage.model,
            round_index=round_index,
            target_indices=tuple(indices),
            metadata=metadata,
        )

    @staticmethod
    def _issues_for(
        stage: StageSpec, issues: Sequence[ReviewIssue], indices: Sequence[int]
    ) -> list[ReviewIssue]:
        """Issues scoped to ``indices`` (falls back to all issues when none are indexed)."""
        wanted = set(indices)
        scoped = [i for i in issues if i.parse_item_index(stage.item_field) in wanted]
        return scoped or list(issues)

    @staticmethod
    def _missing_targets(
        stage: StageSpec, target_indices: Sequence[int], applied_targets: Sequence[str]
    ) -> list[int]:
        applied = set(applied_targets)
        return [
            i for i in sorted(set(target_indices)) if f"{stage.item_field}[{i}]" not in applied
        ]

    def _patch_record(
        self,
        *,
        stage: StageSpec,
        merged_artifact: BaseModel,
        target_indices: Sequence[int],
        applied_targets: Sequence[str],
        responses: Sequence[ProviderResponse[BaseModel]],
        usage: UsageStats,
        escalated_effort: Effort,
        previous_effort: Effort,
        round_index: int,
        step_index: int,
        parallel: bool,
    ) -> StepRecord:
        assert stage.item_field is not None
        total_items = len(getattr(merged_artifact, stage.item_field))
        missing = self._missing_targets(stage, target_indices, applied_targets)
        detail = f"fixed {len(applied_targets)}/{total_items} {stage.item_field}"
        if parallel:
            detail += " (parallel)"
        if missing:
            detail += "; unpatched: " + ", ".join(f"{stage.item_field}[{i}]" for i in missing)
        return StepRecord(
            step_index=step_index,
            stage_id=stage.id,
            kind="patch",
            role=stage.role,
            model=responses[0].model,
            effort=escalated_effort,
            escalated_from=previous_effort if escalated_effort != previous_effort else None,
            round_index=round_index,
            context_isolated=False,
            # Only report targets whose patch actually landed in the merged artifact.
            patched_targets=list(applied_targets),
            status="patched",
            detail=detail,
            usage=usage,
            attempts=max(r.attempts for r in responses),
        )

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
        patch_batch_cls = _build_patch_batch_schema(stage)
        req = self._patch_request(
            stage=stage,
            task_input=task_input,
            artifacts=artifacts,
            target_indices=target_indices,
            issues=issues,
            effort=escalated_effort,
            round_index=round_index,
        )
        responses: list[ProviderResponse[BaseModel]] = [
            self._call(provider, req, patch_batch_cls)
        ]
        merged_artifact, applied_targets = self._merge_patches(
            stage=stage,
            current_artifact=artifacts[stage.id],
            target_indices=target_indices,
            responses=responses,
        )
        missing = self._missing_targets(stage, target_indices, applied_targets)
        if missing:
            # The model answered with wrong/absent indices; ask once more for
            # exactly the targets that did not land.
            retry_req = self._patch_request(
                stage=stage,
                task_input=task_input,
                artifacts=artifacts,
                target_indices=missing,
                issues=self._issues_for(stage, issues, missing),
                effort=escalated_effort,
                round_index=round_index,
                retry_missing=True,
            )
            responses.append(self._call(provider, retry_req, patch_batch_cls))
            merged_artifact, applied_targets = self._merge_patches(
                stage=stage,
                current_artifact=artifacts[stage.id],
                target_indices=target_indices,
                responses=responses,
            )
        usage = UsageStats()
        for resp in responses:
            usage = usage + resp.usage
        record = self._patch_record(
            stage=stage,
            merged_artifact=merged_artifact,
            target_indices=target_indices,
            applied_targets=applied_targets,
            responses=responses,
            usage=usage,
            escalated_effort=escalated_effort,
            previous_effort=previous_effort,
            round_index=round_index,
            step_index=step_index,
            parallel=False,
        )
        return merged_artifact, record

    async def _arun_targeted_item_patch(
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
        parallel_patches: bool = True,
    ) -> tuple[BaseModel, StepRecord]:
        """Async item patching.

        With ``parallel_patches=True`` rejected items are fanned out concurrently,
        but targets that fall inside each other's ``context_window`` are grouped
        into one call: otherwise each would be rewritten against a stale copy of
        its neighbour, which is being rewritten at the same time.
        """
        assert stage.item_field is not None
        patch_batch_cls = _build_patch_batch_schema(stage)

        groups = (
            _group_adjacent(target_indices, stage.context_window)
            if parallel_patches
            else [sorted(set(target_indices))]
        )
        parallel = len(groups) > 1
        requests = [
            self._patch_request(
                stage=stage,
                task_input=task_input,
                artifacts=artifacts,
                target_indices=group,
                issues=self._issues_for(stage, issues, group) if parallel else issues,
                effort=escalated_effort,
                round_index=round_index,
                parallel=parallel,
            )
            for group in groups
        ]
        responses: list[ProviderResponse[BaseModel]] = list(
            await asyncio.gather(
                *(self._acall(provider, req, patch_batch_cls) for req in requests)
            )
        )
        # Concurrent wall-clock time is bounded by the slowest parallel patch call
        wall_latency = max(r.usage.latency_ms for r in responses)

        merged_artifact, applied_targets = self._merge_patches(
            stage=stage,
            current_artifact=artifacts[stage.id],
            target_indices=target_indices,
            responses=responses,
        )
        missing = self._missing_targets(stage, target_indices, applied_targets)
        if missing:
            retry_req = self._patch_request(
                stage=stage,
                task_input=task_input,
                artifacts=artifacts,
                target_indices=missing,
                issues=self._issues_for(stage, issues, missing),
                effort=escalated_effort,
                round_index=round_index,
                retry_missing=True,
            )
            retry_resp = await self._acall(provider, retry_req, patch_batch_cls)
            responses.append(retry_resp)
            wall_latency += retry_resp.usage.latency_ms
            merged_artifact, applied_targets = self._merge_patches(
                stage=stage,
                current_artifact=artifacts[stage.id],
                target_indices=target_indices,
                responses=responses,
            )

        combined_usage = UsageStats(
            input_tokens=sum(r.usage.input_tokens for r in responses),
            output_tokens=sum(r.usage.output_tokens for r in responses),
            thought_tokens=sum(r.usage.thought_tokens for r in responses),
            latency_ms=wall_latency,
            cost_usd=sum(r.usage.cost_usd for r in responses),
        )
        record = self._patch_record(
            stage=stage,
            merged_artifact=merged_artifact,
            target_indices=target_indices,
            applied_targets=applied_targets,
            responses=responses,
            usage=combined_usage,
            escalated_effort=escalated_effort,
            previous_effort=previous_effort,
            round_index=round_index,
            step_index=step_index,
            parallel=parallel,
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
        on_event: EventCallback | None = None,
    ) -> RunResult:
        """Synchronously execute the pipeline and return typed artifacts plus cost/savings telemetry."""
        run_id = uuid.uuid4().hex[:6]
        artifacts: dict[str, BaseModel] = {}
        steps: list[StepRecord] = []
        initial_stage_steps: list[StepRecord] = []
        review_steps: list[StepRecord] = []
        total_usage = UsageStats()
        step_counter = 1

        wave_indices = {
            stage.id: index for index, wave in enumerate(self._waves, 1) for stage in wave
        }
        for stage in self.stages:
            active_effort = effort_override or stage.effort
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "stage",
                        ((stage.id, active_effort),),
                        wave_indices[stage.id],
                        len(self._waves),
                        0,
                    )
                )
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
                metadata={
                    "pipeline": self.name,
                    "strategy": strategy_label,
                    "global_invariants": list(self.global_invariants),
                },
            )
            resp = self._call(provider, req, stage.output_schema)
            artifacts[stage.id] = resp.data
            record = self._make_stage_record(
                step_index=step_counter, stage=stage, effort=active_effort, resp=resp
            )
            steps.append(record)
            initial_stage_steps.append(record)
            total_usage = total_usage + resp.usage
            step_counter += 1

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
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "review", ((review.id, review.effort),), None, len(self._waves), round_idx
                    )
                )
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
                    "global_invariants": list(self.global_invariants),
                },
            )
            rev_resp = self._call(provider, rev_req, ReviewVerdict)
            verdict = rev_resp.data
            passed = (
                verdict.decision == "approve"
                and not verdict.blockers
                and verdict.score >= review.min_score
            )
            if not passed and not verdict.issues and round_idx < review.max_reworks:
                clarify_req = self._build_clarify_review_request(
                    rev_req, review, target_stage, verdict
                )
                clarify_resp = self._call(provider, clarify_req, ReviewVerdict)
                rev_resp = dataclasses.replace(
                    clarify_resp,
                    usage=rev_resp.usage + clarify_resp.usage,
                    attempts=rev_resp.attempts + clarify_resp.attempts,
                )
                verdict = rev_resp.data
                passed = (
                    verdict.decision == "approve"
                    and not verdict.blockers
                    and verdict.score >= review.min_score
                )
            final_verdict = verdict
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
                attempts=rev_resp.attempts,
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
                        rerun_records, rerun_usage, step_counter = self._rerun_downstream(
                            provider=provider,
                            target_stage=target_stage,
                            task_input=task_input,
                            artifacts=artifacts,
                            effort_override=effort_override,
                            round_index=rework_rounds,
                            step_counter=step_counter,
                            on_event=on_event,
                        )
                        steps.extend(rerun_records)
                        total_usage = total_usage + rerun_usage
                final_status = "escalated_to_human"
                break

            rework_rounds += 1
            next_effort = ladder.effort_for_rework(rework_rounds)
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "rework",
                        ((target_stage.id, next_effort),),
                        None,
                        len(self._waves),
                        rework_rounds,
                    )
                )
            rework_issues = self._rework_issues(verdict, review)
            failing_indices = self._find_failing_indices(
                target_stage, artifacts[target_stage.id], rework_issues
            )

            if failing_indices and target_stage.item_field:
                merged_artifact, patch_record = self._run_targeted_item_patch(
                    provider=provider,
                    stage=target_stage,
                    task_input=task_input,
                    artifacts=artifacts,
                    target_indices=failing_indices,
                    issues=rework_issues,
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
                rw_sys, rw_user = self._build_stage_prompts(
                    target_stage,
                    task_input,
                    artifacts,
                    rework_issues=rework_issues,
                    previous_artifact=artifacts[target_stage.id],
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
                        "issues": [i.model_dump() for i in rework_issues],
                        "global_invariants": list(self.global_invariants),
                    },
                )
                rw_resp = self._call(provider, rw_req, target_stage.output_schema)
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
                    attempts=rw_resp.attempts,
                )
                steps.append(rw_record)
                total_usage = total_usage + rw_resp.usage
                step_counter += 1

            # Downstream artifacts derived from the pre-rework target are now
            # stale; regenerate them before any approval can be reported.
            rerun_records, rerun_usage, step_counter = self._rerun_downstream(
                provider=provider,
                target_stage=target_stage,
                task_input=task_input,
                artifacts=artifacts,
                effort_override=effort_override,
                round_index=rework_rounds,
                step_counter=step_counter,
                on_event=on_event,
            )
            steps.extend(rerun_records)
            total_usage = total_usage + rerun_usage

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

    async def arun(
        self,
        task_input: str,
        *,
        provider: ModelProvider,
        effort_override: Effort | None = None,
        skip_review: bool = False,
        strategy_label: str = "thinkshift",
        parallel_patches: bool = True,
        on_event: EventCallback | None = None,
    ) -> RunResult:
        """Asynchronously execute independent DAG waves and parallel item patches.

        At most ``max_concurrency`` provider calls are in flight at once.
        """
        semaphore = (
            asyncio.Semaphore(self.max_concurrency) if self.max_concurrency is not None else None
        )
        token = _ACTIVE_SEMAPHORE.set(semaphore)
        try:
            return await self._arun_impl(
                task_input,
                provider=provider,
                effort_override=effort_override,
                skip_review=skip_review,
                strategy_label=strategy_label,
                parallel_patches=parallel_patches,
                on_event=on_event,
            )
        finally:
            _ACTIVE_SEMAPHORE.reset(token)

    async def _arun_impl(
        self,
        task_input: str,
        *,
        provider: ModelProvider,
        effort_override: Effort | None,
        skip_review: bool,
        strategy_label: str,
        parallel_patches: bool,
        on_event: EventCallback | None,
    ) -> RunResult:
        run_id = uuid.uuid4().hex[:6]
        artifacts: dict[str, BaseModel] = {}
        steps: list[StepRecord] = []
        initial_stage_steps: list[StepRecord] = []
        review_steps: list[StepRecord] = []
        total_usage = UsageStats()
        step_counter = 1

        # 1. Execute topological waves concurrently
        for wave_index, wave in enumerate(self._waves, 1):
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "stage",
                        tuple((stage.id, effort_override or stage.effort) for stage in wave),
                        wave_index,
                        len(self._waves),
                        0,
                    )
                )
            wave_coros = []
            wave_efforts: list[Effort] = []
            for stage in wave:
                active_effort = effort_override or stage.effort
                wave_efforts.append(active_effort)
                sys_p, user_p = self._build_stage_prompts(stage, task_input, artifacts)
                req = ProviderRequest(
                    stage_id=stage.id,
                    kind="stage",
                    role=stage.role,
                    system_prompt=sys_p,
                    user_prompt=user_p,
                    effort=active_effort,
                    model=stage.model,
                    round_index=0,
                    metadata={
                        "pipeline": self.name,
                        "strategy": strategy_label,
                        "global_invariants": list(self.global_invariants),
                        "async_wave_size": len(wave),
                    },
                )
                wave_coros.append(self._acall(provider, req, stage.output_schema))

            wave_responses = await asyncio.gather(*wave_coros)
            wave_wall_ms = max(r.usage.latency_ms for r in wave_responses)

            for stage, effort, resp in zip(wave, wave_efforts, wave_responses, strict=True):
                artifacts[stage.id] = resp.data
                record = self._make_stage_record(
                    step_index=step_counter, stage=stage, effort=effort, resp=resp
                )
                steps.append(record)
                initial_stage_steps.append(record)
                step_counter += 1

            # Track true wall-clock wave latency while summing token & dollar cost across branches
            total_usage = UsageStats(
                input_tokens=total_usage.input_tokens + sum(r.usage.input_tokens for r in wave_responses),
                output_tokens=total_usage.output_tokens + sum(r.usage.output_tokens for r in wave_responses),
                thought_tokens=total_usage.thought_tokens + sum(r.usage.thought_tokens for r in wave_responses),
                latency_ms=total_usage.latency_ms + wave_wall_ms,
                cost_usd=total_usage.cost_usd + sum(r.usage.cost_usd for r in wave_responses),
            )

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

        # 2. Isolated lead review + parallel escalated rework loop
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
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "review", ((review.id, review.effort),), None, len(self._waves), round_idx
                    )
                )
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
                    "global_invariants": list(self.global_invariants),
                },
            )
            rev_resp = await self._acall(provider, rev_req, ReviewVerdict)
            verdict = rev_resp.data
            passed = (
                verdict.decision == "approve"
                and not verdict.blockers
                and verdict.score >= review.min_score
            )
            if not passed and not verdict.issues and round_idx < review.max_reworks:
                clarify_req = self._build_clarify_review_request(
                    rev_req, review, target_stage, verdict
                )
                clarify_resp = await self._acall(provider, clarify_req, ReviewVerdict)
                rev_resp = dataclasses.replace(
                    clarify_resp,
                    usage=rev_resp.usage + clarify_resp.usage,
                    attempts=rev_resp.attempts + clarify_resp.attempts,
                )
                verdict = rev_resp.data
                passed = (
                    verdict.decision == "approve"
                    and not verdict.blockers
                    and verdict.score >= review.min_score
                )
            final_verdict = verdict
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
                attempts=rev_resp.attempts,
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
                        rerun_records, rerun_usage, step_counter = await self._arerun_downstream(
                            provider=provider,
                            target_stage=target_stage,
                            task_input=task_input,
                            artifacts=artifacts,
                            effort_override=effort_override,
                            round_index=rework_rounds,
                            step_counter=step_counter,
                            on_event=on_event,
                        )
                        steps.extend(rerun_records)
                        total_usage = total_usage + rerun_usage
                final_status = "escalated_to_human"
                break

            rework_rounds += 1
            next_effort = ladder.effort_for_rework(rework_rounds)
            if on_event is not None:
                on_event(
                    PipelineEvent(
                        "rework",
                        ((target_stage.id, next_effort),),
                        None,
                        len(self._waves),
                        rework_rounds,
                    )
                )
            rework_issues = self._rework_issues(verdict, review)
            failing_indices = self._find_failing_indices(
                target_stage, artifacts[target_stage.id], rework_issues
            )

            if failing_indices and target_stage.item_field:
                merged_artifact, patch_record = await self._arun_targeted_item_patch(
                    provider=provider,
                    stage=target_stage,
                    task_input=task_input,
                    artifacts=artifacts,
                    target_indices=failing_indices,
                    issues=rework_issues,
                    escalated_effort=next_effort,
                    previous_effort=current_stage_effort,
                    round_index=rework_rounds,
                    step_index=step_counter,
                    parallel_patches=parallel_patches,
                )
                artifacts[target_stage.id] = merged_artifact
                steps.append(patch_record)
                total_usage = total_usage + patch_record.usage
                step_counter += 1
            else:
                rw_sys, rw_user = self._build_stage_prompts(
                    target_stage,
                    task_input,
                    artifacts,
                    rework_issues=rework_issues,
                    previous_artifact=artifacts[target_stage.id],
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
                        "issues": [i.model_dump() for i in rework_issues],
                        "global_invariants": list(self.global_invariants),
                    },
                )
                rw_resp = await self._acall(provider, rw_req, target_stage.output_schema)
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
                    attempts=rw_resp.attempts,
                )
                steps.append(rw_record)
                total_usage = total_usage + rw_resp.usage
                step_counter += 1

            # Downstream artifacts derived from the pre-rework target are now
            # stale; regenerate them before any approval can be reported.
            rerun_records, rerun_usage, step_counter = await self._arerun_downstream(
                provider=provider,
                target_stage=target_stage,
                task_input=task_input,
                artifacts=artifacts,
                effort_override=effort_override,
                round_index=rework_rounds,
                step_counter=step_counter,
                on_event=on_event,
            )
            steps.extend(rerun_records)
            total_usage = total_usage + rerun_usage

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
        return BenchmarkReport(
            pipeline_name=self.name, task_preview=preview, rows=rows, provider=provider.name
        )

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
                "global_invariants": list(self.global_invariants),
                "benchmark_eval": True,
            },
        )
        return self._call(provider, req, ReviewVerdict).data
