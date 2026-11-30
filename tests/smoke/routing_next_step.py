"""Routing owns pipeline position: next_step_for resolves it."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

SLUG = "routing-next"
SCRIPTS_REL = "workflow-runtime/skills/current-task-update/scripts"


def _load_resolver(root: Path):
    path = str(root / SCRIPTS_REL)
    if path not in sys.path:
        sys.path.insert(0, path)
    from routing_write import next_step_for  # noqa: PLC0415 — path set above

    return next_step_for


def _check(
    resolve, step: str, status: dict, expected: str | None, label: str, worktree: Path | None = None
) -> None:
    got = resolve(step, status, worktree)
    if got != expected:
        raise AssertionError(f"fail: {label} expected {expected!r}, got {got!r}")
    print(f"ok: {label}")


def _seeded_worktree(tmp_base: Path, name: str, entries: list[dict]) -> Path:
    worktree = tmp_base / name
    scenarios_path = worktree / "current-task" / "scenarios.json"
    scenarios_path.parent.mkdir(parents=True)
    scenarios_path.write_text(json.dumps({"scenarios": entries}), encoding="utf-8")
    return worktree


def _check_scenarios_remain(resolve, tmp_base: Path) -> None:
    """next_step_when_scenarios_remain only kicks in when a worktree is given."""
    status = {"artifacts": {"scenarios": "current-task/scenarios.json"}}

    remains = _seeded_worktree(
        tmp_base, "remains", [{"id": "a", "done": True}, {"id": "b", "done": False}]
    )
    _check(resolve, "green", status, "red", "green → red (scenario remains, worktree given)", remains)

    all_done = _seeded_worktree(
        tmp_base, "all-done", [{"id": "a", "done": True}, {"id": "b", "done": True}]
    )
    _check(
        resolve,
        "green",
        status,
        "green-refactor",
        "green → green-refactor (none remain, worktree given)",
        all_done,
    )

    no_pointer = tmp_base / "no-pointer"
    no_pointer.mkdir()
    try:
        resolve("green", {"artifacts": {}}, no_pointer)
    except ValueError:
        print("ok: green raises when artifacts.scenarios is absent and worktree given")
    else:
        raise AssertionError("fail: green should raise when artifacts.scenarios is absent")

    no_file = tmp_base / "no-file"
    no_file.mkdir()
    try:
        resolve("green", status, no_file)
    except ValueError:
        print("ok: green raises when the scenarios file does not exist")
    else:
        raise AssertionError("fail: green should raise when the scenarios file does not exist")


def run(root: Path) -> None:
    resolve = _load_resolver(root)
    empty: dict = {"artifacts": {}}
    archived = {"artifacts": {"archive": f"docs/archive/{SLUG}/report.json"}}

    _check(resolve, "start", {}, "spec", "start → spec")
    _check(resolve, "spec", empty, "scenarios", "spec → scenarios")
    _check(resolve, "scenarios", empty, "red", "scenarios → red")
    _check(resolve, "red", empty, "green", "red → green")
    _check(resolve, "green", empty, "green-refactor", "green → green-refactor (no worktree given)")
    _check(resolve, "green-refactor", empty, "red-refactor", "green-refactor → red-refactor")
    _check(resolve, "red-refactor", empty, "review", "red-refactor → review")
    _check(resolve, "review", empty, "acceptance", "review → acceptance")
    _check(resolve, "acceptance", empty, "sync", "acceptance → sync")
    _check(resolve, "archive", empty, "sync", "archive → sync (second pass)")
    _check(resolve, "integrate", empty, "close", "integrate → close")

    _check(resolve, "sync", empty, "archive", "first sync → archive")
    _check(resolve, "sync", archived, "integrate", "second sync → integrate")

    _check(resolve, "done", empty, None, "done has no successor")
    _check(resolve, "nonsense", empty, None, "unknown step resolves to None")

    with tempfile.TemporaryDirectory() as tmp:
        _check_scenarios_remain(resolve, Path(tmp))

    print("smoke-routing-next-step: ok")
