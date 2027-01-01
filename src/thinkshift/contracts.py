"""Typed Pydantic v2 contracts for stages, isolated reviews, targeted patches, and traces."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from thinkshift.effort import Effort

StrategyName = Literal["all-low", "all-high", "thinkshift"]

_INDEX_PATTERN = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\[(\d+)\]$")


class UsageStats(BaseModel):
    """Token, latency, and estimated USD cost accounting for a call or full run."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    thought_tokens: int = Field(default=0, ge=0)
    latency_ms: float = Field(default=0.0, ge=0.0)
    cost_usd: float = Field(default=0.0, ge=0.0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens + self.thought_tokens

    def __add__(self, other: UsageStats) -> UsageStats:
        return UsageStats(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            thought_tokens=self.thought_tokens + other.thought_tokens,
            latency_ms=self.latency_ms + other.latency_ms,
            cost_usd=self.cost_usd + other.cost_usd,
        )


class ChecklistRule(BaseModel):
    """Single review dimension evaluated by the lead reviewer gate."""

    id: str = Field(min_length=1)
    description: str = Field(min_length=1)
    required: bool = True


class ReviewSeverity(StrEnum):
    BLOCKER = "blocker"
    WARN = "warn"


class ReviewIssue(BaseModel):
    """Actionable finding emitted by the context-isolated lead reviewer."""

    target: str = Field(
        description=(
            "Target location of the defect: either 'stage' for whole-artifact rework "
            "or '<item_field>[<0-based-index>]' (e.g., 'shots[2]') for surgical item rework."
        )
    )
    rule: str = Field(description="Checklist rule ID violated.")
    severity: ReviewSeverity = Field(default=ReviewSeverity.BLOCKER)
    reason: str = Field(description="Concise explanation of what failed.")
    fix_hint: str = Field(description="Concrete instruction to resolve the defect.")

    def parse_item_index(self, item_field: str | None) -> int | None:
        """Extract 0-based index when target references '<item_field>[idx]'."""
        if not item_field:
            return None
        match = _INDEX_PATTERN.match(self.target.strip())
        if not match:
            return None
        field_name, raw_idx = match.groups()
        if field_name != item_field:
            return None
        return int(raw_idx)


class ReviewVerdict(BaseModel):
    """Structured decision returned by the lead reviewer gate."""

    decision: Literal["approve", "reject"]
    score: float = Field(ge=0.0, le=10.0)
    summary: str = Field(default="")
    issues: list[ReviewIssue] = Field(default_factory=list)

    @property
    def blockers(self) -> list[ReviewIssue]:
        return [issue for issue in self.issues if issue.severity == ReviewSeverity.BLOCKER]

    @model_validator(mode="after")
    def _enforce_blockers_reject(self) -> ReviewVerdict:
        # Defense-in-depth: any blocker finding must force a reject verdict.
        if self.blockers and self.decision == "approve":
            self.decision = "reject"
        return self


class StageSpec(BaseModel):
    """Declarative specification for one pipeline stage."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    id: str = Field(min_length=1)
    role: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    output_schema: type[BaseModel]
    effort: Effort = Effort.MEDIUM
    mode: Literal["divergent", "balanced", "convergent"] = Field(
        default="balanced",
        description=(
            "Cognitive framing for the stage: 'divergent' encourages broad, non-cliché ideation "
            "(best paired with LOW/MEDIUM effort); 'convergent' emphasizes strict precision."
        ),
    )
    model: str | None = None
    depends_on: list[str] = Field(default_factory=list)
    item_field: str | None = Field(
        default=None,
        description=(
            "Optional list field on output_schema (e.g., 'shots') that enables surgical "
            "item-level rework instead of regenerating the entire artifact."
        ),
    )
    escalate_to: list[Effort] = Field(default_factory=lambda: [Effort.HIGH, Effort.MAX])
    context_window: int = Field(
        default=1,
        ge=0,
        le=5,
        description="Number of neighboring items on each side passed read-only during item patching.",
    )

    @model_validator(mode="after")
    def _validate_item_field(self) -> StageSpec:
        if self.item_field is not None and self.item_field not in self.output_schema.model_fields:
            raise ValueError(
                f"Stage '{self.id}' sets item_field='{self.item_field}', "
                f"which is not a field on {self.output_schema.__name__}."
            )
        return self


class ReviewSpec(BaseModel):
    """Specification for the context-isolated lead reviewer gate."""

    id: str = Field(default="lead_review", min_length=1)
    role: str = Field(default="Lead Reviewer", min_length=1)
    target_stage: str | None = None
    effort: Effort = Effort.HIGH
    model: str | None = None
    isolate_context: bool = Field(
        default=True,
        description="When True, strips all author chat history and scratchpads before reviewing.",
    )
    checklist: list[ChecklistRule] = Field(default_factory=list)
    max_reworks: int = Field(default=2, ge=0, le=6)
    min_score: float = Field(default=8.0, ge=0.0, le=10.0)
    extra_context_stages: list[str] | None = Field(
        default=None,
        description=(
            "Explicit allowlist of upstream stage IDs whose final JSON artifacts are shown "
            "to the reviewer. None defaults to all upstream dependencies."
        ),
    )


class StepRecord(BaseModel):
    """Single recorded execution step in the waterfall trace."""

    step_index: int
    stage_id: str
    kind: Literal["stage", "review", "patch"]
    role: str
    model: str
    effort: Effort
    escalated_from: Effort | None = None
    round_index: int = 0
    context_isolated: bool = False
    patched_targets: list[str] = Field(default_factory=list)
    status: Literal["ok", "approved", "rejected", "patched"]
    detail: str = ""
    usage: UsageStats = Field(default_factory=UsageStats)
    verdict: ReviewVerdict | None = None
    attempts: int = Field(
        default=1,
        ge=1,
        description="Provider attempts behind this step (>1 means retries after invalid output or transient errors).",
    )


class RunResult(BaseModel):
    """Complete result, verified artifacts, and cost/savings telemetry of a pipeline run."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    pipeline_name: str
    run_id: str
    strategy: str = "thinkshift"
    status: Literal["approved", "escalated_to_human", "completed"]
    artifacts: dict[str, BaseModel]
    initial_artifacts: dict[str, BaseModel]
    steps: list[StepRecord]
    final_verdict: ReviewVerdict | None = None
    rework_rounds: int = 0
    total_usage: UsageStats = Field(default_factory=UsageStats)
    baseline_all_high_cost_usd: float = 0.0
    baseline_all_high_latency_ms: float = 0.0

    @property
    def cost_savings_pct(self) -> float:
        if self.baseline_all_high_cost_usd <= 0:
            return 0.0
        return (
            (self.baseline_all_high_cost_usd - self.total_usage.cost_usd)
            / self.baseline_all_high_cost_usd
            * 100.0
        )

    @property
    def latency_savings_pct(self) -> float:
        if self.baseline_all_high_latency_ms <= 0:
            return 0.0
        return (
            (self.baseline_all_high_latency_ms - self.total_usage.latency_ms)
            / self.baseline_all_high_latency_ms
            * 100.0
        )

    def to_trace_dict(self) -> dict[str, Any]:
        """Export a JSON-serializable summary of artifacts, verdict, and telemetry."""
        return {
            "pipeline_name": self.pipeline_name,
            "run_id": self.run_id,
            "strategy": self.strategy,
            "status": self.status,
            "rework_rounds": self.rework_rounds,
            "total_usage": self.total_usage.model_dump(),
            # The all-high baseline is formula-estimated, never executed;
            # label it in every export so savings % cannot be quoted as measured.
            "baseline_all_high_is_estimate": True,
            "simulated": bool(self.steps)
            and all(step.model.startswith("mock/") for step in self.steps),
            "baseline_all_high_cost_usd": round(self.baseline_all_high_cost_usd, 6),
            "baseline_all_high_latency_ms": round(self.baseline_all_high_latency_ms, 2),
            "cost_savings_pct": round(self.cost_savings_pct, 1),
            "latency_savings_pct": round(self.latency_savings_pct, 1),
            "final_verdict": self.final_verdict.model_dump() if self.final_verdict else None,
            "steps": [step.model_dump() for step in self.steps],
            "artifacts": {k: v.model_dump() for k, v in self.artifacts.items()},
        }


class BenchmarkRow(BaseModel):
    """Benchmark comparison record for one orchestration strategy."""

    strategy: StrategyName
    status: str
    eval_score: float = Field(ge=0.0, le=10.0)
    blockers_remaining: int = Field(ge=0)
    rework_rounds: int = Field(ge=0)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    thought_tokens: int = Field(ge=0)
    latency_ms: float = Field(ge=0.0)
    cost_usd: float = Field(ge=0.0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens + self.thought_tokens


class BenchmarkReport(BaseModel):
    """Side-by-side comparison across all-low, all-high, and thinkshift strategies."""

    pipeline_name: str
    task_preview: str
    rows: list[BenchmarkRow]
    # Provenance: which provider produced these numbers. "mock" means the
    # values are scripted simulation, not measurements; exports must say so.
    provider: str = "unknown"

    def row_for(self, strategy: StrategyName) -> BenchmarkRow | None:
        for row in self.rows:
            if row.strategy == strategy:
                return row
        return None
