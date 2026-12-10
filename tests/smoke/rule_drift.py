"""Committed / installed host rule adapters must match install_common renderers."""

from __future__ import annotations

import tempfile
from pathlib import Path

from install_common import (
    CURSOR_RULE_FRONTMATTER,
    render_antigravity_agent,
    render_claude_md,
    render_cursor_rule,
    render_gemini_md,
)

CURSOR_RULE = ".cursor/rules/shinobu-default.mdc"
CLAUDE_MD = "CLAUDE.md"
GEMINI_MD = "GEMINI.md"
ANTIGRAVITY_AGENTS_DIR = ".agents/agents"
SUBAGENT_LINE = (
    "If you are a subagent running from an agent file (`sheep-*`, `black-sheep-*`), "
    "ignore the rest of this file and follow your agent file.\n"
)


def run(root: Path) -> None:
    failures: list[str] = []

    expected_mdc = render_cursor_rule()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_mdc = Path(tmp) / "shinobu-default.mdc"
        tmp_mdc.write_text(expected_mdc, encoding="utf-8")
        committed = root / CURSOR_RULE
        if not committed.is_file():
            failures.append(f"fail: missing committed {CURSOR_RULE}")
        elif committed.read_bytes() != tmp_mdc.read_bytes():
            failures.append(
                f"fail: {CURSOR_RULE} drifts from install_common.render_cursor_rule()"
            )
        else:
            print(f"ok: {CURSOR_RULE} matches render_cursor_rule()")

    expected_claude = render_claude_md()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_claude = Path(tmp) / "CLAUDE.md"
        tmp_claude.write_text(expected_claude, encoding="utf-8")
        installed = root / CLAUDE_MD
        if not installed.is_file():
            failures.append(
                f"fail: missing installed {CLAUDE_MD} — run python3 install.py"
            )
        elif installed.read_bytes() != tmp_claude.read_bytes():
            failures.append(
                f"fail: {CLAUDE_MD} drifts from install_common.render_claude_md()"
            )
        else:
            print(f"ok: {CLAUDE_MD} matches render_claude_md()")

    expected_gemini = render_gemini_md()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_gemini = Path(tmp) / "GEMINI.md"
        tmp_gemini.write_text(expected_gemini, encoding="utf-8")
        installed_gemini = root / GEMINI_MD
        if not installed_gemini.is_file():
            failures.append(
                f"fail: missing installed {GEMINI_MD} — run python3 install.py"
            )
        elif installed_gemini.read_bytes() != tmp_gemini.read_bytes():
            failures.append(
                f"fail: {GEMINI_MD} drifts from install_common.render_gemini_md()"
            )
        else:
            print(f"ok: {GEMINI_MD} matches render_gemini_md()")

    runtime_agents = sorted((root / "workflow-runtime" / "agents").glob("*.md"))
    agents_ok = True
    for src in runtime_agents:
        dest = root / ANTIGRAVITY_AGENTS_DIR / src.name
        expected_agent = render_antigravity_agent(src).encode("utf-8")
        if not dest.is_file():
            failures.append(
                f"fail: missing installed {ANTIGRAVITY_AGENTS_DIR}/{src.name} — run python3 install.py"
            )
            agents_ok = False
        elif dest.read_bytes() != expected_agent:
            failures.append(
                f"fail: {ANTIGRAVITY_AGENTS_DIR}/{src.name} drifts from render_antigravity_agent()"
            )
            agents_ok = False
    if agents_ok:
        print(f"ok: {ANTIGRAVITY_AGENTS_DIR}/*.md match render_antigravity_agent()")

    for label, rendered in (
        (CURSOR_RULE, expected_mdc.removeprefix(CURSOR_RULE_FRONTMATTER)),
        (CLAUDE_MD, expected_claude),
        (GEMINI_MD, expected_gemini),
    ):
        if not rendered.startswith(SUBAGENT_LINE):
            failures.append(f"fail: {label} does not open with the subagent line")
        else:
            print(f"ok: {label} opens with the subagent line")

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-rule-drift: ok")
