"""write-test-block.py: fill matches loop.py; write inserts a test block safely."""

from __future__ import annotations

import shlex
import tempfile
from pathlib import Path

import yaml

from tests.smoke._helpers import json_line, run_py

SCRIPT = "workflow-runtime/skills/test-setup/scripts/write-test-block.py"

REGISTRY = """# registry with comments
version: 1

projects:
  first:
    path: projects/first
    git:
      default_branch: main   # trailing comment
      remote: origin

  # middle project, no test block yet
  middle:
    path: projects/middle
    post_create:
      - pnpm install

  last:
    path: projects/last
    test:
      run_one: "x {test_file} {case}"
      run_all: "x"
      test_file: "t/{slug}.py"
"""

RUN_ONE = "npx vitest run {test_file} -t {case}"
RUN_ALL = "npm test"
TEST_FILE = "tests/{slug}.test.ts"


def run(root: Path) -> None:
    script = (root / SCRIPT).resolve()
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(f"fail: {msg}")

    # fill: identical to loop.py's resolution.
    proc = run_py(script, "fill", "--run-one", RUN_ONE, "--test-file", TEST_FILE,
                  "--slug", "black-sheep-smoke", "--case", "smoke-one")
    out = json_line(proc.stdout)
    want_file = "tests/black-sheep-smoke.test.ts"
    want_cmd = f"npx vitest run {shlex.quote(want_file)} -t {shlex.quote('(^| )smoke-one: Given ')}"
    check(proc.returncode == 0 and out.get("test_file") == want_file and out.get("run_one") == want_cmd,
          f"fill: {proc.returncode} {out}")
    proc = run_py(script, "fill", "--run-one", RUN_ONE, "--test-file", TEST_FILE, "--slug", "s", "--case", "Bad Id")
    check(proc.returncode == 1, "fill accepted a non-kebab case id")

    with tempfile.TemporaryDirectory() as tmp_name:
        ws = Path(tmp_name)
        registry = ws / "shinobu-workspace.yaml"
        registry.write_text(REGISTRY, encoding="utf-8")
        before = yaml.safe_load(REGISTRY)

        def write(project: str, run_one: str = RUN_ONE, test_file: str = TEST_FILE):
            return run_py(script, "write", "--workspace-root", str(ws), "--project", project,
                          "--run-one", run_one, "--run-all", RUN_ALL, "--test-file", test_file, cwd=ws)

        # Insert into the middle project.
        proc = write("middle")
        check(proc.returncode == 0, f"write middle: {proc.stdout} {proc.stderr}")
        text = registry.read_text(encoding="utf-8")
        after = yaml.safe_load(text)
        check(after["projects"]["middle"].get("test") == {"run_one": RUN_ONE, "run_all": RUN_ALL, "test_file": TEST_FILE},
              f"middle test block: {after['projects']['middle']}")
        for key in ("first", "last"):
            check(after["projects"][key] == before["projects"][key], f"{key} entry changed")
        check(after["projects"]["middle"]["post_create"] == ["pnpm install"], "middle post_create changed")
        for comment in ("# registry with comments", "# trailing comment", "# middle project, no test block yet"):
            check(comment in text, f"comment lost: {comment}")

        snapshot = registry.read_bytes()
        # Second insert refused.
        check(write("middle").returncode == 1, "second insert not refused")
        # Missing placeholders refused.
        check(write("first", run_one="npx vitest run {test_file}").returncode == 1, "run_one without {case} accepted")
        check(write("first", test_file="tests/x.test.ts").returncode == 1, "test_file without {slug} accepted")
        # Unknown project refused.
        check(write("nope").returncode == 1, "unknown project accepted")
        check(registry.read_bytes() == snapshot, "refused writes changed the registry")

        # Insert into the first project too (entry followed by a blank line and a comment).
        proc = write("first")
        check(proc.returncode == 0, f"write first: {proc.stdout}")
        after = yaml.safe_load(registry.read_text(encoding="utf-8"))
        check(after["projects"]["first"]["git"] == before["projects"]["first"]["git"], "first git changed")
        check("test" in after["projects"]["first"], "first has no test block")

    if failures:
        raise AssertionError("\n".join(failures))
    print("smoke-test-block: ok")
