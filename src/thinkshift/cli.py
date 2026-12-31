"""Command-line interface for ThinkShift (`demo`, `run`, `bench`, `mcp`, `list`)."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from rich import box
from rich.console import Console
from rich.table import Table
from rich.text import Text

from thinkshift.contracts import RunResult
from thinkshift.demos import DEMO_PRESETS
from thinkshift.effort import (
    ANTHROPIC_THINKING_BUDGET,
    GEMINI_THINKING_LEVEL,
    OPENAI_REASONING_EFFORT,
    Effort,
)
from thinkshift.engine import EventCallback, Pipeline, PipelineEvent
from thinkshift.mcp_server import serve_stdio
from thinkshift.providers import (
    AnthropicProvider,
    GeminiProvider,
    MockProvider,
    ModelProvider,
    OpenAIProvider,
    make_deepseek_provider,
    make_ollama_provider,
    make_openrouter_provider,
)
from thinkshift.telemetry import (
    export_benchmark_markdown,
    export_run_html,
    render_benchmark_table,
    render_patch_diff,
    render_run_waterfall,
)
from thinkshift.yaml_loader import load_pipeline_yaml

PROVIDER_CHOICES = [
    "mock",
    "gemini",
    "openai",
    "anthropic",
    "deepseek",
    "ollama",
    "openrouter",
]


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
    if lowered == "deepseek":
        return make_deepseek_provider(model=model, base_url=base_url)
    if lowered == "ollama":
        return make_ollama_provider(model=model, base_url=base_url)
    if lowered == "openrouter":
        return make_openrouter_provider(model=model, base_url=base_url)
    raise ValueError(
        f"Unsupported provider '{name}'. Choose from: {', '.join(PROVIDER_CHOICES)}."
    )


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
    tier_table.add_column("OpenAI / Compat")
    tier_table.add_column("Anthropic (budget)")
    tier_table.add_column("DeepSeek / Ollama")
    for tier in Effort:
        oa = OPENAI_REASONING_EFFORT[tier] or "off"
        an = f"{ANTHROPIC_THINKING_BUDGET[tier]:,}" if ANTHROPIC_THINKING_BUDGET[tier] else "off"
        ds = "reasoner / r1" if tier >= Effort.HIGH else "chat / qwen3"
        tier_table.add_row(tier.value, GEMINI_THINKING_LEVEL[tier], oa, an, ds)
    console.print(tier_table)
    return 0


def _export_outputs(
    args: argparse.Namespace,
    *,
    result_stage_id: str | None,
    result_item_field: str | None,
    result_obj: object,
    console: Console,
) -> None:
    assert isinstance(result_obj, RunResult)
    render_run_waterfall(result_obj, console=console)
    if args.diff and result_stage_id and result_item_field:
        render_patch_diff(
            result_obj,
            stage_id=result_stage_id,
            item_field=result_item_field,
            console=console,
        )
    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(result_obj.to_trace_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        console.print(f"[dim]Trace JSON saved to {out_path}[/dim]")
    if args.html_out:
        html_path = export_run_html(result_obj, Path(args.html_out))
        console.print(f"[dim]HTML waterfall report saved to {html_path}[/dim]")


def _progress_text(event: PipelineEvent) -> Text:
    active = ", ".join(f"{stage} ({effort.short_label})" for stage, effort in event.active)
    title = (
        f"Wave {event.wave_index}/{event.wave_count}"
        if event.phase == "stage"
        else f"{event.phase.capitalize()} · round {event.round_index}"
    )
    return Text(f"{title}: {active}")


def _run_with_progress(
    pipeline: Pipeline,
    task: str,
    *,
    provider: ModelProvider,
    console: Console,
    async_mode: bool,
    json_out: str | None,
) -> RunResult:
    def execute(on_event: EventCallback | None = None) -> RunResult:
        if async_mode:
            return asyncio.run(
                pipeline.arun(task, provider=provider, parallel_patches=True, on_event=on_event)
            )
        return pipeline.run(task, provider=provider, on_event=on_event)

    # No live escape sequences in redirected output or JSON export runs.
    if not console.is_terminal or json_out:
        return execute()
    with console.status("Preparing pipeline…") as status:
        return execute(lambda event: status.update(_progress_text(event)))


def _cmd_demo(args: argparse.Namespace, console: Console) -> int:
    preset = DEMO_PRESETS[args.preset]
    provider = _make_provider(args.provider, model=args.model, base_url=args.base_url)
    pipeline = preset.build_pipeline()
    task = args.task or preset.default_task

    result = _run_with_progress(
        pipeline,
        task,
        provider=provider,
        console=console,
        async_mode=args.async_mode,
        json_out=args.json_out,
    )

    _export_outputs(
        args,
        result_stage_id=preset.stage_id,
        result_item_field=preset.item_field,
        result_obj=result,
        console=console,
    )
    return 0


def _cmd_run(args: argparse.Namespace, console: Console) -> int:
    yaml_path = Path(args.pipeline_yaml)
    if not yaml_path.exists():
        console.print(f"[bold red]Error:[/bold red] Pipeline file not found: {yaml_path}")
        return 1
    provider = _make_provider(args.provider, model=args.model, base_url=args.base_url)
    pipeline = load_pipeline_yaml(yaml_path)

    result = _run_with_progress(
        pipeline,
        args.task,
        provider=provider,
        console=console,
        async_mode=args.async_mode,
        json_out=args.json_out,
    )

    target = pipeline.review_target_stage
    _export_outputs(
        args,
        result_stage_id=target.id if target else None,
        result_item_field=target.item_field if target else None,
        result_obj=result,
        console=console,
    )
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


def _cmd_mcp(args: argparse.Namespace) -> int:
    provider = _make_provider(args.provider, model=args.model, base_url=args.base_url)
    return serve_stdio(provider)


def _add_provider_flags(parser: argparse.ArgumentParser, *, default_provider: str = "mock") -> None:
    parser.add_argument(
        "--provider",
        default=default_provider,
        choices=PROVIDER_CHOICES,
        help=f"Model provider (default: {default_provider}).",
    )
    parser.add_argument("--model", default=None, help="Optional single model ID override across tiers.")
    parser.add_argument("--base-url", default=None, help="Optional base URL for OpenAI-compatible endpoints.")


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
    _add_provider_flags(demo_p, default_provider="mock")
    demo_p.add_argument(
        "--async",
        dest="async_mode",
        action="store_true",
        default=False,
        help="Execute DAG waves and item patches asynchronously in parallel.",
    )
    demo_p.add_argument(
        "--diff",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Show before/after diff for surgically patched items (default: enabled).",
    )
    demo_p.add_argument("--json-out", default=None, help="Optional path to export full JSON trace.")
    demo_p.add_argument("--html-out", default=None, help="Optional path to export standalone HTML report.")

    run_p = subparsers.add_parser(
        "run",
        help="Execute any standalone declarative YAML pipeline (zero Python boilerplate required).",
    )
    run_p.add_argument("pipeline_yaml", help="Path to a YAML pipeline with inline output schemas.")
    run_p.add_argument("--task", required=True, help="Task prompt to run through the pipeline.")
    _add_provider_flags(run_p, default_provider="mock")
    run_p.add_argument(
        "--async",
        dest="async_mode",
        action="store_true",
        default=False,
        help="Execute DAG waves and item patches asynchronously in parallel.",
    )
    run_p.add_argument(
        "--diff",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Show before/after diff for surgically patched items (default: enabled).",
    )
    run_p.add_argument("--json-out", default=None, help="Optional path to export full JSON trace.")
    run_p.add_argument("--html-out", default=None, help="Optional path to export standalone HTML report.")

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
    _add_provider_flags(bench_p, default_provider="mock")
    bench_p.add_argument("--md-out", default=None, help="Optional path to export Markdown benchmark table.")

    mcp_p = subparsers.add_parser(
        "mcp",
        help="Start a stdio MCP server exposing isolated_lead_review and run_yaml_pipeline tools.",
    )
    _add_provider_flags(mcp_p, default_provider="mock")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "mcp":
        return _cmd_mcp(args)

    console = Console()
    if args.command == "list":
        return _cmd_list(console)
    if args.command == "demo":
        return _cmd_demo(args, console)
    if args.command == "run":
        return _cmd_run(args, console)
    if args.command == "bench":
        return _cmd_bench(args, console)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
