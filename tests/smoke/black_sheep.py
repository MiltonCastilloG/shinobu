"""Black sheep structure: each has its skill; Shinobu never spawns one."""

from __future__ import annotations

import re
from pathlib import Path

AGENTS = "workflow-runtime/agents"
# Shinobu's spawn surface: nothing here may name a black sheep.
SHINOBU_SURFACE = ("workflow-runtime/skills/shinobu/routing.json", "workflow-runtime/agents/shinobu.md")

EXPECTED = {"black-sheep-test-setup", "black-sheep-cancel-worktree", "black-sheep-install-project"}


def run(root: Path) -> None:
    failures: list[str] = []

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
        # 2.0 chunk 7: the permissions-entry and hook-allows-Shell checks are gone;
        # the preToolUse hook no longer applies, so black sheep carry no tool limits.
        if re.search(r"^(tools|disallowedTools|permissionMode):", text, re.M):
            failures.append(f"fail: {name}.md carries a tool or permission limit")

    for rel in SHINOBU_SURFACE:
        if "black-sheep" in (root / rel).read_text(encoding="utf-8"):
            failures.append(f"fail: {rel} mentions black-sheep; Shinobu never spawns one")

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-black-sheep: ok")
