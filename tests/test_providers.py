"""Unit tests for Gemini, OpenAI, and Anthropic provider adapters using stub SDK clients."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel

from thinkshift.effort import Effort
from thinkshift.providers import (
    AnthropicProvider,
    GeminiProvider,
    OpenAIProvider,
    ProviderRequest,
)


class SampleOutput(BaseModel):
    answer: str


def _sample_request(effort: Effort) -> ProviderRequest:
    return ProviderRequest(
        stage_id="s1",
        kind="stage",
        role="Tester",
        system_prompt="Return JSON",
        user_prompt="Hello",
        effort=effort,
    )


def test_gemini_provider_maps_thinking_level_and_uses_interactions_api() -> None:
    captured: dict[str, Any] = {}

    class StubInteractions:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return SimpleNamespace(
                output_text='{"answer": "ok-gemini"}',
                usage=SimpleNamespace(
                    total_input_tokens=100,
                    total_output_tokens=40,
                    total_thought_tokens=250,
                ),
            )

    stub_client = SimpleNamespace(interactions=StubInteractions())
    provider = GeminiProvider(client=stub_client)
    resp = provider.generate_structured(_sample_request(Effort.MAX), SampleOutput)

    assert resp.data.answer == "ok-gemini"
    assert resp.model == "gemini-4-carbon"
    assert captured["store"] is False
    assert captured["generation_config"] == {"thinking_level": "xhigh"}
    assert captured["response_format"]["mime_type"] == "application/json"
    assert resp.usage.thought_tokens == 250
    assert resp.usage.cost_usd > 0


def test_openai_provider_maps_reasoning_effort() -> None:
    captured: dict[str, Any] = {}

    class StubCompletions:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"answer": "ok-openai"}'))],
                usage=SimpleNamespace(
                    prompt_tokens=120,
                    completion_tokens=300,
                    completion_tokens_details=SimpleNamespace(reasoning_tokens=220),
                ),
            )

    stub_client = SimpleNamespace(chat=SimpleNamespace(completions=StubCompletions()))
    provider = OpenAIProvider(client=stub_client)
    resp = provider.generate_structured(_sample_request(Effort.HIGH), SampleOutput)

    assert resp.data.answer == "ok-openai"
    assert captured["reasoning_effort"] == "high"
    assert resp.usage.thought_tokens == 220
    assert resp.usage.output_tokens == 80


def test_anthropic_provider_maps_thinking_budget() -> None:
    captured: dict[str, Any] = {}

    class StubMessages:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return SimpleNamespace(
                content=[SimpleNamespace(type="text", text='```json\n{"answer": "ok-claude"}\n```')],
                usage=SimpleNamespace(input_tokens=150, output_tokens=90, thinking_tokens=1024),
            )

    stub_client = SimpleNamespace(messages=StubMessages())
    provider = AnthropicProvider(client=stub_client)
    resp = provider.generate_structured(_sample_request(Effort.LOW), SampleOutput)

    assert resp.data.answer == "ok-claude"
    assert captured["thinking"] == {"type": "enabled", "budget_tokens": 1024}
    assert resp.usage.thought_tokens == 1024
