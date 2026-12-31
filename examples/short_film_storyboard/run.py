"""Run the flagship Short-Film Script & Storyboard pipeline loaded from YAML."""

from __future__ import annotations

from pathlib import Path

from thinkshift import load_pipeline_yaml
from thinkshift.demos import DEFAULT_STORYBOARD_TASK, STORYBOARD_SCHEMAS
from thinkshift.providers import MockProvider
from thinkshift.telemetry import render_patch_diff, render_run_waterfall


def main() -> None:
    yaml_path = Path(__file__).with_name("pipeline.yaml")
    pipeline = load_pipeline_yaml(yaml_path, schemas=STORYBOARD_SCHEMAS)

    # Swap MockProvider() for GeminiProvider(), OpenAIProvider(), or AnthropicProvider() for live runs
    result = pipeline.run(DEFAULT_STORYBOARD_TASK, provider=MockProvider())
    render_run_waterfall(result)
    render_patch_diff(result, stage_id="storyboard", item_field="shots")


if __name__ == "__main__":
    main()
