#!/usr/bin/env python3
"""Shinobu scenario loop cursor — the single source of run_one/run_all/test_file/base_branch.

Usage:
  loop.py next      --worktree W
  loop.py mark-done --worktree W --id X
  loop.py run       --host {claude,cursor,agy} --worktree W [--answers TEXT]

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

run drives red → green → status for every pending case with no caller in
between. It starts each sheep through the headless CLI for `--host` (`claude`,
`cursor`, or `agy`), optionally overridden per key under `sheep_commands.<host>`
in shinobu-workspace.yaml (the prompt is the sheep's agent file plus its pack,
sent on stdin, or in place of a `{prompt}` token).
After each sheep it writes status in-process (update-status.py), flipping the
case done first after a green with no open_questions. It must start at red or
green. Progress lines go to stderr. Stdout, once:
  {"done": true, "next_step": "green-refactor", "cases": [ids]}
  {"open_questions": [...], "step": "red|green", "scenario": {...}, "cases": [ids]}
  {"errors": [...], "step"?, "scenario"?}   (exit 1; the position is held)
--answers is packed into the first sheep only: the step the last run stopped on.

Input errors print {"errors": [...]} to stdout and exit 1. Never a traceback on
a validation failure.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping, TypeGuard, get_args

from bootstrap_utils import SCRIPT_DIR, load_status, resolve_worktree, workspace_root

HostKey = Literal["claude", "cursor", "agy"]
VALID_HOSTS: tuple[HostKey, ...] = get_args(HostKey)

HOST_SHEEP_COMMANDS: Mapping[HostKey, str] = MappingProxyType({
    "claude": "claude -p --permission-mode bypassPermissions",
    "cursor": "cursor-agent -p --force --trust",
    "agy": "agy --dangerously-skip-permissions -p {prompt}",
})


def is_host_key(value: object) -> TypeGuard[HostKey]:
    """Runtime type guard narrowing an arbitrary value to HostKey ('claude' | 'cursor' | 'agy')."""
    return isinstance(value, str) and value in HOST_SHEEP_COMMANDS

RUNTIME = SCRIPT_DIR.parent.parent.parent
AGENTS_DIR = RUNTIME / "agents"
UPDATE_STATUS = RUNTIME / "skills/current-task-update/scripts/update-status.py"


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


def _parse_host(raw: str | None) -> HostKey:
    allowed = ", ".join(VALID_HOSTS)
    if raw is None or not raw.strip():
        raise InputError([f"--host is required for loop.py run; must be one of: {allowed}"])
    cleaned = raw.strip()
    if not is_host_key(cleaned):
        raise InputError([f"invalid --host {cleaned!r}; must be one of: {allowed}"])
    return cleaned


def _sheep_command(host: HostKey) -> list[str]:
    command = HOST_SHEEP_COMMANDS[host]
    path = workspace_root() / "shinobu-workspace.yaml"
    if path.is_file():
        registry = _load_registry_yaml(path)
        overrides = registry.get("sheep_commands")
        if overrides is not None:
            if not isinstance(overrides, dict):
                raise InputError(["shinobu-workspace.yaml 'sheep_commands' must be a mapping"])
            allowed = ", ".join(VALID_HOSTS)
            for key in overrides:
                if not is_host_key(key):
                    raise InputError([
                        f"unknown host key {key!r} in shinobu-workspace.yaml sheep_commands; "
                        f"must be one of: {allowed}"
                    ])
            if host in overrides:
                override = overrides[host]
                if not isinstance(override, str) or not override.strip():
                    raise InputError([
                        f"sheep_commands.{host} in shinobu-workspace.yaml must be a non-empty string"
                    ])
                command = override
    return shlex.split(command)


def _sheep_prompt(sheep: str, pack: dict[str, Any], answers: str | None) -> str:
    body = (AGENTS_DIR / f"{sheep}.md").read_text(encoding="utf-8")
    if body.startswith("---"):
        body = body.split("---", 2)[2]
    parts = [body.strip(), "## Your inputs\n\n```json\n" + json.dumps(pack, indent=2) + "\n```"]
    if answers:
        parts.append("## Answers from the human to your open questions\n\n" + answers)
    parts.append("End your reply with your return JSON.")
    return "\n\n".join(parts) + "\n"


def _find_return(text: str) -> dict[str, Any] | None:
    """Last top-level JSON object with open_questions; unwraps a host's {"result": "..."}."""
    decoder = json.JSONDecoder()
    found: dict[str, Any] | None = None
    i = text.find("{")
    while i != -1:
        try:
            obj, end = decoder.raw_decode(text, i)
        except ValueError:
            i = text.find("{", i + 1)
            continue
        if isinstance(obj, dict):
            if isinstance(obj.get("open_questions"), list):
                found = obj
            else:
                for key in ("result", "response"):
                    if isinstance(obj.get(key), str):
                        found = _find_return(obj[key]) or found
        i = text.find("{", end)
    return found


def _run_sheep(command: list[str], sheep: str, pack: dict[str, Any], answers: str | None) -> dict[str, Any]:
    prompt = _sheep_prompt(sheep, pack, answers)
    argv = [prompt if arg == "{prompt}" else arg for arg in command]
    try:
        proc = subprocess.run(
            argv,
            # {prompt} mode: the prompt is an argument, so give the CLI no stdin to wait on.
            **({"stdin": subprocess.DEVNULL} if "{prompt}" in command else {"input": prompt}),
            capture_output=True,
            text=True,
            cwd=workspace_root(),
        )
    except OSError as exc:
        raise InputError([f"{sheep}: host CLI failed to start: {exc}"]) from exc
    found = _find_return(proc.stdout)
    if proc.returncode != 0 or found is None:
        tail = (proc.stdout + proc.stderr).strip()[-800:]
        raise InputError([f"{sheep}: no return JSON (exit {proc.returncode}): {tail}"])
    return found


def _write_status(worktree: Path, step: str, open_questions: list[Any]) -> str:
    summary = json.dumps({"completed_step": step, "open_questions": open_questions})
    proc = subprocess.run(
        [sys.executable, str(UPDATE_STATUS), "--worktree", str(worktree), "--step", step],
        input=summary,
        capture_output=True,
        text=True,
        cwd=workspace_root(),
    )
    try:
        out = json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        out = {}
    if proc.returncode != 0 or out.get("written") is not True:
        raise InputError(out.get("errors") or [f"status write failed: {proc.stdout}{proc.stderr}"])
    return out["next_step"]


def cmd_run(worktree_arg: str, host_arg: str | None, answers: str | None) -> dict[str, Any]:
    worktree, status, errors = _resolve_and_load_status(worktree_arg)
    if status is None:
        raise InputError(errors)
    host = _parse_host(host_arg)
    command = _sheep_command(host)
    done: list[str] = []
    step = (status.get("task") or {}).get("next_step")
    if step not in ("red", "green"):
        raise InputError([f"loop runs from red or green; position is {step!r}"])
    while step in ("red", "green"):
        cursor = cmd_next(str(worktree))
        scenario = cursor["scenario"]
        if scenario is None:
            raise InputError([f"position is {step} but no case is pending"])
        if step == "red":
            pack = {"scenario": scenario, "worktree": str(worktree),
                    "run_one": cursor["run_one"], "test_file": cursor["test_file"]}
        else:
            pack = {"worktree": str(worktree), "run_one": cursor["run_one"],
                    "base_branch": cursor["base_branch"]}
        print(f"loop: {step} {scenario['id']}", file=sys.stderr, flush=True)
        try:
            ret = _run_sheep(command, f"sheep-{step}", pack, answers)
        except InputError as exc:
            exc.context = {"step": step, "scenario": scenario}  # type: ignore[attr-defined]
            raise
        answers = None
        open_questions = ret.get("open_questions") or []
        if step == "green" and not open_questions:
            cmd_mark_done(str(worktree), scenario["id"])
            done.append(scenario["id"])
        next_step = _write_status(worktree, step, open_questions)
        if open_questions:
            print(f"loop: {step} {scenario['id']} stopped with open_questions", file=sys.stderr)
            return {"open_questions": open_questions, "step": step, "scenario": scenario, "cases": done}
        step = next_step
    return {"done": True, "next_step": step, "cases": done}


def main() -> int:
    parser = argparse.ArgumentParser(description="Shinobu scenario loop cursor.")
    sub = parser.add_subparsers(dest="command", required=True)

    next_p = sub.add_parser("next")
    next_p.add_argument("--worktree", required=True)

    mark_p = sub.add_parser("mark-done")
    mark_p.add_argument("--worktree", required=True)
    mark_p.add_argument("--id", required=True)

    run_p = sub.add_parser("run")
    run_p.add_argument("--host", default=None, help="invoking host key: claude, cursor, or agy")
    run_p.add_argument("--worktree", required=True)
    run_p.add_argument("--answers", help="the human's answers for the sheep the last run stopped on")

    args = parser.parse_args()

    try:
        if args.command == "next":
            result = cmd_next(args.worktree)
        elif args.command == "run":
            result = cmd_run(args.worktree, args.host, args.answers)
        else:
            result = cmd_mark_done(args.worktree, args.id)
    except InputError as exc:
        print(json.dumps({"errors": exc.errors, **getattr(exc, "context", {})}))
        return 1

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
