"""Unit tests for native Codex CLI and Google Antigravity agent adapters + setup CLI."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from thinkshift import ChecklistRule, Effort, Pipeline, ReviewSpec, ReviewVerdict, StageSpec
from thinkshift.cli import main as cli_main
from thinkshift.providers import AntigravityProvider, CodexCLIProvider, ProviderRequest


class PlanArtifact(BaseModel):
    title: str
    steps: list[str]


def _make_req(kind: str, effort: Effort) -> ProviderRequest:
    return ProviderRequest(
        stage_id="plan" if kind == "stage" else "lead_review",
        kind=kind,  # type: ignore[arg-type]
        role="Architect",
        system_prompt="Return structured JSON.",
        user_prompt="Draft a short deployment plan.",
        effort=effort,
    )


def test_codex_cli_provider_flags_schema_and_readonly_review_guard() -> None:
    calls: list[list[str]] = []

    def stub_runner(
        cmd: Any,
        prompt: str,
        cwd: Path | None,
    ) -> subprocess.CompletedProcess[str]:
        cmd_list = list(cmd)
        calls.append(cmd_list)
        # Verify schema file exists and write structured output to -o path
        schema_path = Path(cmd_list[cmd_list.index("--output-schema") + 1])
        out_path = Path(cmd_list[cmd_list.index("-o") + 1])
        schema_obj = json.loads(schema_path.read_text(encoding="utf-8"))
        assert "properties" in schema_obj

        if "decision" in schema_obj["properties"]:
            out_path.write_text(
                ReviewVerdict(decision="approve", score=9.2, summary="Looks solid").model_dump_json(),
                encoding="utf-8",
            )
        else:
            out_path.write_text(
                PlanArtifact(title="Deploy v0.2.1", steps=["Build", "Verify"]).model_dump_json(),
                encoding="utf-8",
            )
        jsonl_stdout = json.dumps(
            {"type": "turn.completed", "usage": {"input_tokens": 210, "output_tokens": 95, "reasoning_tokens": 340}}
        )
        return subprocess.CompletedProcess(cmd_list, 0, stdout=jsonl_stdout, stderr="")

    provider = CodexCLIProvider(stage_sandbox="workspace-write", runner=stub_runner)
    pipeline = Pipeline(
        name="codex-e2e",
        stages=[
            StageSpec(
                id="plan",
                role="Engineer",
                prompt="Plan deployment",
                effort=Effort.LOW,
                output_schema=PlanArtifact,
            )
        ],
        review=ReviewSpec(
            id="lead_review",
            role="Lead Reviewer",
            effort=Effort.HIGH,
            checklist=[ChecklistRule(id="safety", description="Must include verify step")],
        ),
    )

    result = pipeline.run("Ship release safely", provider=provider)
    assert result.status == "approved"
    assert len(calls) == 2

    # Stage call uses workspace-write & low reasoning effort
    stage_cmd = calls[0]
    assert stage_cmd[:2] == ["codex", "exec"]
    assert stage_cmd[stage_cmd.index("--sandbox") + 1] == "workspace-write"
    assert "model_reasoning_effort=low" in stage_cmd

    # Review call forces read-only sandbox & high reasoning effort
    review_cmd = calls[1]
    assert review_cmd[review_cmd.index("--sandbox") + 1] == "read-only"
    assert "model_reasoning_effort=high" in review_cmd
    assert result.total_usage.thought_tokens == 680


def test_codex_cli_provider_raises_on_nonzero_exit() -> None:
    def failing_runner(cmd: Any, prompt: str, cwd: Path | None) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(list(cmd), 1, stdout="", stderr="codex auth missing")

    provider = CodexCLIProvider(runner=failing_runner)
    with pytest.raises(RuntimeError, match="codex auth missing"):
        provider.generate_structured(_make_req("stage", Effort.MEDIUM), PlanArtifact)


def test_antigravity_provider_effort_routing_and_v1beta_contract() -> None:
    captured_calls: list[dict[str, Any]] = []

    class StubInteractions:
        def create(self, **kwargs: Any) -> Any:
            captured_calls.append(kwargs)
            return SimpleNamespace(
                output_text='```json\n{"title": "Ship", "steps": ["Test", "Deploy"]}\n```',
                usage=SimpleNamespace(
                    total_input_tokens=300,
                    total_output_tokens=110,
                    total_thought_tokens=520,
                ),
            )

    provider = AntigravityProvider(client=SimpleNamespace(interactions=StubInteractions()))

    expected_models = {
        Effort.LOW: "gemini-3.5-flash-lite",
        Effort.MEDIUM: "gemini-4-hydrogen",
        Effort.HIGH: "gemini-4-neon",
        Effort.MAX: "gemini-4-carbon",
    }
    for effort, expected_model in expected_models.items():
        resp = provider.generate_structured(_make_req("stage", effort), PlanArtifact)
        assert resp.data.title == "Ship"
        assert resp.model == f"antigravity:{expected_model}"
        assert resp.usage.thought_tokens == 520

    assert len(captured_calls) == 4
    for call, expected_model in zip(captured_calls, expected_models.values(), strict=True):
        assert call["agent"] == "antigravity-preview-09-2026"
        assert call["environment"] == "remote"
        assert call["store"] is False
        assert call["agent_config"] == {"type": "antigravity", "model": expected_model}
        assert call["response_format"]["mime_type"] == "application/json"


def test_cli_setup_codex_and_antigravity() -> None:
    assert cli_main(["setup", "codex", "--provider", "openai"]) == 0
    assert cli_main(["setup", "antigravity", "--provider", "gemini"]) == 0
