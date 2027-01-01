"""Reversible Codex instructions for automatic native delegation. No model calls."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

_START = "<!-- thinkshift:auto:start"
_END = "<!-- thinkshift:auto:end -->"
_GUIDANCE = """## ThinkShift automatic routing

For the main coordinator only. A delegated worker must never delegate again.
At intake and when blockers or new dependencies appear, silently assess the
actual deliverables, interacting constraints, independent work, risk and prior
failures. Skip simple questions, routine edits and mechanical lists. Respect
user opt-outs, host restrictions, project instructions and resource limits.

For substantive work with at least two independently useful deliverables, or
a coupled problem needing independent validation, use the installed ThinkShift
skill automatically. Read `~/.agents/skills/thinkshift/SKILL.md` before dispatch.
If the host blocks file access, follow this embedded ThinkShift policy directly
and disclose limited mode. These instructions explicitly request native
subagents for qualifying tasks only. Never use a separate provider API, MCP or
nested model CLI for delegation. Do not change models or grant new permissions.

Check `list_agent_models` when exposed. Use only the current model's live
efforts, allowed tool arguments and user limits. Assign each child separately:
low for short copy, medium for bounded drafting, high for analysis or review,
xhigh for interacting constraints, max for hard conflicts, ultra for exceptional
complexity. Use the next supported tier within limits or the highest permitted
lower tier. Omit overrides if unknown or prohibited. Never infer persistent.
If an explicit effort cap cannot be enforced, stop before dispatch.
Use fresh contexts (`fork_turns: "none"` if supported). Run independent units
together, merge completed results, then use a fresh reviewer to check the whole.
At most two concurrent children and eight calls total. Reserve a review slot.
Repair only failed items, at most twice. If native tools are unavailable, do a
self-check and disclose the limitation. Report actual calls when format permits.
"""


def _split(original: bytes) -> tuple[bytes, bytes]:
    """Remove only an intact managed block, keeping surrounding bytes unchanged."""
    s = original.decode("utf-8")
    if _START not in s and _END not in s:
        return original, b""
    if s.count(_START) == s.count(_END) == 1:
        match = re.search(
            re.escape(_START) + r" v1 ([0-9a-f]{64}) -->(\r?\n)(.*?)" + re.escape(_END) + r"\r?\n",
            s,
            re.DOTALL,
        )
        if match:
            digest, newline, body = match.groups()
            begin = match.start() - 2 * len(newline)
            if (
                begin >= 0
                and s[begin : match.start()] == newline * 2
                and hashlib.sha256(body.replace("\r\n", "\n").encode()).hexdigest() == digest
            ):
                return s[:begin].encode(), s[match.end() :].encode()
    raise ValueError(
        "Edited or incomplete ThinkShift instructions. Inspect the managed block first."
    )


@dataclass(frozen=True)
class Instructions:
    path: Path
    original: bytes
    updated: bytes
    enabled: bool

    def save(self) -> None:
        if self.original == self.updated:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.path.parent) as tmp:
            stage = Path(tmp) / "instructions"
            stage.write_bytes(self.updated)
            if self.path.exists():
                shutil.copymode(self.path, stage)
            if self.path.is_symlink() or _read(self.path) != self.original:
                raise ValueError(
                    "Codex instructions changed during setup. Retry with the current file."
                )
            stage.replace(self.path)


def _read(path: Path) -> bytes:
    if path.is_symlink():
        raise ValueError(f"Refusing linked instructions file at {path}.")
    return path.read_bytes() if path.exists() else b""


def _plan(path: Path, enable: bool | None) -> Instructions:
    original = _read(path)
    before, after = _split(original)
    current = before + after != original
    if enable is None:
        return Instructions(path, original, original, current)
    if enable:
        nl = "\r\n" if b"\r\n" in original else "\n"
        digest = hashlib.sha256(_GUIDANCE.encode()).hexdigest()
        block = f"\n\n{_START} v1 {digest} -->\n{_GUIDANCE}{_END}\n"
        updated = before + block.replace("\n", nl).encode() + after
    else:
        separator = b""
        if before and after and not before.endswith(b"\n") and not after.startswith((b"\r", b"\n")):
            separator = b"\r\n" if b"\r\n" in original else b"\n"
        updated = before + separator + after
    return Instructions(path, original, updated, enable)


def prepare_auto(enable: bool | None) -> tuple[Instructions, Instructions]:
    """Preflight both files. A shadowed block must not reappear after disable."""
    root = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    active, other = root / "AGENTS.md", root / "AGENTS.override.md"
    if _read(other).strip():
        active, other = other, active
    return _plan(active, enable), _plan(other, None if enable is None else False)
