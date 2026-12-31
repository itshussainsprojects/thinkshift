"""Provider protocol and request/response structures."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ValidationError

from thinkshift.contracts import UsageStats
from thinkshift.effort import Effort

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class ProviderRequest:
    """Stateless, single-turn structured generation request.

    Context isolation is enforced structurally: there is intentionally no
    conversational history field passed between author and lead-reviewer calls.
    """

    stage_id: str
    kind: Literal["stage", "review", "patch"]
    role: str
    system_prompt: str
    user_prompt: str
    effort: Effort
    model: str | None = None
    round_index: int = 0
    target_indices: tuple[int, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProviderResponse(Generic[T]):
    """Typed response returned by a ModelProvider."""

    data: T
    model: str
    usage: UsageStats
    raw_text: str = ""
    attempts: int = 1


class StructuredOutputError(ValueError):
    """Model output failed JSON/schema validation after a billable provider call.

    Carries the raw text and the usage of the failed call so the retry layer
    can feed the validation error back to the model and still account for the
    tokens that were spent on the rejected output.
    """

    def __init__(
        self,
        message: str,
        *,
        raw_text: str,
        model: str,
        usage: UsageStats,
    ) -> None:
        super().__init__(message)
        self.raw_text = raw_text
        self.model = model
        self.usage = usage


def parse_structured(
    output_schema: type[T],
    raw: str | dict[str, Any] | BaseModel,
    *,
    model: str,
    usage: UsageStats,
) -> T:
    """Validate provider output against ``output_schema``.

    Raises :class:`StructuredOutputError` (with raw text + usage attached)
    instead of a bare ``ValidationError`` so callers can retry with feedback.
    """
    try:
        if isinstance(raw, output_schema):
            return raw
        if isinstance(raw, str):
            return output_schema.model_validate_json(raw)
        if isinstance(raw, BaseModel):
            return output_schema.model_validate(raw.model_dump())
        return output_schema.model_validate(raw)
    except ValidationError as exc:
        raw_text = raw if isinstance(raw, str) else repr(raw)
        raise StructuredOutputError(
            f"Output from '{model}' failed validation against "
            f"'{output_schema.__name__}': {exc}",
            raw_text=raw_text,
            model=model,
            usage=usage,
        ) from exc


class ModelProvider(ABC):
    """Unified interface implemented by Mock, Gemini, OpenAI, Anthropic, and custom providers."""

    name: str = "base"

    @abstractmethod
    def resolve_model(self, effort: Effort, override: str | None = None) -> str:
        """Select the concrete model ID for an effort tier."""

    @abstractmethod
    def generate_structured(
        self,
        request: ProviderRequest,
        output_schema: type[T],
    ) -> ProviderResponse[T]:
        """Execute a stateless structured completion at the requested effort tier."""

    async def agenerate_structured(
        self,
        request: ProviderRequest,
        output_schema: type[T],
    ) -> ProviderResponse[T]:
        """Async structured completion (defaults to non-blocking worker thread delegation)."""
        return await asyncio.to_thread(self.generate_structured, request, output_schema)
