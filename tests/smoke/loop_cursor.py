"""loop.py on its own: the scenario cursor, mark-done, crash recovery, strict done."""

from __future__ import annotations

import json
import os
import shlex
import shutil
import tempfile
from pathlib import Path

from tests.smoke._helpers import run_py, script

FIXTURE_REL = "workflow-runtime/skills/shinobu/scripts/fixtures/loop"
LOOP_REL = "workflow-runtime/skills/shinobu/scripts/loop.py"
WT_REL = "worktrees/loop-fixture"
NEXT_KEYS = {"scenario", "feature_path", "run_one", "run_all", "base_branch", "remaining"}


def _copy_fixture(root: Path, tmp: Path, name: str) -> tuple[Path, Path]:
    ws = tmp / name
    shutil.copytree(root / FIXTURE_REL, ws)
    return ws, (ws / WT_REL).resolve()


def _loop(loop: Path, ws: Path, *args: str):
    proc = run_py(loop, *args, env={**os.environ, "SHINOBU_WORKSPACE_ROOT": str(ws)})
    out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc, out


def _scenarios_path(wt: Path) -> Path:
    return wt / "current-task/scenarios.json"


def _entries(wt: Path) -> list[dict]:
    return json.loads(_scenarios_path(wt).read_text(encoding="utf-8"))["scenarios"]


def _ok(cond: bool, label: str, detail: object = "") -> None:
    if not cond:
        raise AssertionError(f"fail: {label} {detail}")
    print(f"ok: {label}")


def run(root: Path) -> None:
    loop = script(root, LOOP_REL)

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        ws, wt = _copy_fixture(root, tmpdir, "walk")
        first_id, second_id = (e["id"] for e in _entries(wt))
        first_entry = _entries(wt)[0]
        first_title = first_entry["title"]

        # 1. next packs the first scenario.
        before = _scenarios_path(wt).read_bytes()
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 0, "next exits 0", proc.stdout + proc.stderr)
        _ok(set(out) == NEXT_KEYS, "next output keys are exact", sorted(out))
        _ok(out["base_branch"] == "main", "next packs scope.base_branch", out)
        _ok(out["feature_path"] == "features/loop-fixture.feature", "next builds <features_dir>/<slug>.feature", out)
        want = {k: first_entry[k] for k in ("id", "title", "gherkin")}
        _ok(out["scenario"] == want, "next packs the first scenario's id, title and gherkin", out)
        _ok(out["remaining"] == 2, "next remaining is 2", out)
        _ok(shlex.quote(out["feature_path"]) in out["run_one"]
            and first_title not in out["run_one"] and shlex.quote(first_title) not in out["run_one"],
            "run_one has the shell-quoted feature path and no title", out)
        _ok(first_title not in out["run_all"] and shlex.quote(first_title) not in out["run_all"],
            "run_all has no title", out)

        # 2. next is read-only.
        _ok(_scenarios_path(wt).read_bytes() == before, "next leaves scenarios.json unchanged")

        # 3. mark-done on the second id is refused and writes nothing.
        proc, out = _loop(loop, ws, "mark-done", "--worktree", str(wt), "--id", second_id)
        _ok(proc.returncode == 1, "mark-done second id exits 1", proc.returncode)
        _ok(isinstance(out.get("errors"), list) and out["errors"], "mark-done second id prints errors", out)
        _ok(_scenarios_path(wt).read_bytes() == before, "refused mark-done changes nothing")

        # 4. mark-done on the first id flips exactly that entry.
        old = _entries(wt)
        proc, out = _loop(loop, ws, "mark-done", "--worktree", str(wt), "--id", first_id)
        _ok(proc.returncode == 0, "mark-done first id exits 0", proc.stdout + proc.stderr)
        _ok(out == {"written": True, "id": first_id, "remaining": 1}, "mark-done output", out)
        new = _entries(wt)
        changed = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
        _ok(len(old) == len(new) and changed == [0], "exactly one entry changed", changed)
        _ok(new[0] == {**old[0], "done": True}, "only done flipped to true", new[0])

        # 5. Crash recovery: after the flip, next points at the second scenario.
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 0, "next after flip exits 0", proc.stdout + proc.stderr)
        _ok((out.get("scenario") or {}).get("id") == second_id, "next packs the second scenario after flip", out)
        _ok(out.get("remaining") == 1, "next remaining is 1 after flip", out)

        # 6. Loop exit.
        proc, out = _loop(loop, ws, "mark-done", "--worktree", str(wt), "--id", second_id)
        _ok(proc.returncode == 0 and out.get("remaining") == 0, "second mark-done leaves 0", out)
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 0, "next after loop exit exits 0", proc.stdout + proc.stderr)
        _ok(out.get("scenario") is None and out.get("run_one") is None and out.get("remaining") == 0,
            "next after loop exit is null / null / 0", out)

        # 7. Strict done: only boolean true counts.
        ws, wt = _copy_fixture(root, tmpdir, "strict")
        doc = json.loads(_scenarios_path(wt).read_text(encoding="utf-8"))
        doc["scenarios"][0]["done"] = "true"
        _scenarios_path(wt).write_text(json.dumps(doc), encoding="utf-8")
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok((out.get("scenario") or {}).get("id") == first_id, 'done: "true" is still pending', out)
        _ok(out.get("remaining") == 2, 'done: "true" counts in remaining', out)

        # 8. Input error: missing base_branch, no traceback.
        ws, wt = _copy_fixture(root, tmpdir, "no-base")
        status_path = wt / "current-task/status.json"
        status = json.loads(status_path.read_text(encoding="utf-8"))
        del status["scope"]["base_branch"]
        status_path.write_text(json.dumps(status), encoding="utf-8")
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 1, "next without base_branch exits 1", proc.returncode)
        _ok(any("base_branch" in e for e in out.get("errors", [])), "errors name base_branch", out)
        _ok("Traceback" not in proc.stderr, "no traceback on input error", proc.stderr)

        # 9. Input error: the removed {title} placeholder is refused.
        ws, wt = _copy_fixture(root, tmpdir, "old-title")
        registry_path = ws / "shinobu-workspace.yaml"
        registry = registry_path.read_text(encoding="utf-8")
        registry_path.write_text(registry.replace("{feature}", "{feature} --name {title}"), encoding="utf-8")
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 1, "next with {title} in run_one exits 1", proc.stdout + proc.stderr)
        _ok(any("{title}" in e for e in out.get("errors", [])), "errors name {title}", out)

    print("smoke-loop-cursor: ok")
