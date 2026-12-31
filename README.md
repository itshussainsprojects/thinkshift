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
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-18181b?style=flat-square&amp;logo=python&amp;logoColor=fafafa" />
  <img alt="Pydantic v2" src="https://img.shields.io/badge/Pydantic-v2-18181b?style=flat-square&amp;logo=pydantic&amp;logoColor=fafafa" />
  <img alt="mypy strict" src="https://img.shields.io/badge/mypy-strict-18181b?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-fafafa?style=flat-square&amp;labelColor=18181b" />
</p>

**ThinkShift** is a lightweight Python runtime and CLI for **tiered thinking-effort multi-agent orchestration**.

Instead of burning frontier reasoning tokens on every pipeline stage—or trusting fast models without verification—ThinkShift lets you assign explicit thinking gears (`none | low | medium | high | max`) to each stage, gates the result behind a **context-isolated Lead Reviewer**, and **automatically escalates thinking effort only on the specific rejected items**.

Distilled from real multi-stage short-film production pipelines (beat sheet → shooting script → storyboard → director continuity gate), generalized for any structured multi-agent workflow.

---

## Try It in 10 Seconds (Zero API Keys Required)

Run directly from GitHub via [`uvx`](https://docs.astral.sh/uv/) — no clone, no API keys needed:

```bash
# 1. Watch the flagship short-film storyboard pipeline (LOW -> MED -> HIGH lead review -> surgical MED->HIGH patch)
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo storyboard

# 2. Benchmark all-low vs all-high vs thinkshift on the same isolated judge
uvx --from git+https://github.com/zh683/thinkshift thinkshift bench storyboard

# 3. Try a second domain (API Spec Review) or run live with Gemini / OpenAI / Anthropic
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo api-spec
GEMINI_API_KEY=... uvx --from "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo storyboard --provider gemini
```

Or install into your Python project:

```bash
pip install "thinkshift @ git+https://github.com/zh683/thinkshift.git"             # core runtime + CLI + mock provider
pip install "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git"     # Google Gemini (google-genai Interactions API)
pip install "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git"     # OpenAI & OpenAI-compatible endpoints
pip install "thinkshift[anthropic] @ git+https://github.com/zh683/thinkshift.git"  # Anthropic Claude extended thinking
```

> Once published to PyPI, the shorter `uvx thinkshift demo storyboard` and `pip install thinkshift` forms work identically.

<p align="center">
  <img alt="ThinkShift CLI demo showing tiered effort waterfall, isolated lead reviewer findings, and surgical shot patch diff" src="./assets/demo-terminal.png" width="760" />
</p>

---

## Why ThinkShift?

| Pattern | Cost & Latency | Continuity / QA | Failure Mode |
| --- | --- | --- | --- |
| **All-High Reasoning** | Expensive & slow on every step | High, but still misses cross-stage slips | Over-thinks simple steps; full reruns multiply cost |
| **All-Low / Fast Models** | Cheap & fast | Low on multi-step constraints | Silent drift & continuity breaks compound downstream |
| **Same-Thread Self-Review** | Moderate | Unreliable | Context coherence bias — authors rubber-stamp their own drafts |
| **ThinkShift (Tiered + Isolated Gate + Escalation)** | **Cuts cost & latency vs All-High** | **Strict isolated lead-model QA** | **Surgically patches only failing items (`shots[2]`, `shots[4]`) at escalated effort** |

---

## How It Works

```mermaid
flowchart LR
    S1["1. Beat Sheet<br/>effort: LOW"] --> S2["2. Script<br/>effort: MEDIUM"]
    S2 --> S3["3. Storyboard (6 shots)<br/>effort: MEDIUM"]
    S3 -->|"Contracts + JSON only<br/>(zero author chat history)"| R["4. Lead Reviewer<br/>effort: HIGH (isolated)"]
    R -->|"APPROVED"| DONE["Verified Artifact<br/>+ Cost/Savings Waterfall"]
    R -->|"REJECT shots[2], shots[4]"| P["5. Surgical Item Patch<br/>⚡ ESCALATE: MED → HIGH"]
    P -->|"merge 2/6 shots"| R
```

1. **Unified Thinking Effort Across Providers** — Configure `none | low | medium | high | max` once; ThinkShift maps it cleanly to each SDK's native reasoning parameter.
2. **Zero-Leak Lead Reviewer Gate** — `ProviderRequest` structurally carries **no conversation history** between author and reviewer. The lead model inspects only the original task, upstream contracts, checklist, and candidate JSON artifact.
3. **Surgical Item-Level Rework + Effort Escalation** — Set `item_field="shots"` (or `"endpoints"`, `"sections"`, etc.). When the lead reviewer flags `shots[2]` and `shots[4]`, ThinkShift **leaves the 4 passing shots untouched** and re-runs only the 2 failing shots with their read-only neighbors at the next escalated tier (`escalate_to: [high, max]`).
4. **Built-in Waterfall & Benchmark Reports** — Every run prints a Rich cost/latency/thought-token waterfall against an estimated All-High baseline, and exports JSON traces, Markdown tables, or standalone HTML reports (`--html-out`).

---

## Declarative YAML or Typed Python API

Define your workflow in YAML (`examples/short_film_storyboard/pipeline.yaml`):

```yaml
name: short-film-storyboard

stages:
  - id: beat_sheet
    role: Story Architect
    effort: low
    prompt: "Break the premise into 4 dramatic beats with continuity anchors."
    output_schema: BeatSheet

  - id: script
    role: Screenwriter
    effort: medium
    depends_on: [beat_sheet]
    prompt: "Expand beats into a 3-scene shooting script."
    output_schema: Script

  - id: storyboard
    role: Cinematographer
    effort: medium
    depends_on: [beat_sheet, script]
    prompt: "Translate the script into a 6-shot shootable storyboard."
    output_schema: Storyboard
    item_field: shots          # enables surgical item-level rework
    escalate_to: [high, max]   # auto-upshift only rejected shots
    context_window: 1          # pass neighboring shots read-only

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
    - id: emotional_arc
      description: "Preserve every script beat and climax payoff."
    - id: camera_grammar
      description: "Framing and camera moves are motivated and shootable."
```

Run it in 6 lines of Python:

```python
from thinkshift import load_pipeline_yaml
from thinkshift.demos import DEFAULT_STORYBOARD_TASK, STORYBOARD_SCHEMAS
from thinkshift.providers import GeminiProvider
from thinkshift.telemetry import render_patch_diff, render_run_waterfall

pipeline = load_pipeline_yaml("examples/short_film_storyboard/pipeline.yaml", schemas=STORYBOARD_SCHEMAS)
result = pipeline.run(DEFAULT_STORYBOARD_TASK, provider=GeminiProvider())

render_run_waterfall(result)
render_patch_diff(result, stage_id="storyboard", item_field="shots")
```

---

## Cross-Provider Effort Mapping

| ThinkShift `Effort` | Gemini (`thinking_level`) | OpenAI (`reasoning_effort`) | Anthropic (`thinking.budget_tokens`) |
| --- | --- | --- | --- |
| `none` | `minimal` | off | `0` (off) |
| `low` | `low` | `low` | `1,024` |
| `medium` | `medium` | `medium` | `4,096` |
| `high` | `high` | `high` | `12,000` |
| `max` | `xhigh` | `high` | `24,000` |

All providers accept either a single model override (`model="..."`) to shift pure thinking depth, or a per-effort routing table (`model_by_effort={Effort.LOW: ..., Effort.HIGH: ...}`).

---

## CLI Reference

```bash
thinkshift list                                      # Show demos & cross-provider effort mappings
thinkshift demo storyboard                           # Instant zero-key waterfall + surgical patch diff
thinkshift demo storyboard --html-out report.html    # Export standalone shareable HTML waterfall
thinkshift demo storyboard --json-out trace.json     # Export machine-readable trace & artifacts
thinkshift bench storyboard --md-out bench.md        # Compare all-low vs all-high vs thinkshift
```

### Sample Benchmark Output (`thinkshift bench storyboard`)

> Generated by the built-in deterministic zero-key `MockProvider` to verify the harness and telemetry pipeline. Pass `--provider gemini|openai|anthropic` to benchmark your own live models, or [propose a real-world benchmark workload](https://github.com/zh683/thinkshift/issues/new?template=benchmark_workload.yml).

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

- [ ] Async parallel execution for independent DAG branches & parallel item patches
- [ ] Built-in JSONL trace replay & regression diffing between prompt/model revisions
- [ ] MCP server mode to expose ThinkShift review gates as callable tools
- [ ] Published multi-model real-world benchmark pack (Gemini / OpenAI / Anthropic)

## License

MIT — see [LICENSE](./LICENSE).
