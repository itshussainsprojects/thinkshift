---
name: thinkshift
description: >-
  Run tiered thinking-effort multi-agent pipelines, isolated lead-model review gates,
  and surgical item-level rework escalation with ThinkShift. Use in Antigravity or
  Codex whenever drafting multi-item artifacts (storyboards, API specs, migration plans,
  multi-section docs) that need independent black-box verification without self-review bias.
---

# ThinkShift Skill (Antigravity & Codex Compatible)

Use **ThinkShift** to eliminate same-thread self-review bias and avoid paying high
reasoning effort on every step of a multi-stage workflow.

## When to Activate

- You have produced a structured multi-item deliverable (`shots`, `endpoints`,
  `migrations`, `sections`, `tasks`) and want an **independent, zero-context-leak
  Lead Reviewer** to verify continuity, invariants, and edge cases.
- You want to run a declarative multi-stage YAML workflow where early stages use
  `low`/`medium` effort and only rejected items escalate to `high`/`max`.
- You want to compare `all-low` vs `all-high` vs `thinkshift` cost and quality.

## Preferred Workflow

### 1. If the `thinkshift` MCP server is connected (Recommended)
Call the MCP tools directly:
1. **`isolated_lead_review`**: Pass the original `task`, candidate `artifact` JSON,
   explicit `checklist` rules, `global_invariants`, and optional `item_field`
   (e.g. `"shots"` or `"endpoints"`).
2. Inspect returned `verdict.decision` and `verdict.issues`:
   - If `approve` with zero blockers: proceed.
   - If `reject`: surgically fix **only** the flagged indices (e.g. `shots[2]`,
     `shots[4]`) while preserving untouched items verbatim and obeying every
     global invariant, then re-invoke `isolated_lead_review` (bounded to at most
     2 rework rounds before escalating to the user).
3. **`run_yaml_pipeline`**: Execute any standalone ThinkShift YAML workflow end-to-end.

### 2. Via CLI (Zero-Install with `uvx`)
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
# Install globally as an Antigravity plugin (MCP + Skill) using local Python (fast, offline-friendly)
thinkshift setup antigravity --provider gemini --local --install

# Or print config snippets without writing files
thinkshift setup antigravity --provider gemini
thinkshift setup codex --provider openai
```
