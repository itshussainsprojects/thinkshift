"""Regression tests for surgical rework edge cases and the provider retry/concurrency layer."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from thinkshift import (
    NO_RETRY,
    Effort,
    Pipeline,
    RetryPolicy,
    ReviewIssue,
    ReviewSeverity,
    ReviewSpec,
    StageSpec,
    StructuredOutputError,
    UsageStats,
)
from thinkshift.engine import _group_adjacent
from thinkshift.providers import (
    AnthropicProvider,
    GeminiProvider,
    MockProvider,
    ModelProvider,
    OpenAIProvider,
    ProviderRequest,
    ProviderResponse,
)
from thinkshift.resilience import acall_structured, call_structured, is_transient_error


class Shot(BaseModel):
    n: int
    v: str


class Board(BaseModel):
    shots: list[Shot]


class Note(BaseModel):
    text: str


def _board_pipeline(
    *,
    max_reworks: int = 1,
    context_window: int = 1,
    retry_policy: RetryPolicy | None = None,
    max_concurrency: int | None = 8,
) -> Pipeline:
    return Pipeline(
        name="board-test",
        stages=[
            StageSpec(
                id="board",
                role="DP",
                prompt="Build 4 shots",
                output_schema=Board,
                item_field="shots",
                effort=Effort.MEDIUM,
                context_window=context_window,
            )
        ],
        review=ReviewSpec(
            id="director",
            target_stage="board",
            effort=Effort.HIGH,
            max_reworks=max_reworks,
            min_score=8.0,
        ),
        retry_policy=retry_policy or NO_RETRY,
        max_concurrency=max_concurrency,
    )


# ---------------------------------------------------------------------------
# Bug 1: Score-only / empty-issues rejection must not blindly rebuild stage
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_async", [False, True])
def test_empty_issues_rejection_clarifies_and_runs_surgical_patch(use_async: bool) -> None:
    review_calls = 0

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        nonlocal review_calls
        if req.kind == "stage":
            return {"shots": [{"n": i, "v": f"orig{i}"} for i in range(4)]}
        if req.kind == "review":
            review_calls += 1
            if review_calls == 1:
                return {"decision": "reject", "score": 7.0, "summary": "too weak", "issues": []}
            if review_calls == 2:
                assert req.metadata.get("clarify_empty_issues") is True
                assert "ZERO access to how the author reasoned" in req.system_prompt
                return {
                    "decision": "reject",
                    "score": 7.0,
                    "summary": "shot 2 is weak",
                    "issues": [
                        {
                            "target": "shots[2]",
                            "rule": "continuity",
                            "severity": "blocker",
                            "reason": "wrong lighting",
                            "fix_hint": "restore storm lighting",
                        }
                    ],
                }
            return {"decision": "approve", "score": 9.2, "summary": "fixed", "issues": []}
        # Patch call: only shots[2] should be rewritten
        assert req.target_indices == (2,)
        return {"patches": [{"index": 2, "item": {"n": 2, "v": "fixed2"}}]}

    pipeline = _board_pipeline(max_reworks=1)
    provider = MockProvider(handler=handler)
    result = (
        asyncio.run(pipeline.arun("Storm harbor", provider=provider))
        if use_async
        else pipeline.run("Storm harbor", provider=provider)
    )

    assert result.status == "approved"
    assert review_calls == 3
    review_step = next(s for s in result.steps if s.kind == "review")
    assert review_step.attempts == 2
    patch_steps = [s for s in result.steps if s.kind == "patch"]
    assert len(patch_steps) == 1
    assert patch_steps[0].patched_targets == ["shots[2]"]
    final_board = result.artifacts["board"]
    assert isinstance(final_board, Board)
    assert [s.v for s in final_board.shots] == ["orig0", "orig1", "fixed2", "orig3"]


def test_stubborn_empty_issues_rejection_synthesizes_issue_and_keeps_previous_artifact() -> None:
    rework_prompts: list[str] = []

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        if req.kind == "stage":
            if req.metadata.get("rework"):
                rework_prompts.append(req.user_prompt)
                return {"shots": [{"n": i, "v": f"revised{i}"} for i in range(4)]}
            return {"shots": [{"n": i, "v": f"orig{i}"} for i in range(4)]}
        if req.kind == "review":
            return {"decision": "reject", "score": 7.0, "summary": "flat pacing", "issues": []}
        return {"patches": []}

    result = _board_pipeline(max_reworks=1).run("Storm harbor", provider=MockProvider(handler=handler))

    assert len(rework_prompts) == 1
    prompt = rework_prompts[0]
    assert "min_score" in prompt
    assert "flat pacing" in prompt
    assert "Previous Artifact (Rejected)" in prompt
    assert '"orig0"' in prompt
    assert "Resolve every blocker:\n[]" not in prompt
    assert result.status == "escalated_to_human"


def test_warn_only_low_score_rejection_still_triggers_surgical_item_patch() -> None:
    seen_review = 0

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        nonlocal seen_review
        if req.kind == "stage":
            return {"shots": [{"n": i, "v": f"orig{i}"} for i in range(4)]}
        if req.kind == "review":
            seen_review += 1
            if seen_review == 1:
                # Decision approve, 0 blockers, but score < min_score with a warn on shots[1]
                return {
                    "decision": "approve",
                    "score": 7.4,
                    "summary": "minor dip in shot 1",
                    "issues": [
                        ReviewIssue(
                            target="shots[1]",
                            rule="pacing",
                            severity=ReviewSeverity.WARN,
                            reason="too static",
                            fix_hint="add camera move",
                        ).model_dump()
                    ],
                }
            return {"decision": "approve", "score": 8.9, "summary": "solid", "issues": []}
        assert req.target_indices == (1,)
        return {"patches": [{"index": 1, "item": {"n": 1, "v": "patched1"}}]}

    result = _board_pipeline(max_reworks=1).run("Storm harbor", provider=MockProvider(handler=handler))

    assert result.status == "approved"
    # No clarification call was needed because warn-level findings were already present
    assert seen_review == 2
    final_board = result.artifacts["board"]
    assert isinstance(final_board, Board)
    assert [s.v for s in final_board.shots] == ["orig0", "patched1", "orig2", "orig3"]


# ---------------------------------------------------------------------------
# Bug 2: Mismatched patch indices must retry and never lie in patched_targets
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_async", [False, True])
def test_mismatched_patch_index_retries_once_and_recovers(use_async: bool) -> None:
    patch_calls = 0

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        nonlocal patch_calls
        if req.kind == "stage":
            return {"shots": [{"n": i, "v": f"orig{i}"} for i in range(4)]}
        if req.kind == "review":
            shots = (req.metadata.get("artifact") or {}).get("shots", [])
            if shots[1]["v"] == "fixed1":
                return {"decision": "approve", "score": 9.1, "summary": "ok", "issues": []}
            return {
                "decision": "reject",
                "score": 5.5,
                "issues": [
                    {
                        "target": "shots[1]",
                        "rule": "c",
                        "reason": "broken",
                        "fix_hint": "fix shot 1",
                    }
                ],
            }
        patch_calls += 1
        if patch_calls == 1:
            return {"patches": [{"index": 3, "item": {"n": 3, "v": "WRONG"}}]}
        assert req.metadata.get("retry_missing_targets") is True
        assert req.target_indices == (1,)
        return {"patches": [{"index": 1, "item": {"n": 1, "v": "fixed1"}}]}

    pipeline = _board_pipeline(max_reworks=1)
    provider = MockProvider(handler=handler)
    result = (
        asyncio.run(pipeline.arun("t", provider=provider))
        if use_async
        else pipeline.run("t", provider=provider)
    )

    assert patch_calls == 2
    assert result.status == "approved"
    patch_step = next(s for s in result.steps if s.kind == "patch")
    assert patch_step.patched_targets == ["shots[1]"]
    assert "unpatched" not in patch_step.detail
    final_board = result.artifacts["board"]
    assert isinstance(final_board, Board)
    assert [s.v for s in final_board.shots] == ["orig0", "fixed1", "orig2", "orig3"]


@pytest.mark.parametrize("use_async", [False, True])
def test_persistent_mismatched_patch_index_reports_empty_targets_honestly(use_async: bool) -> None:
    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        if req.kind == "stage":
            return {"shots": [{"n": i, "v": f"orig{i}"} for i in range(4)]}
        if req.kind == "review":
            return {
                "decision": "reject",
                "score": 5.0,
                "issues": [
                    {"target": "shots[1]", "rule": "c", "reason": "bad", "fix_hint": "fix"}
                ],
            }
        # Always returns wrong index 3
        return {"patches": [{"index": 3, "item": {"n": 3, "v": "WRONG"}}]}

    pipeline = _board_pipeline(max_reworks=1)
    provider = MockProvider(handler=handler)
    result = (
        asyncio.run(pipeline.arun("t", provider=provider))
        if use_async
        else pipeline.run("t", provider=provider)
    )

    patch_step = next(s for s in result.steps if s.kind == "patch")
    assert patch_step.patched_targets == []
    assert "fixed 0/4 shots" in patch_step.detail
    assert "unpatched: shots[1]" in patch_step.detail
    final_board = result.artifacts["board"]
    assert isinstance(final_board, Board)
    # Untouched shot 3 was NOT overwritten and shot 1 remained orig1
    assert [s.v for s in final_board.shots] == ["orig0", "orig1", "orig2", "orig3"]


# ---------------------------------------------------------------------------
# Bug 3: Adjacent targets within context_window must be grouped, not stale-parallel
# ---------------------------------------------------------------------------


def test_group_adjacent_respects_context_window() -> None:
    assert _group_adjacent([1, 2], window=1) == [[1, 2]]
    assert _group_adjacent([0, 3], window=1) == [[0], [3]]
    assert _group_adjacent([0, 1, 3], window=1) == [[0, 1], [3]]
    assert _group_adjacent([1, 2], window=0) == [[1], [2]]
    assert _group_adjacent([0, 2, 5], window=2) == [[0, 2], [5]]


def test_parallel_patch_groups_adjacent_shots_and_fans_out_distant_shots() -> None:
    seen_groups: list[tuple[int, ...]] = []
    review_calls = 0

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        nonlocal review_calls
        if req.kind == "stage":
            return {"shots": [{"n": i, "v": f"orig{i}"} for i in range(6)]}
        if req.kind == "review":
            review_calls += 1
            if review_calls == 1:
                # shots[1] & shots[2] are adjacent (gap 1 <= window 1); shots[5] is distant
                return {
                    "decision": "reject",
                    "score": 5.0,
                    "issues": [
                        {"target": "shots[1]", "rule": "c", "reason": "r1", "fix_hint": "f1"},
                        {"target": "shots[2]", "rule": "c", "reason": "r2", "fix_hint": "f2"},
                        {"target": "shots[5]", "rule": "c", "reason": "r5", "fix_hint": "f5"},
                    ],
                }
            return {"decision": "approve", "score": 9.3, "summary": "ok", "issues": []}
        seen_groups.append(req.target_indices)
        return {
            "patches": [
                {"index": idx, "item": {"n": idx, "v": f"new{idx}"}} for idx in req.target_indices
            ]
        }

    pipeline = _board_pipeline(max_reworks=1, context_window=1)
    result = asyncio.run(pipeline.arun("t", provider=MockProvider(handler=handler), parallel_patches=True))

    assert result.status == "approved"
    assert sorted(seen_groups) == [(1, 2), (5,)]
    final_board = result.artifacts["board"]
    assert isinstance(final_board, Board)
    assert [s.v for s in final_board.shots] == ["orig0", "new1", "new2", "orig3", "orig4", "new5"]


# ---------------------------------------------------------------------------
# Resilience layer: validation feedback retries, transient backoff, timeout, concurrency
# ---------------------------------------------------------------------------


def test_invalid_structured_output_retries_with_feedback_and_accounts_wasted_usage() -> None:
    calls = 0
    prompts: list[str] = []

    def handler(req: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        prompts.append(req.user_prompt)
        if calls == 1:
            return {"wrong_field": 123}  # triggers StructuredOutputError via parse_structured
        return {"text": "recovered"}

    provider = MockProvider(handler=handler)
    req = ProviderRequest(
        stage_id="s",
        kind="stage",
        role="Writer",
        system_prompt="sys",
        user_prompt="Write a note",
        effort=Effort.LOW,
    )
    resp = call_structured(provider, req, Note, policy=RetryPolicy(max_attempts=3))

    assert calls == 2
    assert resp.data.text == "recovered"
    assert resp.attempts == 2
    assert "Previous Attempt Rejected" in prompts[1]
    assert "wrong_field" in prompts[1]
    # Usage must account for BOTH the failed attempt and the successful attempt
    single_call = provider._simulate_usage(req, provider.resolve_model(Effort.LOW))
    assert resp.usage.input_tokens == single_call.input_tokens * 2
    assert resp.usage.cost_usd == pytest.approx(single_call.cost_usd * 2)


def test_exhausted_invalid_output_carries_cumulative_usage() -> None:
    provider = MockProvider(handler=lambda _req, _schema: {"bad": True})
    req = ProviderRequest(
        stage_id="s",
        kind="stage",
        role="Writer",
        system_prompt="sys",
        user_prompt="Write a note",
        effort=Effort.LOW,
    )
    with pytest.raises(StructuredOutputError) as exc_info:
        call_structured(provider, req, Note, policy=RetryPolicy(max_attempts=2))

    single_call = provider._simulate_usage(req, provider.resolve_model(Effort.LOW))
    assert exc_info.value.usage.input_tokens == single_call.input_tokens * 2


class _FakeHTTPError(Exception):
    def __init__(self, status_code: int) -> None:
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


def test_transient_errors_retry_with_backoff_while_non_retryable_fail_fast() -> None:
    assert is_transient_error(_FakeHTTPError(429)) is True
    assert is_transient_error(_FakeHTTPError(503)) is True
    assert is_transient_error(TimeoutError("timed out")) is True
    assert is_transient_error(ConnectionError("reset")) is True
    assert is_transient_error(_FakeHTTPError(400)) is False
    assert is_transient_error(ValueError("bad config")) is False

    slept: list[float] = []
    attempts = 0

    class FlakyProvider(ModelProvider):
        name = "flaky"

        def resolve_model(self, effort: Effort, override: str | None = None) -> str:
            return "flaky-1"

        def generate_structured(
            self, request: ProviderRequest, output_schema: type[Any]
        ) -> ProviderResponse[Any]:
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise _FakeHTTPError(429)
            return ProviderResponse(
                data=output_schema.model_validate({"text": "ok"}),
                model="flaky-1",
                usage=UsageStats(input_tokens=10, output_tokens=5, latency_ms=100.0),
            )

    req = ProviderRequest(
        stage_id="s", kind="stage", role="R", system_prompt="s", user_prompt="u", effort=Effort.LOW
    )
    policy = RetryPolicy(max_attempts=3, initial_backoff_s=0.5, jitter_ratio=0.0)
    resp = call_structured(FlakyProvider(), req, Note, policy=policy, sleep=slept.append)

    assert attempts == 3
    assert slept == [0.5, 1.0]
    assert resp.attempts == 3
    assert resp.usage.latency_ms == pytest.approx(1600.0)

    # Non-retryable 400 fails on attempt 1 with zero sleeps
    slept_400: list[float] = []
    calls_400 = 0

    class BadReqProvider(ModelProvider):
        name = "badreq"

        def resolve_model(self, effort: Effort, override: str | None = None) -> str:
            return "bad-1"

        def generate_structured(
            self, request: ProviderRequest, output_schema: type[Any]
        ) -> ProviderResponse[Any]:
            nonlocal calls_400
            calls_400 += 1
            raise _FakeHTTPError(400)

    with pytest.raises(_FakeHTTPError):
        call_structured(BadReqProvider(), req, Note, policy=policy, sleep=slept_400.append)
    assert calls_400 == 1
    assert slept_400 == []


def test_async_timeout_triggers_retry_and_recovers() -> None:
    calls = 0

    class SlowOnceProvider(ModelProvider):
        name = "slow"

        def resolve_model(self, effort: Effort, override: str | None = None) -> str:
            return "slow-1"

        def generate_structured(
            self, request: ProviderRequest, output_schema: type[Any]
        ) -> ProviderResponse[Any]:
            raise NotImplementedError

        async def agenerate_structured(
            self, request: ProviderRequest, output_schema: type[Any]
        ) -> ProviderResponse[Any]:
            nonlocal calls
            calls += 1
            if calls == 1:
                await asyncio.sleep(0.2)
            return ProviderResponse(
                data=output_schema.model_validate({"text": "fast"}),
                model="slow-1",
                usage=UsageStats(input_tokens=5, output_tokens=5, latency_ms=10.0),
            )

    req = ProviderRequest(
        stage_id="s", kind="stage", role="R", system_prompt="s", user_prompt="u", effort=Effort.LOW
    )

    async def _no_sleep(_: float) -> None:
        return None

    policy = RetryPolicy(max_attempts=2, timeout_s=0.05, initial_backoff_s=0.0, jitter_ratio=0.0)
    resp = asyncio.run(acall_structured(SlowOnceProvider(), req, Note, policy=policy, sleep=_no_sleep))
    assert calls == 2
    assert resp.attempts == 2
    assert resp.data.text == "fast"


def test_pipeline_max_concurrency_caps_inflight_async_calls() -> None:
    in_flight = 0
    peak_in_flight = 0

    class ConcurrencyProbeProvider(ModelProvider):
        name = "probe"

        def resolve_model(self, effort: Effort, override: str | None = None) -> str:
            return "probe-1"

        def generate_structured(
            self, request: ProviderRequest, output_schema: type[Any]
        ) -> ProviderResponse[Any]:
            raise NotImplementedError

        async def agenerate_structured(
            self, request: ProviderRequest, output_schema: type[Any]
        ) -> ProviderResponse[Any]:
            nonlocal in_flight, peak_in_flight
            in_flight += 1
            peak_in_flight = max(peak_in_flight, in_flight)
            try:
                await asyncio.sleep(0.03)
                return ProviderResponse(
                    data=output_schema.model_validate({"text": request.stage_id}),
                    model="probe-1",
                    usage=UsageStats(input_tokens=10, output_tokens=5, latency_ms=30.0),
                )
            finally:
                in_flight -= 1

    stages = [
        StageSpec(id=f"s{i}", role="W", prompt="p", output_schema=Note, effort=Effort.LOW)
        for i in range(6)
    ]
    pipeline = Pipeline(name="cap", stages=stages, max_concurrency=2, retry_policy=NO_RETRY)
    result = asyncio.run(pipeline.arun("t", provider=ConcurrencyProbeProvider()))

    assert result.status == "completed"
    assert peak_in_flight == 2


def test_real_providers_wrap_bad_json_as_structured_output_error_with_usage() -> None:
    req = ProviderRequest(
        stage_id="s", kind="stage", role="R", system_prompt="s", user_prompt="u", effort=Effort.LOW
    )

    # OpenAI
    fake_oai = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **_kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="not json"))],
                    usage=SimpleNamespace(
                        prompt_tokens=120, completion_tokens=30, completion_tokens_details=None
                    ),
                )
            )
        )
    )
    with pytest.raises(StructuredOutputError) as oai_exc:
        OpenAIProvider(client=fake_oai).generate_structured(req, Note)
    assert oai_exc.value.usage.input_tokens == 120
    assert oai_exc.value.raw_text == "not json"

    # Gemini
    fake_gem = SimpleNamespace(
        interactions=SimpleNamespace(
            create=lambda **_kw: SimpleNamespace(
                output_text="{bad",
                usage=SimpleNamespace(
                    total_input_tokens=80, total_output_tokens=20, total_thought_tokens=10
                ),
            )
        )
    )
    with pytest.raises(StructuredOutputError) as gem_exc:
        GeminiProvider(client=fake_gem).generate_structured(req, Note)
    assert gem_exc.value.usage.input_tokens == 80
    assert gem_exc.value.usage.thought_tokens == 10

    # Anthropic
    fake_ant = SimpleNamespace(
        messages=SimpleNamespace(
            create=lambda **_kw: SimpleNamespace(
                content=[SimpleNamespace(type="text", text='{"wrong": 1}')],
                usage=SimpleNamespace(
                    input_tokens=90, output_tokens=25, output_tokens_details=None
                ),
            )
        )
    )
    with pytest.raises(StructuredOutputError) as ant_exc:
        AnthropicProvider(client=fake_ant).generate_structured(req, Note)
    assert ant_exc.value.usage.input_tokens == 90
    assert ant_exc.value.usage.output_tokens == 25


def test_retry_policy_rejects_invalid_parameters() -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        RetryPolicy(max_attempts=0)
    with pytest.raises(ValueError, match="timeout_s"):
        RetryPolicy(timeout_s=0)
    with pytest.raises(ValueError, match="jitter_ratio"):
        RetryPolicy(jitter_ratio=1.0)
    with pytest.raises(ValueError, match="max_concurrency"):
        Pipeline(
            name="bad",
            stages=[StageSpec(id="a", role="A", prompt="p", output_schema=Note)],
            max_concurrency=0,
        )
