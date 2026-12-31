"""Google Antigravity Managed Agent provider (`antigravity-preview-09-2026` on v1beta)."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Mapping
from typing import Any, TypeVar

from pydantic import BaseModel

from thinkshift.contracts import UsageStats
from thinkshift.effort import Effort
from thinkshift.providers.base import (
    ModelProvider,
    ProviderRequest,
    ProviderResponse,
    parse_structured,
)
from thinkshift.telemetry import estimate_cost_usd

T = TypeVar("T", bound=BaseModel)

ANTIGRAVITY_AGENT_ID = "antigravity-preview-09-2026"

# Official Antigravity agent_config.model routing across ThinkShift Effort tiers
DEFAULT_ANTIGRAVITY_MODELS: dict[Effort, str] = {
    Effort.NONE: "gemini-3.5-flash-lite",
    Effort.LOW: "gemini-3.5-flash-lite",
    Effort.MEDIUM: "gemini-4-hydrogen",
    Effort.HIGH: "gemini-4-neon",
    Effort.MAX: "gemini-4-carbon",
}

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class AntigravityProvider(ModelProvider):
    """Execute ThinkShift stages via Google's Antigravity Managed Agent (`v1beta` Interactions API).

    Routes each ThinkShift `Effort` tier to the matching Antigravity backing model via
    `agent_config={"type": "antigravity", "model": ...}` inside a remote sandboxed
    environment (`environment="remote"`), with `store=False` for strict context isolation
    on lead-reviewer gates.
    """

    name = "antigravity"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        agent: str = ANTIGRAVITY_AGENT_ID,
        model: str | None = None,
        model_by_effort: Mapping[Effort, str] | None = None,
        environment: str | Mapping[str, Any] = "remote",
        client: Any | None = None,
    ) -> None:
        self._api_key = api_key
        self._agent = agent
        self._default_model = model
        self._model_by_effort = dict(DEFAULT_ANTIGRAVITY_MODELS)
        if model_by_effort:
            self._model_by_effort.update(model_by_effort)
        self._environment = environment
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from google import genai
        except ImportError as exc:
            raise ImportError(
                "AntigravityProvider requires 'google-genai>=3.8.0'. "
                "Install it with: pip install 'thinkshift[gemini]'"
            ) from exc
        kwargs: dict[str, Any] = {"http_options": {"api_version": "v1beta"}}
        if self._api_key:
            kwargs["api_key"] = self._api_key
        self._client = genai.Client(**kwargs)
        return self._client

    def resolve_model(self, effort: Effort, override: str | None = None) -> str:
        if override:
            return override
        if self._default_model:
            return self._default_model
        return self._model_by_effort[effort]

    def generate_structured(
        self,
        request: ProviderRequest,
        output_schema: type[T],
    ) -> ProviderResponse[T]:
        client = self._get_client()
        model_id = self.resolve_model(request.effort, request.model)
        schema = output_schema.model_json_schema()

        sys_prompt = (
            f"{request.system_prompt}\n\n"
            f"Return ONLY raw JSON conforming to this schema:\n"
            f"{json.dumps(schema, ensure_ascii=False)}"
        )

        start = time.perf_counter()
        interaction = client.interactions.create(
            agent=self._agent,
            input=request.user_prompt,
            system_instruction=sys_prompt,
            environment=self._environment,
            store=False,
            agent_config={"type": "antigravity", "model": model_id},
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        )
        latency_ms = (time.perf_counter() - start) * 1000.0

        raw_text = (interaction.output_text or "").strip()
        clean_json = _FENCE_RE.sub("", raw_text).strip()

        raw_usage = getattr(interaction, "usage", None)
        input_tokens = int(getattr(raw_usage, "total_input_tokens", 0) or 0)
        output_tokens = int(getattr(raw_usage, "total_output_tokens", 0) or 0)
        thought_tokens = int(getattr(raw_usage, "total_thought_tokens", 0) or 0)

        usage = UsageStats(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            thought_tokens=thought_tokens,
            latency_ms=latency_ms,
            cost_usd=estimate_cost_usd(
                model_id,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                thought_tokens=thought_tokens,
            ),
        )
        parsed = parse_structured(
            output_schema, clean_json, model=f"antigravity:{model_id}", usage=usage
        )
        return ProviderResponse(
            data=parsed,
            model=f"antigravity:{model_id}",
            usage=usage,
            raw_text=clean_json,
        )
