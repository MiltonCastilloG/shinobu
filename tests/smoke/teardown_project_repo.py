"""teardown-worktree.sh works in the repo that owns the worktree, not the workspace repo.

A project worktree (worktrees/<project>-<slug>) is registered in projects/<project>'s
repo. Teardown must prune and delete the branch there, including when the folder is
already gone, and must keep working for worktrees of the workspace repo itself.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

TEARDOWN = "workflow-runtime/skills/close-scope/scripts/teardown-worktree.sh"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "smoke",
    "GIT_AUTHOR_EMAIL": "smoke@example.invalid",
    "GIT_COMMITTER_NAME": "smoke",
    "GIT_COMMITTER_EMAIL": "smoke@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env=GIT_ENV,
        check=True,
    )
    return proc.stdout


def init_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    (path / "README.md").write_text("x\n", encoding="utf-8")
    git(path, "add", "README.md")
    git(path, "commit", "-q", "-m", "init")


def registered(repo: Path, wt: Path) -> bool:
    target = os.path.realpath(wt)
    for line in git(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree ") and os.path.realpath(line[9:]) == target:
            return True
    return False


def has_branch(repo: Path, branch: str) -> bool:
    return bool(git(repo, "branch", "--list", branch).strip())


def teardown(root: Path, ws: Path, wt: str, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(root / TEARDOWN), str(ws), wt, *extra],
        capture_output=True,
        text=True,
        env=GIT_ENV,
    )


def check_gone(label: str, proc, repo: Path, wt: Path, branch: str, failures: list[str]) -> None:
    if proc.returncode != 0:
        failures.append(f"fail: {label}: exit {proc.returncode}: {proc.stderr.strip()}")
        return
    if wt.exists():
        failures.append(f"fail: {label}: worktree folder still exists")
    if registered(repo, wt):
        failures.append(f"fail: {label}: worktree still registered in owning repo")
    if has_branch(repo, branch):
        failures.append(f"fail: {label}: branch {branch} still exists in owning repo")


def run(root: Path) -> None:
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "ws"
        init_repo(ws)
        project = ws / "projects" / "proj"
        init_repo(project)
        (ws / "worktrees").mkdir()

        # 1. Project worktree, folder present, no git_root: derive from the worktree.
        wt = ws / "worktrees" / "proj-one"
        git(project, "worktree", "add", "-q", "-b", "feature/one", str(wt))
        proc = teardown(root, ws, "worktrees/proj-one")
        check_gone("project worktree, derived root", proc, project, wt, "feature/one", failures)

        # 2. Project worktree, folder already deleted, explicit git_root.
        wt = ws / "worktrees" / "proj-two"
        git(project, "worktree", "add", "-q", "-b", "feature/two", str(wt))
        shutil.rmtree(wt)
        proc = teardown(root, ws, "worktrees/proj-two", str(project))
        check_gone("project worktree, folder missing, explicit root", proc, project, wt, "feature/two", failures)

        # 3. Workspace's own worktree (the shinobu self-project), no git_root.
        wt = ws / "worktrees" / "shinobu-three"
        git(ws, "worktree", "add", "-q", "-b", "feature/three", str(wt))
        proc = teardown(root, ws, str(wt))
        check_gone("workspace worktree", proc, ws, wt, "feature/three", failures)

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-teardown-project-repo: ok")
