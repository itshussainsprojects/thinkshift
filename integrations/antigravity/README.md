# Using ThinkShift with Google Antigravity

ThinkShift integrates with **Google Antigravity** in both directions:

## 1. Inside Antigravity App / IDE (Plugin: MCP Review Gate + Skill)

### Option A — Automatic Workspace Plugin Discovery (Zero Config)
This repository ships a complete Antigravity plugin bundle at [`.agents/plugins/thinkshift/`](../../.agents/plugins/thinkshift/) containing:
- `plugin.json` — plugin manifest
- `mcp_config.json` — stdio MCP server definition (`thinkshift`)
- `skills/thinkshift/SKILL.md` — bundled workflow skill

Opening this repository in Antigravity automatically discovers the **ThinkShift** plugin, registers both the `thinkshift` skill and the `thinkshift` MCP server (`isolated_lead_review`, `run_yaml_pipeline`, `list_effort_tiers`), and enables them as a single unit.

### Option B — One-Command Global Install (Recommended for Cloned Repos / All Workspaces)
If you want ThinkShift available across **every** workspace — or want fast, offline-friendly MCP startup using your local Python environment instead of `uvx` cloning from GitHub on first launch:

```bash
# Inside your cloned ThinkShift checkout (pre-installs Gemini SDK once)
uv sync --extra gemini
uv run thinkshift setup antigravity --provider gemini --local --install
```

This writes a self-contained plugin into `~/.gemini/config/plugins/thinkshift/`. (Omit `--local` to configure `uvx` instead.)

### Option C — Manual Global `mcp_config.json`
Merge [`mcp_config.json`](./mcp_config.json) into `~/.gemini/config/mcp_config.json` (or run `thinkshift setup antigravity --provider gemini`), then reload MCP servers in **Additional Options (...) → MCP Servers**.

### Troubleshooting
- **GUI Antigravity cannot see `GEMINI_API_KEY` (or other provider keys):** Desktop apps often do not inherit shell `export` variables. Add `"env": {"GEMINI_API_KEY": "..."}` to the `thinkshift` entry in `mcp_config.json`.
- **MCP server times out on first start:** The default `uvx --from git+https://...` entry clones from GitHub on first run. Use Option B (`--local --install`) after `uv sync --extra gemini` so Antigravity launches your local Python directly.

## 2. Orchestrating the Antigravity Managed Agent (`--provider antigravity`)

Use `AntigravityProvider` to execute ThinkShift stages inside Google's sandboxed `antigravity-preview-09-2026` managed agent (`google-genai >= 3.8.0`, `v1beta`), automatically shifting backing models by `Effort`:

| ThinkShift Effort | Antigravity `agent_config.model` |
| --- | --- |
| `none` / `low` | `gemini-3.5-flash-lite` |
| `medium` | `gemini-4-hydrogen` |
| `high` | `gemini-4-neon` |
| `max` | `gemini-4-carbon` |

```bash
pip install "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git"
GEMINI_API_KEY=... thinkshift demo storyboard --provider antigravity --async
```
