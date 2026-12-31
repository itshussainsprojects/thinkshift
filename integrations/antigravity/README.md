# Using ThinkShift with Google Antigravity

ThinkShift integrates with **Google Antigravity** in both directions:

## 1. Inside Antigravity App / IDE (Host Integration: Skill + MCP Review Gate)

1. **Auto-discovered Skill**: Opening any workspace containing `.agents/skills/thinkshift/SKILL.md` automatically registers the `thinkshift` skill in Antigravity. To enable it globally across all projects, copy `.agents/skills/thinkshift/SKILL.md` into `~/.gemini/config/skills/thinkshift/SKILL.md`.
2. **MCP Server**: Merge [`mcp_config.json`](./mcp_config.json) into `~/.gemini/config/mcp_config.json` (or run `thinkshift setup antigravity --provider gemini`), then reload MCP servers in **Additional Options (...) → MCP Servers**.

Antigravity can now invoke `isolated_lead_review` and `run_yaml_pipeline` as black-box verification gates without leaking its own drafting history.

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
