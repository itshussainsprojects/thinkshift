# Using ThinkShift inside an agent

## Automatic routing in Codex

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --install --auto
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --auto-status
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --no-auto
```

The first command installs the skill and adds a marked block to the user-wide
`$CODEX_HOME/AGENTS.md` (normally `~/.codex/AGENTS.md`). A nonempty
`AGENTS.override.md` there takes precedence. Start a new chat after changes.
With the matching skill already installed at the default path, use `--auto`
alone. Status checks the local configuration. Disable before removing the skill.
Disabling keeps the skill available for normal matching. Edited blocks require
manual inspection. Other hosts and custom directories support skill-only setup.

This is an instruction to the coordinator. Project policies, user opt-outs,
context limits, tool availability and model decisions can affect each run.
If reading the skill is blocked, the installed block contains a shorter policy.
Native delegation requires host permission. Without it, expect a labeled
self-check. No external model API, nested CLI or background service is needed.
The skill requests effort from live capabilities, with up to two simultaneous
children and eight calls by default. `persistent` requires explicit authorization.
See the [acceptance prompts and observed results](../../examples/auto-routing/).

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
Cursor installers upgrade stock v0.3.0 and v0.4.0 files and preserve custom edits. Back up changes before
replacing a previous version. To uninstall, remove just the installed ThinkShift
folder. Avoid installing both project and user copies if the host lists duplicates.

Start a new conversation and look for ThinkShift in the skills picker. If missing,
check the path, workspace trust and whether skills are enabled, then restart the host.
Try `$thinkshift` in Codex or `/thinkshift` in Claude Code with a draft and rules.
The host agent coordinates the work. Its normal permissions and usage limits apply.
When delegation requires explicit permission, say “Use real native subagents at
different reasoning efforts and report their calls.” The skill cannot grant
permissions or enforce a model's internal compute budget.

The coordinator checks the available tools and uses fresh, disjoint workers when
possible. It uses the host default when effort overrides are unavailable, labels
shared-context reviews and identifies self-checks. Mandatory independent review
stays unresolved if the host cannot provide it.

For independent text items the bundled `scripts/dispatch.py` can validate waves,
receipts and targeted changes with Python 3.11+. It only reads JSON from stdin
and prints the next proposed calls or the final result. The host agent invokes
its native tools. For other tasks or without Python it follows the same workflow
directly. [Inspect an actual run and replay instructions](../../examples/native-review/).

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
