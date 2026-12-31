"""Zero-dependency stdio MCP (Model Context Protocol) server exposing ThinkShift review gates."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from typing import Any, TextIO

from thinkshift.contracts import ChecklistRule, ReviewVerdict
from thinkshift.effort import (
    ANTHROPIC_EFFORT,
    ANTHROPIC_THINKING_TYPE,
    OPENAI_REASONING_EFFORT,
    Effort,
    gemini_thinking_level,
)
from thinkshift.providers.base import ModelProvider, ProviderRequest
from thinkshift.providers.gemini import DEFAULT_GEMINI_MODELS
from thinkshift.yaml_loader import load_pipeline_yaml

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "thinkshift-mcp", "version": "0.2.1"}

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "isolated_lead_review",
        "description": (
            "Run a zero-leak, context-isolated lead-model review on a candidate artifact "
            "against checklist rules and optional global invariants. Returns a typed ReviewVerdict "
            "with decision, score, and actionable blockers (supporting item targets like 'shots[2]')."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "Original task or requirement specification."},
                "artifact": {
                    "type": "object",
                    "description": "Candidate structured artifact (JSON object) to inspect.",
                },
                "checklist": {
                    "type": "array",
                    "description": "List of review criteria objects with 'id' and 'description'.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "description": {"type": "string"},
                        },
                        "required": ["id", "description"],
                    },
                },
                "global_invariants": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional global constraints that must never be violated.",
                },
                "item_field": {
                    "type": "string",
                    "description": "Optional list field name on artifact (e.g. 'shots') for indexed targeting.",
                },
                "effort": {
                    "type": "string",
                    "enum": ["none", "low", "medium", "high", "max"],
                    "default": "high",
                },
                "role": {"type": "string", "default": "Lead Reviewer"},
                "min_score": {"type": "number", "default": 8.0},
            },
            "required": ["task", "artifact", "checklist"],
        },
    },
    {
        "name": "run_yaml_pipeline",
        "description": (
            "Execute a declarative ThinkShift YAML pipeline (with inline schemas, tiered effort "
            "routing, isolated review gate, and surgical rework escalation) and return verified "
            "artifacts plus cost/savings telemetry."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "yaml_source": {
                    "type": "string",
                    "description": "Path to a pipeline.yaml file or inline YAML pipeline string.",
                },
                "task": {"type": "string", "description": "Task prompt to execute."},
            },
            "required": ["yaml_source", "task"],
        },
    },
    {
        "name": "list_effort_tiers",
        "description": "Return ThinkShift's cross-provider thinking-effort parameter mapping table.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _run_isolated_review_tool(args: Mapping[str, Any], provider: ModelProvider) -> dict[str, Any]:
    task = str(args["task"])
    artifact = args["artifact"]
    raw_checklist = args.get("checklist") or []
    checklist = [
        ChecklistRule(id=str(item["id"]), description=str(item["description"]))
        for item in raw_checklist
    ]
    invariants = [str(inv) for inv in (args.get("global_invariants") or [])]
    item_field = str(args["item_field"]) if args.get("item_field") else None
    effort = Effort(str(args.get("effort", "high")).lower())
    role = str(args.get("role") or "Lead Reviewer")
    min_score = float(args.get("min_score", 8.0))

    target_hint = (
        f"Target defective elements as '{item_field}[<0-based-index>]', or 'stage' otherwise."
        if item_field
        else "Set issue.target to 'stage'."
    )
    sys_prompt = (
        f"You are {role}, an independent skeptical Lead Reviewer with ZERO access to author history. "
        f"Only approve if score >= {min_score:.1f} with zero blockers. {target_hint}"
    )
    checklist_md = "\n".join(f"- [{r.id}]: {r.description}" for r in checklist)
    sections = [
        f"## Original Task\n{task}",
        f"## Review Checklist\n{checklist_md}",
    ]
    if invariants:
        inv_md = "\n".join(f"- {inv}" for inv in invariants)
        sections.append(f"## Global Invariants (Must Never Be Violated)\n{inv_md}")
    sections.append(f"## Artifact Under Review\n{json.dumps(artifact, indent=2, ensure_ascii=False)}")

    req = ProviderRequest(
        stage_id="mcp_lead_review",
        kind="review",
        role=role,
        system_prompt=sys_prompt,
        user_prompt="\n\n".join(sections),
        effort=effort,
        round_index=0,
        metadata={
            "isolate_context": True,
            "artifact": artifact,
            "checklist": [r.id for r in checklist],
            "global_invariants": invariants,
        },
    )
    resp = provider.generate_structured(req, ReviewVerdict)
    return {
        "model": resp.model,
        "effort": effort.value,
        "context_isolated": True,
        "verdict": resp.data.model_dump(),
        "usage": resp.usage.model_dump(),
    }


def _call_tool(name: str, args: Mapping[str, Any], provider: ModelProvider) -> dict[str, Any]:
    if name == "isolated_lead_review":
        return _run_isolated_review_tool(args, provider)
    if name == "run_yaml_pipeline":
        pipeline = load_pipeline_yaml(str(args["yaml_source"]))
        result = pipeline.run(str(args["task"]), provider=provider)
        return result.to_trace_dict()
    if name == "list_effort_tiers":
        return {
            "tiers": [
                {
                    "effort": tier.value,
                    "gemini_model": DEFAULT_GEMINI_MODELS[tier],
                    "gemini_thinking_level": gemini_thinking_level(
                        DEFAULT_GEMINI_MODELS[tier], tier
                    ),
                    "openai_reasoning_effort": OPENAI_REASONING_EFFORT[tier],
                    "anthropic_thinking_type": ANTHROPIC_THINKING_TYPE[tier],
                    "anthropic_effort": ANTHROPIC_EFFORT[tier],
                }
                for tier in Effort
            ]
        }
    raise ValueError(f"Unknown MCP tool: '{name}'")


def handle_jsonrpc_message(
    message: Mapping[str, Any],
    *,
    provider: ModelProvider,
) -> dict[str, Any] | None:
    """Process one MCP JSON-RPC 2.0 request and return the response dict (or None for notifications)."""
    msg_id = message.get("id")
    method = str(message.get("method") or "")
    params: Mapping[str, Any] = message.get("params") or {}

    if method == "notifications/initialized":
        return None

    try:
        if method == "initialize":
            result: Any = {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOL_DEFINITIONS}
        elif method == "tools/call":
            tool_name = str(params.get("name") or "")
            tool_args = params.get("arguments") or {}
            payload = _call_tool(tool_name, tool_args, provider)
            result = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(payload, indent=2, ensure_ascii=False),
                    }
                ],
                "isError": False,
            }
        else:
            if msg_id is None:
                return None
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
    except Exception as exc:
        if msg_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32000, "message": str(exc)},
        }

    if msg_id is None:
        return None
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def serve_stdio(
    provider: ModelProvider,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> int:
    """Run the newline-delimited JSON-RPC 2.0 MCP server loop over stdio."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout

    for raw_line in in_stream:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            out_stream.write(json.dumps(err, ensure_ascii=False) + "\n")
            out_stream.flush()
            continue

        response = handle_jsonrpc_message(message, provider=provider)
        if response is not None:
            out_stream.write(json.dumps(response, ensure_ascii=False) + "\n")
            out_stream.flush()
    return 0
