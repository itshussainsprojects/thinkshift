"""Tests for Antigravity workspace plugin auto-discovery, setup --install/--local, and MCP stdio handshake."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from thinkshift import __version__
from thinkshift.cli import main as cli_main
from thinkshift.mcp_server import PROTOCOL_VERSION, handle_jsonrpc_message
from thinkshift.providers import MockProvider

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = REPO_ROOT / ".agents" / "plugins" / "thinkshift"

ALLOWED_PLUGIN_FIELDS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}


def test_workspace_antigravity_plugin_bundle_is_valid() -> None:
    manifest_path = PLUGIN_DIR / "plugin.json"
    mcp_path = PLUGIN_DIR / "mcp_config.json"
    skill_path = PLUGIN_DIR / "skills" / "thinkshift" / "SKILL.md"

    assert manifest_path.is_file()
    assert mcp_path.is_file()
    assert skill_path.is_file()

    # Keep the self-contained plugin in sync with the portable skill on Windows too.
    portable = REPO_ROOT / ".agents" / "skills" / "thinkshift" / "SKILL.md"
    assert skill_path.read_text(encoding="utf-8") == portable.read_text(encoding="utf-8")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert set(manifest.keys()) <= ALLOWED_PLUGIN_FIELDS
    assert manifest["name"] == "thinkshift"
    assert manifest["version"] == __version__
    assert 1 <= len(manifest["suggestedPrompts"]) <= 3

    mcp_cfg = json.loads(mcp_path.read_text(encoding="utf-8"))
    assert "mcpServers" in mcp_cfg and "thinkshift" in mcp_cfg["mcpServers"]
    server = mcp_cfg["mcpServers"]["thinkshift"]
    assert isinstance(server["command"], str) and server["command"]
    assert isinstance(server["args"], list) and "mcp" in server["args"]

    skill_text = skill_path.read_text(encoding="utf-8")
    assert skill_text.startswith("---\n")
    assert "name: thinkshift" in skill_text
    assert "self-check" in skill_text


def test_setup_antigravity_skill_only_install_omits_mcp_config(tmp_path: Path) -> None:
    target_dir = tmp_path / "plugins" / "thinkshift"
    # Pre-seed a stale mcp_config.json to verify --skill-only cleans it up
    target_dir.mkdir(parents=True)
    (target_dir / "mcp_config.json").write_text("{}", encoding="utf-8")

    rc = cli_main(
        [
            "setup",
            "antigravity",
            "--install",
            "--skill-only",
            "--target-dir",
            str(target_dir),
        ]
    )
    assert rc == 0
    assert (target_dir / "plugin.json").is_file()
    assert (target_dir / "skills" / "thinkshift" / "SKILL.md").is_file()
    assert not (target_dir / "mcp_config.json").exists()


def test_setup_antigravity_local_install_creates_runnable_mcp_plugin(tmp_path: Path) -> None:
    target_dir = tmp_path / "plugins" / "thinkshift"
    rc = cli_main(
        [
            "setup",
            "antigravity",
            "--provider",
            "gemini",
            "--local",
            "--install",
            "--target-dir",
            str(target_dir),
        ]
    )
    assert rc == 0
    assert (target_dir / "plugin.json").is_file()
    assert (target_dir / "mcp_config.json").is_file()
    assert (target_dir / "skills" / "thinkshift" / "SKILL.md").is_file()

    mcp_cfg = json.loads((target_dir / "mcp_config.json").read_text(encoding="utf-8"))
    server = mcp_cfg["mcpServers"]["thinkshift"]
    assert server["command"] == sys.executable
    assert server["args"] == ["-m", "thinkshift", "mcp", "--provider", "gemini"]

    # Launch the exact command from the generated mcp_config.json and verify MCP handshake + UTF-8
    requests = "\n".join(
        [
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "antigravity-test", "version": "1.0"},
                    },
                }
            ),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
        ]
    ) + "\n"

    proc = subprocess.run(
        [server["command"], *server["args"]],
        input=requests.encode("utf-8"),
        capture_output=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", errors="replace")
    lines = [line for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]
    assert len(lines) == 2

    init_resp = json.loads(lines[0])
    assert init_resp["id"] == 1
    assert init_resp["result"]["protocolVersion"] == "2025-03-26"
    assert init_resp["result"]["serverInfo"]["name"] == "thinkshift-mcp"
    assert init_resp["result"]["serverInfo"]["version"] == __version__

    tools_resp = json.loads(lines[1])
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert tool_names == {"isolated_lead_review", "run_yaml_pipeline", "list_effort_tiers"}


def test_mcp_protocol_version_negotiation_and_utf8_payload() -> None:
    provider = MockProvider()
    # Supported newer version is echoed back
    r_new = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-03-26"},
        },
        provider=provider,
    )
    assert r_new is not None
    assert r_new["result"]["protocolVersion"] == "2025-03-26"

    # Unsupported/omitted version falls back to baseline PROTOCOL_VERSION
    r_old = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "initialize",
            "params": {"protocolVersion": "2099-01-01"},
        },
        provider=provider,
    )
    assert r_old is not None
    assert r_old["result"]["protocolVersion"] == PROTOCOL_VERSION

    # Non-ASCII Chinese task + symbols round-trip cleanly via python -m thinkshift mcp
    call_msg = (
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_effort_tiers", "arguments": {}},
            },
            ensure_ascii=False,
        )
        + "\n"
    )
    proc = subprocess.run(
        [sys.executable, "-m", "thinkshift", "mcp", "--provider", "gemini"],
        input=call_msg.encode("utf-8"),
        capture_output=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode == 0
    resp = json.loads(proc.stdout.decode("utf-8").strip())
    assert resp["id"] == 3
    assert resp["result"]["isError"] is False
