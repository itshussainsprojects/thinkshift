"""Command-line interface for ThinkShift (`thinkshift demo`, `thinkshift bench`, `thinkshift list`)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from rich import box
from rich.console import Console
from rich.table import Table

from thinkshift.demos import DEMO_PRESETS
from thinkshift.effort import (
    ANTHROPIC_THINKING_BUDGET,
    GEMINI_THINKING_LEVEL,
    OPENAI_REASONING_EFFORT,
    Effort,
)
from thinkshift.providers import (
    AnthropicProvider,
    GeminiProvider,
    MockProvider,
    ModelProvider,
    OpenAIProvider,
)
from thinkshift.telemetry import (
    export_benchmark_markdown,
    export_run_html,
    render_benchmark_table,
    render_patch_diff,
    render_run_waterfall,
)


def _make_provider(
    name: str,
    *,
    model: str | None = None,
    base_url: str | None = None,
) -> ModelProvider:
    lowered = name.lower()
    if lowered == "mock":
        return MockProvider()
    if lowered == "gemini":
        return GeminiProvider(model=model)
    if lowered == "openai":
        return OpenAIProvider(model=model, base_url=base_url)
    if lowered == "anthropic":
        return AnthropicProvider(model=model)
    raise ValueError(f"Unsupported provider '{name}'. Choose from: mock, gemini, openai, anthropic.")


def _cmd_list(console: Console) -> int:
    demo_table = Table(title="Built-in Demos", box=box.ROUNDED, header_style="bold")
    demo_table.add_column("Preset", style="bold cyan")
    demo_table.add_column("Title", style="bold")
    demo_table.add_column("Orchestration Flow")
    for preset in DEMO_PRESETS.values():
        demo_table.add_row(preset.key, preset.title, preset.description)
    console.print(demo_table)

    tier_table = Table(title="Unified Thinking Effort Mapping", box=box.ROUNDED, header_style="bold")
    tier_table.add_column("ThinkShift Effort", style="bold yellow")
    tier_table.add_column("Gemini (thinking_level)")
    tier_table.add_column("OpenAI (reasoning_effort)")
    tier_table.add_column("Anthropic (budget_tokens)")
    for tier in Effort:
        oa = OPENAI_REASONING_EFFORT[tier] or "off"
        an = f"{ANTHROPIC_THINKING_BUDGET[tier]:,}" if ANTHROPIC_THINKING_BUDGET[tier] else "off"
        tier_table.add_row(tier.value, GEMINI_THINKING_LEVEL[tier], oa, an)
    console.print(tier_table)
    return 0


def _cmd_demo(args: argparse.Namespace, console: Console) -> int:
    preset = DEMO_PRESETS[args.preset]
    provider = _make_provider(args.provider, model=args.model, base_url=args.base_url)
    pipeline = preset.build_pipeline()
    task = args.task or preset.default_task

    result = pipeline.run(task, provider=provider)
    render_run_waterfall(result, console=console)
    if args.diff:
        render_patch_diff(
            result,
            stage_id=preset.stage_id,
            item_field=preset.item_field,
            console=console,
        )
    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(result.to_trace_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        console.print(f"[dim]Trace JSON saved to {out_path}[/dim]")
    if args.html_out:
        html_path = export_run_html(result, Path(args.html_out))
        console.print(f"[dim]HTML waterfall report saved to {html_path}[/dim]")
    return 0


def _cmd_bench(args: argparse.Namespace, console: Console) -> int:
    preset = DEMO_PRESETS[args.preset]
    provider = _make_provider(args.provider, model=args.model, base_url=args.base_url)
    pipeline = preset.build_pipeline()
    task = args.task or preset.default_task

    report = pipeline.benchmark(task, provider=provider)
    render_benchmark_table(report, console=console)
    if args.md_out:
        md_path = Path(args.md_out)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(export_benchmark_markdown(report), encoding="utf-8")
        console.print(f"[dim]Markdown benchmark saved to {md_path}[/dim]")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="thinkshift",
        description="Shift thinking effort per agent stage — escalate only when the lead reviewer rejects.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List built-in showcase demos and provider effort mappings.")

    demo_p = subparsers.add_parser(
        "demo",
        help="Run a built-in tiered-effort + lead-review showcase (zero API keys needed in mock mode).",
    )
    demo_p.add_argument(
        "preset",
        nargs="?",
        default="storyboard",
        choices=sorted(DEMO_PRESETS.keys()),
        help="Showcase preset to run (default: storyboard).",
    )
    demo_p.add_argument("--task", default=None, help="Custom task prompt overriding the preset default.")
    demo_p.add_argument(
        "--provider",
        default="mock",
        choices=["mock", "gemini", "openai", "anthropic"],
        help="Model provider (default: mock for zero-key instant preview).",
    )
    demo_p.add_argument("--model", default=None, help="Optional single model ID override across tiers.")
    demo_p.add_argument("--base-url", default=None, help="Optional base URL for OpenAI-compatible endpoints.")
    demo_p.add_argument(
        "--diff",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Show before/after diff for surgically patched items (default: enabled).",
    )
    demo_p.add_argument("--json-out", default=None, help="Optional path to export full JSON trace.")
    demo_p.add_argument("--html-out", default=None, help="Optional path to export standalone HTML report.")

    bench_p = subparsers.add_parser(
        "bench",
        help="Benchmark all-low vs all-high vs thinkshift on the same task & isolated judge.",
    )
    bench_p.add_argument(
        "preset",
        nargs="?",
        default="storyboard",
        choices=sorted(DEMO_PRESETS.keys()),
        help="Showcase preset to benchmark (default: storyboard).",
    )
    bench_p.add_argument("--task", default=None, help="Custom task prompt.")
    bench_p.add_argument(
        "--provider",
        default="mock",
        choices=["mock", "gemini", "openai", "anthropic"],
        help="Model provider (default: mock).",
    )
    bench_p.add_argument("--model", default=None, help="Optional single model ID override.")
    bench_p.add_argument("--base-url", default=None, help="Optional OpenAI-compatible base URL.")
    bench_p.add_argument("--md-out", default=None, help="Optional path to export Markdown benchmark table.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    console = Console()

    if args.command == "list":
        return _cmd_list(console)
    if args.command == "demo":
        return _cmd_demo(args, console)
    if args.command == "bench":
        return _cmd_bench(args, console)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
