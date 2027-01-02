# Changelog

All notable changes to ThinkShift are recorded here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow the Git tags. Entries before this file existed were
reconstructed from the tagged commits.

## [Unreleased]

## [0.6.0] - 2027-01-02

### Added

- Zero-arg auto-detecting `thinkshift install` command supporting **12 mainstream coding agent hosts** (`codex`, `claude`, `cursor`, `antigravity`, `gemini-cli`, `opencode`, `copilot`, `windsurf`, `kiro`, `trae`, `qwen-code`, `kimi-code`), with `--list`, `--dry-run`, `--host`, and `--all`.
- Four memorable shorthand verb modes in `SKILL.md`: `diverge`, `review`, `patch`, and `auto`.
- Real-record `Without vs With ThinkShift` side-by-side comparison cards (`assets/compare-dark.svg`, `assets/compare-light.svg`) and a transparent [`benchmarks/real-runs/`](./benchmarks/real-runs/README.md) Hall of Catches submission kit.
- Unified Zeno (`@zh683`) ink-sketchbook & melting-bear visual system across banners, 4-wave animated `replay.gif`, `social-preview.png`, interactive GitHub Pages showcase, and CLI `--html-out` reports.

## [0.5.0] - 2027-01-01

### Added

- Opt-in automatic routing in Codex (`thinkshift setup codex --install --auto`):
  simple edits stay local, complex tasks split across native subagents with
  capability-aware reasoning-effort routing. `--auto-status` checks the state
  read-only; `--no-auto` turns routing off while keeping the skill.

## [0.4.0] - 2027-01-01

### Added

- Native host-subagent coordination: effort routing by role, scoped repairs
  that only touch rejected items, and receipt checks on the merged result.

## [0.3.0] - 2027-01-01

### Added

- Agent Skill as the primary form: install the standalone skill (ZIP or
  per-host `--install`) and let the host's native subagents do the work, with
  cross-domain review examples leading the README.
- Live progress events for CLI and Python callers (`PipelineEvent`, Rich
  rendering), including downstream reruns. First external contribution
  (PR #5, itshussainsprojects).

## [0.2.2] - 2026-12-31

### Added

- Zero-key native subagent mode and `--skill-only` install; Antigravity
  workspace plugin auto-discovery with local MCP setup.
- Bundled storyboard example (`thinkshift run --example storyboard`) so the
  zero-API-key demo works from any directory; Chinese README.
- TensorBlock MCP Index badge.

### Fixed

- Default model table: replaced retired/shut-down provider defaults and fake
  effort tiers (PR #9).
- MCP review gate: no more silent mock approval, malformed frames no longer
  crash the server, YAML input restricted, downstream reruns after rework,
  missing-key guards for third-party providers (PR #11).
- Engine rework hardening and provider retry/concurrency layer (PR #13).
- Paper citations, demo command, and mock-benchmark warning on the front page
  (PR #8).

## [0.2.1] - 2026-12-31

### Added

- Native Codex CLI and Google Antigravity adapters, portable skill, and the
  `thinkshift setup` CLI.

## [0.2.0] - 2026-12-31

### Added

- Async parallel execution, global invariants, standalone YAML CLI, local
  provider presets, MCP review-gate server, and the GitHub Pages demo.
- Community templates, CI/release badges, social preview, and the PyPI
  trusted-publisher publish workflow (not yet enabled).

## [0.1.0] - 2026-12-31

### Added

- Initial release: tiered thinking-effort multi-agent runtime
  ("diverge low, converge high") with a context-isolated high-effort reviewer
  and surgical patching of rejected items.
