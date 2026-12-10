from __future__ import annotations

import json
from pathlib import Path


def run(root: Path) -> None:
    # 2.0 chunk 7: the enforce-agent-tools.sh allow/deny cases are gone (the hook is
    # dead code, no longer wired). Check instead that no tool limit is wired in.
    hooks = json.loads((root / ".cursor/hooks.json").read_text(encoding="utf-8"))
    if "preToolUse" in hooks.get("hooks", {}):
        raise AssertionError("fail: .cursor/hooks.json still wires a preToolUse hook")
    print("smoke-agent-tools: ok")
