"""Provider protocol and request/response structures."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel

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
