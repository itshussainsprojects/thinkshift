# Using ThinkShift with OpenAI Codex CLI

ThinkShift integrates with **Codex CLI** in both directions:

## 1. Inside Codex CLI (Host Integration: MCP Review Gate + Skill)

Register ThinkShift as a stdio MCP server in one command:

```bash
codex mcp add thinkshift -- uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift mcp --provider openai
```

Or append [`config.toml`](./config.toml) to `~/.codex/config.toml` (you can also run `thinkshift setup codex`).

To install the portable skill, copy `.agents/skills/thinkshift/SKILL.md` into `~/.codex/skills/thinkshift/SKILL.md`.

## 2. Orchestrating `codex exec` as a ThinkShift Backend (`--provider codex`)

`CodexCLIProvider` runs non-interactive `codex exec` per stage with:
- `-c model_reasoning_effort=<minimal|low|medium|high|xhigh>` mapped from ThinkShift's `Effort` tier,
- `--output-schema <schema.json>` and `-o <output.json>` for strict Pydantic v2 validation,
- automatic `--sandbox read-only` enforcement on all isolated lead-reviewer gates.

```bash
thinkshift demo storyboard --provider codex --async
```
