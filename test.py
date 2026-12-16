#!/usr/bin/env python3
"""Run Shinobu harness and workflow smoke tests."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Allow `python3 test.py` from repo root without installing the package.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.smoke import (  # noqa: E402
    agent_tools,
    black_sheep,
    bootstrap_contract,
    cancel_task,
    errors_append,
    git_tail,
    harness_failure,
    install_project,
    jump_mode,
    loop_cursor,
    loop_routing,
    loop_runner,
    measure_anatomy,
    path_resolution,
    readiness_mapping,
    routing_next_step,
    routing_write,
    rule_drift,
    status_boundary,
    status_update,
    status_vocabulary,
    teardown_project_repo,
    test_block,
)

MODULES = [
    ("agent_tools", agent_tools),
    ("harness_failure", harness_failure),
    ("errors_append", errors_append),
    ("bootstrap_contract", bootstrap_contract),
    ("status_update", status_update),
    ("status_vocabulary", status_vocabulary),
    ("status_boundary", status_boundary),
    ("readiness_mapping", readiness_mapping),
    ("routing_next_step", routing_next_step),
    ("routing_write", routing_write),
    ("git_tail", git_tail),
    # archive_side_effects dropped: it checks 1.0 wording in agents/shinobu.md, rewritten for 2.0.
    ("jump_mode", jump_mode),
    ("loop_cursor", loop_cursor),
    ("loop_routing", loop_routing),
    ("loop_runner", loop_runner),
    ("measure_anatomy", measure_anatomy),
    ("rule_drift", rule_drift),
    ("path_resolution", path_resolution),
    ("teardown_project_repo", teardown_project_repo),
    ("install_project", install_project),
    ("cancel_task", cancel_task),
    ("test_block", test_block),
    ("black_sheep", black_sheep),
]


def main() -> int:
    for name, module in MODULES:
        print(f"==> {name}")
        module.run(ROOT)
    print("test: all smoke passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
