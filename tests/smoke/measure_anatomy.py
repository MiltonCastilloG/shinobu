"""Smoke test for test-run/scripts/measure.py: cost split, streaming tool_use dedup, and Bash/Read bucketing."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def _write_jsonl(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")


def _assistant(ts: str, mid: str, content: list[dict], usage: dict | None = None, model: str = "claude-sonnet-5-5") -> dict:
    return {
        "type": "assistant",
        "timestamp": ts,
        "message": {
            "id": mid,
            "model": model,
            "content": content,
            "usage": usage or {},
        },
    }


def _tool_result(ts: str, tid: str, content) -> dict:
    return {
        "type": "user",
        "timestamp": ts,
        "message": {
            "content": [{"type": "tool_result", "tool_use_id": tid, "content": content}],
        },
    }


def _human(ts: str, text: str) -> dict:
    return {"type": "user", "timestamp": ts, "message": {"content": text}}


def run(root: Path) -> None:
    measure_py = root / "workflow-runtime" / "skills" / "test-run" / "scripts" / "measure.py"
    assert measure_py.is_file(), f"missing {measure_py}"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        parent = tmp / "session.jsonl"
        sub_dir = tmp / "session" / "subagents"
        sub_dir.mkdir(parents=True, exist_ok=True)
        green = sub_dir / "agent-green.jsonl"
        review = sub_dir / "agent-review.jsonl"

        # Parent: 2 API calls (first with 1h CW, second with 5m CW), plus streaming split on msg_p1
        # and a duplicate tool_use id (tu_read_a) that must not be double-counted.
        _write_jsonl(
            parent,
            [
                _human("2026-12-16T10:00:00Z", "Run task"),
                # Streaming chunk 1 of msg_p1: carries Read /repo/a.ts and usage (1h CW = cold start)
                _assistant(
                    "2026-12-16T10:00:05Z",
                    "msg_p1",
                    [{"type": "tool_use", "id": "tu_read_a", "name": "Read", "input": {"file_path": "/repo/a.ts"}}],
                    usage={
                        "input_tokens": 1000,
                        "output_tokens": 2000,
                        "cache_read_input_tokens": 10000,
                        "cache_creation_input_tokens": 5000,
                        "cache_creation": {"ephemeral_1h_input_tokens": 5000},
                    },
                ),
                # Streaming chunk 2 of SAME msg_p1: carries Read /repo/b.ts (must NOT be dropped by seen_msg)
                # and repeats usage (must NOT be double-billed)
                _assistant(
                    "2026-12-16T10:00:06Z",
                    "msg_p1",
                    [{"type": "tool_use", "id": "tu_read_b", "name": "Read", "input": {"file_path": "/repo/b.ts"}}],
                    usage={
                        "input_tokens": 1000,
                        "output_tokens": 2000,
                        "cache_read_input_tokens": 10000,
                        "cache_creation_input_tokens": 5000,
                        "cache_creation": {"ephemeral_1h_input_tokens": 5000},
                    },
                ),
                # Duplicate tool_use id must be ignored
                _assistant(
                    "2026-12-16T10:00:07Z",
                    "msg_p1",
                    [{"type": "tool_use", "id": "tu_read_a", "name": "Read", "input": {"file_path": "/repo/a.ts"}}],
                ),
                _tool_result("2026-12-16T10:00:08Z", "tu_read_a", "A" * 100),
                _tool_result("2026-12-16T10:00:08Z", "tu_read_b", [{"type": "text", "text": "B" * 250}]),
                # Call 2 (growth CW: 5m) + Bash other
                _assistant(
                    "2026-12-16T10:00:20Z",
                    "msg_p2",
                    [{"type": "tool_use", "id": "tu_other", "name": "Bash", "input": {"command": "echo hi"}}],
                    usage={
                        "input_tokens": 500,
                        "output_tokens": 1000,
                        "cache_read_input_tokens": 20000,
                        "cache_creation_input_tokens": 4000,
                    },
                ),
                _tool_result("2026-12-16T10:00:21Z", "tu_other", "hi\n"),
                # Excluded phase entry (must not count toward total or tool_output)
                _assistant(
                    "2026-12-16T10:05:10Z",
                    "msg_excl",
                    [{"type": "tool_use", "id": "tu_excl", "name": "Bash", "input": {"command": "pnpm test:all"}}],
                    usage={"input_tokens": 999999, "output_tokens": 999999},
                ),
                _tool_result("2026-12-16T10:05:11Z", "tu_excl", "X" * 50000),
            ],
        )

        # Subagent sheep-green: reads /repo/a.ts (cross-role repeat #1) + /repo/c.ts;
        # runs cat on a path containing "test" (must bucket as read/search, NOT test/check),
        # plus quiet pnpm test:all and python3 -m pytest (both test/check).
        (sub_dir / "agent-green.meta.json").write_text(json.dumps({"agentType": "sheep-green"}), encoding="utf-8")
        _write_jsonl(
            green,
            [
                _assistant(
                    "2026-12-16T10:01:00Z",
                    "msg_g1",
                    [
                        {"type": "tool_use", "id": "tu_g_read_a", "name": "Read", "input": {"file_path": "/repo/a.ts"}},
                        {"type": "tool_use", "id": "tu_g_read_c", "name": "Read", "input": {"file_path": "/repo/c.ts"}},
                        {"type": "tool_use", "id": "tu_g_cat_test_path", "name": "Bash", "input": {"command": "cat /repo/tests/foo.test.ts"}},
                    ],
                    usage={"input_tokens": 0, "output_tokens": 1000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 8000},
                ),
                _tool_result("2026-12-16T10:01:01Z", "tu_g_read_a", "A" * 100),
                _tool_result("2026-12-16T10:01:01Z", "tu_g_read_c", "C" * 300),
                _tool_result("2026-12-16T10:01:02Z", "tu_g_cat_test_path", "T" * 1200),
                _assistant(
                    "2026-12-16T10:01:10Z",
                    "msg_g2",
                    [
                        {
                            "type": "tool_use",
                            "id": "tu_g_test_all",
                            "name": "Bash",
                            "input": {"command": 'pnpm test:all > /tmp/check.log 2>&1; rc=$?; echo "EXIT:$rc"; tail -n 20 /tmp/check.log'},
                        },
                        {"type": "tool_use", "id": "tu_g_pytest", "name": "Bash", "input": {"command": "python3 -m pytest"}},
                    ],
                    usage={"input_tokens": 0, "output_tokens": 500, "cache_read_input_tokens": 8000, "cache_creation_input_tokens": 2000},
                ),
                _tool_result("2026-12-16T10:01:12Z", "tu_g_test_all", "EXIT:0\n" + "S" * 400),
                _tool_result("2026-12-16T10:01:13Z", "tu_g_pytest", "P" * 300),
            ],
        )

        # Subagent sheep-review: reads /repo/a.ts again (cross-role repeat #2 on same file) + git diff
        (sub_dir / "agent-review.meta.json").write_text(json.dumps({"agentType": "sheep-review"}), encoding="utf-8")
        _write_jsonl(
            review,
            [
                _assistant(
                    "2026-12-16T10:02:00Z",
                    "msg_r1",
                    [
                        {"type": "tool_use", "id": "tu_r_read_a", "name": "Read", "input": {"file_path": "/repo/a.ts"}},
                        {"type": "tool_use", "id": "tu_r_git", "name": "Bash", "input": {"command": "git diff origin/main HEAD"}},
                    ],
                    usage={"input_tokens": 0, "output_tokens": 500, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 4000},
                ),
                _tool_result("2026-12-16T10:02:01Z", "tu_r_read_a", "A" * 100),
                _tool_result("2026-12-16T10:02:02Z", "tu_r_git", "D" * 900),
            ],
        )

        manifest = tmp / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "runs": {
                        "smoke": {
                            "parents": [str(parent)],
                            "phases": [
                                {"name": "build", "start": "2026-12-16T10:00:00Z", "end": "2026-12-16T10:05:00Z"},
                                {"name": "side", "start": "2026-12-16T10:05:00Z", "end": "2026-12-16T10:06:00Z", "exclude": True},
                            ],
                        }
                    }
                }
            ),
            encoding="utf-8",
        )

        res_json = subprocess.run(
            [sys.executable, str(measure_py), "measure", str(manifest), "--json"],
            check=True,
            capture_output=True,
            text=True,
        )
        data = json.loads(res_json.stdout)["smoke"]

        # 1. Backwards-compatible keys
        for k in ("files", "transcripts_with_calls", "models", "total", "excluded", "by_phase", "by_role", "tool_output", "agents", "turns"):
            assert k in data, f"missing top-level key {k}"
        tot = data["total"]
        assert tot["calls"] == 5, f"expected 5 counted calls (streaming dedup + excluded drop), got {tot['calls']}"

        # 2. Exact token-type cost split & cold vs growth CW invariant
        # claude-sonnet-5-5 prices ($/M): input=2, output=10, cache_read=0.10, cw5m=2.5, cw1h=4.0
        assert abs(tot["cost_input"] - 1500 * 2.0 / 1e6) < 1e-9
        assert abs(tot["cost_output"] - 5000 * 10.0 / 1e6) < 1e-9
        assert abs(tot["cost_cache_read"] - 38000 * 0.10 / 1e6) < 1e-9
        assert abs(tot["cost_cache_write_5m"] - 18000 * 2.5 / 1e6) < 1e-9
        assert abs(tot["cost_cache_write_1h"] - 5000 * 4.0 / 1e6) < 1e-9
        parts_sum = (
            tot["cost_input"]
            + tot["cost_output"]
            + tot["cost_cache_read"]
            + tot["cost_cache_write_5m"]
            + tot["cost_cache_write_1h"]
        )
        assert abs(parts_sum - tot["cost"]) < 1e-9, f"parts sum {parts_sum} != total cost {tot['cost']}"
        assert abs((tot["first_call_cw_cost"] + tot["subseq_cw_cost"]) - (tot["cost_cache_write_5m"] + tot["cost_cache_write_1h"])) < 1e-9
        # Parent cold = 5000*4/1e6 (0.02), green cold = 8000*2.5/1e6 (0.02), review cold = 4000*2.5/1e6 (0.01) => 0.05
        assert abs(tot["first_call_cw_cost"] - 0.05) < 1e-9, f"unexpected cold CW {tot['first_call_cw_cost']}"
        # Parent growth = 4000*2.5/1e6 (0.01), green growth = 2000*2.5/1e6 (0.005) => 0.015
        assert abs(tot["subseq_cw_cost"] - 0.015) < 1e-9, f"unexpected growth CW {tot['subseq_cw_cost']}"

        # 3. Read volume & cross-role repeats (streaming chunk 2 included, duplicate tool_use id ignored)
        rd = data["tool_output"]["read"]
        assert rd == {
            "chars": 100 + 250 + 100 + 300 + 100,
            "calls": 5,
            "unique_files": 3,
            "cross_role_repeat_files": 1,
            "cross_role_repeat_reads": 2,
        }, f"unexpected read stats: {rd}"

        # 4. Bash bucketing (cat /repo/tests/foo.test.ts -> read/search, NOT test/check; excluded call ignored)
        bs = data["tool_output"]["bash"]
        assert bs["calls"] == 5, f"expected 5 bash calls, got {bs}"
        assert bs["buckets"]["test/check"] == {"chars": 407 + 300, "calls": 2}, f"unexpected test/check: {bs['buckets']}"
        assert bs["buckets"]["read/search"] == {"chars": 1200, "calls": 1}, f"unexpected read/search: {bs['buckets']}"
        assert bs["buckets"]["git"] == {"chars": 900, "calls": 1}, f"unexpected git: {bs['buckets']}"
        assert bs["buckets"]["other"] == {"chars": 3, "calls": 1}, f"unexpected other: {bs['buckets']}"

        # 5. Markdown rendering
        res_md = subprocess.run(
            [sys.executable, str(measure_py), "measure", str(manifest)],
            check=True,
            capture_output=True,
            text=True,
        )
        md = res_md.stdout
        for needle in ("## Summary", "### By role", "### Cost & output anatomy", "| Bash bucket |", "| test/check |"):
            assert needle in md, f"missing {needle!r} in markdown output"

    print("smoke-measure-anatomy: ok")
