---
name: thinkshift
description: >-
  Run tiered thinking-effort multi-agent pipelines, isolated lead-model review gates,
  and surgical item-level rework escalation with ThinkShift — either zero-key via
  Antigravity's native subagents (reusing the user's built-in quota) or via the
  ThinkShift MCP server. Use whenever drafting multi-item artifacts (storyboards,
  API specs, migration plans, multi-section docs) that need independent black-box
  verification without self-review bias.
---

# ThinkShift Skill (Antigravity & Codex Compatible)

Use **ThinkShift** to apply **Diverge Low, Converge High**: draft creatively at low/medium
effort, gate output behind a **context-isolated Lead Reviewer** (zero author chat history),
and **surgically patch only rejected items** at an escalated tier while preserving untouched
items verbatim.

## When to Activate

- You have produced (or are about to produce) a structured multi-item deliverable
  (`shots`, `endpoints`, `migrations`, `sections`, `tasks`) that needs independent
  black-box verification for continuity, invariants, and edge cases.
- You want to avoid paying high reasoning effort on every creative drafting step and
  avoid same-thread self-review bias.
- You want to run a declarative multi-stage ThinkShift YAML workflow or compare
  `all-low` vs `all-high` vs `thinkshift`.

---

## Choosing an Execution Mode

Pick the mode automatically — **never block the user on an API key when Mode 1 can run**:

1. **Mode 1 — Zero-Key Native Subagent Mode (Default inside Antigravity / Codex; No API Key Required)**
   Use this whenever the user has not configured an external provider API key, the
   `thinkshift` MCP server is unavailable, or an MCP call fails with a missing API key error.
   Reuses the host agent's own signed-in quota with zero external credentials.
2. **Mode 2 — ThinkShift MCP Review Gate (Optional; Cross-Provider API / Local Ollama)**
   Use when the `thinkshift` MCP server is connected **and** backed by a configured
   provider key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`)
   or local Ollama (`--provider ollama`). Provides strict cross-vendor effort routing,
   YAML pipeline execution, and token/cost telemetry.
3. **Mode 3 — CLI / Standalone YAML (`uvx` / `thinkshift run`)**
   Use for scripted runs, benchmarks, or HTML/JSON trace export.

---

## Mode 1: Zero-Key Native Subagent Mode (Antigravity Built-In Quota)

Execute the exact ThinkShift protocol using fresh, isolated host subagents:

### Step 1 — Divergent Drafting (Low / Fast Tier)
- Define the task, explicit `global_invariants` (hard constraints that must never break),
  and a concise `checklist` (3–6 testable rules with IDs).
- Draft the structured multi-item artifact with numbered 0-based indices
  (e.g., `shots[0]..shots[5]`, `endpoints[0]..endpoints[4]`).
- If delegating drafting to a subagent, use a fast/light tier (`Model: "flash"`,
  `Role: "Divergent Drafter"`) to preserve original, non-cliché exploration.

### Step 2 — Zero-Leak Context-Isolated Lead Review (High / Pro Tier)
Launch a **brand-new** subagent (`invoke_subagent` with `TypeName: "research"` or `"self"`,
`Role: "Isolated Lead Reviewer"`, `Model: "pro"`):
- **Strict Zero-Leak Rule**: Pass **ONLY**:
  1. Original task specification
  2. Explicit `checklist` rules & `global_invariants`
  3. Final upstream contracts (if any)
  4. The candidate artifact JSON / numbered items
- **NEVER** include your own drafting reasoning, brainstorming, rejected drafts,
  prior rework chat, or hints telling the reviewer to be lenient.
- Require the reviewer subagent to act skeptically and return **ONLY valid JSON**
  matching this exact `ReviewVerdict` contract:
  ```json
  {
    "decision": "approve",
    "score": 9.0,
    "summary": "Concise overall verdict.",
    "issues": [
      {
        "target": "shots[2]",
        "rule": "continuity",
        "severity": "blocker",
        "reason": "What failed.",
        "fix_hint": "Concrete fix instruction."
      }
    ]
  }
  ```
- **Gate Rule (Defense-in-Depth)**:
  Approve **ONLY** when `decision == "approve"` AND zero `blocker` issues AND
  `score >= min_score` (default `8.0`). Any blocker forces a reject regardless of `decision`.
  If rejected with an empty `issues` list, ask the reviewer once to itemize concrete
  `target` findings before reworking.

### Step 3 — Escalated Surgical Item Patch (Only If Rejected)
- **Item-level patch** (when blockers target specific indices such as `shots[2]`, `shots[4]`):
  - Rewrite **ONLY** the flagged indices at an escalated tier (`Model: "pro"`).
  - Pass each target item together with its read-only neighboring items (`±1` context window),
    `global_invariants`, and the reviewer's blockers.
  - Group adjacent failing indices (within the `±1` window, e.g., `shots[1]` and `shots[2]`)
    into one patch call so neither rewrites against a stale copy of its neighbor; non-adjacent
    failing indices may be patched in parallel.
  - Keep every untouched item **verbatim** — verify with a diff that untouched items did not change.
- **Stage-level rework** (only if a blocker targets `"stage"`): revise the previous artifact
  while keeping unflagged parts intact.

### Step 4 — Fresh Re-Verification & Bounded Loop
- After patching, invoke a **brand-new** isolated `pro` Lead Reviewer subagent (do NOT reuse
  the previous reviewer conversation) to inspect the merged artifact.
- Cap rework at **at most 2 rounds** (`max_reworks = 2`). If still rejected after 2 rounds,
  present the remaining blockers and current artifact to the user (HITL escalation).
- Report a brief summary: what each round caught, which exact items were patched, and
  which items stayed untouched.

---

## Mode 2: ThinkShift MCP Server (Optional Cross-Provider Gate)

If the `thinkshift` MCP server is connected and has credentials (or local Ollama):
1. Call **`isolated_lead_review`** with `task`, `artifact`, `checklist`,
   `global_invariants`, and optional `item_field`.
2. On `reject`, surgically fix only the flagged indices and re-call `isolated_lead_review`
   (max 2 rework rounds).
3. Call **`run_yaml_pipeline`** to execute any standalone ThinkShift YAML workflow end-to-end,
   or **`list_effort_tiers`** to inspect cross-provider effort mappings.
4. **Automatic Fallback**: If an MCP tool returns a missing API key error (e.g.
   `GEMINI_API_KEY` not set) or connection failure, immediately switch to **Mode 1
   (Zero-Key Native Subagent Mode)** so the user's task completes seamlessly.

---

## Mode 3: CLI (Zero-Install with `uvx`)

```bash
# Instant zero-key preview
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo storyboard --async

# Execute a custom standalone YAML pipeline
uvx --from git+https://github.com/zh683/thinkshift thinkshift run pipeline.yaml --task "..." --async --provider gemini

# Run ThinkShift stages using Codex CLI or Antigravity Managed Agent as the backend
thinkshift demo storyboard --provider codex
GEMINI_API_KEY=... thinkshift demo storyboard --provider antigravity
```

## Setup Commands

```bash
# Zero-key global Antigravity plugin (Skill + Native Subagent Mode, no API key / no MCP needed)
thinkshift setup antigravity --install --skill-only

# Full global Antigravity plugin (Skill + local Python MCP server; supports Ollama for zero-key MCP)
thinkshift setup antigravity --provider ollama --local --install
thinkshift setup antigravity --provider gemini --local --install

# Codex CLI setup snippet
thinkshift setup codex --provider openai
```
