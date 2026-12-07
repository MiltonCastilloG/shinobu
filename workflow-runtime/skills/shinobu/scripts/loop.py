#!/usr/bin/env python3
"""Shinobu scenario loop cursor — the single source of run_one/run_all/test_file/base_branch.

Usage:
  loop.py next      --worktree W
  loop.py mark-done --worktree W --id X

Stdout JSON on success:
  next:      {"scenario", "test_file", "run_one", "run_all", "base_branch", "remaining"}
             scenario is {"id", "scenario"} — the sentence, verbatim (scenarios.v3)

Registry test block (shinobu-workspace.yaml, per project):
  test_file: path template with {slug}, e.g. "tests/{slug}.test.ts"
  run_one:   runs one case; {test_file} and {case} are filled in, shell-quoted.
             {case} is the name regex "(^| )<id>: Given " — test names start with
             "<id>: Given ", and runners such as Vitest match -t against the full
             name, which is prefixed by the file and any suites.
  run_all:   runs the whole suite, used as written
  mark-done: {"written": true, "id": X, "remaining": N}

Input errors print {"errors": [...]} to stdout and exit 1. Never a traceback on
a validation failure.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path
from typing import Any

from bootstrap_utils import load_status, resolve_worktree, workspace_root


class InputError(Exception):
    """One or more input validation failures."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


def _load_registry_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise InputError(["PyYAML is required: pip install pyyaml"]) from exc
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _resolve_and_load_status(worktree_arg: str) -> tuple[Path, dict[str, Any] | None, list[str]]:
    worktree = resolve_worktree(worktree_arg)
    try:
        status = load_status(worktree)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        return worktree, None, [f"status.json unreadable: {exc}"]
    return worktree, status, []


def _load_scenarios_list(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any] | None, str | None]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        return [], None, f"scenarios file unreadable ({path}): {exc}"
    if not isinstance(doc, dict):
        return [], None, f"scenarios file malformed ({path}): must be a JSON object"
    raw = doc.get("scenarios")
    if raw is None:
        raw = []
    if not isinstance(raw, list) or not all(isinstance(entry, dict) for entry in raw):
        return [], None, f"scenarios file malformed ({path}): 'scenarios' must be a list of objects"
    shape = _shape_errors(doc, raw)
    if shape:
        return [], None, "; ".join(shape)
    return raw, doc, None


V3_SHAPE = 'scenarios.v3 entries are {id, scenario, done}: scenario is one "Given … When … Then …" sentence'
REMOVED_FIELDS = ("title", "given", "when", "then")


def _shape_errors(doc: dict[str, Any], scenarios: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    meta = doc.get("meta")
    if isinstance(meta, dict) and meta.get("schema") == "scenarios.v2":
        errors.append(f"meta.schema scenarios.v2 is no longer supported; {V3_SHAPE}")
    for entry in scenarios:
        label = f"scenario {entry.get('id')!r}"
        old = [key for key in REMOVED_FIELDS if key in entry]
        if old:
            errors.append(f"{label} has removed field(s) {', '.join(old)}; {V3_SHAPE}")
            continue
        text = entry.get("scenario")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{label}: 'scenario' must be a non-empty string; {V3_SHAPE}")
        elif "\n" in text or "\r" in text:
            errors.append(f"{label}: 'scenario' must be one line")
        elif not text.startswith("Given "):
            errors.append(f"{label}: 'scenario' must start with \"Given \"")
    return errors


def _first_pending(scenarios: list[dict[str, Any]]) -> dict[str, Any] | None:
    for entry in scenarios:
        if entry.get("done") is not True:
            return entry
    return None


CASE_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REMOVED_PLACEHOLDERS = ("{feature}", "{title}")


def _resolve_run_one(template: str, test_file: str, case_id: str) -> str:
    return template.replace("{test_file}", shlex.quote(test_file)).replace(
        "{case}", shlex.quote(f"(^| ){case_id}: Given ")
    )


def cmd_next(worktree_arg: str) -> dict[str, Any]:
    worktree, status, errors = _resolve_and_load_status(worktree_arg)
    if status is None:
        raise InputError(errors)

    task = status.get("task") or {}
    scope = status.get("scope") or {}
    artifacts = status.get("artifacts") or {}

    project = task.get("project")
    slug = task.get("slug")
    base_branch = scope.get("base_branch")
    scenarios_rel = artifacts.get("scenarios")

    if not project:
        errors.append("task.project missing")
    if not slug:
        errors.append("task.slug missing")
    if not base_branch:
        errors.append("scope.base_branch missing")
    if not scenarios_rel:
        errors.append("artifacts.scenarios missing")

    scenarios_list: list[dict[str, Any]] = []
    if scenarios_rel:
        if not isinstance(scenarios_rel, str):
            errors.append("artifacts.scenarios must be a string")
        else:
            scenarios_list, _doc, err = _load_scenarios_list(worktree / scenarios_rel)
            if err:
                errors.append(err)

    registry_path = workspace_root() / "shinobu-workspace.yaml"
    test_cfg: dict[str, Any] = {}
    if not registry_path.is_file():
        errors.append(f"shinobu-workspace.yaml missing: {registry_path}")
    else:
        try:
            registry = _load_registry_yaml(registry_path)
        except InputError as exc:
            errors.extend(exc.errors)
            registry = {}
        if project:
            projects_cfg = registry.get("projects")
            if not isinstance(projects_cfg, dict):
                errors.append("shinobu-workspace.yaml 'projects' must be a mapping")
            else:
                proj_cfg = projects_cfg.get(project)
                if not isinstance(proj_cfg, dict):
                    errors.append(f"project {project!r} not found in shinobu-workspace.yaml")
                else:
                    test_cfg = proj_cfg.get("test")
                    if not isinstance(test_cfg, dict) or not test_cfg:
                        errors.append(f"project {project!r} has no test block in shinobu-workspace.yaml")
                        test_cfg = {}
                    else:
                        for key in ("run_one", "run_all", "test_file"):
                            value = test_cfg.get(key)
                            if key not in test_cfg:
                                errors.append(f"test.{key} missing for project {project!r}")
                            elif not isinstance(value, str) or not value:
                                errors.append(f"test.{key} must be a non-empty string for project {project!r}")
                        for placeholder in REMOVED_PLACEHOLDERS:
                            if any(placeholder in str(test_cfg.get(key)) for key in ("run_one", "run_all")):
                                errors.append(
                                    f"test.run_one/run_all: {placeholder} is no longer supported; "
                                    "run_one takes {test_file} and {case}"
                                )
                        if "features_dir" in test_cfg:
                            errors.append(
                                "test.features_dir is no longer supported; "
                                "set test.test_file, e.g. \"tests/{slug}.test.ts\""
                            )
                        if isinstance(test_cfg.get("test_file"), str) and "{slug}" not in test_cfg["test_file"]:
                            errors.append("test.test_file must contain {slug}")
                        if isinstance(test_cfg.get("run_one"), str) and "{case}" not in test_cfg["run_one"]:
                            errors.append("test.run_one must contain {case} to select one case")

    if errors:
        raise InputError(errors)

    test_file = test_cfg["test_file"].replace("{slug}", slug)
    scenario = _first_pending(scenarios_list)
    remaining = sum(1 for entry in scenarios_list if entry.get("done") is not True)

    scenario_out: dict[str, Any] | None = None
    run_one: str | None = None
    if scenario is not None:
        case_id = scenario.get("id")
        if not isinstance(case_id, str) or not CASE_ID.match(case_id):
            raise InputError([f"scenario id {case_id!r} must be lowercase kebab-case"])
        scenario_out = {key: scenario.get(key) for key in ("id", "scenario")}
        run_one = _resolve_run_one(test_cfg["run_one"], test_file, case_id)

    run_all = test_cfg["run_all"]

    return {
        "scenario": scenario_out,
        "test_file": test_file,
        "run_one": run_one,
        "run_all": run_all,
        "base_branch": base_branch,
        "remaining": remaining,
    }


def cmd_mark_done(worktree_arg: str, target_id: str) -> dict[str, Any]:
    worktree, status, errors = _resolve_and_load_status(worktree_arg)
    if status is None:
        raise InputError(errors)

    artifacts = status.get("artifacts") or {}
    scenarios_rel = artifacts.get("scenarios")
    if not scenarios_rel:
        raise InputError(["artifacts.scenarios missing"])
    if not isinstance(scenarios_rel, str):
        raise InputError(["artifacts.scenarios must be a string"])

    scenarios_path = worktree / scenarios_rel
    scenarios_list, doc, err = _load_scenarios_list(scenarios_path)
    if err:
        raise InputError([err])

    first_pending = _first_pending(scenarios_list)
    if first_pending is None or first_pending.get("id") != target_id:
        current = first_pending.get("id") if first_pending else None
        raise InputError(
            [f"id {target_id!r} is not the first pending scenario (first pending is {current!r})"]
        )

    first_pending["done"] = True
    scenarios_path.write_text(
        json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    remaining = sum(1 for entry in scenarios_list if entry.get("done") is not True)
    return {"written": True, "id": target_id, "remaining": remaining}


def main() -> int:
    parser = argparse.ArgumentParser(description="Shinobu scenario loop cursor.")
    sub = parser.add_subparsers(dest="command", required=True)

    next_p = sub.add_parser("next")
    next_p.add_argument("--worktree", required=True)

    mark_p = sub.add_parser("mark-done")
    mark_p.add_argument("--worktree", required=True)
    mark_p.add_argument("--id", required=True)

    args = parser.parse_args()

    try:
        if args.command == "next":
            result = cmd_next(args.worktree)
        else:
            result = cmd_mark_done(args.worktree, args.id)
    except InputError as exc:
        print(json.dumps({"errors": exc.errors}))
        return 1

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
