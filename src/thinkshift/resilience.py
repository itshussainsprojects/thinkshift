"""Retry, timeout, and concurrency layer wrapped around every provider call.

Real model calls fail in two very different ways, and ThinkShift handles both:

* **Invalid structured output** (bad JSON / schema mismatch): the call was
  billed, so the wasted usage is kept in the accounting, and the validation
  error plus the rejected output are fed back to the model on the next attempt.
* **Transient transport errors** (timeouts, connection resets, HTTP 408/409/
  425/429/5xx/529): retried with capped exponential backoff and jitter.

Anything else (auth errors, HTTP 400, missing SDKs, config errors) is raised
immediately: retrying would only burn budget.
"""

from __future__ import annotations

import asyncio
import dataclasses
import random
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

from thinkshift.contracts import UsageStats
from thinkshift.providers.base import (
    ModelProvider,
    ProviderRequest,
    ProviderResponse,
    StructuredOutputError,
)

T = TypeVar("T", bound=BaseModel)

RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({408, 409, 425, 429, 500, 502, 503, 504, 529})
_RETRYABLE_NAME_HINTS: tuple[str, ...] = (
    "timeout",
    "ratelimit",
    "connection",
    "overloaded",
    "serviceunavailable",
    "internalserver",
)
MAX_FEEDBACK_CHARS = 2_000


@dataclass(frozen=True)
class RetryPolicy:
    """How provider calls are retried and bounded.

    ``max_attempts`` counts the first call (``1`` disables retries).
    ``timeout_s`` bounds each async attempt; synchronous calls rely on the
    provider SDK's own timeout. Note that a timed-out call delegated to a
    worker thread (the default ``agenerate_structured``) cannot be killed and
    may finish in the background.
    """

    max_attempts: int = 3
    initial_backoff_s: float = 1.0
    max_backoff_s: float = 20.0
    backoff_multiplier: float = 2.0
    jitter_ratio: float = 0.2
    timeout_s: float | None = 600.0
    retry_on_invalid_output: bool = True

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("RetryPolicy.max_attempts must be >= 1.")
        if self.initial_backoff_s < 0 or self.max_backoff_s < 0:
            raise ValueError("RetryPolicy backoff values must be >= 0.")
        if self.backoff_multiplier < 1:
            raise ValueError("RetryPolicy.backoff_multiplier must be >= 1.")
        if not 0 <= self.jitter_ratio < 1:
            raise ValueError("RetryPolicy.jitter_ratio must be in [0, 1).")
        if self.timeout_s is not None and self.timeout_s <= 0:
            raise ValueError("RetryPolicy.timeout_s must be > 0 or None.")

    def backoff_for(self, failed_attempt: int) -> float:
        """Seconds to wait after the 1-indexed ``failed_attempt``."""
        delay = min(
            self.max_backoff_s,
            self.initial_backoff_s * self.backoff_multiplier ** max(0, failed_attempt - 1),
        )
        if self.jitter_ratio and delay > 0:
            delay *= 1.0 + random.uniform(-self.jitter_ratio, self.jitter_ratio)
        return max(0.0, delay)


NO_RETRY = RetryPolicy(max_attempts=1, timeout_s=None)


def is_transient_error(exc: BaseException) -> bool:
    """Best-effort, SDK-agnostic detection of retryable transport errors."""
    if isinstance(exc, StructuredOutputError):
        return False
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True
    candidates = [getattr(exc, attr, None) for attr in ("status_code", "status", "code")]
    candidates.append(getattr(getattr(exc, "response", None), "status_code", None))
    for value in candidates:
        if isinstance(value, int) and not isinstance(value, bool) and value in RETRYABLE_STATUS_CODES:
            return True
    name = type(exc).__name__.lower()
    return any(hint in name for hint in _RETRYABLE_NAME_HINTS)


def _with_feedback(
    original: ProviderRequest, error: StructuredOutputError, failed_attempt: int
) -> ProviderRequest:
    """Re-issue ``original`` with the validation failure appended (latest error only)."""
    detail = str(error)[:MAX_FEEDBACK_CHARS]
    rejected = error.raw_text[:MAX_FEEDBACK_CHARS]
    feedback = (
        "## Previous Attempt Rejected (Invalid Structured Output)\n"
        f"Attempt {failed_attempt} returned output that failed schema validation:\n"
        f"{detail}\n\n"
        f"Rejected output (truncated):\n{rejected}\n\n"
        "Return ONLY corrected JSON that strictly conforms to the required schema."
    )
    return dataclasses.replace(
        original,
        user_prompt=f"{original.user_prompt}\n\n{feedback}",
        metadata={**original.metadata, "retry_attempt": failed_attempt + 1},
    )


def _finalize(
    resp: ProviderResponse[T], wasted: UsageStats, attempts: int
) -> ProviderResponse[T]:
    if attempts == 1 and wasted == UsageStats():
        return resp
    return dataclasses.replace(resp, usage=resp.usage + wasted, attempts=attempts)


def call_structured(
    provider: ModelProvider,
    request: ProviderRequest,
    output_schema: type[T],
    *,
    policy: RetryPolicy | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> ProviderResponse[T]:
    """Synchronous provider call with output-validation feedback and transient retries."""
    policy = policy or RetryPolicy()
    wasted = UsageStats()
    current = request
    for attempt in range(1, policy.max_attempts + 1):
        last = attempt >= policy.max_attempts
        try:
            resp = provider.generate_structured(current, output_schema)
        except StructuredOutputError as exc:
            wasted = wasted + exc.usage
            if last or not policy.retry_on_invalid_output:
                exc.usage = wasted  # cumulative spend of every failed attempt
                raise
            current = _with_feedback(request, exc, attempt)
            continue
        except Exception as exc:
            if last or not is_transient_error(exc):
                raise
            delay = policy.backoff_for(attempt)
            sleep(delay)
            wasted = wasted + UsageStats(latency_ms=delay * 1000.0)
            continue
        return _finalize(resp, wasted, attempt)
    raise AssertionError("unreachable: retry loop always returns or raises")


async def acall_structured(
    provider: ModelProvider,
    request: ProviderRequest,
    output_schema: type[T],
    *,
    policy: RetryPolicy | None = None,
    semaphore: asyncio.Semaphore | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> ProviderResponse[T]:
    """Async twin of :func:`call_structured` with per-attempt timeout.

    ``semaphore`` bounds how many provider calls are in flight at once; it is
    held only for the call itself, never during backoff sleeps.
    """
    policy = policy or RetryPolicy()
    wasted = UsageStats()
    current = request

    async def _invoke(req: ProviderRequest) -> ProviderResponse[T]:
        call = provider.agenerate_structured(req, output_schema)
        if policy.timeout_s is not None:
            return await asyncio.wait_for(call, policy.timeout_s)
        return await call

    for attempt in range(1, policy.max_attempts + 1):
        last = attempt >= policy.max_attempts
        try:
            if semaphore is not None:
                async with semaphore:
                    resp = await _invoke(current)
            else:
                resp = await _invoke(current)
        except StructuredOutputError as exc:
            wasted = wasted + exc.usage
            if last or not policy.retry_on_invalid_output:
                exc.usage = wasted  # cumulative spend of every failed attempt
                raise
            current = _with_feedback(request, exc, attempt)
            continue
        except Exception as exc:
            if last or not is_transient_error(exc):
                raise
            delay = policy.backoff_for(attempt)
            await sleep(delay)
            wasted = wasted + UsageStats(latency_ms=delay * 1000.0)
            continue
        return _finalize(resp, wasted, attempt)
    raise AssertionError("unreachable: retry loop always returns or raises")
