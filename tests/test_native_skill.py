"""Portable skill discovery, installation and release notes demo checks."""

from pathlib import Path

import pytest
import yaml

from thinkshift.cli import main
from thinkshift.demos import DEMO_PRESETS
from thinkshift.providers import MockProvider

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("agent", "directory"), [("codex", ".agents"), ("claude", ".claude"), ("cursor", ".cursor")]
)
def test_native_setup(
    agent: str, directory: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    dest = tmp_path / directory / "skills" / "thinkshift"
    assert main(["setup", agent, "--skill-only"]) == 0
    assert not dest.exists()
    for _ in range(2):
        assert main(["setup", agent, "--install"]) == 0
    skill = (dest / "SKILL.md").read_text(encoding="utf-8")
    assert skill == (ROOT / ".agents/skills/thinkshift/SKILL.md").read_text(encoding="utf-8")
    meta = yaml.safe_load(skill.split("---", 2)[1])
    assert meta["name"] == dest.name
    assert meta["description"]
    assert not (dest / "mcp_config.json").exists()
    if agent == "codex":
        config = yaml.safe_load((dest / "agents/openai.yaml").read_text(encoding="utf-8"))
        assert config["policy"]["allow_implicit_invocation"] is True
        assert "$thinkshift" in config["interface"]["default_prompt"]


def test_preserve_custom_skill(tmp_path: Path) -> None:
    existing = tmp_path / "agents/openai.yaml"
    existing.parent.mkdir()
    existing.write_text("custom", encoding="utf-8")
    assert main(["setup", "codex", "--target-dir", str(tmp_path), "--install"]) == 1
    assert existing.read_text(encoding="utf-8") == "custom"
    assert not (tmp_path / "SKILL.md").exists()


def test_release_notes_preserve_accurate_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    preset = DEMO_PRESETS["release-notes"]
    provider = MockProvider()
    run = preset.build_pipeline().run(preset.default_task, provider=provider)
    assert run.status == "approved"
    assert run.rework_rounds == 1
    before = run.initial_artifacts["notes"].model_dump()["lines"]
    after = run.artifacts["notes"].model_dump()["lines"]
    assert len(before) == len(after) == 3
    assert before[0] == after[0] and before[2] == after[2]
    assert "everyone" in before[1]["text"] and "only on Pro" in after[1]["text"]
    assert [r.target_indices for r in provider.requests if r.kind == "patch"] == [(1,)]
    assert main(["run", "--example", preset.key, "--task", preset.default_task, "--async"]) == 0
