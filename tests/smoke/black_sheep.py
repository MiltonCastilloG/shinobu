"""Black sheep structure: each has its skill and permissions; Shinobu never spawns one."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.smoke._helpers import run_hook

AGENTS = "workflow-runtime/agents"
PERMISSIONS = ".cursor/hooks/agent-permissions.json"
HOOK = ".cursor/hooks/enforce-agent-tools.sh"
# Shinobu's spawn surface: nothing here may name a black sheep.
SHINOBU_SURFACE = ("workflow-runtime/skills/shinobu/routing.json", "workflow-runtime/agents/shinobu.md")

EXPECTED = {"black-sheep-test-setup", "black-sheep-cancel-worktree", "black-sheep-install-project"}


def run(root: Path) -> None:
    failures: list[str] = []
    permissions = json.loads((root / PERMISSIONS).read_text(encoding="utf-8"))

    found = {p.stem for p in (root / AGENTS).glob("black-sheep-*.md")}
    if found != EXPECTED:
        failures.append(f"fail: black sheep agents {sorted(found)} != {sorted(EXPECTED)}")

    for name in sorted(found):
        text = (root / AGENTS / f"{name}.md").read_text(encoding="utf-8")
        front = re.search(r"^name:\s*(\S+)\s*$", text, re.M)
        if not front or front.group(1) != name:
            failures.append(f"fail: {name}.md frontmatter name mismatch")
        skill = re.search(r"Skill: ([a-z0-9-]+)", text)
        if not skill or not (root / "workflow-runtime/skills" / skill.group(1) / "SKILL.md").is_file():
            failures.append(f"fail: {name}.md names no existing skill")
        if "Parent-only" not in text:
            failures.append(f"fail: {name}.md description does not say Parent-only")
        if name not in permissions:
            failures.append(f"fail: {name} has no permissions entry")
        else:
            result = run_hook(root / HOOK, {"tool_name": "Shell", "subagent_type": name})
            if result.get("permission") != "allow":
                failures.append(f"fail: hook denies Shell to {name}: {result}")
            if permissions[name].get("task") or permissions[name].get("ask_question"):
                failures.append(f"fail: {name} must not spawn agents or ask the user")

    for rel in SHINOBU_SURFACE:
        if "black-sheep" in (root / rel).read_text(encoding="utf-8"):
            failures.append(f"fail: {rel} mentions black-sheep; Shinobu never spawns one")

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-black-sheep: ok")
