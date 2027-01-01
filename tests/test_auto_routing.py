"""Opt-in Codex instructions and semantic routing boundaries."""

import json
import runpy
from pathlib import Path

import pytest

from thinkshift.auto import prepare_auto
from thinkshift.cli import main

ROOT = Path(__file__).resolve().parents[1]
planner = runpy.run_path(str(ROOT / ".agents/skills/thinkshift/scripts/dispatch.py"))
advance = planner["advance"]


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "custom"))
    (tmp_path / "custom").mkdir()
    return tmp_path / "custom" / "AGENTS.md"


def setup(*flags):
    return main(["setup", "codex", *flags])


@pytest.mark.parametrize(
    "original", [b"", b"no newline", b"\xef\xbb\xbfhello\r\n", "中文\n".encode()]
)
def test_opt_in_and_reversal(home, original):
    home.write_bytes(original)
    assert setup("--auto-status") == 0
    assert setup("--auto") == 1
    assert setup("--install") == 0
    assert home.read_bytes() == original
    assert setup("--auto") == 0
    first = home.read_bytes()
    assert first.startswith(original) and b"list_agent_models" in first
    assert setup("--install", "--auto") == setup("--auto-status") == 0
    assert first == home.read_bytes()
    assert setup("--no-auto") == setup("--no-auto") == 0
    assert home.read_bytes() == original
    assert (Path.home() / ".agents/skills/thinkshift/SKILL.md").is_file()


def test_override_and_intervening_edits(home):
    home.write_bytes(b"local")
    assert setup("--install", "--auto") == 0
    other = home.with_name("AGENTS.override.md")
    other.write_bytes(b"override\n")
    assert setup("--auto-status") == 0
    assert prepare_auto(None)[1].enabled
    assert setup("--auto") == 0
    assert home.read_bytes() == b"local"
    other.write_bytes(other.read_bytes() + b"later")
    assert setup("--no-auto") == 0
    assert other.read_bytes() == b"override\nlater"


def test_protect_edits(home):
    plan, _ = prepare_auto(True)
    home.write_bytes(b"someone else")
    with pytest.raises(ValueError):
        plan.save()
    assert home.read_bytes() == b"someone else"
    home.write_bytes(plan.updated.replace(b"Skip simple", b"Keep simple"))
    before = home.read_bytes()
    assert setup("--install", "--auto") == setup("--no-auto") == 1
    assert home.read_bytes() == before
    assert not (Path.home() / ".agents").exists()


def test_no_surprising_global_writes(home):
    assert main(["setup", "claude", "--auto"]) == 1
    assert setup("--target-dir", str(home.parent), "--install", "--auto") == 1
    assert setup("--install", "--auto-status") == 1
    assert not home.exists()


@pytest.fixture
def task():
    return dict(
        task="Draft copy",
        rules=["Plain English"],
        auto=True,
        work={"a": "draft"},
        host=dict(delegate=True, fresh=True, slots=10, efforts=list(planner["TIERS"])),
    )


def test_semantic_routing(task):
    assert advance(dict(task, task="x" * 10000))["status"] == "local"
    for signal in ("risk", "failed", "coupled", "independent_review"):
        assert advance(dict(task, signals={signal: True}))["report"]["route"] == "focused"
    task["work"]["b"] = "explore"
    assert advance(task)["report"]["route"] == "team"
    assert advance(dict(task, signals={"opt_out": True}))["status"] == "local"
    assert advance(dict(task, host={}))["status"] == "self-check"


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("explore", "low"),
        ("draft", "medium"),
        ("analyze", "high"),
        ("integrate", "xhigh"),
        ("resolve", "max"),
        ("critical", "ultra"),
    ],
)
def test_per_worker(task, kind, expected):
    task["work"] = {"a": kind, "b": "draft", "c": "analyze"}
    assert [c["reasoning_effort"] for c in advance(task)["calls"]] == [expected, "medium"]
    task["host"].update(efforts=["medium", "high", "unknown", "max"], max_effort="xhigh")
    assert advance(task)["calls"][0]["reasoning_effort"] in {"medium", "high"}
    task["host"]["efforts"] = ["ultra"]
    assert advance(task)["status"] == "blocked"
    task["host"]["efforts"] = ["unknown", "persistent"]
    assert advance(task)["status"] == "blocked"
    del task["host"]["max_effort"]
    assert "reasoning_effort" not in advance(task)["calls"][0]


def test_persistent_is_separate(task):
    task["work"]["a"] = "persistent"
    task["host"]["efforts"].append("persistent")
    assert advance(task)["status"] == "blocked"
    task["host"]["allow_persistent"] = True
    assert advance(task)["calls"][0]["reasoning_effort"] == "persistent"
    task["host"]["max_effort"] = "ultra"
    assert advance(task)["status"] == "blocked"


def test_review_budget(task):
    task["work"] = {str(i): "draft" for i in range(8)}
    task["host"]["max_agents"] = None
    assert advance(task)["status"] == "blocked"
    task["work"] = {"a": "draft", "b": "draft"}
    task["host"]["max_agents"] = 2
    assert advance(task)["status"] == "blocked"


def test_complex_repair_and_review():
    case = json.loads((ROOT / "examples/native-review/record.json").read_text(encoding="utf-8"))
    case.update(auto=True, signals={"coupled": True})
    case["host"]["efforts"] = list(planner["TIERS"])
    events = case.pop("events")
    case["events"] = events[:2]
    for event, level in [(events[2], "xhigh"), (events[3], "max"), (events[4], "xhigh")]:
        assert advance(case)["calls"][0]["reasoning_effort"] == level
        case["events"].append(dict(event, requested=level))
    case["events"][-1]["result"] = events[2]["result"]
    assert advance(case)["calls"][0]["reasoning_effort"] == "ultra"
    case["host"]["max_agents"] = 6
    assert advance(case)["status"] == "blocked"
