# Using ThinkShift inside an agent

## Native skill

Open this checkout in Codex for repository-scoped discovery. In another project,
copy [the skill folder](../../.agents/skills/thinkshift/) into the appropriate
skills directory, or choose one user-wide installer below. Run these commands
from a checkout with `uv run` before `thinkshift` or use an installed CLI.

| Host | Install | User location |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `thinkshift setup codex --install` | `~/.agents/skills/thinkshift/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `thinkshift setup claude --install` | `~/.claude/skills/thinkshift/` |
| [Cursor](https://cursor.com/docs/context/skills) | `thinkshift setup cursor --install` | `~/.cursor/skills/thinkshift/` |
| [Antigravity](../antigravity/) | `thinkshift setup antigravity --install --skill-only` | `~/.gemini/config/plugins/thinkshift/` |

For a single project, run `thinkshift setup codex --install --target-dir .agents/skills/thinkshift`
from its root. The destination is the exact skill directory. The Codex, Claude and
Cursor installers preserve differing local files. Back up custom changes before
replacing a previous version. To uninstall, remove just the installed ThinkShift
folder. Avoid installing both project and user copies if the host lists duplicates.

Start a new conversation and look for ThinkShift in the skills picker. If missing,
check the path, workspace trust and whether skills are enabled, then restart the host.
Try `$thinkshift` in Codex or `/thinkshift` in Claude Code with a draft and rules.
The agent does the review. Its usual limits apply. Independent review requires an
available, permitted reviewer with fresh context. Otherwise the skill labels a self-check.

## Optional Codex MCP integration

Register ThinkShift as a stdio MCP server in one command:

```bash
codex mcp add thinkshift -- uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift mcp --provider openai
```

Or append [`config.toml`](./config.toml) to `~/.codex/config.toml` (you can also run `thinkshift setup codex`).

## Orchestrating `codex exec` as a ThinkShift Backend (`--provider codex`)

`CodexCLIProvider` runs non-interactive `codex exec` per stage with:
- `-c model_reasoning_effort=<none|low|medium|high|xhigh>` mapped from ThinkShift's `Effort` tier (default models `gpt-6.1-terra` for none/low/medium, `gpt-6.2-sol` for high/max),
- `--output-schema <schema.json>` and `-o <output.json>` for strict Pydantic v2 validation,
- automatic `--sandbox read-only` enforcement on all isolated lead-reviewer gates.

```bash
thinkshift demo storyboard --provider codex --async
```
