#!/usr/bin/env python3
"""Cancel an ongoing task destructively: no archive, no record.

Usage:
  cancel-task.py --task <project>:<n> | <project>/<slug> [--workspace-root <dir>]

Order (each step skips when its target is already gone; a failed step stops the run,
and the registry entry is removed last so a re-run can still resolve the task):
  1. resolve   task in global-status.json; project path + remote from the registry;
               branch from the owning repo's `git worktree list --porcelain`
  2. remote    delete the branch on the remote when it exists there
  3. teardown  close-scope/scripts/teardown-worktree.sh <ws> <wt> <project_git_root>
  4. unregister close-scope/scripts/unregister-global-status.sh <ws> <task_id>
  5. regen     <ws>/scripts/generate-code-workspace.sh (skip when absent; a failure warns)

Guards: the worktree must live under <ws>/worktrees/, and the branch must not be the
project's default branch. Never touches docs/archive/, the default branch, or other
worktrees.

Stdout: exactly one JSON line.
  {"status": "ok"|"error"|"question", "task_id", "worktree", "branch",
   "remote_branch", "steps": {...}, "errors": [...], "question"?: str}
Exit 0 on ok, 1 on error, 2 on question.
Only black-sheep-cancel-worktree should invoke this script (registry write boundary).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

SKILLS = Path(__file__).resolve().parents[2]
TEARDOWN = SKILLS / "close-scope" / "scripts" / "teardown-worktree.sh"
UNREGISTER = SKILLS / "close-scope" / "scripts" / "unregister-global-status.sh"


class CancelError(Exception):
    pass


class CancelQuestion(Exception):
    pass


def default_workspace_root() -> Path:
    # <ws>/workflow-runtime/skills/cancel-task/scripts/cancel-task.py
    return Path(__file__).resolve().parents[4]


def real(path: Path | str) -> str:
    return os.path.realpath(path)


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)


def load_registry(workspace: Path) -> dict[str, Any]:
    path = workspace / "shinobu-workspace.yaml"
    if not path.is_file():
        raise CancelError("shinobu-workspace.yaml not found")
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise CancelError("PyYAML is required: pip install pyyaml") from exc
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def resolve_task(workspace: Path, ref: str) -> tuple[str, dict[str, Any]]:
    global_path = workspace / "global-status.json"
    tasks = {}
    if global_path.is_file():
        tasks = json.loads(global_path.read_text(encoding="utf-8")).get("tasks") or {}

    if ":" in ref:
        if ref in tasks:
            return ref, tasks[ref]
        raise CancelError(f"no such task: {ref}")
    if "/" in ref:
        project, slug = ref.split("/", 1)
        matches = [(k, v) for k, v in tasks.items() if v.get("project") == project and v.get("slug") == slug]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise CancelError(f"{ref} matches several tasks: {', '.join(k for k, _ in matches)}")
        folder = workspace / "worktrees" / f"{project}-{slug}"
        if folder.exists():
            raise CancelQuestion(
                f"worktrees/{project}-{slug} exists but no task in global-status.json matches {ref}. "
                "It may belong to work outside Shinobu; nothing was deleted. Remove it by hand, or "
                "register it and cancel again?"
            )
        raise CancelError(f"no such task: {ref}")
    raise CancelError(f"task ref {ref!r} must be <project>:<n> or <project>/<slug>")


def branch_for(git_root: Path, worktree: Path) -> str:
    proc = git(git_root, "worktree", "list", "--porcelain")
    if proc.returncode != 0:
        raise CancelError(f"git worktree list failed in {git_root}: {proc.stderr.strip()}")
    target = real(worktree)
    current = None
    for line in proc.stdout.splitlines():
        if line.startswith("worktree "):
            current = real(line[len("worktree "):])
        elif line.startswith("branch refs/heads/") and current == target:
            return line[len("branch refs/heads/"):]
    return ""


def new_report() -> dict[str, Any]:
    return {
        "status": "error",
        "task_id": None,
        "worktree": None,
        "branch": None,
        "remote_branch": None,
        "steps": {"remote": "pending", "teardown": "pending", "unregister": "pending", "regen": "pending"},
        "errors": [],
    }


def cancel(workspace: Path, ref: str, report: dict[str, Any]) -> dict[str, Any]:
    steps = report["steps"]

    task_id, entry = resolve_task(workspace, ref)
    report["task_id"] = task_id
    project = entry.get("project")
    worktree_rel = entry.get("worktree_path") or ""
    worktree = Path(real(workspace / worktree_rel))
    report["worktree"] = worktree_rel

    worktrees_root = Path(real(workspace / "worktrees"))
    if worktree_rel in ("", ".") or worktrees_root not in worktree.parents:
        raise CancelError(f"refusing: worktree {worktree_rel!r} is not under worktrees/")

    cfg = (load_registry(workspace).get("projects") or {}).get(project)
    if not cfg:
        raise CancelError(f"project {project!r} is not in shinobu-workspace.yaml")
    git_root = Path(real(workspace / (cfg.get("path") or ".")))
    git_cfg = cfg.get("git") or {}
    remote = git_cfg.get("remote") or "origin"
    default_branch = git_cfg.get("default_branch")

    branch = branch_for(git_root, worktree)
    report["branch"] = branch or None
    if branch and branch == default_branch:
        raise CancelError(f"refusing: worktree is on the default branch {branch!r}")

    # 2. Remote branch.
    if not branch:
        steps["remote"] = "skip"
    elif git(git_root, "remote", "get-url", remote).returncode != 0:
        steps["remote"] = "skip"
    else:
        listed = git(git_root, "ls-remote", "--heads", remote, f"refs/heads/{branch}")
        if listed.returncode != 0:
            steps["remote"] = "failed"
            raise CancelError(f"git ls-remote {remote} failed: {listed.stderr.strip()}")
        if listed.stdout.strip():
            pushed = git(git_root, "push", remote, "--delete", branch)
            if pushed.returncode != 0:
                steps["remote"] = "failed"
                raise CancelError(f"git push {remote} --delete {branch} failed: {pushed.stderr.strip()}")
            steps["remote"] = "done"
            report["remote_branch"] = f"{remote}/{branch}"
        else:
            steps["remote"] = "skip"

    # 3. Teardown in the owning repo.
    had_folder = worktree.exists()
    torn = subprocess.run(
        ["bash", str(TEARDOWN), str(workspace), str(worktree), str(git_root)],
        capture_output=True,
        text=True,
    )
    if torn.returncode != 0:
        steps["teardown"] = "failed"
        raise CancelError(f"teardown failed: {(torn.stderr or torn.stdout).strip()}")
    steps["teardown"] = "done" if had_folder or branch else "skip"

    # 4. Unregister last.
    unreg = subprocess.run(["bash", str(UNREGISTER), str(workspace), task_id], capture_output=True, text=True)
    if unreg.returncode != 0:
        steps["unregister"] = "failed"
        raise CancelError(f"unregister failed: {(unreg.stderr or unreg.stdout).strip()}")
    steps["unregister"] = "done"

    # 5. Regenerate the code-workspace (best effort).
    regen_script = workspace / "scripts" / "generate-code-workspace.sh"
    if regen_script.is_file():
        regen = subprocess.run(["bash", str(regen_script)], capture_output=True, text=True)
        steps["regen"] = "done" if regen.returncode == 0 else "failed"
        if regen.returncode != 0:
            report["errors"].append(f"warn: regen failed: {(regen.stderr or regen.stdout).strip()}")
    else:
        steps["regen"] = "skip"

    report["status"] = "ok"
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--task", required=True)
    parser.add_argument("--workspace-root", type=Path, default=None)
    args = parser.parse_args(argv)
    workspace = Path(real(args.workspace_root or default_workspace_root()))
    report = new_report()
    try:
        cancel(workspace, args.task, report)
    except CancelQuestion as exc:
        report.update(status="question", question=str(exc))
        print(json.dumps(report))
        return 2
    except CancelError as exc:
        report["status"] = "error"
        report["errors"].append(str(exc))
        print(json.dumps(report))
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
