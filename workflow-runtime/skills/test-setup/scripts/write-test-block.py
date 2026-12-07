#!/usr/bin/env python3
"""Shinobu side of test-setup: resolve run_one like the loop does, and write the test block.

Usage:
  write-test-block.py fill  --run-one T --test-file F --slug S --case ID
  write-test-block.py write --project P --run-one T --run-all A --test-file F [--workspace-root DIR]

fill:  prints {"test_file", "run_one"} filled exactly as loop.py fills them (same code,
       imported from skills/shinobu/scripts/loop.py), for test-setup's proof step.
write: inserts `test:` (run_one, run_all, test_file) at the end of the project's entry in
       shinobu-workspace.yaml as text, so comments are kept; re-parses and restores the
       original bytes on any mismatch. Refuses when the project is missing or already
       has a `test:` key.

Templates: test_file must contain {slug}; run_one must contain {test_file} and {case},
unquoted (both are filled shell-quoted).

Stdout: exactly one JSON line; {"status": "ok", ...} exit 0, or {"status": "error",
"errors": [...]} exit 1.
Only black-sheep-test-setup should invoke `write` (registry write boundary).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

SKILLS = Path(__file__).resolve().parents[2]
LOOP = SKILLS / "shinobu" / "scripts" / "loop.py"


class BlockError(Exception):
    pass


def default_workspace_root() -> Path:
    # <ws>/workflow-runtime/skills/test-setup/scripts/write-test-block.py
    return Path(__file__).resolve().parents[4]


def load_yaml(text: str) -> Any:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise BlockError("PyYAML is required: pip install pyyaml") from exc
    return yaml.safe_load(text)


def loop_module():
    # loop.py imports its sibling bootstrap_utils, so its folder must be importable.
    if str(LOOP.parent) not in sys.path:
        sys.path.insert(0, str(LOOP.parent))
    spec =importlib.util.spec_from_file_location("shinobu_loop", LOOP)
    if spec is None or spec.loader is None:
        raise BlockError(f"cannot load {LOOP}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate(run_one: str, test_file: str, run_all: str | None = None) -> None:
    errors = []
    if "{slug}" not in test_file:
        errors.append("test_file must contain {slug}")
    for placeholder in ("{test_file}", "{case}"):
        if placeholder not in run_one:
            errors.append(f"run_one must contain {placeholder}")
    if run_all is not None and not run_all.strip():
        errors.append("run_all must be a non-empty command")
    if errors:
        raise BlockError("; ".join(errors))


def cmd_fill(run_one: str, test_file: str, slug: str, case: str) -> dict[str, Any]:
    validate(run_one, test_file)
    loop = loop_module()
    if not loop.CASE_ID.match(case):
        raise BlockError(f"case id {case!r} must be lowercase kebab-case")
    resolved_file = test_file.replace("{slug}", slug)
    return {"status": "ok", "test_file": resolved_file, "run_one": loop._resolve_run_one(run_one, resolved_file, case)}


def find_entry(lines: list[str], project: str) -> tuple[int, int, str]:
    """Return (key line index, index after the entry's last content line, child indent)."""
    in_projects = False
    key_re = re.compile(rf"^(\s+){re.escape(project)}:\s*(#.*)?$")
    for i, line in enumerate(lines):
        if re.match(r"^projects:\s*(#.*)?$", line):
            in_projects = True
            continue
        if not in_projects:
            continue
        if line and not line[0].isspace() and not line.startswith("#"):
            break  # next top-level key
        match = key_re.match(line)
        if not match:
            continue
        key_indent = len(match.group(1))
        end = i + 1
        child_indent = None
        for j in range(i + 1, len(lines)):
            text = lines[j]
            stripped = text.strip()
            if not stripped:
                continue
            indent = len(text) - len(text.lstrip())
            if indent <= key_indent and not stripped.startswith("#"):
                break
            if stripped.startswith("#") and indent <= key_indent:
                break
            if child_indent is None:
                child_indent = indent
            end = j + 1
        if child_indent is None:
            raise BlockError(f"project {project!r} entry has no fields to align with")
        return i, end, " " * child_indent
    raise BlockError(f"project {project!r} not found under projects:")


def cmd_write(workspace: Path, project: str, run_one: str, run_all: str, test_file: str) -> dict[str, Any]:
    validate(run_one, test_file, run_all)
    registry = workspace / "shinobu-workspace.yaml"
    if not registry.is_file():
        raise BlockError("shinobu-workspace.yaml not found")
    original = registry.read_text(encoding="utf-8")
    before = load_yaml(original) or {}
    projects = before.get("projects") or {}
    if project not in projects:
        raise BlockError(f"project {project!r} is not registered")
    if "test" in (projects[project] or {}):
        raise BlockError(f"project {project!r} already has a test block; edit it by hand or remove it first")

    lines = original.split("\n")
    _, end, indent = find_entry(lines, project)
    block = [
        f"{indent}test:",
        f"{indent}  run_one: {json.dumps(run_one)}",
        f"{indent}  run_all: {json.dumps(run_all)}",
        f"{indent}  test_file: {json.dumps(test_file)}",
    ]
    new_text = "\n".join(lines[:end] + block + lines[end:])
    registry.write_text(new_text, encoding="utf-8")

    expected = {"run_one": run_one, "run_all": run_all, "test_file": test_file}
    try:
        after = load_yaml(new_text) or {}
    except Exception as exc:
        registry.write_text(original, encoding="utf-8")
        raise BlockError(f"registry no longer parses after insert; restored: {exc}") from exc
    want = json.loads(json.dumps(before))
    want["projects"][project] = {**(projects[project] or {}), "test": expected}
    if after != want:
        registry.write_text(original, encoding="utf-8")
        raise BlockError("registry did not parse as intended after insert; restored")
    return {"status": "ok", "project": project, "test": expected}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    fill = sub.add_parser("fill")
    fill.add_argument("--run-one", required=True)
    fill.add_argument("--test-file", required=True)
    fill.add_argument("--slug", required=True)
    fill.add_argument("--case", required=True)
    write = sub.add_parser("write")
    write.add_argument("--project", required=True)
    write.add_argument("--run-one", required=True)
    write.add_argument("--run-all", required=True)
    write.add_argument("--test-file", required=True)
    write.add_argument("--workspace-root", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "fill":
            result = cmd_fill(args.run_one, args.test_file, args.slug, args.case)
        else:
            workspace = (args.workspace_root or default_workspace_root()).resolve()
            result = cmd_write(workspace, args.project, args.run_one, args.run_all, args.test_file)
    except BlockError as exc:
        print(json.dumps({"status": "error", "errors": [str(exc)]}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
