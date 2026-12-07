"""cancel-task.py destroys a task: remote + local branch, worktree, registry entry."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from tests.smoke._helpers import json_line, run_py

SCRIPT = "workflow-runtime/skills/cancel-task/scripts/cancel-task.py"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "smoke",
    "GIT_AUTHOR_EMAIL": "smoke@example.invalid",
    "GIT_COMMITTER_NAME": "smoke",
    "GIT_COMMITTER_EMAIL": "smoke@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}

REGISTRY = """version: 1
projects:
  proj:
    path: projects/proj
    git:
      default_branch: main
      remote: origin
"""


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True, env=GIT_ENV
    ).stdout


def add_task(ws: Path, project: Path, slug: str, push: bool) -> Path:
    wt = ws / "worktrees" / f"proj-{slug}"
    git(project, "worktree", "add", "-q", "-b", f"feature/{slug}", str(wt))
    if push:
        git(wt, "push", "-q", "origin", f"feature/{slug}")
    return wt


def write_global(ws: Path, tasks: dict, active: str | None) -> None:
    (ws / "global-status.json").write_text(
        json.dumps({"version": 1, "active_task": active, "tasks": tasks}, indent=2) + "\n", encoding="utf-8"
    )


def entry(slug: str, worktree_path: str | None = None) -> dict:
    path = worktree_path if worktree_path is not None else f"worktrees/proj-{slug}"
    return {"project": "proj", "slug": slug, "worktree_path": path, "status_path": f"{path}/current-task/status.json"}


def run(root: Path) -> None:
    script = (root / SCRIPT).resolve()
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(f"fail: {msg}")

    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        origin = tmp / "origin.git"
        seed = tmp / "seed"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        (seed / "README.md").write_text("x\n", encoding="utf-8")
        git(seed, "add", ".")
        git(seed, "commit", "-q", "-m", "init")
        subprocess.run(["git", "clone", "-q", "--bare", str(seed), str(origin)], check=True, env=GIT_ENV)

        ws = tmp / "ws"
        (ws / "worktrees").mkdir(parents=True)
        (ws / "shinobu-workspace.yaml").write_text(REGISTRY, encoding="utf-8")
        project = ws / "projects" / "proj"
        subprocess.run(["git", "clone", "-q", str(origin), str(project)], check=True, env=GIT_ENV)

        def cancel(ref: str):
            proc = run_py(script, "--workspace-root", str(ws), "--task", ref, cwd=ws, env=GIT_ENV)
            return proc.returncode, json_line(proc.stdout) if proc.stdout.strip() else {"stderr": proc.stderr}

        def global_data() -> dict:
            return json.loads((ws / "global-status.json").read_text(encoding="utf-8"))

        def remote_has(branch: str) -> bool:
            return bool(git(origin, "branch", "--list", branch).strip())

        def local_has(branch: str) -> bool:
            return bool(git(project, "branch", "--list", branch).strip())

        def registered(wt: Path) -> bool:
            return os.path.realpath(wt) in {
                os.path.realpath(line[9:])
                for line in git(project, "worktree", "list", "--porcelain").splitlines()
                if line.startswith("worktree ")
            }

        # 1. Full cancel by <project>/<slug>: everything gone, active_task moves on.
        wt1 = add_task(ws, project, "one", push=True)
        write_global(ws, {"proj:1": entry("one"), "proj:2": entry("two")}, "proj:1")
        code, out = cancel("proj/one")
        check(code == 0 and out.get("status") == "ok", f"cancel proj/one: {code} {out}")
        check(not wt1.exists(), "worktree folder still exists")
        check(not registered(wt1), "worktree still registered in project repo")
        check(not local_has("feature/one"), "local branch still exists")
        check(not remote_has("feature/one"), "remote branch still exists")
        check(out.get("remote_branch") == "origin/feature/one", f"remote_branch not reported: {out}")
        data = global_data()
        check("proj:1" not in data["tasks"], "registry entry still present")
        check(data.get("active_task") == "proj:2", f"active_task did not move: {data.get('active_task')}")
        check(out.get("steps", {}).get("regen") == "skip", "regen should skip without scripts/")

        # 2. Re-run: no such task, nothing else touched.
        before = (ws / "global-status.json").read_bytes()
        code, out = cancel("proj/one")
        check(code == 1 and "no such task" in " ".join(out.get("errors", [])), f"re-run: {code} {out}")
        check((ws / "global-status.json").read_bytes() == before, "re-run changed global-status.json")

        # 3. Folder already deleted, entry still registered: finishes, branch removed.
        wt3 = add_task(ws, project, "three", push=False)
        write_global(ws, {"proj:2": entry("two"), "proj:3": entry("three")}, "proj:2")
        shutil.rmtree(wt3)
        code, out = cancel("proj:3")
        check(code == 0, f"folder-missing cancel: {code} {out}")
        check(not local_has("feature/three"), "folder-missing: local branch still exists")
        check(not registered(wt3), "folder-missing: still registered")
        check(out.get("steps", {}).get("remote") == "skip", "unpushed branch: remote should skip")
        check("proj:3" not in global_data()["tasks"], "folder-missing: entry still present")

        # 4. Unknown ref: error, nothing changed.
        before = (ws / "global-status.json").read_bytes()
        code, out = cancel("proj:99")
        check(code == 1, f"unknown ref should fail: {code} {out}")
        check((ws / "global-status.json").read_bytes() == before, "unknown ref changed global-status.json")

        # 5. Folder with no task: question, nothing deleted.
        orphan = ws / "worktrees" / "proj-orphan"
        orphan.mkdir()
        code, out = cancel("proj/orphan")
        check(code == 2 and out.get("status") == "question", f"orphan: {code} {out}")
        check(orphan.is_dir(), "orphan folder was deleted")

        # 6. Guard: a task whose worktree_path is the workspace itself is refused.
        write_global(ws, {"proj:2": entry("two"), "proj:7": entry("seven", worktree_path=".")}, "proj:2")
        code, out = cancel("proj:7")
        check(code == 1 and "not under worktrees" in " ".join(out.get("errors", [])), f"guard: {code} {out}")
        check((ws / "shinobu-workspace.yaml").is_file() and project.is_dir(), "guard: workspace damaged")
        check("proj:7" in global_data()["tasks"], "guard: entry removed despite refusal")

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-cancel-task: ok")
