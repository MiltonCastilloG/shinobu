"""add-project.py clones, detects, installs once, and appends a registry entry safely."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import yaml

from tests.smoke._helpers import json_line, run_py

SCRIPT = "workflow-runtime/skills/install-project/scripts/add-project.py"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "smoke",
    "GIT_AUTHOR_EMAIL": "smoke@example.invalid",
    "GIT_COMMITTER_NAME": "smoke",
    "GIT_COMMITTER_EMAIL": "smoke@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}

REGISTRY = """# hand-edited registry — comments must survive
version: 1

projects:
  # the workspace itself
  shinobu:
    path: .
    git:
      default_branch: main
      remote: origin
    post_create: []  # nothing to install
"""


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, env=GIT_ENV)


def make_remote(tmp: Path) -> Path:
    src = tmp / "src"
    src.mkdir()
    git(src, "init", "-q", "-b", "trunk")
    (src / "pnpm-lock.yaml").write_text("lockfileVersion: 9\n", encoding="utf-8")
    git(src, "add", ".")
    git(src, "commit", "-q", "-m", "init")
    bare = tmp / "demo-app.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(src), str(bare)], check=True, env=GIT_ENV)
    return bare


def make_shim(tmp: Path) -> Path:
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    shim = bin_dir / "pnpm"
    shim.write_text('#!/bin/sh\necho "$@" > pnpm-ran.txt\n', encoding="utf-8")
    shim.chmod(0o755)
    return bin_dir


def run(root: Path) -> None:
    script = (root / SCRIPT).resolve()
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        bare = make_remote(tmp)
        env = {**GIT_ENV, "PATH": f"{make_shim(tmp)}{os.pathsep}{os.environ['PATH']}"}
        ws = tmp / "ws"
        ws.mkdir()
        registry = ws / "shinobu-workspace.yaml"
        registry.write_text(REGISTRY, encoding="utf-8")

        def add(*args: str):
            return run_py(script, "--workspace-root", str(ws), *args, cwd=ws, env=env)

        # 1. Happy path: name from URL, default branch trunk, pnpm detected and run.
        proc = add("--url", str(bare))
        out = json_line(proc.stdout)
        if proc.returncode != 0 or out.get("status") != "ok":
            failures.append(f"fail: install: {proc.stdout} {proc.stderr}")
        else:
            entry = (yaml.safe_load(registry.read_text(encoding="utf-8"))["projects"] or {}).get("demo-app")
            want = {
                "url": str(bare),
                "path": "projects/demo-app",
                "git": {"default_branch": "trunk", "remote": "origin"},
                "copy": [".env", ".env.*", "node_modules"],
                "post_create": ["pnpm install"],
                "gitignore": ["worktrees/", "docs/archive/"],
            }
            if entry != want:
                failures.append(f"fail: entry mismatch: {entry}")
            if "test" in (entry or {}):
                failures.append("fail: entry must not carry a test block")
            if not (ws / "projects/demo-app/pnpm-ran.txt").is_file():
                failures.append("fail: pnpm install did not run in the clone")
            text = registry.read_text(encoding="utf-8")
            if not text.startswith(REGISTRY):
                failures.append("fail: original registry bytes (comments) not preserved")

        # 2. Same name again: refused, registry unchanged.
        before = registry.read_bytes()
        proc = add("--url", str(bare))
        if proc.returncode == 0 or json_line(proc.stdout).get("status") != "error":
            failures.append("fail: duplicate name was not refused")
        if registry.read_bytes() != before:
            failures.append("fail: duplicate attempt changed the registry")

        # 3. Bad URL: error, no clone left, registry unchanged.
        proc = add("--url", str(tmp / "nope.git"), "--name", "ghost")
        if proc.returncode == 0:
            failures.append("fail: bad url did not fail")
        if (ws / "projects/ghost").exists():
            failures.append("fail: bad url left projects/ghost behind")
        if registry.read_bytes() != before:
            failures.append("fail: bad url changed the registry")

        # 4. Failing install: clone removed, registry unchanged.
        (tmp / "bin/pnpm").write_text("#!/bin/sh\nexit 3\n", encoding="utf-8")
        proc = add("--url", str(bare), "--name", "broken")
        if proc.returncode == 0:
            failures.append("fail: failing install did not fail")
        if (ws / "projects/broken").exists():
            failures.append("fail: failing install left its clone")
        if registry.read_bytes() != before:
            failures.append("fail: failing install changed the registry")

        # 5. Invalid name.
        proc = add("--url", str(bare), "--name", "Bad_Name")
        if proc.returncode == 0:
            failures.append("fail: invalid name accepted")

        # 6. Missing registry.
        registry.unlink()
        proc = add("--url", str(bare), "--name", "other")
        if proc.returncode == 0 or (ws / "projects/other").exists():
            failures.append("fail: missing registry not refused before cloning")

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-install-project: ok")
