"""loop.py run: every pending case, red → green → status, with no caller in between."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from tests.smoke._helpers import run_py, script

FIXTURE_REL = "workflow-runtime/skills/shinobu/scripts/fixtures/loop"
LOOP_REL = "workflow-runtime/skills/shinobu/scripts/loop.py"
UPDATE_REL = "workflow-runtime/skills/current-task-update/scripts/update-status.py"
FAKE_REL = "tests/smoke/fake_sheep_cli.py"
WT_REL = "worktrees/loop-fixture"


def _ok(cond: bool, label: str, detail: object = "") -> None:
    if not cond:
        raise AssertionError(f"fail: {label} {detail}")
    print(f"ok: {label}")


class _Run:
    def __init__(
        self,
        root: Path,
        tmp: Path,
        name: str,
        sheep_commands: dict[str, str] | None,
    ) -> None:
        self.ws = tmp / name
        shutil.copytree(root / FIXTURE_REL, self.ws)
        self.wt = (self.ws / WT_REL).resolve()
        if sheep_commands is not None:
            with (self.ws / "shinobu-workspace.yaml").open("a", encoding="utf-8") as f:
                f.write("\nsheep_commands:\n")
                for host_key, cmd in sheep_commands.items():
                    f.write(f"  {host_key}: {json.dumps(cmd)}\n")
        self.root = root
        self.log = self.ws / "calls.jsonl"
        self.env = {**os.environ, "SHINOBU_WORKSPACE_ROOT": str(self.ws), "FAKE_SHEEP_LOG": str(self.log)}
        # Scenarios gate passed: position is red.
        summary = json.dumps({"completed_step": "scenarios", "open_questions": []})
        path = self.ws / "seed.json"
        path.write_text(summary, encoding="utf-8")
        proc = run_py(script(root, UPDATE_REL), "--worktree", str(self.wt), "--json-path", str(path),
                      "--step", "scenarios", cwd=root, env=self.env)
        _ok(proc.returncode == 0, f"{name}: seed at red", proc.stdout + proc.stderr)

    def run(self, *extra: str, **env: str) -> tuple[int, dict]:
        proc = run_py(script(self.root, LOOP_REL), "run", "--worktree", str(self.wt), *extra,
                      env={**self.env, **env})
        out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
        return proc.returncode, out

    def calls(self) -> list[dict]:
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def next_step(self) -> str | None:
        status = json.loads((self.wt / "current-task/status.json").read_text(encoding="utf-8"))
        return status["task"]["next_step"]

    def done(self) -> list[bool]:
        doc = json.loads((self.wt / "current-task/scenarios.json").read_text(encoding="utf-8"))
        return [entry.get("done") is True for entry in doc["scenarios"]]


def run(root: Path) -> None:
    fake = f"{sys.executable} {root / FAKE_REL}"
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)

        # 1. One call (--host claude) runs every case; prompt on stdin; return inside a {"result": ...} envelope.
        r = _Run(root, tmpdir, "all", {"claude": fake})
        code, out = r.run("--host", "claude", FAKE_SHEEP_ENVELOPE="1")
        _ok(code == 0 and out.get("done") is True, "run: done", out)
        _ok(out.get("next_step") == "green-refactor", "run: ends at green-refactor", out)
        _ok(out.get("cases") == ["first-scenario", "second-scenario"], "run: both cases built", out)
        order = [(c["sheep"], c["pack"]["run_one"].split("'")[1]) for c in r.calls()]
        _ok([s for s, _ in order] == ["sheep-red", "sheep-green"] * 2, "run: red, green, red, green", order)
        _ok(all("first-scenario" in case for _, case in order[:2])
            and all("second-scenario" in case for _, case in order[2:]), "run: cases in order", order)
        red_pack = r.calls()[0]["pack"]
        _ok(red_pack["scenario"]["id"] == "first-scenario" and red_pack["test_file"]
            and red_pack["worktree"] == str(r.wt), "run: red pack has scenario, test file, worktree", red_pack)
        green_pack = r.calls()[1]["pack"]
        _ok(set(green_pack) == {"worktree", "run_one", "base_branch"}, "run: green pack", green_pack)
        _ok(r.next_step() == "green-refactor" and r.done() == [True, True], "run: disk at green-refactor")

        # 2. Green asks on the second case (--host agy, {prompt} argv + {"response": ...} envelope).
        r = _Run(root, tmpdir, "ask", {"agy": f"{fake} {{prompt}}"})
        code, out = r.run("--host", "agy", FAKE_SHEEP_ASK="sheep-green:second-scenario", FAKE_SHEEP_ENVELOPE="response")
        _ok(code == 0 and out.get("step") == "green" and out.get("open_questions"), "ask: stops on green", out)
        _ok(out.get("scenario", {}).get("id") == "second-scenario", "ask: names the case", out)
        _ok(out.get("cases") == ["first-scenario"], "ask: first case built", out)
        _ok(len(r.calls()) == 4, "ask: no sheep after the question", len(r.calls()))
        _ok(r.next_step() == "green" and r.done() == [True, False], "ask: position held at green")

        # 3. Resume with answers: they reach green only, then the loop ends.
        code, out = r.run(
            "--host", "agy", "--answers", "use the cache",
            FAKE_SHEEP_ASK="sheep-green:second-scenario", FAKE_SHEEP_ENVELOPE="response",
        )
        _ok(code == 0 and out.get("done") is True and out.get("cases") == ["second-scenario"], "resume: done", out)
        resumed = r.calls()[4:]
        _ok([c["sheep"] for c in resumed] == ["sheep-green"], "resume: only green runs", resumed)
        _ok(resumed[0]["answers"] == "use the cache", "resume: answers packed", resumed)
        _ok(r.next_step() == "green-refactor", "resume: ends at green-refactor")

        # 4. Red asks on the first case (--host cursor): no green, position held at red.
        r = _Run(root, tmpdir, "red-ask", {"cursor": fake})
        code, out = r.run("--host", "cursor", FAKE_SHEEP_ASK="sheep-red:first-scenario")
        _ok(out.get("step") == "red" and len(r.calls()) == 1, "red ask: stops before green", out)
        _ok(r.next_step() == "red" and r.done() == [False, False], "red ask: position held at red")

        # 5. Host fails with no return JSON: errors, nothing written.
        r = _Run(root, tmpdir, "crash", {"claude": f"{sys.executable} -c \"print('boom')\""})
        status_before = (r.wt / "current-task/status.json").read_bytes()
        code, out = r.run("--host", "claude")
        _ok(code == 1 and out.get("errors") and out.get("step") == "red", "crash: errors with step", out)
        _ok((r.wt / "current-task/status.json").read_bytes() == status_before, "crash: status untouched")

        # 6. Type-safe host key enforcement: missing --host, unknown --host, and unknown sheep_commands key.
        r = _Run(root, tmpdir, "unset", None)
        code, out = r.run()
        _ok(
            code == 1 and "--host is required" in out.get("errors", [""])[0],
            "missing --host: rejected with exit 1",
            out,
        )
        code, out = r.run("--host", "antigravity")
        _ok(
            code == 1 and "claude, cursor, agy" in out.get("errors", [""])[0],
            "invalid --host: names exact 3 valid keys",
            out,
        )
        r_bad_cfg = _Run(root, tmpdir, "bad-cfg", {"antigravity": fake})
        code, out = r_bad_cfg.run("--host", "agy")
        _ok(
            code == 1 and "unknown host key 'antigravity'" in out.get("errors", [""])[0],
            "invalid sheep_commands key: rejected with exit 1",
            out,
        )

    print("smoke-loop-runner: ok")
