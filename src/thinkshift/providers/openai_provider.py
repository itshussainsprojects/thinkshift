"""OpenAI and OpenAI-compatible provider with unified reasoning_effort routing."""

from __future__ import annotations

import json
import time
from collections.abc import Mapping
from typing import Any, TypeVar

from pydantic import BaseModel

from thinkshift.contracts import UsageStats
from thinkshift.effort import OPENAI_REASONING_EFFORT, Effort
from thinkshift.providers.base import ModelProvider, ProviderRequest, ProviderResponse
from thinkshift.telemetry import estimate_cost_usd

T = TypeVar("T", bound=BaseModel)

DEFAULT_OPENAI_MODELS: dict[Effort, str] = {
    Effort.NONE: "gpt-5-mini",
    Effort.LOW: "gpt-5-mini",
    Effort.MEDIUM: "gpt-5-mini",
    Effort.HIGH: "gpt-5",
    Effort.MAX: "gpt-5",
}


class OpenAIProvider(ModelProvider):
    """Adapter for OpenAI and OpenAI-compatible endpoints (OpenRouter, DeepSeek, vLLM, etc.)."""

    name = "openai"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        model_by_effort: Mapping[Effort, str] | None = None,
        client: Any | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._default_model = model
        self._model_by_effort = dict(DEFAULT_OPENAI_MODELS)
        if model_by_effort:
            self._model_by_effort.update(model_by_effort)
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ImportError(
                "OpenAIProvider requires 'openai>=1.60.0'. "
                "Install it with: pip install 'thinkshift[openai]'"
            ) from exc
        kwargs: dict[str, Any] = {}
        if self._api_key:
            kwargs["api_key"] = self._api_key
        if self._base_url:
            kwargs["base_url"] = self._base_url
        self._client = OpenAI(**kwargs)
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
        reasoning_effort = OPENAI_REASONING_EFFORT[request.effort]

        schema_json = json.dumps(output_schema.model_json_schema(), ensure_ascii=False)
        sys_prompt = (
            f"{request.system_prompt}\n\n"
            f"Respond ONLY with valid JSON conforming to this schema:\n{schema_json}"
        )

        kwargs: dict[str, Any] = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        if reasoning_effort is not None:
            kwargs["reasoning_effort"] = reasoning_effort

        start = time.perf_counter()
        completion = client.chat.completions.create(**kwargs)
        latency_ms = (time.perf_counter() - start) * 1000.0

        raw_text = (completion.choices[0].message.content or "").strip()
        parsed = output_schema.model_validate_json(raw_text)

        raw_usage = getattr(completion, "usage", None)
        input_tokens = int(getattr(raw_usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(raw_usage, "completion_tokens", 0) or 0)
        details = getattr(raw_usage, "completion_tokens_details", None)
        thought_tokens = int(getattr(details, "reasoning_tokens", 0) or 0)
        output_tokens = max(0, completion_tokens - thought_tokens)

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
        return ProviderResponse(data=parsed, model=model_id, usage=usage, raw_text=raw_text)
