<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
    <img alt="ThinkShift · Review drafts and fix only failing items in your agent" src="./assets/banner-dark.svg" width="100%" />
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
  <a href="https://www.tensorblock.co/mcp/servers/github-zh683-thinkshift-6be200a2"><img src="https://mcp-index.tensorblock.co/v1/servers/github-zh683-thinkshift-6be200a2/badge.svg" alt="Indexed on TensorBlock MCP Index" /></a>
</p>

<p align="center"><a href="./README.md">English</a> · <a href="./README.zh-CN.md">简体中文</a></p>

## Check a draft in your agent. Fix only what breaks the rules.

**ThinkShift** gives your agent a repeatable way to draft, check each item against your requirements, and preserve the parts you already approved. The [Agent Skill](./.agents/skills/thinkshift/SKILL.md) runs in your current chat with **no separate model API key, Python runtime or MCP server**.

### Describe the task and let Codex decide when to delegate

Enable once with [uv](https://docs.astral.sh/uv/), then start a new chat. You can skip the `$thinkshift` prefix.

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --install --auto
```

> Write a headline, a front desk checklist and boundary tests for community room bookings. Members get two hours per day. Offline requests are only expressions of interest. Check all three for consistency and correct the old promise of guaranteed offline bookings.

Simple edits stay local. For independent deliverables or interacting constraints, the coordinator assigns native workers, merges their results and requests a fresh review. Each role gets an effort the current model supports, including `xhigh`, `max` and `ultra` when available. Unknown capabilities use host defaults. Normal host usage applies. [See a live test without a skill mention](./examples/auto-routing/) · [Follow a five-agent repair](./examples/native-review/)

`--auto` adds removable instructions to your user-wide Codex configuration for new chats. Replace `--install --auto` with `--auto-status` to inspect or `--no-auto` to remove the instructions and keep the skill. ZIP and skill-only installs rely on host matching. [Scope and limits](./integrations/codex/README.md#automatic-routing-in-codex)

**Example of a targeted edit**

| Draft | Reviewed copy |
| --- | --- |
| Search is faster for everyone. | Unchanged |
| Offline access is available to everyone. | **Offline access is available only on Pro.** |
| CSV export is unchanged. | Unchanged |

[Explore the interactive examples](https://zh683.github.io/thinkshift) · [Read the skill](./.agents/skills/thinkshift/SKILL.md) · [Python and MCP](#how-it-works)

### Use it with the agent you already have

**Install from a ZIP** · [Download the v0.5.0 skill](https://github.com/zh683/thinkshift/releases/download/v0.5.0/thinkshift-skill-v0.5.0.zip), extract it and place the whole `thinkshift` folder in [your agent’s skills directory](./integrations/codex/README.md). Start a new chat. Direct use requires no Python or uv. The optional text planner uses Python 3.11+ and its standard library.

**One task, no install.** Give an agent with repository access this instruction, followed by your draft and rules. If it cannot open links, paste the [skill text](./.agents/skills/thinkshift/SKILL.md) into the chat.

> Read https://github.com/zh683/thinkshift/blob/main/.agents/skills/thinkshift/SKILL.md and apply it here. Check my draft against the brief, fix only failing items and tell me what changed.

**For repeated use**, open this checkout in Codex or copy [the skill folder](./.agents/skills/thinkshift/) into your agent’s skills directory. With [uv](https://docs.astral.sh/uv/), run **one** command below to install across projects.

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --install
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup claude --install
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup cursor --install
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup antigravity --install --skill-only
```

Start a new chat. Ask naturally or invoke `$thinkshift` in Codex or `/thinkshift` in Claude Code. Automatic selection depends on the host. Run the same setup command to upgrade an unmodified v0.3.0 or v0.4.0 installation. Back up custom edits first. [Install paths and troubleshooting](./integrations/codex/README.md)

### What can you check?

| Work | Ask your agent |
| --- | --- |
| Migration plan | “Find steps without rollback instructions. Keep approved owners and dates.” |
| Research report | “Check each claim against the supplied evidence. Flag unsupported claims without inventing citations.” |
| Product spec | “Each requirement needs a testable acceptance criterion. Fix only vague ones.” |
| Storyboard | “Keep the brass lantern in every shot. Preserve the approved dialogue.” |

### See the Python workflow

The CLI demos use scripted data by default. They show the repair loop and simulated usage. Use the skill above for your own draft.

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo release-notes
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo api-spec --async
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo storyboard --async
```

<details>
<summary>Storyboard terminal recording and optional model providers</summary>

<p align="center">
  <img alt="ThinkShift animated CLI demo showing tiered effort waterfall, isolated lead reviewer blockers, parallel MED->HIGH escalation, and surgical shot patch diff" src="./assets/demo-terminal.gif" width="820" />
</p>

Run with live cloud or local models:

```bash
# Google Gemini (Interactions API thinking_level)
GEMINI_API_KEY=... uvx --from "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo release-notes --provider gemini --async

# DeepSeek (NONE/LOW/MED -> deepseek-flash, HIGH/MAX -> deepseek-v4-pro)
DEEPSEEK_API_KEY=... uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo release-notes --provider deepseek --async

# Local Ollama (zero API cost: qwen3:8b -> deepseek-r1:14b)
uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo release-notes --provider ollama --async
```

Or install into your Python project:

```bash
pip install "thinkshift @ git+https://github.com/zh683/thinkshift.git"             # core runtime + CLI + MCP server + mock
pip install "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git"     # Google Gemini (google-genai)
pip install "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git"     # OpenAI / DeepSeek / Ollama / OpenRouter
pip install "thinkshift[anthropic] @ git+https://github.com/zh683/thinkshift.git"  # Anthropic Claude adaptive thinking + effort
```

</details>

## Research Foundations: Why Not Just Run High Effort Everywhere?

ThinkShift's architecture is grounded in recent empirical and theoretical findings on reasoning models, creativity, and self-correction (full breakdown in [`docs/research.md`](./docs/research.md)):

| Finding | Paper (title/authors/link checked; findings as reported by the authors) | Takeaway for ThinkShift |
| --- | --- | --- |
| **Correctness-driven reasoning causes diversity collapse** | Luyten & van der Schaar (Cambridge, 2026), [*The Reasoning-Creativity Trade-off*](https://arxiv.org/abs/2601.00747) (`arXiv:2601.00747`) | Proves the *Diversity Decay Theorem*: RL/reasoning loops slash semantic entropy into a **"reasoning monoculture"**. Keep ideation stages at `LOW` effort (`mode: divergent`). |
| **Reasoning narrows multi-path exploration (`Pass@k`)** | Dang, Baek, Kolter & Raghunathan (CMU, ICLR 2025 SSI-FM workshop), [*Assessing Diversity Collapse in Reasoning*](https://openreview.net/forum?id=AMiKsHLjQh) (OpenReview) · [*When Reasoning Narrows the Move*](https://arxiv.org/abs/2607.19523) | High-reasoning post-training boosts narrow single-path convergence while collapsing alternative creative trajectories. |
| **Decoupling divergence from convergence boosts diversity ~1.6× (educational task generation)** | Nguyen, Tschiatschek & Singla (MPI-SWS / Univ. of Vienna, 2025), [*Enhancing Diversity of LLM-Generated Educational Tasks*](https://arxiv.org/abs/2512.23601) (`arXiv:2512.23601`; method: CreativeDC) | In Python programming educational-task generation, splitting divergent exploration from convergent constraint satisfaction yields **~1.6× more distinct high-utility tasks** than baselines. Evidence is from that domain; not a general claim about all creative output. |
| **Overthinking hurts agentic tasks** | Cuadron, Li, Gonzalez et al. (UC Berkeley / ETH / CMU, 2025), [*The Danger of Overthinking*](https://arxiv.org/abs/2502.08235) · Chen et al. (ICML 2025), [*Do NOT Think That Much for 2+3=?*](https://arxiv.org/abs/2412.21187) | Curbing unnecessary reasoning in agentic workflows improved task performance by **~30%** while cutting compute by **43%**. |
| **Same-thread self-correction fails without external verification** | Huang et al. (DeepMind, ICLR 2024), [*LLMs Cannot Self-Correct Reasoning Yet*](https://arxiv.org/abs/2310.01798) · Kamoi et al. (TACL 2024), [*Critical Survey*](https://arxiv.org/abs/2406.01297) | Justifies ThinkShift's **zero-leak context-isolated Lead Reviewer** backed by explicit `ChecklistRule` and `global_invariants`. |

---

## How It Works

Explore options quickly, spend more effort checking constraints, then repair only the failing items. The native skill guides this process in chat. The optional Python runtime adds explicit effort tiers, usage tracking and trace exports.

```mermaid
flowchart LR
    A["Explore · LOW"] --> B["Draft items · MEDIUM"]
    B --> C["Check rules · HIGH"]
    C -->|Pass| D["Deliver"]
    C -->|"Flag item 2"| E["Repair item 2 only"]
    E --> C
```

1. **Unified Thinking Effort Across Providers** — Declare `none | low | medium | high | max` once across Gemini, OpenAI, Anthropic, DeepSeek, Ollama, and OpenRouter.
2. **Zero-Leak Lead Reviewer Gate + Global Invariants** — `ProviderRequest` structurally carries **no conversation history** between author and reviewer. Optional `global_invariants` propagate into every stage, review, and local patch so fixing item `k` never breaks global rules.
3. **Async DAG Waves + Parallel Surgical Item Rework** — `await pipeline.arun(..., parallel_patches=True)` runs independent DAG branches concurrently and fans out rejected `item_field` items in parallel at the next escalated tier (`escalate_to: [high, max]`), preserving untouched items verbatim.
4. **Zero-Python Standalone YAML, Hardened MCP Server & Zero-Key Antigravity Plugin** — Run inline YAML schemas (`thinkshift run --example storyboard`), attach ThinkShift as a hardened stdio MCP review gate (`thinkshift mcp`), or open the repo directly in Antigravity with zero API keys via native subagents.
5. **Production Resilience & Concurrency Layer (`thinkshift.resilience`)** — Built-in `RetryPolicy` with structured-output validation-feedback retries, cumulative billable usage accounting, exponential backoff, async timeouts, `Pipeline(max_concurrency=...)`, and adjacent patch grouping within `context_window`.

---

Interactive `thinkshift demo` and `thinkshift run` commands show a live status
with the active wave, effort tier, and review/rework round. Redirected output
and `--json-out` runs omit the live indicator. Python callers can also pass
`on_event=callback` to `Pipeline.run` or `Pipeline.arun`; each immutable
`PipelineEvent` contains stage IDs and effort tiers, wave and round numbers,
not task prompts or artifacts. The callback runs synchronously before the
corresponding provider calls, including downstream stages re-run after rework.
An exception raised by the callback aborts the run.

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
    mode: divergent            # preserves broad, non-cliché ideation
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

Run the built-in copy from anywhere (no clone required), your own YAML file, or from Python (`await pipeline.arun(...)` / `pipeline.run(...)`):

```bash
thinkshift run --example storyboard --task "Harbor blackout rescue" --async
thinkshift run path/to/your-pipeline.yaml --task "Harbor blackout rescue" --async
```

---

## Native Agent Integrations (Codex CLI & Google Antigravity)

ThinkShift works **in both directions** with **OpenAI Codex CLI** and **Google Antigravity**:

### 1. Use Codex CLI or Antigravity Managed Agent as a ThinkShift Backend
```bash
# Orchestrate non-interactive `codex exec` stages (`--output-schema`, read-only review sandbox)
thinkshift demo release-notes --provider codex --async

# Orchestrate Google Antigravity Managed Agent (`antigravity-preview-09-2026` on v1beta)
GEMINI_API_KEY=... thinkshift demo release-notes --provider antigravity --async
```

### 2. Native skill and optional MCP server

The [portable skill](./.agents/skills/thinkshift/) and the [Antigravity plugin](./.agents/plugins/thinkshift/) use the current agent by default. Configure MCP separately for external models or YAML pipelines.

  ```bash
  thinkshift setup codex --install
  thinkshift setup antigravity --install --skill-only               # zero-key native subagent plugin (no API key)
  thinkshift setup antigravity --provider gemini --local --install  # full plugin + local MCP server
  thinkshift setup codex --provider openai                          # codex mcp add + ~/.codex/config.toml
  ```
- Full guides & drop-in config files: [`integrations/codex/`](./integrations/codex/) · [`integrations/antigravity/`](./integrations/antigravity/)

---

## MCP Review-Gate Server (Claude Code / Cursor / Codex / Antigravity)

ThinkShift ships with a zero-dependency stdio MCP server (`thinkshift mcp`) exposing three tools:
- `isolated_lead_review` — black-box lead-model review with zero author chat history
- `run_yaml_pipeline` — execute a standalone YAML pipeline end-to-end from inline YAML text
- `list_effort_tiers` — inspect cross-provider effort mappings

The MCP server defaults to a real provider (`--provider gemini`) so the review gate never silently approves with scripted mock verdicts; `--provider mock` is for local demos only and its verdicts are flagged `"mock": true` with a warning. `run_yaml_pipeline` accepts inline YAML only — local file paths are rejected unless the server operator sets `THINKSHIFT_MCP_YAML_ROOT` to an allowlist directory containing the pipeline file.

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

| ThinkShift `Effort` | Gemini model (`thinking_level`) | Antigravity Agent (`agent_config.model`) | Codex CLI model (`model_reasoning_effort`) | OpenAI model (`reasoning_effort`) | Anthropic model (`thinking` / `output_config.effort`) | DeepSeek model (thinking / `reasoning_effort`) / Ollama |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | `gemini-3.5-flash-lite` (`minimal`) | `gemini-3.5-flash-lite` | `gpt-6.1-terra` (`none`) | `gpt-6.1-terra` (`none`) | `claude-haiku-5-5` (`disabled` / `low`) | `deepseek-flash` (`disabled`) / `qwen3:8b` |
| `low` | `gemini-helium` (`low`) | `gemini-3.5-flash-lite` | `gpt-6.1-terra` (`low`) | `gpt-6.1-terra` (`low`) | `claude-haiku-5-5` (`adaptive` / `low`) | `deepseek-flash` (`low`) / `qwen3:8b` |
| `medium` | `gemini-helium` (`medium`) | `gemini-4-hydrogen` | `gpt-6.1-terra` (`medium`) | `gpt-6.1-terra` (`medium`) | `claude-sonnet-5-6` (`adaptive` / `medium`) | `deepseek-flash` (`high`) / `qwen3:8b` |
| `high` | `gemini-4-neon` (`high`) | `gemini-4-neon` | `gpt-6.2-sol` (`high`) | `gpt-6.2-sol` (`high`) | `claude-sonnet-5-6` (`adaptive` / `high`) | `deepseek-v4-pro` (`high`) / `deepseek-r1:14b` |
| `max` | `gemini-4-carbon` (`high`, capped) | `gemini-4-carbon` | `gpt-6.2-sol` (`xhigh`) | `gpt-6.2-sol` (`xhigh`) | `claude-opus-5-6` (`adaptive` / `max`) | `deepseek-v4-pro` (`max`) / `deepseek-r1:14b` |

Notes: `gemini-4-carbon` supports only `low`/`medium`/`high`, so MAX clamps `xhigh` to `high` instead of failing with HTTP 400 (levels are clamped per model, including user overrides). `gpt-6.2-sol` rejects `reasoning_effort=none`, so `none`/`low`/`medium` run on `gpt-6.1-terra`, which accepts `none` explicitly (omitting the parameter would default to `medium`). DeepSeek thinking mode has only `low`/`high`/`max`, so `medium` sends `high` on `deepseek-flash` and `high` escalates the model to `deepseek-v4-pro`.

All providers accept either a single model override (`--model ...`) or a per-effort routing map (`model_by_effort={...}`).

---

## CLI Reference & Sample Benchmark

```bash
thinkshift list                                                       # Show demos & cross-provider effort mappings
thinkshift demo release-notes --async                                 # Instant zero-key waterfall + surgical patch diff
thinkshift run --example release-notes --task "..." --async         # Run the built-in YAML example (no clone needed)
thinkshift run pipeline.yaml --task "..." --async --html-out out.html # Run your own standalone YAML & export HTML report
thinkshift bench storyboard --md-out bench.md                         # Compare all-low vs all-high vs thinkshift
thinkshift mcp --provider gemini                                      # Start stdio MCP review-gate server
thinkshift setup codex                                                # Print copy-paste MCP + Skill setup snippets
```

### Sample Benchmark Output (`thinkshift bench storyboard`)

> ⚠️ **Mock self-check, not a real-model result.** The table below is generated by the built-in deterministic zero-key `MockProvider` purely to verify the harness and telemetry pipeline end to end. The scores, latencies, and costs (including the `-40%` figure) come from scripted mock behavior — they do **not** measure real model quality or real savings, and should not be quoted as benchmark results. Pass `--provider gemini|openai|anthropic|deepseek|ollama` to benchmark live models, or [propose a real-world benchmark workload](https://github.com/zh683/thinkshift/issues/new?template=benchmark_workload.yml). A published multi-model real-world benchmark pack is on the roadmap.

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
- [x] Native Codex CLI & Google Antigravity adapters + `thinkshift setup` (`v0.2.1`)
- [x] Stage cognitive modes (`divergent | balanced | convergent`), 9-paper research foundations & bilingual EN/ZH docs (`v0.2.2`)
- [x] Zero-Key Antigravity workspace plugin (`--skill-only` / `--local --install`), hardened MCP review-gate safety, `RetryPolicy` & concurrency resilience layer (`v0.2.2`)
- [x] Portable Agent Skill, release notes example and live pipeline progress (`v0.3.0`)
- [x] Native subagent effort routing, fresh review, scoped repairs and offline receipt validation (`v0.4.0`)
- [x] Opt-in automatic routing in Codex and per-model effort limits (`v0.5.0`)
- [ ] Published multi-model real-world benchmark pack (Gemini / OpenAI / Anthropic / DeepSeek / Ollama)
- [ ] Trace replay & regression diffing across prompt/model revisions

## License

MIT — see [LICENSE](./LICENSE).
