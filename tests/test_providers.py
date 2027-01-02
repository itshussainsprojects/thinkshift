"""Unit tests for provider adapters using stub SDK clients.

The per-tier tables below are the regression guard for the P0 default
model table: every Effort tier's (model, effort parameter) pair must be
a combination the vendor API actually accepts (verified 2026-12-31),
and adjacent tiers must not collapse into identical requests.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from thinkshift.effort import GEMINI_SUPPORTED_THINKING_LEVELS, Effort
from thinkshift.providers import (
    AnthropicProvider,
    CodexCLIProvider,
    GeminiProvider,
    OpenAIProvider,
    ProviderRequest,
    make_deepseek_provider,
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


# --- Gemini ---------------------------------------------------------------

# (model, thinking_level) per tier. MAX stays on frontier carbon, which
# caps at "high" and rejects "xhigh"; the level must be clamped.
GEMINI_EXPECTED: dict[Effort, tuple[str, str]] = {
    Effort.NONE: ("gemini-3.5-flash-lite", "minimal"),
    Effort.LOW: ("gemini-helium", "low"),
    Effort.MEDIUM: ("gemini-helium", "medium"),
    Effort.HIGH: ("gemini-4-neon", "high"),
    Effort.MAX: ("gemini-4-carbon", "high"),
}


def _gemini_stub(captured: dict[str, Any]) -> Any:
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

    return SimpleNamespace(interactions=StubInteractions())


@pytest.mark.parametrize("effort", list(Effort))
def test_gemini_default_routing_is_a_legal_model_level_pair(effort: Effort) -> None:
    captured: dict[str, Any] = {}
    provider = GeminiProvider(client=_gemini_stub(captured))
    resp = provider.generate_structured(_sample_request(effort), SampleOutput)

    expected_model, expected_level = GEMINI_EXPECTED[effort]
    assert resp.model == expected_model
    assert captured["generation_config"] == {"thinking_level": expected_level}
    # Legality table: the sent level must be supported by the sent model.
    assert expected_level in GEMINI_SUPPORTED_THINKING_LEVELS[expected_model]
    assert captured["store"] is False
    assert captured["response_format"]["mime_type"] == "application/json"


def test_gemini_max_does_not_send_xhigh_to_carbon() -> None:
    captured: dict[str, Any] = {}
    provider = GeminiProvider(client=_gemini_stub(captured))
    resp = provider.generate_structured(_sample_request(Effort.MAX), SampleOutput)

    assert resp.data.answer == "ok-gemini"
    assert resp.model == "gemini-4-carbon"
    assert captured["generation_config"] == {"thinking_level": "high"}
    assert resp.usage.thought_tokens == 250
    assert resp.usage.cost_usd > 0


@pytest.mark.parametrize(
    ("model", "effort", "expected_level"),
    [
        # User overrides are clamped to legal levels too.
        ("gemini-4-carbon", Effort.MAX, "high"),
        ("gemini-4-carbon", Effort.NONE, "low"),
        ("gemini-4-neon", Effort.MAX, "xhigh"),
        ("gemini-4-neon", Effort.NONE, "low"),
        ("gemini-helium", Effort.MAX, "xhigh"),
        ("gemini-3.5-flash-lite", Effort.MAX, "high"),
    ],
)
def test_gemini_level_clamped_for_model_override(
    model: str, effort: Effort, expected_level: str
) -> None:
    captured: dict[str, Any] = {}
    provider = GeminiProvider(model=model, client=_gemini_stub(captured))
    provider.generate_structured(_sample_request(effort), SampleOutput)
    assert captured["generation_config"] == {"thinking_level": expected_level}
    assert expected_level in GEMINI_SUPPORTED_THINKING_LEVELS[model]


# --- OpenAI ---------------------------------------------------------------

OPENAI_EXPECTED: dict[Effort, tuple[str, str]] = {
    Effort.NONE: ("gpt-6.1-terra", "none"),
    Effort.LOW: ("gpt-6.1-terra", "low"),
    Effort.MEDIUM: ("gpt-6.1-terra", "medium"),
    Effort.HIGH: ("gpt-6.2-sol", "high"),
    Effort.MAX: ("gpt-6.2-sol", "xhigh"),
}


def _openai_stub(captured: dict[str, Any]) -> Any:
    class StubCompletions:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(message=SimpleNamespace(content='{"answer": "ok-openai"}'))
                ],
                usage=SimpleNamespace(
                    prompt_tokens=120,
                    completion_tokens=300,
                    completion_tokens_details=SimpleNamespace(reasoning_tokens=220),
                ),
            )

    return SimpleNamespace(chat=SimpleNamespace(completions=StubCompletions()))


@pytest.mark.parametrize("effort", list(Effort))
def test_openai_default_routing(effort: Effort) -> None:
    captured: dict[str, Any] = {}
    provider = OpenAIProvider(client=_openai_stub(captured))
    resp = provider.generate_structured(_sample_request(effort), SampleOutput)

    expected_model, expected_effort = OPENAI_EXPECTED[effort]
    assert resp.model == expected_model
    # Always sent explicitly: omitting reasoning_effort defaults to
    # "medium", which silently turned NONE into MEDIUM.
    assert captured["reasoning_effort"] == expected_effort
    assert "extra_body" not in captured


def test_openai_high_and_max_requests_differ() -> None:
    requests: dict[Effort, dict[str, Any]] = {}
    for effort in (Effort.HIGH, Effort.MAX):
        captured: dict[str, Any] = {}
        provider = OpenAIProvider(client=_openai_stub(captured))
        resp = provider.generate_structured(_sample_request(effort), SampleOutput)
        assert resp.usage.thought_tokens == 220
        assert resp.usage.output_tokens == 80
        requests[effort] = captured
    assert requests[Effort.HIGH] != requests[Effort.MAX]


# --- DeepSeek preset --------------------------------------------------------

DEEPSEEK_EXPECTED: dict[Effort, tuple[str, str | None, str]] = {
    # (model, reasoning_effort or None if omitted, thinking type)
    Effort.NONE: ("deepseek-flash", None, "disabled"),
    Effort.LOW: ("deepseek-flash", "low", "enabled"),
    Effort.MEDIUM: ("deepseek-flash", "high", "enabled"),
    Effort.HIGH: ("deepseek-v4-pro", "high", "enabled"),
    Effort.MAX: ("deepseek-v4-pro", "max", "enabled"),
}


@pytest.mark.parametrize("effort", list(Effort))
def test_deepseek_preset_routing(effort: Effort) -> None:
    captured: dict[str, Any] = {}
    provider = make_deepseek_provider(api_key="test-key")
    provider._client = _openai_stub(captured)
    resp = provider.generate_structured(_sample_request(effort), SampleOutput)

    expected_model, expected_effort, expected_thinking = DEEPSEEK_EXPECTED[effort]
    assert provider.base_url == "https://api.deepseek.com"
    assert resp.model == expected_model
    if expected_effort is None:
        assert "reasoning_effort" not in captured
    else:
        assert captured["reasoning_effort"] == expected_effort
    assert captured["extra_body"] == {"thinking": {"type": expected_thinking}}


# --- Anthropic --------------------------------------------------------------

ANTHROPIC_EXPECTED: dict[Effort, tuple[str, str, str]] = {
    # (model, thinking type, output_config effort)
    Effort.NONE: ("claude-haiku-5-5", "disabled", "low"),
    Effort.LOW: ("claude-haiku-5-5", "adaptive", "low"),
    Effort.MEDIUM: ("claude-sonnet-5-6", "adaptive", "medium"),
    Effort.HIGH: ("claude-sonnet-5-6", "adaptive", "high"),
    Effort.MAX: ("claude-opus-5-6", "adaptive", "max"),
}


def _anthropic_stub(captured: dict[str, Any]) -> Any:
    class StubMessages:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return SimpleNamespace(
                content=[
                    SimpleNamespace(type="text", text='```json\n{"answer": "ok-claude"}\n```')
                ],
                usage=SimpleNamespace(
                    input_tokens=150,
                    output_tokens=1114,
                    output_tokens_details=SimpleNamespace(thinking_tokens=1024),
                ),
            )

    return SimpleNamespace(messages=StubMessages())


@pytest.mark.parametrize("effort", list(Effort))
def test_anthropic_default_routing(effort: Effort) -> None:
    captured: dict[str, Any] = {}
    provider = AnthropicProvider(client=_anthropic_stub(captured))
    resp = provider.generate_structured(_sample_request(effort), SampleOutput)

    expected_model, expected_thinking, expected_effort = ANTHROPIC_EXPECTED[effort]
    assert resp.model == expected_model
    assert captured["thinking"] == {"type": expected_thinking}
    assert captured["output_config"] == {"effort": expected_effort}
    # Legacy budget form is rejected (400) by current models.
    assert "budget_tokens" not in json.dumps(captured)
    # Non-streaming SDK ceiling: above 21,333 the request is refused
    # before it is sent.
    assert captured["max_tokens"] <= 21_333
    # Thinking tokens are split out of output_tokens, not double-counted.
    assert resp.usage.thought_tokens == 1024
    assert resp.usage.output_tokens == 90


def test_anthropic_all_tiers_send_distinct_requests() -> None:
    seen: list[str] = []
    for effort in Effort:
        captured: dict[str, Any] = {}
        provider = AnthropicProvider(client=_anthropic_stub(captured))
        provider.generate_structured(_sample_request(effort), SampleOutput)
        seen.append(
            json.dumps(
                {
                    "model": captured["model"],
                    "thinking": captured["thinking"],
                    "output_config": captured["output_config"],
                    "max_tokens": captured["max_tokens"],
                },
                sort_keys=True,
            )
        )
    assert len(set(seen)) == len(list(Effort))


# --- Codex CLI ----------------------------------------------------------------

CODEX_EXPECTED: dict[Effort, tuple[str, str]] = {
    Effort.NONE: ("gpt-6.1-terra", "none"),
    Effort.LOW: ("gpt-6.1-terra", "low"),
    Effort.MEDIUM: ("gpt-6.1-terra", "medium"),
    Effort.HIGH: ("gpt-6.2-sol", "high"),
    Effort.MAX: ("gpt-6.2-sol", "xhigh"),
}


@pytest.mark.parametrize("effort", list(Effort))
def test_codex_default_routing(effort: Effort) -> None:
    commands: list[list[str]] = []

    def runner(
        cmd: Sequence[str], prompt: str, cwd: Path | None
    ) -> subprocess.CompletedProcess[str]:
        commands.append(list(cmd))
        out_path = Path(cmd[cmd.index("-o") + 1])
        out_path.write_text('{"answer": "ok-codex"}', encoding="utf-8")
        return subprocess.CompletedProcess(list(cmd), 0, stdout="", stderr="")

    provider = CodexCLIProvider(runner=runner)
    resp = provider.generate_structured(_sample_request(effort), SampleOutput)

    expected_model, expected_effort = CODEX_EXPECTED[effort]
    assert resp.model == f"codex:{expected_model}"
    assert commands[0][commands[0].index("-m") + 1] == expected_model
    assert f"model_reasoning_effort={expected_effort}" in commands[0]


@pytest.mark.parametrize("effort", list(Effort))
def test_azure_openai_preset_uses_deployment_and_omits_unsupported_effort(
    effort: Effort,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys

    from thinkshift.providers import make_azure_openai_provider

    captured: dict[str, Any] = {}
    client_args: dict[str, Any] = {}

    def fake_openai(**kwargs: Any) -> Any:
        client_args.update(kwargs)
        return _openai_stub(captured)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=fake_openai))
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "azure-test-key")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://test-resource.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "test-deployment")
    monkeypatch.setenv("OPENAI_API_KEY", "not-for-azure")
    provider = make_azure_openai_provider()
    response = provider.generate_structured(_sample_request(effort), SampleOutput)
    assert provider.name == "azure-openai"
    assert response.model == "test-deployment"
    assert response.data.answer == "ok-openai"
    assert captured["model"] == "test-deployment"
    assert captured["response_format"] == {"type": "json_object"}
    assert "reasoning_effort" not in captured
    assert client_args == {
        "api_key": "azure-test-key",
        "base_url": "https://test-resource.openai.azure.com/openai/v1/",
    }


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://test-resource.openai.azure.com",
        "https://test-resource.openai.azure.com.evil.example",
        "https://name:secret@test-resource.openai.azure.com",
        "https://test-resource.openai.azure.com/openai/deployments/example",
        "https://test-resource.openai.azure.com?api-version=old",
        "https://test-resource.openai.azure.com:1234/openai/v1",
    ],
)
def test_azure_openai_refuses_non_v1_or_unsafe_endpoint(endpoint: str) -> None:
    from thinkshift.providers import make_azure_openai_provider

    with pytest.raises(ValueError, match="Azure OpenAI v1 endpoint") as exc:
        make_azure_openai_provider(api_key="azure-test-key", base_url=endpoint, model="test")
    assert "secret" not in str(exc.value)
    assert "azure-test-key" not in str(exc.value)


def test_azure_openai_requires_own_key_endpoint_and_deployment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from thinkshift.providers import make_azure_openai_provider

    for name in ("AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_DEPLOYMENT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "not-for-azure")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.openai.com")
    with pytest.raises(ValueError, match="AZURE_OPENAI_API_KEY"):
        make_azure_openai_provider()
    with pytest.raises(ValueError, match="AZURE_OPENAI_ENDPOINT"):
        make_azure_openai_provider(api_key="test")
    with pytest.raises(ValueError, match="AZURE_OPENAI_DEPLOYMENT"):
        make_azure_openai_provider(api_key="test", base_url="https://example.openai.azure.com")


def test_azure_openai_cli_and_mcp_entry_use_openai_extra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from thinkshift.cli import _make_provider, _mcp_server_entry, build_parser

    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "test")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://env.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "env-model")
    endpoint = "https://test-resource.services.ai.azure.com/openai/v1/"
    args = build_parser().parse_args(
        ["mcp", "--provider", "azure-openai", "--model", "deployment", "--base-url", endpoint]
    )
    provider = _make_provider(args.provider, model=args.model, base_url=args.base_url)
    assert provider.name == "azure-openai"
    assert isinstance(provider, OpenAIProvider)
    assert provider.base_url == endpoint
    assert provider.resolve_model(Effort.MAX) == "deployment"
    entry = _mcp_server_entry("azure-openai", model="deployment", base_url=endpoint)
    assert "thinkshift[openai]" in entry["args"][1]
    assert entry["args"][-6:] == [
        "--provider",
        "azure-openai",
        "--model",
        "deployment",
        "--base-url",
        endpoint,
    ]
