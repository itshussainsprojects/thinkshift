"""End-to-end orchestration tests: tiered effort, context isolation, targeted patch, HITL, DAG."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel

from thinkshift import (
    ChecklistRule,
    Effort,
    Pipeline,
    ReviewIssue,
    ReviewSeverity,
    ReviewSpec,
    ReviewVerdict,
    StageSpec,
)
from thinkshift.demos import (
    DEFAULT_API_SPEC_TASK,
    DEFAULT_STORYBOARD_TASK,
    Storyboard,
    build_api_spec_pipeline,
    build_storyboard_pipeline,
)
from thinkshift.providers import MockProvider, ProviderRequest


def test_storyboard_surgical_rework_and_effort_escalation() -> None:
    provider = MockProvider()
    pipeline = build_storyboard_pipeline()
    result = pipeline.run(DEFAULT_STORYBOARD_TASK, provider=provider)

    assert result.status == "approved"
    assert result.rework_rounds == 1
    assert result.final_verdict is not None
    assert result.final_verdict.score >= 9.0
    assert result.final_verdict.blockers == []

    # Verify stage efforts: LOW -> MEDIUM -> MEDIUM -> HIGH (review) -> HIGH (patch) -> HIGH (review)
    efforts = [(s.stage_id, s.kind, s.effort, s.escalated_from) for s in result.steps]
    assert efforts == [
        ("beat_sheet", "stage", Effort.LOW, None),
        ("script", "stage", Effort.MEDIUM, None),
        ("storyboard", "stage", Effort.MEDIUM, None),
        ("director_gate", "review", Effort.HIGH, None),
        ("storyboard", "patch", Effort.HIGH, Effort.MEDIUM),
        ("director_gate", "review", Effort.HIGH, None),
    ]

    # Verify surgical rework touched ONLY shots[2] and shots[4], leaving [0, 1, 3, 5] identical
    before = result.initial_artifacts["storyboard"]
    after = result.artifacts["storyboard"]
    assert isinstance(before, Storyboard) and isinstance(after, Storyboard)
    for untouched in (0, 1, 3, 5):
        assert before.shots[untouched] == after.shots[untouched]
    assert before.shots[2] != after.shots[2]
    assert before.shots[4] != after.shots[4]

    # Verify positive cost savings compared against estimated all-high baseline
    assert result.baseline_all_high_cost_usd > result.total_usage.cost_usd
    assert result.cost_savings_pct > 0.0


def test_context_isolation_strips_author_scratchpad_from_reviewer() -> None:
    provider = MockProvider()
    pipeline = build_storyboard_pipeline()
    pipeline.run(DEFAULT_STORYBOARD_TASK, provider=provider)

    review_requests = [r for r in provider.requests if r.kind == "review"]
    assert len(review_requests) == 2
    for req in review_requests:
        assert req.metadata.get("isolate_context") is True
        assert "ZERO access to how the author reasoned" in req.system_prompt
        # Reviewer prompt should never include prior rework instructions or patch hints
        assert "Mandatory Reviewer Fixes" not in req.user_prompt
        assert "REWRITE_REQUIRED" not in req.user_prompt


def test_api_spec_showcase_passes_after_targeted_patch() -> None:
    provider = MockProvider()
    pipeline = build_api_spec_pipeline()
    result = pipeline.run(DEFAULT_API_SPEC_TASK, provider=provider)

    assert result.status == "approved"
    assert result.rework_rounds == 1
    patch_steps = [s for s in result.steps if s.kind == "patch"]
    assert len(patch_steps) == 1
    assert patch_steps[0].patched_targets == ["endpoints[1]", "endpoints[3]"]
    assert patch_steps[0].escalated_from == Effort.MEDIUM
    assert patch_steps[0].effort == Effort.HIGH


def test_blocker_forces_reject_even_if_model_says_approve() -> None:
    verdict = ReviewVerdict(
        decision="approve",
        score=9.5,
        summary="Looks mostly ok",
        issues=[
            ReviewIssue(
                target="shots[0]",
                rule="continuity",
                severity=ReviewSeverity.BLOCKER,
                reason="Missing prop",
                fix_hint="Restore lantern",
            )
        ],
    )
    assert verdict.decision == "reject"
    assert len(verdict.blockers) == 1


def test_multi_round_escalation_and_hitl_fallback() -> None:
    class Draft(BaseModel):
        body: str

    seen_efforts: list[Effort] = []

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        if req.kind == "review":
            return ReviewVerdict(
                decision="reject",
                score=5.0,
                summary="Still weak",
                issues=[
                    ReviewIssue(
                        target="stage",
                        rule="rigor",
                        severity=ReviewSeverity.BLOCKER,
                        reason="Missing proof",
                        fix_hint="Add formal bound",
                    )
                ],
            ).model_dump()
        seen_efforts.append(req.effort)
        return {"body": f"draft-round-{req.round_index}"}

    hitl_called: list[str] = []

    def on_hitl(artifact: BaseModel, verdict: ReviewVerdict) -> BaseModel:
        hitl_called.append(verdict.summary)
        return Draft(body="human-approved-final")

    pipeline = Pipeline(
        name="escalation-test",
        stages=[
            StageSpec(
                id="draft",
                role="Writer",
                prompt="Write draft",
                effort=Effort.LOW,
                escalate_to=[Effort.HIGH, Effort.MAX],
                output_schema=Draft,
            )
        ],
        review=ReviewSpec(
            effort=Effort.HIGH,
            max_reworks=2,
            checklist=[ChecklistRule(id="rigor", description="Must be rigorous")],
        ),
        on_hitl=on_hitl,
    )
    result = pipeline.run("Prove theorem", provider=MockProvider(handler=handler))

    assert seen_efforts == [Effort.LOW, Effort.HIGH, Effort.MAX]
    assert result.status == "escalated_to_human"
    assert result.rework_rounds == 2
    assert hitl_called == ["Still weak"]
    assert isinstance(result.artifacts["draft"], Draft)
    assert result.artifacts["draft"].body == "human-approved-final"


def test_dag_cycle_and_unknown_dependency_validation() -> None:
    class Out(BaseModel):
        text: str

    with pytest.raises(ValueError, match="unknown stage"):
        Pipeline(
            name="bad-dep",
            stages=[
                StageSpec(id="a", role="A", prompt="p", output_schema=Out, depends_on=["missing"])
            ],
        )

    with pytest.raises(ValueError, match="cycle"):
        Pipeline(
            name="cycle",
            stages=[
                StageSpec(id="a", role="A", prompt="p", output_schema=Out, depends_on=["b"]),
                StageSpec(id="b", role="B", prompt="p", output_schema=Out, depends_on=["a"]),
            ],
        )


def test_benchmark_compares_all_three_strategies() -> None:
    pipeline = build_storyboard_pipeline()
    report = pipeline.benchmark(DEFAULT_STORYBOARD_TASK, provider=MockProvider())

    assert [r.strategy for r in report.rows] == ["all-low", "all-high", "thinkshift"]
    low = report.row_for("all-low")
    high = report.row_for("all-high")
    ts = report.row_for("thinkshift")
    assert low is not None and high is not None and ts is not None

    assert low.status == "FAIL"
    assert low.blockers_remaining > 0
    assert high.status == "PASS"
    assert ts.status == "PASS"
    assert ts.cost_usd < high.cost_usd
    assert ts.eval_score >= high.eval_score
