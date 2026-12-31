"""Unified reasoning / thinking effort tiers and escalation ladders across LLM providers."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

_EFFORT_ORDER: tuple[str, ...] = ("none", "low", "medium", "high", "max")


class Effort(StrEnum):
    """Cross-provider thinking / reasoning intensity tier."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    MAX = "max"

    @property
    def rank(self) -> int:
        return _EFFORT_ORDER.index(self.value)

    @property
    def short_label(self) -> str:
        return {
            Effort.NONE: "NONE",
            Effort.LOW: "LOW",
            Effort.MEDIUM: "MED",
            Effort.HIGH: "HIGH",
            Effort.MAX: "MAX",
        }[self]

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Effort):
            return NotImplemented
        return self.rank < other.rank

    def __le__(self, other: object) -> bool:
        if not isinstance(other, Effort):
            return NotImplemented
        return self.rank <= other.rank

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, Effort):
            return NotImplemented
        return self.rank > other.rank

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, Effort):
            return NotImplemented
        return self.rank >= other.rank


# Official cross-provider parameter mappings
GEMINI_THINKING_LEVEL: dict[Effort, str] = {
    Effort.NONE: "minimal",
    Effort.LOW: "low",
    Effort.MEDIUM: "medium",
    Effort.HIGH: "high",
    Effort.MAX: "xhigh",
}

OPENAI_REASONING_EFFORT: dict[Effort, str | None] = {
    Effort.NONE: None,
    Effort.LOW: "low",
    Effort.MEDIUM: "medium",
    Effort.HIGH: "high",
    Effort.MAX: "high",
}

ANTHROPIC_THINKING_BUDGET: dict[Effort, int] = {
    Effort.NONE: 0,
    Effort.LOW: 1024,
    Effort.MEDIUM: 4096,
    Effort.HIGH: 12000,
    Effort.MAX: 24000,
}

# Relative thought-token & latency multipliers used for transparent all-high baseline estimates
EFFORT_THOUGHT_MULTIPLIER: dict[Effort, float] = {
    Effort.NONE: 0.0,
    Effort.LOW: 0.25,
    Effort.MEDIUM: 0.55,
    Effort.HIGH: 1.0,
    Effort.MAX: 1.65,
}


@dataclass(frozen=True)
class EffortLadder:
    """Deterministic escalation schedule for a stage undergoing rework."""

    base: Effort
    escalate_to: tuple[Effort, ...] = (Effort.HIGH, Effort.MAX)

    def effort_for_rework(self, rework_round: int) -> Effort:
        """Return the effort tier for a 1-indexed rework round without ever downgrading."""
        if rework_round <= 0:
            return self.base
        higher_steps = [tier for tier in self.escalate_to if tier > self.base]
        if not higher_steps:
            return self.base
        idx = min(rework_round - 1, len(higher_steps) - 1)
        return higher_steps[idx]

    @classmethod
    def from_sequence(
        cls,
        base: Effort,
        escalate_to: Sequence[Effort] | None = None,
    ) -> EffortLadder:
        steps = tuple(escalate_to) if escalate_to is not None else (Effort.HIGH, Effort.MAX)
        return cls(base=base, escalate_to=steps)
