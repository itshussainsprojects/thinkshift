# Using ThinkShift with Google Antigravity

ThinkShift integrates with **Google Antigravity** in both directions — and works **with zero external API keys** out of the box.

## 1. Inside Antigravity App / IDE (Plugin: Zero-Key Subagent Mode + Optional MCP Gate)

### Option A — Zero-Key Automatic Workspace Plugin (No API Key Required)
This repository ships a complete Antigravity plugin bundle at [`.agents/plugins/thinkshift/`](../../.agents/plugins/thinkshift/) containing:
- `plugin.json` — plugin manifest
- `skills/thinkshift/SKILL.md` — workflow skill supporting **Zero-Key Native Subagent Mode**
- `mcp_config.json` — optional stdio MCP server (`thinkshift`)

Opening this repository in Antigravity automatically discovers the **ThinkShift** plugin:
- **Zero API keys needed**: The bundled Skill runs ThinkShift's full **Diverge Low (`flash`) → Context-Isolated Lead Review (fresh `pro` subagent with zero author history) → Surgical Item Patch** protocol directly on your signed-in Antigravity quota.
- **Automatic MCP fallback**: If the `thinkshift` MCP server is connected with a configured provider key (or local Ollama), it can invoke `isolated_lead_review` and `run_yaml_pipeline` directly; if no API key is set, it seamlessly falls back to Zero-Key Native Subagent Mode.

### Option B — One-Command Global Install (All Workspaces)

```bash
# Zero-key global plugin (Skill + Native Subagent Mode — no API key, no MCP process)
uv run thinkshift setup antigravity --install --skill-only

# Full global plugin with local Python MCP server (zero-key with Ollama, or cloud provider with API key)
uv sync --extra gemini
uv run thinkshift setup antigravity --provider gemini --local --install
```

Both install cleanly into `~/.gemini/config/plugins/thinkshift/`.

### Option C — Manual Global `mcp_config.json`
Merge [`mcp_config.json`](./mcp_config.json) into `~/.gemini/config/mcp_config.json` (or run `thinkshift setup antigravity --provider gemini`), then reload MCP servers in **Additional Options (...) → MCP Servers**.

### Troubleshooting
- **Why does MCP ask for `GEMINI_API_KEY`?** The standalone MCP server is a local Python subprocess that calls the Gemini API directly and cannot reuse Antigravity's login session. If you don't want to configure any API key, use **Zero-Key Native Subagent Mode** (Option A / `--install --skill-only`) or `--provider ollama`.
- **GUI Antigravity cannot see `GEMINI_API_KEY`:** Desktop apps often do not inherit shell `export` variables. Add `"env": {"GEMINI_API_KEY": "..."}` to the `thinkshift` entry in `mcp_config.json`.
- **MCP server times out on first start:** The default `uvx --from git+https://...` entry clones from GitHub on first run. Use `--local --install` after `uv sync --extra gemini` so Antigravity launches your local Python directly.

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
