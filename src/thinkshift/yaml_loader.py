"""Declarative YAML pipeline loader supporting both registered Pydantic schemas and zero-Python inline schemas."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, create_model

from thinkshift.contracts import ChecklistRule, ReviewSpec, StageSpec
from thinkshift.effort import Effort
from thinkshift.engine import Pipeline

_SCALAR_TYPES: dict[str, Any] = {
    "str": str,
    "string": str,
    "int": int,
    "integer": int,
    "float": float,
    "number": float,
    "bool": bool,
    "boolean": bool,
    "list[str]": list[str],
    "list[int]": list[int],
    "list[float]": list[float],
    "dict": dict[str, Any],
}


def _to_camel(raw: str) -> str:
    return "".join(part.capitalize() for part in raw.replace("-", "_").split("_") if part) or "Model"


def build_inline_model(model_name: str, spec: Mapping[str, Any]) -> type[BaseModel]:
    """Build a strict Pydantic v2 BaseModel dynamically from a concise YAML field mapping.

    Supported field syntaxes:
      - Scalar shorthand: `title: str`, `duration_sec: float`, `tags: list[str]`
      - Nested list of objects (enables `item_field` surgical rework without writing Python!):
        ```yaml
        shots:
          type: list
          item:
            shot_number: int
            visual: str
        ```
      - Nested object:
        ```yaml
        meta:
          type: object
          fields:
            author: str
        ```
    """
    fields: dict[str, Any] = {}
    for field_name, field_def in spec.items():
        if isinstance(field_def, str):
            key = field_def.strip().lower()
            if key not in _SCALAR_TYPES:
                raise ValueError(
                    f"Unsupported inline schema type '{field_def}' for field '{field_name}'. "
                    f"Supported: {sorted(_SCALAR_TYPES.keys())}"
                )
            fields[field_name] = (_SCALAR_TYPES[key], ...)
        elif isinstance(field_def, Mapping):
            kind = str(field_def.get("type", "object")).strip().lower()
            if kind == "list":
                item_def = field_def.get("item")
                if isinstance(item_def, str):
                    item_type = _SCALAR_TYPES.get(item_def.strip().lower())
                    if item_type is None:
                        raise ValueError(f"Unsupported list item type '{item_def}' for '{field_name}'.")
                    fields[field_name] = (list[item_type], ...)  # type: ignore[valid-type]
                elif isinstance(item_def, Mapping):
                    sub_cls = build_inline_model(f"{model_name}{_to_camel(field_name)}Item", item_def)
                    fields[field_name] = (list[sub_cls], ...)  # type: ignore[valid-type]
                else:
                    raise ValueError(
                        f"Inline list field '{field_name}' must specify 'item' as a type name or field mapping."
                    )
            elif kind == "object":
                nested = field_def.get("fields") or {
                    k: v for k, v in field_def.items() if k != "type"
                }
                if not isinstance(nested, Mapping) or not nested:
                    raise ValueError(f"Inline object field '{field_name}' must define nested fields.")
                sub_cls = build_inline_model(f"{model_name}{_to_camel(field_name)}", nested)
                fields[field_name] = (sub_cls, ...)
            else:
                raise ValueError(f"Unsupported inline field kind '{kind}' for '{field_name}'.")
        else:
            raise ValueError(f"Invalid inline schema definition for field '{field_name}'.")

    return create_model(model_name, **fields)


def load_pipeline_yaml(
    source: str | Path,
    *,
    schemas: Mapping[str, type[BaseModel]] | None = None,
) -> Pipeline:
    """Load a ThinkShift Pipeline from a YAML file path or raw YAML string.

    Each stage's `output_schema` may be either:
    - a string name resolved against `schemas` (or top-level `schemas:` block in YAML), or
    - an inline YAML field mapping (zero Python boilerplate required).
    """
    if isinstance(source, Path):
        raw_text = source.read_text(encoding="utf-8")
    elif "\n" not in source and Path(source).exists():
        raw_text = Path(source).read_text(encoding="utf-8")
    else:
        raw_text = source
    data = yaml.safe_load(raw_text)
    if not isinstance(data, dict):
        raise ValueError("Pipeline YAML root must be a mapping.")

    name = str(data.get("name") or "untitled-pipeline")
    registry: dict[str, type[BaseModel]] = dict(schemas or {})

    # Optional top-level YAML `schemas:` definitions
    yaml_schemas = data.get("schemas")
    if isinstance(yaml_schemas, Mapping):
        for s_name, s_spec in yaml_schemas.items():
            if not isinstance(s_spec, Mapping):
                raise ValueError(f"Top-level schema '{s_name}' must be a field mapping.")
            registry[str(s_name)] = build_inline_model(str(s_name), s_spec)

    raw_stages: list[dict[str, Any]] = data.get("stages") or []
    if not raw_stages:
        raise ValueError("Pipeline YAML must define at least one entry under 'stages'.")

    stages: list[StageSpec] = []
    for item in raw_stages:
        stage_id = str(item["id"])
        raw_schema = item.get("output_schema")
        if isinstance(raw_schema, Mapping):
            output_cls = build_inline_model(f"{_to_camel(stage_id)}Output", raw_schema)
        elif isinstance(raw_schema, str) and raw_schema in registry:
            output_cls = registry[raw_schema]
        else:
            raise ValueError(
                f"Stage '{stage_id}' references unknown output_schema '{raw_schema}'. "
                f"Define it inline in YAML or register it in schemas: {sorted(registry.keys())}"
            )

        escalate_raw = item.get("escalate_to")
        escalate_tiers = (
            [Effort(str(t).lower()) for t in escalate_raw]
            if escalate_raw is not None
            else [Effort.HIGH, Effort.MAX]
        )
        stages.append(
            StageSpec(
                id=stage_id,
                role=str(item.get("role") or stage_id),
                prompt=str(item["prompt"]),
                output_schema=output_cls,
                effort=Effort(str(item.get("effort", "medium")).lower()),
                mode=str(item.get("mode", "balanced")).lower(),  # type: ignore[arg-type]
                model=item.get("model"),
                depends_on=[str(d) for d in (item.get("depends_on") or [])],
                item_field=item.get("item_field"),
                escalate_to=escalate_tiers,
                context_window=int(item.get("context_window", 1)),
            )
        )

    review_spec: ReviewSpec | None = None
    raw_review = data.get("review")
    if isinstance(raw_review, dict):
        checklist = [
            ChecklistRule(
                id=str(rule["id"]),
                description=str(rule["description"]),
                required=bool(rule.get("required", True)),
            )
            for rule in (raw_review.get("checklist") or [])
        ]
        extra_ctx = raw_review.get("extra_context_stages")
        review_spec = ReviewSpec(
            id=str(raw_review.get("id") or "lead_review"),
            role=str(raw_review.get("role") or "Lead Reviewer"),
            target_stage=raw_review.get("target_stage"),
            effort=Effort(str(raw_review.get("effort", "high")).lower()),
            model=raw_review.get("model"),
            isolate_context=bool(raw_review.get("isolate_context", True)),
            checklist=checklist,
            max_reworks=int(raw_review.get("max_reworks", 2)),
            min_score=float(raw_review.get("min_score", 8.0)),
            extra_context_stages=[str(s) for s in extra_ctx] if extra_ctx is not None else None,
        )

    raw_invariants = data.get("global_invariants") or []
    global_invariants = [str(inv) for inv in raw_invariants]

    return Pipeline(
        name=name,
        stages=stages,
        review=review_spec,
        global_invariants=global_invariants,
    )
