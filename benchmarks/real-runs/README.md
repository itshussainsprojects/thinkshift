# Real-Model Runs & Hall of Catches

ThinkShift separates **recorded real runs** from scripted mock demos (see [`docs/evidence.md`](../../docs/evidence.md)).
This directory tracks transparent, reproducible real-model comparisons and community-submitted **catches** — moments where an isolated fresh reviewer flagged a concrete violation and surgical repair preserved every passing item verbatim.

## Recorded Baseline Runs

| Run | Host / Model | Pattern | Result | Evidence |
| --- | --- | --- | --- | --- |
| **Release Notes (3 items)** | Codex CLI (native subagents) | `work_0 (low)` + `work_1 (medium)` → `review_0 (high, fresh)` → `repair_1 (high)` → `review_1 (high, fresh)` | Flagged broken `B` ("Everyone gets offline access." → "Only Pro users get offline access."); **`1/3` touched**, `A` & `C` preserved verbatim | [`examples/native-review/record.json`](../../examples/native-review/record.json) |
| **Auto-Routing Intake** | Codex CLI (`--auto`) | Complexity gate (simple stays local vs multi-item splits automatically) | Verified opt-in automatic routing without explicit skill invocation | [`examples/auto-routing/`](../../examples/auto-routing/README.md) |

## How to Contribute a Real Comparison (PR or Issue)

Run the same brief + rules under:
1. **Baseline**: Single-pass high effort or same-thread self-review.
2. **ThinkShift**: Native skill (`diverge` / `review` / `patch`) or `thinkshift bench <preset> --provider <real-provider> --md-out result.md`.

Record honestly:
- Exact host / model / date
- Prompt & explicit rules (sanitized — remove private code or secrets)
- Which rule(s) failed in baseline vs caught by ThinkShift
- **Collateral churn**: how many passing items were altered (`items touched / total`)
- Any limitations or unresolved gaps

Open a quick submission with the [Share an Example form](https://github.com/zh683/thinkshift/issues/new?template=share_example.yml) or add a subfolder under `benchmarks/real-runs/<slug>/`.
