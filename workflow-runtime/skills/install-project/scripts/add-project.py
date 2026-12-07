#!/usr/bin/env python3
"""Add a project to Shinobu: clone it and append its entry to shinobu-workspace.yaml.

Usage:
  add-project.py --url <git-url> [--name <name>] [--workspace-root <dir>]

Steps: refuse on any collision -> git clone into projects/<name> -> detect the default
branch -> detect the package manager and run its install once in the clone -> append
the registry entry as text (comments kept), re-parse and check it.

Any failure after the clone removes the clone and leaves the registry byte-identical.
Never writes a `test:` block (that is black-sheep-test-setup's job).

Stdout: exactly one JSON line.
  {"status": "ok", "name", "path", "url", "default_branch", "post_create", "install", "errors": []}
  {"status": "error", "name", "errors": [...]}
Exit 0 on ok, 1 on error.
Only black-sheep-install-project should invoke this script (registry write boundary).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

# Lockfile -> install command, in priority order.
LOCKFILES = (
    ("pnpm-lock.yaml", "pnpm install"),
    ("package-lock.json", "npm install"),
    ("yarn.lock", "yarn install"),
)

DEFAULT_COPY = [".env", ".env.*", "node_modules"]
DEFAULT_GITIGNORE = ["worktrees/", "docs/archive/"]


class AddError(Exception):
    pass


def default_workspace_root() -> Path:
    # <ws>/workflow-runtime/skills/install-project/scripts/add-project.py
    return Path(__file__).resolve().parents[4]


def name_from_url(url: str) -> str:
    tail = re.split(r"[/:]", url.rstrip("/"))[-1]
    return tail[:-4] if tail.endswith(".git") else tail


def load_yaml(text: str) -> Any:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise AddError("PyYAML is required: pip install pyyaml") from exc
    return yaml.safe_load(text)


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)


def detect_default_branch(clone: Path) -> str:
    sym = git(clone, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if sym.returncode == 0 and sym.stdout.strip():
        return sym.stdout.strip().split("/", 1)[-1]
    head = git(clone, "rev-parse", "--abbrev-ref", "HEAD")
    if head.returncode == 0 and head.stdout.strip() not in ("", "HEAD"):
        return head.stdout.strip()
    raise AddError("could not detect the default branch")


def detect_post_create(clone: Path) -> list[str]:
    for lockfile, command in LOCKFILES:
        if (clone / lockfile).is_file():
            return [command]
    return []


def yaml_list(key: str, items: list[str], indent: str) -> str:
    if not items:
        return f"{indent}{key}: []\n"
    lines = "".join(f"{indent}  - {json.dumps(item)}\n" for item in items)
    return f"{indent}{key}:\n{lines}"


def render_entry(name: str, url: str, default_branch: str, post_create: list[str]) -> str:
    return (
        f"\n  {name}:\n"
        f"    url: {json.dumps(url)}\n"
        f"    path: projects/{name}\n"
        f"    git:\n"
        f"      default_branch: {json.dumps(default_branch)}\n"
        f"      remote: origin\n"
        + yaml_list("copy", DEFAULT_COPY, "    ")
        + yaml_list("post_create", post_create, "    ")
        + yaml_list("gitignore", DEFAULT_GITIGNORE, "    ")
    )


def expected_entry(name: str, url: str, default_branch: str, post_create: list[str]) -> dict[str, Any]:
    return {
        "url": url,
        "path": f"projects/{name}",
        "git": {"default_branch": default_branch, "remote": "origin"},
        "copy": DEFAULT_COPY,
        "post_create": post_create,
        "gitignore": DEFAULT_GITIGNORE,
    }


def append_entry(registry: Path, original: str, name: str, entry_text: str, expected: dict[str, Any]) -> None:
    before = load_yaml(original) or {}
    text = original if original.endswith("\n") else original + "\n"
    new_text = text + entry_text
    registry.write_text(new_text, encoding="utf-8")
    try:
        after = load_yaml(new_text) or {}
    except Exception as exc:  # yaml.YAMLError and friends
        registry.write_text(original, encoding="utf-8")
        raise AddError(f"registry no longer parses after append; restored: {exc}") from exc

    problems: list[str] = []
    projects_after = after.get("projects") or {}
    if projects_after.get(name) != expected:
        problems.append(f"entry for {name} did not parse as written (is `projects:` the last top-level key?)")
    projects_before = before.get("projects") or {}
    for key, value in projects_before.items():
        if projects_after.get(key) != value:
            problems.append(f"existing entry {key} changed")
    for key, value in before.items():
        if key != "projects" and after.get(key) != value:
            problems.append(f"top-level key {key} changed")
    if problems:
        registry.write_text(original, encoding="utf-8")
        raise AddError("; ".join(problems) + "; registry restored")


def add_project(workspace: Path, url: str, name: str | None) -> dict[str, Any]:
    name = name or name_from_url(url)
    if not NAME_RE.match(name):
        raise AddError(f"project name {name!r} must be lowercase letters, digits and hyphens")

    registry = workspace / "shinobu-workspace.yaml"
    if not registry.is_file():
        raise AddError("shinobu-workspace.yaml not found; run python3 install.py first")
    original = registry.read_text(encoding="utf-8")
    data = load_yaml(original) or {}
    if name in (data.get("projects") or {}):
        raise AddError(f"project {name!r} is already registered")

    rel_path = f"projects/{name}"
    clone = workspace / rel_path
    if clone.exists():
        raise AddError(f"{rel_path} already exists")

    clone.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["git", "clone", "-q", url, str(clone)], capture_output=True, text=True)
    if proc.returncode != 0:
        shutil.rmtree(clone, ignore_errors=True)
        raise AddError(f"git clone failed: {proc.stderr.strip()}")

    try:
        default_branch = detect_default_branch(clone)
        post_create = detect_post_create(clone)
        install = "skip"
        for command in post_create:
            run = subprocess.run(command, shell=True, cwd=clone, capture_output=True, text=True)
            if run.returncode != 0:
                tail = (run.stderr or run.stdout).strip().splitlines()[-5:]
                raise AddError(f"{command!r} failed in {rel_path}: " + " | ".join(tail))
            install = "done"
        expected = expected_entry(name, url, default_branch, post_create)
        append_entry(registry, original, name, render_entry(name, url, default_branch, post_create), expected)
    except Exception:
        shutil.rmtree(clone, ignore_errors=True)
        raise

    return {
        "status": "ok",
        "name": name,
        "path": rel_path,
        "url": url,
        "default_branch": default_branch,
        "post_create": post_create,
        "install": install,
        "errors": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", required=True)
    parser.add_argument("--name")
    parser.add_argument("--workspace-root", type=Path, default=None)
    args = parser.parse_args(argv)
    workspace = (args.workspace_root or default_workspace_root()).resolve()
    try:
        result = add_project(workspace, args.url, args.name)
    except AddError as exc:
        print(json.dumps({"status": "error", "name": args.name or name_from_url(args.url), "errors": [str(exc)]}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
