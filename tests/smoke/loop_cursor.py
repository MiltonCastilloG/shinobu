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
NEXT_KEYS = {"scenario", "test_file", "run_one", "run_all", "base_branch", "remaining"}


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
        first_sentence = first_entry["scenario"]

        # 1. next packs the first scenario.
        before = _scenarios_path(wt).read_bytes()
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 0, "next exits 0", proc.stdout + proc.stderr)
        _ok(set(out) == NEXT_KEYS, "next output keys are exact", sorted(out))
        _ok(out["base_branch"] == "main", "next packs scope.base_branch", out)
        _ok(out["test_file"] == "tests/loop-fixture.test.py", "next fills {slug} in test_file", out)
        want = {k: first_entry[k] for k in ("id", "scenario")}
        _ok(out["scenario"] == want, "next packs the first scenario's id and scenario sentence", out)
        _ok(out["remaining"] == 2, "next remaining is 2", out)
        _ok(out["run_one"] == f"python3 run_tests.py {shlex.quote(out['test_file'])} --case "
            + shlex.quote(f"(^| ){first_id}: Given "),
            "run_one has the shell-quoted test file and the (^| )<id>: Given case pattern", out)
        _ok(first_sentence not in out["run_one"], "run_one has no scenario sentence", out)
        _ok(out["run_all"] == "python3 run_tests.py", "run_all is used as written", out)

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

        # 9. Input error: the removed Gherkin-era registry keys are refused.
        for label, old, new, needle in (
            ("old-title", "{case}", "{case} --name {title}", "{title}"),
            ("old-feature", "{test_file}", "{feature}", "{feature}"),
            ("old-features-dir", 'test_file: "tests/{slug}.test.py"', 'test_file: "tests/{slug}.test.py"\n      features_dir: "features"', "features_dir"),
            ("no-case", " --case {case}", "", "{case}"),
        ):
            ws, wt = _copy_fixture(root, tmpdir, label)
            registry_path = ws / "shinobu-workspace.yaml"
            registry = registry_path.read_text(encoding="utf-8")
            registry_path.write_text(registry.replace(old, new), encoding="utf-8")
            proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
            _ok(proc.returncode == 1, f"next with {label} registry exits 1", proc.stdout + proc.stderr)
            _ok(any(needle in e for e in out.get("errors", [])), f"errors name {needle}", out)

        # 10. Input error: a non-kebab id is refused (run_one selects by ^<id>:).
        ws, wt = _copy_fixture(root, tmpdir, "bad-id")
        doc = json.loads(_scenarios_path(wt).read_text(encoding="utf-8"))
        doc["scenarios"][0]["id"] = "First Scenario"
        _scenarios_path(wt).write_text(json.dumps(doc), encoding="utf-8")
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 1, "next with non-kebab id exits 1", proc.stdout + proc.stderr)
        _ok(any("kebab" in e for e in out.get("errors", [])), "errors name kebab-case", out)

        # 11. Input error: a scenarios.v2-shaped entry is refused, naming the v3 shape.
        ws, wt = _copy_fixture(root, tmpdir, "v2-entry")
        doc = json.loads(_scenarios_path(wt).read_text(encoding="utf-8"))
        doc["scenarios"][0] = {"id": first_id, "title": "t", "given": "g", "when": "w", "then": "t", "done": False}
        _scenarios_path(wt).write_text(json.dumps(doc), encoding="utf-8")
        proc, out = _loop(loop, ws, "next", "--worktree", str(wt))
        _ok(proc.returncode == 1, "next with a v2-shaped entry exits 1", proc.stdout + proc.stderr)
        _ok(any("scenario" in e and "given" in e for e in out.get("errors", [])),
            "errors name the removed fields and the scenario shape", out)
        _ok("Traceback" not in proc.stderr, "no traceback on a v2-shaped entry", proc.stderr)

    print("smoke-loop-cursor: ok")
