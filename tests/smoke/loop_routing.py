"""loop.py + update-status.py end to end, in the order shinobu.md drives them."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from tests.smoke._helpers import run_py, script

FIXTURE_REL = "workflow-runtime/skills/shinobu/scripts/fixtures/loop"
LOOP_REL = "workflow-runtime/skills/shinobu/scripts/loop.py"
UPDATE_REL = "workflow-runtime/skills/current-task-update/scripts/update-status.py"
WT_REL = "worktrees/loop-fixture"


def _copy_fixture(root: Path, tmp: Path, name: str) -> tuple[Path, Path]:
    ws = tmp / name
    shutil.copytree(root / FIXTURE_REL, ws)
    return ws, (ws / WT_REL).resolve()


def _json(proc) -> dict:
    return json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}


def _ok(cond: bool, label: str, detail: object = "") -> None:
    if not cond:
        raise AssertionError(f"fail: {label} {detail}")
    print(f"ok: {label}")


class _Drive:
    def __init__(self, root: Path, ws: Path, wt: Path) -> None:
        self.root, self.ws, self.wt = root, ws, wt
        self.loop = script(root, LOOP_REL)
        self.update = script(root, UPDATE_REL)
        self.env = {**os.environ, "SHINOBU_WORKSPACE_ROOT": str(ws)}
        self.n = 0

    def loop_run(self, *args: str) -> dict:
        proc = run_py(self.loop, *args, "--worktree", str(self.wt), env=self.env)
        _ok(proc.returncode == 0, f"loop {args[0]} exits 0", proc.stdout + proc.stderr)
        return _json(proc)

    def next_id(self) -> str:
        return (self.loop_run("next").get("scenario") or {}).get("id")

    def status(self, step: str, open_questions: list | None = None):
        self.n += 1
        summary = self.ws / f"summary-{self.n}.json"
        summary.write_text(
            json.dumps({"completed_step": step, "open_questions": open_questions or []}),
            encoding="utf-8",
        )
        proc = run_py(
            self.update, "--worktree", str(self.wt), "--json-path", str(summary),
            "--step", step, cwd=self.root, env=self.env,
        )
        return proc, _json(proc)

    def disk_next(self) -> str | None:
        status = json.loads((self.wt / "current-task/status.json").read_text(encoding="utf-8"))
        return (status.get("task") or {}).get("next_step")

    def expect(self, step: str, want: str, label: str, open_questions: list | None = None) -> None:
        proc, out = self.status(step, open_questions)
        _ok(proc.returncode == 0 and out.get("written") is True, f"{label}: written", out)
        got = self.disk_next()
        _ok(got == want, f"{label}: next_step on disk is {want}", got)


def run(root: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        ws, wt = _copy_fixture(root, tmpdir, "walk")
        d = _Drive(root, ws, wt)

        # 1. Scenarios gate passed.
        d.expect("scenarios", "red", "scenarios → red")

        scenarios = json.loads((wt / "current-task/scenarios.json").read_text(encoding="utf-8"))
        first, second = (e["id"] for e in scenarios["scenarios"])

        # 2. Red hold, then red advances.
        _ok(d.next_id() == first, "next before red packs the first scenario")
        d.expect("red", "red", "red with open_questions holds at red",
                 open_questions=["Test fails for the wrong reason — fixture or code?"])
        d.next_id()
        d.expect("red", "green", "red → green")

        # 3. Green on the first scenario: mark-done takes the id from the next
        # run before green, then routing loops back to red.
        cur = d.next_id()
        _ok(cur == first, "next before green packs the first scenario", cur)
        out = d.loop_run("mark-done", "--id", cur)
        _ok(out.get("remaining") == 1, "mark-done first leaves 1", out)
        d.expect("green", "red", "green → red (one scenario remains)")

        # 4. Second scenario: red → green → green-refactor.
        _ok(d.next_id() == second, "next packs the second scenario after the flip")
        d.expect("red", "green", "red → green (second scenario)")
        cur = d.next_id()
        _ok(cur == second, "next before green packs the second scenario", cur)
        out = d.loop_run("mark-done", "--id", cur)
        _ok(out.get("remaining") == 0, "mark-done second leaves 0", out)
        d.expect("green", "green-refactor", "green → green-refactor (none remain)")

        # 5. Refactor order, one status write each.
        d.loop_run("next")
        d.expect("green-refactor", "red-refactor", "green-refactor → red-refactor")
        d.loop_run("next")
        d.expect("red-refactor", "review", "red-refactor → review")

        # 6. Unreadable scenarios after green: refuse, write nothing.
        ws, wt = _copy_fixture(root, tmpdir, "unreadable")
        d = _Drive(root, ws, wt)
        d.expect("scenarios", "red", "unreadable: seed scenarios → red")
        cur = d.next_id()
        _ok(isinstance(cur, str), "unreadable: next packs a scenario", cur)
        out = d.loop_run("mark-done", "--id", cur)
        _ok(out.get("remaining") == 1, "unreadable: one scenario still pending", out)
        status_path = wt / "current-task/status.json"
        before = status_path.read_bytes()
        (wt / "current-task/scenarios.json").unlink()
        proc, out = d.status("green")
        _ok(proc.returncode == 1, "unreadable scenarios: exit 1", proc.returncode)
        _ok(out.get("written") is False, "unreadable scenarios: written false", out)
        _ok(bool(out.get("errors")), "unreadable scenarios: errors non-empty", out)
        _ok(status_path.read_bytes() == before, "unreadable scenarios: status.json byte-identical")

    print("smoke-loop-routing: ok")
