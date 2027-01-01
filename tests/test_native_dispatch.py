"""Replay the live example and exercise offline dispatch boundaries."""

import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from thinkshift.cli import main

ROOT = Path(__file__).resolve().parents[1]
PLANNER = ROOT / ".agents/skills/thinkshift/scripts/dispatch.py"
RECORD = ROOT / "examples/native-review/record.json"
advance = runpy.run_path(str(PLANNER))["advance"]


@pytest.fixture
def case():
    return json.loads(RECORD.read_text(encoding="utf-8"))


def test_live_example(case):
    events = case.pop("events")
    case["events"] = []
    for wave in [[0, 1], [2], [3], [4]]:
        plan = advance(case)
        assert plan["status"] == "dispatch"
        assert plan["report"]["agents"] == wave[0]
        assert len(wave) == len(plan["calls"])
        for index, call in zip(wave, plan["calls"], strict=True):
            assert call["fork_turns"] == "none"
            assert call["task_name"] == events[index]["task_name"]
            assert call["reasoning_effort"] == events[index]["requested"]
            payload = json.loads(call["message"].split("\n", 1)[1])
            if call["task_name"].startswith("review"):
                assert set(payload) == {"task", "rules", "items"}
            if index == 4:
                assert "Everyone gets" not in call["message"]
            case["events"].append(events[index])
    done = advance(case)
    assert done["status"] == "approved"
    assert done["report"]["completed"] == 5
    assert done["report"]["repairs"] == [["B"]]
    assert done["report"]["preserved"] == ["A", "C"]
    assert done["items"]["B"] == "Only Pro users get offline access."
    assert done["items"]["A"] == events[0]["result"]["text"]


@pytest.mark.parametrize("host", [{}, {"delegate": False}, {"delegate": True, "slots": 0}])
def test_no_delegate(case, host):
    result = advance(dict(case, host=host, events=[]))
    assert result["status"] == "self-check"
    assert not result["report"]["calls"]


def test_restricted_host(case):
    case.update(work={}, events=[])
    case["host"]["fresh"] = False
    assert advance(case)["status"] == "blocked"
    case["require_fresh"] = False
    call = advance(case)["calls"][0]
    assert set(call) == {"task_name", "message"}
    case["events"].append(
        {
            "task_name": "review_0",
            "agent_id": "r",
            "requested": None,
            "fork": None,
            "status": "completed",
            "result": {"decision": "approve", "issues": []},
        }
    )
    assert advance(case)["status"] == "shared-context-pass"


def test_slots_effort_and_defaults(case):
    case["events"] = []
    case["host"].update(slots=1, efforts=["medium", "high"])
    assert [c["reasoning_effort"] for c in advance(case)["calls"]] == ["medium"]
    case["host"].update(slots=3, efforts=[])
    case["work"]["D"] = "analyze"
    assert all("reasoning_effort" not in c for c in advance(case)["calls"])
    case["host"]["efforts"] = ["low", "medium", "high"]
    assert [c["reasoning_effort"] for c in advance(case)["calls"]] == ["low", "medium", "high"]


def test_second_repair_and_hard_stop(case):
    events = case["events"]
    rejection = events[2]["result"]
    events[-1]["result"] = rejection
    call = advance(case)["calls"][0]
    assert call["reasoning_effort"] == "max"
    case["host"]["efforts"] = ["low", "medium", "high", "xhigh"]
    assert advance(case)["calls"][0]["reasoning_effort"] == "xhigh"
    events.extend(
        [
            dict(
                events[3],
                task_name="repair_2",
                agent_id="p2",
                requested="xhigh",
                result={"changes": {"B": "Offline access is for Pro users only."}},
            ),
            dict(events[2], task_name="review_2", agent_id="r2"),
        ]
    )
    assert advance(case)["status"] == "blocked"


def test_read_only_or_locked(case):
    case.update(work={}, events=case["events"][2:3], review_only=True)
    report = advance(case)
    assert report["status"] == "rejected" and report["items"] == case["items"]
    case.update(review_only=False, locked=["B"])
    assert advance(case)["status"] == "blocked"


@pytest.mark.parametrize(
    "tamper",
    [
        {"agent_id": "/root/work_0"},
        {"agent_id": ""},
        {"requested": "low"},
        {"fork": "all"},
        {"task_name": "review_1"},
        {"status": "pending"},
        {"result": {"decision": "approve", "issues": [{"target": "B", "reason": "bad"}]}},
        {"result": {"decision": "reject", "issues": []}},
    ],
)
def test_reject_bad_receipt_or_verdict(case, tamper):
    case["events"][2].update(tamper)
    with pytest.raises(ValueError):
        advance(case)


def test_block_failed_partial_and_extra_events(case):
    with pytest.raises(ValueError):
        advance(dict(case, events=case["events"][:1]))
    case["events"][0]["status"] = "failed"
    result = advance(dict(case, events=case["events"][:2]))
    assert result["status"] == "blocked" and result["report"]["completed"] == 1
    with pytest.raises(ValueError):
        advance(case)


def test_reject_scope_creep(case):
    case["events"][3]["result"]["changes"]["A"] = "An unrequested change."
    with pytest.raises(ValueError, match="out-of-scope"):
        advance(case)


@pytest.mark.parametrize("host", ["codex", "cursor", "claude", "antigravity"])
def test_installed_offline_script(host, tmp_path):
    assert main(["setup", host, "--install", "--skill-only", "--target-dir", str(tmp_path)]) == 0
    dest = tmp_path / "skills/thinkshift" if host == "antigravity" else tmp_path
    script = dest / "scripts/dispatch.py"
    assert script.read_text(encoding="utf-8") == PLANNER.read_text(encoding="utf-8")
    for data, code in [(RECORD.read_bytes(), 0), (b'{"task":null}', 2)]:
        p = subprocess.run(
            [sys.executable, "-I", "-S", str(script)],
            input=data,
            capture_output=True,
            cwd=tmp_path,
            timeout=10,
            check=False,
        )
        assert p.returncode == code
        assert json.loads(p.stderr if code else p.stdout)["status"] == (
            "invalid" if code else "approved"
        )


def test_preserve_custom_planner(tmp_path):
    script = tmp_path / "scripts/dispatch.py"
    script.parent.mkdir()
    script.write_text("custom\n", encoding="utf-8")
    assert main(["setup", "codex", "--install", "--target-dir", str(tmp_path)]) == 1
    assert script.read_text(encoding="utf-8") == "custom\n"
    assert not (tmp_path / "SKILL.md").exists()
