"""Unit tests for Effort ordering, escalation ladders, and provider mapping completeness."""

from thinkshift.effort import (
    ANTHROPIC_THINKING_BUDGET,
    GEMINI_THINKING_LEVEL,
    OPENAI_REASONING_EFFORT,
    Effort,
    EffortLadder,
)


def test_effort_ordering() -> None:
    ordered = [Effort.NONE, Effort.LOW, Effort.MEDIUM, Effort.HIGH, Effort.MAX]
    assert ordered == sorted(reversed(ordered))
    assert Effort.LOW < Effort.MEDIUM < Effort.HIGH < Effort.MAX


def test_ladder_escalates_monotonically_and_caps() -> None:
    ladder = EffortLadder.from_sequence(Effort.LOW, [Effort.MEDIUM, Effort.HIGH, Effort.MAX])
    assert ladder.effort_for_rework(0) == Effort.LOW
    assert ladder.effort_for_rework(1) == Effort.MEDIUM
    assert ladder.effort_for_rework(2) == Effort.HIGH
    assert ladder.effort_for_rework(3) == Effort.MAX
    assert ladder.effort_for_rework(10) == Effort.MAX


def test_ladder_never_downgrades() -> None:
    ladder = EffortLadder.from_sequence(Effort.HIGH, [Effort.LOW, Effort.MEDIUM])
    assert ladder.effort_for_rework(1) == Effort.HIGH


def test_all_effort_tiers_mapped_for_every_provider() -> None:
    for tier in Effort:
        assert tier in GEMINI_THINKING_LEVEL
        assert tier in OPENAI_REASONING_EFFORT
        assert tier in ANTHROPIC_THINKING_BUDGET
