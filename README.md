<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
    <img alt="ThinkShift — Shift thinking effort per agent stage, escalate only when the lead reviewer rejects." src="./assets/banner-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <a href="https://github.com/zh683/thinkshift/actions/workflows/ci.yml">
    <img alt="CI" src="https://github.com/zh683/thinkshift/actions/workflows/ci.yml/badge.svg" />
  </a>
  <a href="https://github.com/zh683/thinkshift/releases/latest">
    <img alt="Latest Release" src="https://img.shields.io/github/v/release/zh683/thinkshift?style=flat-square&amp;color=18181b&amp;labelColor=27272a" />
  </a>
  <a href="https://zh683.github.io/thinkshift">
    <img alt="Live Demo" src="https://img.shields.io/badge/Interactive_Demo-Live-18181b?style=flat-square" />
  </a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-18181b?style=flat-square&amp;logo=python&amp;logoColor=fafafa" />
  <img alt="Pydantic v2" src="https://img.shields.io/badge/Pydantic-v2-18181b?style=flat-square&amp;logo=pydantic&amp;logoColor=fafafa" />
  <img alt="mypy strict" src="https://img.shields.io/badge/mypy-strict-18181b?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-fafafa?style=flat-square&amp;labelColor=18181b" />
</p>

**ThinkShift** is a lightweight Python runtime, CLI, and MCP review-gate server for **tiered thinking-effort multi-agent orchestration** — with only 3 core dependencies (`pydantic`, `pyyaml`, `rich`).

Instead of burning frontier reasoning tokens on every pipeline stage—or trusting fast models without verification—ThinkShift lets you assign explicit thinking gears (`none | low | medium | high | max`) to each stage, gates output behind a **context-isolated Lead Reviewer**, enforces **`global_invariants`**, and **surgically patches only rejected list items in parallel at an escalated effort tier**.

👉 **[Explore the Interactive Trace & Diff Demo (zero install)](https://zh683.github.io/thinkshift)**

---

## Try It in 10 Seconds (Zero API Keys Required)

Run directly from GitHub via [`uvx`](https://docs.astral.sh/uv/) — no clone, no API keys needed:

```bash
# 1. Watch the flagship short-film storyboard pipeline (LOW -> MED -> HIGH isolated review -> parallel MED->HIGH patch)
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo storyboard --async

# 2. Run a standalone YAML pipeline with inline schemas (zero Python code required)
uvx --from git+https://github.com/zh683/thinkshift thinkshift run examples/short_film_storyboard/standalone.yaml --task "Harbor blackout rescue" --async

# 3. Benchmark all-low vs all-high vs thinkshift on the same isolated judge
uvx --from git+https://github.com/zh683/thinkshift thinkshift bench storyboard
```

<p align="center">
  <img alt="ThinkShift animated CLI demo showing tiered effort waterfall, isolated lead reviewer blockers, parallel MED->HIGH escalation, and surgical shot patch diff" src="./assets/demo-terminal.gif" width="820" />
</p>

Run with live cloud or local models:

```bash
# Google Gemini (Interactions API thinking_level)
GEMINI_API_KEY=... uvx --from "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo storyboard --provider gemini --async

# DeepSeek (LOW/MED -> deepseek-chat, HIGH/MAX -> deepseek-reasoner)
DEEPSEEK_API_KEY=... uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo storyboard --provider deepseek --async

# Local Ollama (zero API cost: qwen3:8b -> deepseek-r1:14b)
uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo storyboard --provider ollama --async
```

Or install into your Python project:

```bash
pip install "thinkshift @ git+https://github.com/zh683/thinkshift.git"             # core runtime + CLI + MCP server + mock
pip install "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git"     # Google Gemini (google-genai)
pip install "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git"     # OpenAI / DeepSeek / Ollama / OpenRouter
pip install "thinkshift[anthropic] @ git+https://github.com/zh683/thinkshift.git"  # Anthropic Claude extended thinking
```

---

## Why ThinkShift?

| Pattern | Cost & Latency | Continuity / QA | Failure Mode |
| --- | --- | --- | --- |
| **All-High Reasoning** | Expensive & slow on every step | High, still misses cross-stage slips | Over-thinks simple steps; full reruns multiply cost |
| **All-Low / Fast Models** | Cheap & fast | Low on multi-step constraints | Silent drift & continuity breaks compound downstream |
| **Same-Thread Self-Review** | Moderate | Unreliable | Context coherence bias — authors rubber-stamp their own drafts |
| **ThinkShift (Tiered + Isolated Gate + Escalation)** | **Cuts cost & wall latency vs All-High** | **Strict isolated lead-model QA + Global Invariants** | **Surgically patches only failing items (`shots[2]`, `shots[4]`) in parallel at escalated effort** |

---

## How It Works

```mermaid
flowchart LR
    S1["1. Beat Sheet<br/>effort: LOW"] --> S2["2. Script<br/>effort: MEDIUM"]
    S2 --> S3["3. Storyboard (6 shots)<br/>effort: MEDIUM"]
    S3 -->|"Contracts + Global Invariants + JSON<br/>(zero author chat history)"| R["4. Lead Reviewer<br/>effort: HIGH (isolated)"]
    R -->|"APPROVED"| DONE["Verified Artifact<br/>+ Cost/Savings Waterfall"]
    R -->|"REJECT shots[2], shots[4]"| P["5. Parallel Surgical Patch<br/>⚡ ESCALATE: MED → HIGH"]
    P -->|"merge 2/6 shots"| R
```

1. **Unified Thinking Effort Across Providers** — Declare `none | low | medium | high | max` once across Gemini, OpenAI, Anthropic, DeepSeek, Ollama, and OpenRouter.
2. **Zero-Leak Lead Reviewer Gate + Global Invariants** — `ProviderRequest` structurally carries **no conversation history** between author and reviewer. Optional `global_invariants` propagate into every stage, review, and local patch so fixing item `k` never breaks global rules.
3. **Async DAG Waves + Parallel Surgical Item Rework** — `await pipeline.arun(..., parallel_patches=True)` runs independent DAG branches concurrently and fans out rejected `item_field` items in parallel at the next escalated tier (`escalate_to: [high, max]`), preserving untouched items verbatim.
4. **Zero-Python Standalone YAML & Stdio MCP Server** — Define inline schemas right in YAML (`thinkshift run pipeline.yaml --task "..."`), or attach ThinkShift directly to Claude Code / Cursor / Codex as an isolated MCP review-gate server (`thinkshift mcp`).

---

## Zero-Python Standalone YAML (`thinkshift run`)

No Pydantic boilerplate needed — declare `global_invariants` and inline `output_schema` directly in YAML ([`examples/short_film_storyboard/standalone.yaml`](./examples/short_film_storyboard/standalone.yaml)):

```yaml
name: short-film-storyboard

global_invariants:
  - Setting stays strictly in a stormy blackout night harbor.
  - Protagonist Mina wears a drenched yellow raincoat and carries a dented brass lantern.

stages:
  - id: beat_sheet
    role: Story Architect
    effort: low
    prompt: "Break the premise into 4 tight dramatic beats."
    output_schema:
      title: str
      logline: str
      beats:
        type: list
        item: { beat_number: int, name: str, summary: str }

  - id: storyboard
    role: Cinematographer
    effort: medium
    depends_on: [beat_sheet]
    prompt: "Translate beats into a 6-shot shootable storyboard."
    item_field: shots          # enables surgical item-level rework
    escalate_to: [high, max]   # auto-upshift only rejected shots
    context_window: 1          # pass neighboring shots read-only
    output_schema:
      title: str
      shots:
        type: list
        item: { shot_number: int, framing: str, visual: str, wardrobe_props: str }

review:
  id: director_gate
  role: Lead Film Director
  target_stage: storyboard
  effort: high
  isolate_context: true
  max_reworks: 2
  min_score: 8.5
  checklist:
    - id: continuity
      description: "Props, wardrobe, lighting, and time-of-day stay consistent."
```

Run it directly from the terminal or in Python (`await pipeline.arun(...)` / `pipeline.run(...)`):

```bash
thinkshift run examples/short_film_storyboard/standalone.yaml --task "Harbor blackout rescue" --async
```

---

## Native Agent Integrations (Codex CLI & Google Antigravity)

ThinkShift works **in both directions** with **OpenAI Codex CLI** and **Google Antigravity**:

### 1. Use Codex CLI or Antigravity Managed Agent as a ThinkShift Backend
```bash
# Orchestrate non-interactive `codex exec` stages (`--output-schema`, read-only review sandbox)
thinkshift demo storyboard --provider codex --async

# Orchestrate Google Antigravity Managed Agent (`antigravity-preview-09-2026` on v1beta)
GEMINI_API_KEY=... thinkshift demo storyboard --provider antigravity --async
```

### 2. Attach ThinkShift inside Codex CLI & Antigravity (Skill + MCP Review Gate)
- **Portable Skill**: [`.agents/skills/thinkshift/SKILL.md`](./.agents/skills/thinkshift/SKILL.md) (auto-discovered by Antigravity workspaces; installable into `~/.codex/skills/thinkshift/SKILL.md` for Codex).
- **One-command config generator**:
  ```bash
  thinkshift setup codex --provider openai        # codex mcp add + ~/.codex/config.toml
  thinkshift setup antigravity --provider gemini  # ~/.gemini/config/mcp_config.json
  ```
- Full guides & drop-in config files: [`integrations/codex/`](./integrations/codex/) · [`integrations/antigravity/`](./integrations/antigravity/)

---

## MCP Review-Gate Server (Claude Code / Cursor / Codex / Antigravity)

ThinkShift ships with a zero-dependency stdio MCP server (`thinkshift mcp`) exposing three tools:
- `isolated_lead_review` — black-box lead-model review with zero author chat history
- `run_yaml_pipeline` — execute any standalone YAML pipeline end-to-end
- `list_effort_tiers` — inspect cross-provider effort mappings

Add to your MCP config (e.g. Claude Code / Cursor):

```json
{
  "mcpServers": {
    "thinkshift": {
      "command": "uvx",
      "args": [
        "--from",
        "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git",
        "thinkshift",
        "mcp",
        "--provider",
        "gemini"
      ]
    }
  }
}
```

---

## Cross-Provider Effort Mapping

| ThinkShift `Effort` | Gemini (`thinking_level`) | Antigravity Agent (`agent_config.model`) | Codex CLI (`model_reasoning_effort`) | OpenAI (`reasoning_effort`) | Anthropic (`budget_tokens`) | DeepSeek / Ollama |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | `minimal` | `gemini-3.5-flash-lite` | `minimal` | off | `0` (off) | `deepseek-chat` / `qwen3:8b` |
| `low` | `low` | `gemini-3.5-flash-lite` | `low` | `low` | `1,024` | `deepseek-chat` / `qwen3:8b` |
| `medium` | `medium` | `gemini-4-hydrogen` | `medium` | `medium` | `4,096` | `deepseek-chat` / `qwen3:8b` |
| `high` | `high` | `gemini-4-neon` | `high` | `high` | `12,000` | `deepseek-reasoner` / `deepseek-r1:14b` |
| `max` | `xhigh` | `gemini-4-carbon` | `xhigh` | `high` | `24,000` | `deepseek-reasoner` / `deepseek-r1:14b` |

All providers accept either a single model override (`--model ...`) or a per-effort routing map (`model_by_effort={...}`).

---

## CLI Reference & Sample Benchmark

```bash
thinkshift list                                                       # Show demos & cross-provider effort mappings
thinkshift demo storyboard --async                                    # Instant zero-key waterfall + surgical patch diff
thinkshift run pipeline.yaml --task "..." --async --html-out out.html # Run your own standalone YAML & export HTML report
thinkshift bench storyboard --md-out bench.md                         # Compare all-low vs all-high vs thinkshift
thinkshift mcp --provider gemini                                      # Start stdio MCP review-gate server
thinkshift setup codex / antigravity                                  # Print copy-paste MCP + Skill setup snippets
```

### Sample Benchmark Output (`thinkshift bench storyboard`)

> Generated by the built-in deterministic zero-key `MockProvider` to verify the harness and telemetry pipeline. Pass `--provider gemini|openai|anthropic|deepseek|ollama` to benchmark live models, or [propose a real-world benchmark workload](https://github.com/zh683/thinkshift/issues/new?template=benchmark_workload.yml).

| Strategy | QA Gate | Score | Blockers | Reworks | Tokens (Thought) | Latency | Cost | vs All-High |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all-low | FAIL | 5.0/10 | 3 | 0 | 5,760 (780) | 4.7s | $0.0038 | -98% |
| all-high | PASS | 9.0/10 | 0 | 0 | 27,540 (13,800) | 29.4s | $0.2095 | baseline |
| **thinkshift** | PASS | **9.4/10** | **0** | **1** | **27,053 (8,997)** | **24.2s** | **$0.1254** | **-40%** |

---

## Development

```bash
uv sync --extra dev
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

## Roadmap

- [x] Async parallel DAG waves & concurrent surgical item patching (`v0.2.0`)
- [x] Global invariant anchors across stages, review, and local rework (`v0.2.0`)
- [x] Zero-Python inline YAML schemas (`thinkshift run`) & local Ollama / DeepSeek presets (`v0.2.0`)
- [x] Stdio MCP server exposing isolated lead-reviewer gates (`v0.2.0`)
- [ ] Published multi-model real-world benchmark pack (Gemini / OpenAI / Anthropic / DeepSeek / Ollama)
- [ ] Trace replay & regression diffing across prompt/model revisions

## License

MIT — see [LICENSE](./LICENSE).
