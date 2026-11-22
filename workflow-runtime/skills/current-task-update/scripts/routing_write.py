"""Routing helpers for update-status write path."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MODES = ("normal", "jump")

_ROUTING_PATH = (
    Path(__file__).resolve().parent.parent.parent / "shinobu" / "routing.json"
)


def load_routing() -> dict[str, Any]:
    if not _ROUTING_PATH.is_file():
        raise FileNotFoundError(f"routing missing: {_ROUTING_PATH}")
    data = json.loads(_ROUTING_PATH.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def next_step_for(
    step: str, status: dict[str, Any], worktree: Path | None = None
) -> str | None:
    """Resolve the step that follows `step` from routing plus status."""
    routing = load_routing()
    cfg = ((routing.get("steps") or {}).get(step)) or {}
    if not cfg:
        return None
    archived = cfg.get("next_step_when_archived")
    if archived and (status.get("artifacts") or {}).get("archive"):
        return archived
    scenarios_remain_step = cfg.get("next_step_when_scenarios_remain")
    if scenarios_remain_step and worktree is not None:
        scenarios_rel = (status.get("artifacts") or {}).get("scenarios")
        if not scenarios_rel:
            raise ValueError("next_step_for: status.artifacts.scenarios is missing")
        scenarios_path = worktree / scenarios_rel
        try:
            scenarios_data = json.loads(scenarios_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise ValueError(f"next_step_for: cannot read scenarios file: {e}") from e
        entries = scenarios_data.get("scenarios") if isinstance(scenarios_data, dict) else None
        if not isinstance(entries, list):
            raise ValueError("next_step_for: scenarios file has no 'scenarios' array")
        for entry in entries:
            if isinstance(entry, dict) and entry.get("done") is not True:
                return scenarios_remain_step
    return cfg.get("default_next_step")
