# Completed tasks

Shipped work moved out of [`tasks.md`](tasks.md) to keep the backlog lean. Task archives: [`archive/`](archive/).

---

## Shinobu — Stage 2

This repository forked from Nicki at `v0.3.0-nicki-baseline`. Jobs land here as they pass audit. Plan: [`2026-09-19-shinobu-stage-2-plan.md`](2026-09-19-shinobu-stage-2-plan.md).

| # | Job | Notes |
|---|-----|-------|
| **S1** | Identity rename — `nicki` → `shinobu` | 75 files. Orchestrator `shinobu.md`, rule `shinobu-default.md` (+ regenerated `.mdc` and `CLAUDE.md`), `skills/shinobu/`, `shinobu-workspace.example.yaml` (self key `shinobu:`), `shinobu.code-workspace`, `shinobu_version.yaml` at `0.1.0`, `SHINOBU_WORKSPACE_ROOT`, installers, permissions keys, 13 smoke modules, README. Added a stderr warning on `create-worktree.py`'s registry fallback. Audited: suite green, grep allowlist clean, fresh clone + both installers + worktree probe, agent `name:` ↔ filename, no change under `projects/` or `worktrees/`. Human's manual registry rename still pending. |
| **S2** | Remove the Nicki tail | Deleted `sheep-subtask`, `sheep-execute`, `subtask-maker/`, `execute-plan/`, `validation/`; routing is `start → spec → gherkin → review → acceptance → sync → archive → sync → integrate → close` (`gherkin → review` is a placeholder until S4 adds `red`); `fix` step and the review fix-loop replaced by the settled jump-to-gherkin/spec model; `current-task/subtasks/` no longer scaffolded; permissions keys ↔ agent files a bijection. Rule file and fixtures updated too (write-domain table had missed them). `errors-recording`'s `validation_errors` schema untouched. Audited: suite green, graph terminates at `done`, no assertion weakened (`routing_next_step` 15→13 = 3 removed + 1 added). Commit `5478d3a`. Follow-up by the architect: README's remaining subtask/execute lines, which the prompt had wrongly fenced off. |
| **S2a** | `scenarios.json` + one name at every level | `sheep-scenarios` writes `current-task/scenarios.json` — `{ meta, feature, scenarios[{ id, title, gherkin, done }] }`, array order = dependency order — instead of a Markdown checklist, so the loop reads the first `done: false` and flips a boolean. Renamed at every level: step `scenarios`, `sheep-scenarios`, `scenario-maker/scenario-format.md`, `artifacts.scenarios`. Every split / order / amend rule carried over by name. Audited: suite green, chain `start → spec → scenarios → review → …`, permissions bijection, example JSON parses, no assertion weakened (all counts equal). Worker caught a hardcoded `gherkin` step value in `harness_failure.py` the prompt missed. Commit `5bbf848`. Architect follow-ups: deleted the deprecated `current-task-context-format.md` (referenced by one legacy link, described a file nothing writes); fixed two stale `story-format.md` links in deferred items. `report.json.story` (a "what shipped" keyword line, unrelated concept) kept as-is. A parallel S2a (`1d18dc6` + docs `d98ebf6`, `b67cec0`) landed on origin; reconciled by merge `e9b1d6d`, which kept origin's scenario-format wording. Merge audit: suite green on a fresh clone; restored the closed-shape "No other fields" rule the merge dropped; fixed SHINOBU.md's over-renamed "`scenarios` text" → "`gherkin` text" (an S2a miss on both sides). |
| **S3a** | `sheep-red` + `sheep-green` | New sheep and skills `red-implementation` / `green-implementation`. Red writes one packed scenario verbatim into a caller-owned feature file, extends discovered step definitions, runs `run_one` once; success is an assertion failure at `Then`, anything else `open_questions`. Green reads the diff (incl. untracked), makes the smallest implementation change, runs `run_one` once. Both return `task: false`; neither opens `scenarios.json`. Commit `c60e349`. Audited by an independent reviewer + architect: suite green on fresh clone, purity / return-shape / banned-string checks clean. Follow-up tightened: "shared" class defined narrowly (the prompt's contract had defined it so broadly green could edit nothing — architect's error), idempotent re-spawn, When-records-outcome technique, lazy import that cannot escape as an import error, no pre-run of the command, no git undo. Nothing wired yet — S4. |
| **S3b** | `sheep-green-refactor` + `sheep-red-refactor` | New sheep and skills `green-refactor` / `red-refactor`. Serial: green-refactor (implementation; may also delete unused dependency entries from a manifest, never runs the package manager, reports the lockfile for the human) on the post-loop diff, then red-refactor (step definitions, test support, feature-file comments only; may not weaken assertions) on what it leaves. Each runs `run_all` before and after; not green before → question, not green after → restore the tree (incl. created/deleted files) and question. Generated and other shared files (lockfiles, build/runner config) are unowned by both. **Write domains confirmed by the human at the S3b audit.** Commit `ebf7b0d` (merge `a8ae2c2`). Audited by an independent reviewer + architect. Follow-up: red-refactor had been allowed `Background:` and tags (contract rule 4 listed too few Gherkin lines — architect's error); "shared" narrowed (amendment arrived after the worker finished); restore covers created/deleted files; "pass" defined; edits limited to the diff. Nothing wired yet — S4. |
| **S3c** | Review hardening | `sheep-review` + `review-execution` gain two named duties: **regression** (run `run_all` once; any failure is a blocking `[regression]`, reported even if it may pre-date the task) and **scenario compliance** (every `done: true` scenario present line-for-line in a feature file, actually ran and passed, and genuinely satisfied; any `done: false` is blocking; `[scenario-<id>]`). Inputs packed: worktree, spec (optional), scenario-list path, `run_all`. Dropped the dead `current-task/review-inputs/rN-review.json` default. Commit `288d47b` (merge `4bd1756`). Audited by an independent reviewer + architect. Follow-up: "passed" now requires the scenario actually ran — a tag-skipped or pending scenario no longer passes on a green suite (the prompt had said "judge from a fully green run" — architect's error); diff is taken against the merge-base with main plus untracked files; whitespace-tolerant line match; no stash/checkout; Background checked. Nothing wired yet — S4. |
| **S4a** | Loop script, test config, PyYAML, base branch | New `skills/shinobu/scripts/loop.py`: `next` packs the first `done: false` scenario plus `feature_path`, `run_one`, `run_all`, `base_branch`, `remaining`; `mark-done` flips only the first pending id. Placeholders `{feature}`/`{title}` substituted shell-quoted. Input errors print `{"errors": [...]}` and exit 1. Per-project `test: {run_one, run_all, features_dir}` in the workspace registry; feature file `<features_dir>/<slug>.feature`. PyYAML is now a hard requirement checked by `install.py`; the stdlib fallback parser and the YAML fallback in `append-error.py` are gone (a non-JSON `errors.json` now raises instead of being overwritten). `create-worktree.py` writes `scope.base_branch` (the branch actually used). Commits `b36e287`, `a17c0f8` (merge `73ebada`). Audited by an independent reviewer + architect. Follow-up `cf8b0fd`: `done` must be exactly `true` (matched routing; a string `"false"` looped red forever — worker missed it); `str.replace` instead of `str.format` (any other brace crashed — contract silent); example `run_all` ran only the feature file (worker missed it). Known gaps accepted: whole-file rewrite on `mark-done`; `{title}` not regex-escaped for name filters. |
| **S4b** | Routing and status writer | `scenarios → red → green`, `green` loops to `red` via `next_step_when_scenarios_remain` while any scenario is not `done: true`, else `green-refactor → red-refactor → review`. `next_step_for(step, status, worktree=None)`; an unreadable scenarios file after green fails the write (`written: false`) instead of skipping ahead. `task` added to the sheep return contract. `--yaml-path` removed. Two smoke modules updated in place (`routing_next_step`, `status_vocabulary`); `routing_next_step` gained two helper functions for worktree-backed checks (deviation from "no new function", kept). Also updated the README pipeline, sheep list and steps table — outside its domain but correct; S7 keeps it. Commits `73e09eb`, `7c05048`, `87282d3` (merge `543cd56`). Audited by an independent reviewer + architect. Follow-up `cf8b0fd`: the `status_vocabulary` rehold test could not fail (blocked step equalled the held step — architect's prompt was wrong, and the test was already empty before S4); now proven by mutation. |
| **S4c** | Orchestrator, rule, permissions, carry-overs | `shinobu.md`: shell allow-list is `bootstrap-context.py` + `loop.py`; scenarios gate renders id/title/gherkin and asks "build these?" (one of exactly two consents, with `sync`); before red/green/refactors/review Shinobu runs `loop.py next` with an absolute worktree path and packs per `routing.json`; after green with no questions `mark-done` then `sheep-status`; lockfile notice at the review yes when `dependencies_removed`; crash recovery at green (`next` already points past the flipped scenario: null → jump to `green-refactor`, title not yet in the feature file → jump to `red`). Rule gains ad-hoc packing for the four test sheep and review. `loop.py` registered under `harness_failure.scripts` (`required_fields: []`). Four permission keys (no task/ask; refactors may delete). Allowlist adds `loop.py`, `git merge-base`, `git ls-files`. Four diff skills and sheep use the merge-base with the packed `base_branch`. `worktrees/.gitkeep` committed (also by the S4a/S4b follow-up; identical, merged clean). Plan §3 amended. Commits `b1f47fe`, `e350b2b`, `e8344c0` (merge `c62af10`). Audited by an independent reviewer + architect. Follow-up `c300ec6`: packing table in `shinobu.md` duplicated `routing.json` and had already drifted (worker missed it); `base_branch` added as a required input in the four skills (flagged by the worker). The contract's crash-gap sentence was wrong (architect's error); the worker's replacement was verified on the fixture. Open for S6: Cursor allowlist matching; a managed project that doesn't ignore `current-task/` adds diff noise; the lockfile notice is lost if the session ends between green-refactor and the review yes. |
| **S5** | Loop and routing smokes | Two new smoke modules, stdlib + `_helpers.py`, each on a temp copy of the `loop` fixture with `SHINOBU_WORKSPACE_ROOT` and an absolute worktree path. `tests/smoke/loop_cursor.py` drives `loop.py` alone: `next` packs the first pending scenario with exact output keys, shell-quoted title in `run_one` only, and writes nothing; `mark-done` refuses any id but the first pending (exit 1, `errors`, no change), flips exactly one entry; crash recovery (after a flip `next` packs the following scenario); loop exit (`scenario`/`run_one` null, `remaining: 0`); strict `done` (string `"true"` stays pending); missing `scope.base_branch` → `errors`, no traceback. `tests/smoke/loop_routing.py` drives `loop.py` + `update-status.py` in `shinobu.md` order and asserts `next_step` on disk after each write: `scenarios → red`, red `open_questions` hold, `green → red` while one remains, `green → green-refactor` when none remain, `green-refactor → red-refactor → review` as separate writes, and unreadable `scenarios.json` after green → `written: false`, `errors`, `status.json` byte-identical. The "routing assertions S2 deferred" (`scenarios → red`) were already added to `routing_next_step.py` by S4b; `routing_next_step.py` is not touched (`loop_routing` checks `scenarios → red` only as the on-disk result of a script write). Commit `6bb0e1e`. Mutation-proven by hand, each reverted: `loop.py` truthy `done` and `mark-done` accepting any pending id → `loop_cursor` fails; `routing_write.py` scenarios-remain check never applied, `update-status.py` open-questions hold removed, `routing.json` `green-refactor` → `review`, and `update-status.py` unreadable scenarios falling through to `green-refactor` → `loop_routing` fails. Follow-up `26b34a3` after an independent review: `loop_cursor` pins the packed scenario to the fixture id/title/gherkin (dropping `gherkin` or nulling `title` in `loop.py` had survived; both now fail), and `loop_routing` takes the `mark-done` id from the `next` run before green, as `shinobu.md` says. Follow-up `2cb1eb9`: `next` now asserts the packed `base_branch` and `feature_path` values, not only the keys (gap in the architect's prompt). |
| **S7** | Docs | `docs/NICKI.md` → `docs/RUNTIME.md`, rewritten as a lean "how it runs" page (356→105 lines) that links `routing.json`, `shinobu.md`, `loop.py` and the format docs instead of restating them. `docs/PLAN.md` (a CLI never built) moved unedited to `docs/archive/plan-cli/`. `WORKFLOW-DIAGRAMS.md` is one pipeline diagram plus one loop iteration (246→51). `OWNERSHIP.md` lists what actually shipped per job, with deleted rows marked, and the real layout (224→129). `SHINOBU.md` and `SHINOBU_NEXT_STEPS.md` describe the fork neutrally, with done work reduced to "done in S<n>" (167→86). README: layout tree, links, JSON (not YAML) returns, review inputs, and exactly two yeses. `archive-format.md` gains red / green / refactor step rows. `.cursor/hooks/state/sessions.json` untracked and the folder gitignored. The old product name is gone outside `docs/archive/**` and `docs/tasks/**`. Commit `9e42bb3`. Audited by an independent reviewer: links resolve (58, plus `tasks.md`), pipeline matches `routing.json`, every rewritten doc shorter, suite green on a fresh clone after `install.py`, history byte-identical apart from the `PLAN.md` rename and two `tasks.md` link lines. Follow-up `184bc87`: `close-task` / `close-scope` asked the user to confirm the worktree delete, contradicting `shinobu.md`'s two consents. **The human decided close needs no confirm**, and the lines were removed (the worker had documented around this instead of reporting it). Also: two stale facts in the Settled table (the flip is `loop.py mark-done`; no reference to `execute`), the diagrams row in `tasks.md`, and `RUNTIME.md` now says the `test:` block is required and that a null scenario at `red` stops. Two workers ran on the same S7 handoff in one worktree; one result kept. Also dropped the close confirm in `close-task` / `close-scope` (human decision; outside its domain, kept). Follow-up `2cb1eb9`: `permissions.json` still required a close/integrate confirm; consent wording made consistent (scenarios gate re-asked on every `scenarios` run; other stops are questions); stale "git diff only" inputs, "read-only conductor", README packed-inputs column replaced by a link to `routing.json`; `RUNTIME.md` no longer claims every project ignores `current-task/`. |
| **S6-fix** | `run_one` runs the task's feature file | The S6 dogfood setup on `castlemill-landing` stopped at its runner gate ([report](2026-12-01-s6-dogfood-report.md)): Vitest's `-t {title}` filter is an unanchored regex, so a title with parentheses ran nothing, a title matching nothing still exited 0 (a false pass for green), and a partial title ran several scenarios. **Human decision (2026-12-01):** `run_one` stops selecting by title and runs the task's feature file, and for red and green "passed means ran". `loop.py` substitutes only `{feature}` and rejects `{title}` in `run_one` / `run_all` as an input error; examples, loop fixture and `loop_cursor` updated (27 → 29 assertions). `red-implementation` judges only its own scenario, which must appear in the output, and treats an earlier scenario's failure as a question; `green-implementation` requires the whole file to pass with its scenario shown as passed. Red's Step 1 setup check, which still required a one-scenario command, was changed to match. No escaping, anchoring or per-runner logic. Commit `5c8da53`. |
| | **Spec output path is caller-owned** | `routing.json` said `specs/<slug>.json`, `spec-maker` defaulted to `current-task/specs/<slug>.json`. Now routing names `current-task/specs/` and the skill carries no default — the caller packs the path, per the existing ownership rule. Found during S2, fixed alongside it. |
| | **Single installer for both hosts** | `install.py` always sets up Cursor and Claude; `install-claude.py` deleted. Smoke, README, and `.gitignore` updated to the one-command path. |


---

## Shinobu — Stage 3: black sheep

Design: [`2026-12-06-black-sheep-design.md`](../future-tasks/2026-12-06-black-sheep-design.md). Plan: [`2026-12-07-black-sheep-plan.md`](2026-12-07-black-sheep-plan.md).

| # | Job | Notes |
|---|-----|-------|
| **B1** | Teardown in the owning repo | `teardown-worktree.sh` ran `worktree list` / `prune` / `branch -D` in the workspace repo, so closing a managed project's task left its branch and a stale registration in `projects/<project>`; it also crashed when the worktree folder was already gone. Now takes an optional `git_root` (close-scope passes the project path), else the worktree's own repo, else the workspace; paths resolve without existing; branch-in-use is an exact match. Smoke `teardown_project_repo` reproduced both bugs before the fix. |
| **B2** | `black-sheep-install-project` | `add-project.py`: refuse on collision → clone → default branch from `origin/HEAD` → lockfile → `post_create`, install once → append entry as text, re-parse, restore on mismatch. Any failure removes the clone. Dropped the design's code-workspace regen: that file lists only worktrees, so install never changes it. |
| **B3** | `black-sheep-cancel-worktree` | `cancel-task.py`: resolve → remote delete → teardown (B1) → unregister → regen; registry entry removed last so a re-run resumes. Guards beyond the design: worktree must be under `worktrees/`, branch must not be the default branch. Folder with no task → `question`, nothing deleted. |
| **B4** | `black-sheep-test-setup` | Skill describes the JUNG-style harness in its own terms, with the Standalone rule and a two-case throwaway proof. `write-test-block.py fill` resolves `run_one` with `loop.py`'s own function (imported, not copied); `write` inserts the block as text with a re-parse check. |
| **B5** | Wiring and docs | Three permission keys (cancel and install: read + shell only), five smokes in `test.py`, `black_sheep` structure smoke (skills exist, permissions, nothing in `routing.json` / `shinobu.md`), rule section + regenerated `.mdc`, docs. |

---

# Nicki baseline — inherited at the fork

Everything below shipped in the Nicki repository before the fork and is inherited history. It is not a record of Shinobu work, and the `.cursor/`-era paths it names were superseded by `workflow-runtime/`.

---

## P1 — Workflow correct functioning (done)

| # | Task | Notes |
|---|------|-------|
| 1 | `create-worktree.py` | Pull base branch, `git worktree add`, workspace `worktrees/<project>-<slug>`, copy gitignored locals from registry, `post_create`, scaffold `current-task/`, register `global-status.json`. Archive: [`archive/nicki/04/`](archive/nicki/04/). |
| 2 | Root `worktrees/` layout | Shipped with #1. **Unified:** `worktrees/<project>-<slug>` at workspace root (single hyphen). See `create-worktree.py` and `nicki-workspace.example.yaml`. |
| 3 | `post_create` copy list | Shipped with #1. Per-project `copy` and `post_create` in workspace registry; readable by `create-worktree.py`. |
| 4 | Migrate active task | `tetris-clone-frp` active at `worktrees/tetris-clone-frp-ghost-piece-rendering`; `global-status.json` and `status.json` use unified paths. No legacy `projects/tetris-clone-frp/worktrees/`. Archive: [`archive/ghost-piece-rendering/`](archive/ghost-piece-rendering/). |
| 5 | Wire `sheep-start` to new script | `sheep-start.md` invokes `create-worktree.py` per `start-task/SKILL.md`; legacy `start-worktrees.sh` retired from agent path. Archive: [`archive/wire-sheep-start/`](archive/wire-sheep-start/). |
| 6 | **Gherkin + spec mutual understanding** | Archive: [`archive/gherkin-spec-mutual-understanding/`](archive/gherkin-spec-mutual-understanding/). See below. |
| 15 | `nicki.code-workspace` sync | `scripts/generate-code-workspace.sh` wired into `create-worktree.py` (start) and `close-scope` (close). Warn on regen failure; skip on `--dry-run`. Archive: [`archive/code-workspace-sync/`](archive/code-workspace-sync/). |
| 16 | **Context handling** | Disk-first bootstrap in `nicki.md` + `nicki-default.mdc`. Archive: [`archive/context-handling/`](archive/context-handling/). |
| 18 | **`bootstrap-context.py`** | Nicki reads orchestration context from stdout. (Originally sibling to check-gate; gate retired 2026-08-05.) Archive: [`archive/bootstrap-script/`](archive/bootstrap-script/) — merge `55dca0a`. |
| | **status.json YAGNI (v2)** | Simplify per-task status to task-status.v2: step pointers + `artifacts.*`, no verbose history. Originally shipped with `task.completed_steps`; that list was **removed 2026-07-29** (position is `current_step`/`next_step` only — see [`archive/flexibility/report.md`](archive/flexibility/report.md)). Archive: [`archive/status-json-yagni/`](archive/status-json-yagni/). |

Projects on disk: `castlemill-landing`, `project-psychic-lemon`, `tetris-clone-frp` (one active worktree). Gitignored env is copied by script — not a layout problem.

Worktree path rule: always `worktrees/<project>-<slug>` — e.g. `worktrees/nicki-create-worktree-py`, `worktrees/tetris-clone-frp-hero-section`. Never double hyphen.

Scripts: `.cursor/skills/start-task/scripts/create-worktree.py`, `register-global-status.py`, `WORKFLOW.md` (manual recovery).

### Gherkin + spec mutual understanding (#6)

**Goal:** Nicki and sheep do not advance past `describe` / `spec` until user and agent share the same understanding — not just formatted output.

| Step | Who | Behavior |
|------|-----|----------|
| `describe` | **sheep-describe** + **story-maker** | Ask before draft; do not invent specifics. Draft in relay until user approves. Write `story.md` only when clear and approved. |
| `describe` relay | **Nicki** | Relay blocked `open_questions` or draft `summary`; re-send sheep-describe with user context. Pause when user is silent. |
| `spec` | **sheep-spec** + **spec-maker** | Block without write when vague or forked; `open_questions` for Nicki relay. No spec file until resolved. |
| `spec` relay | **Nicki** | Present `open_questions`; re-send sheep-spec after user answers. No subtasks while spec `open_questions` non-empty. |
| Gate | **Harness** | `routing.yaml` / `check-gate.py`: block `spec` without `artifacts.story`; block `subtasks` while spec `open_questions` non-empty. |

**Shipped:** `story-maker/SKILL.md`, `sheep-describe.md`, `nicki.md` (Describe + Spec relay), `sheep-spec.md`, `spec-maker/SKILL.md`, `routing.yaml` (describe → `sheep-describe`).

### status.json YAGNI (v2)

**Goal:** Per-task `status.json` holds only fields Nicki and sheep read — step pointers, artifact paths, `open_questions` — without verbose history or duplicate gates.

| Area | Shipped |
|------|---------|
| Schema | `task-status.v2` — originally included `task.completed_steps`; **removed 2026-07-29**. Now `current_step`/`next_step` + `artifacts.*` pointers, lean `meta` |
| Writers | `current-task-update` emits v2 only; `create-worktree.py` scaffolds v2 example |
| Readers | `status-read.md`, `routing.yaml`, `nicki.md`, sheep disk-inputs use `artifacts.story` |
| Archive | `task-archive` sources process from artifact handoffs, not status history |

---

## P2 — Harness and guardrails (done)

| # | Task | Notes |
|---|------|-------|
| 7 | `check-gate.py` | Shipped then **retired 2026-08-05** (`30c16b8`). Archives: [`archive/check-gate-py/`](archive/check-gate-py/), [`archive/retire-check-gate/`](archive/retire-check-gate/). |
| 8 | Nicki **calls** gate script | Shipped then retired with #7. Archive: [`archive/nicki-gate-wiring/`](archive/nicki-gate-wiring/). |
| 10 | Smoke fixtures | Live suite: `python3 test.py`. Gate matrix retired — [`archive/retire-check-gate/`](archive/retire-check-gate/). |
| 11 | Permissions | Bootstrap (and formerly check-gate) allowlisted; check-gate entry removed 2026-08-05. |
| | **`update-status.py`** | Authoritative write for `current-task/status.json` via `sheep-status`. |
| | **sheep-fallback** | Failure recording + harness-failure routing. Archive: [`archive/sheep-fallback/`](archive/sheep-fallback/). |
| | **Smoke CI** | `.github/workflows/smoke.yml` runs both installers then `python3 test.py`. |
| | **Flexibility** | Ad-hoc + jump + consent model shipped; dogfood done. Optional quoting polish only → `story-format.md`. Detail: [`flexibility.md`](flexibility.md) · archive: [`archive/flexibility/report.md`](archive/flexibility/report.md). |

Harness shape: **read** (`bootstrap-context.py`) · **write** (`update-status.py`). Consent is Nicki chat (execute + sync).

---

## P3 — Trimming (done)

| # | Task | Notes |
|---|------|-------|
| 12 | Trim `nicki.md` | Dropped numbered workflow, readiness table, sheep map, duplicated gate prose. Later: gate invocation removed; consent execute+sync only. |
| 13 | Trim `status-read.md` | Example shows `current_step: gherkin` / `next_step: subtasks`; matches live `start → spec → gherkin → subtasks`. Closed in Stage 1 docs pass. |
| 14 | Shorten `NICKI.md` | Shell allowlist for bootstrap; harness read/write table. |
| | **Stage 1 docs cleanup** | Live docs match `start → spec → gherkin → subtasks` / `sheep-gherkin`; Shinobu blurbs point at fork plan. See [`SHINOBU_NEXT_STEPS.md`](../SHINOBU_NEXT_STEPS.md). |

Historical deletion map: [`archive/investigation-complexity/report.md`](archive/investigation-complexity/report.md).

---

## Stage 1 — Spec-first + Gherkin transform (done)

Nicki pipeline head is `start → spec → gherkin → subtasks → execute → …`. Gherkin is a transform of the spec (`sheep-gherkin` + `story-maker`), not an interview. SoT: `routing.json`, `nicki.md`. Destination notes: [`SHINOBU_NEXT_STEPS.md`](../SHINOBU_NEXT_STEPS.md) · [`OWNERSHIP.md`](../OWNERSHIP.md).

Remaining Stage 1 extract work after Approach A: complete (**#20a–20c**, **#21**). Next pre-fork item: **#22** in [`tasks.md`](tasks.md).

---

## Host runtime (done)

| # | Task | Notes |
|---|------|-------|
| 19 | Fresh-install `install.py` | Post-clone registry + `worktrees/` bootstrap; `.cursor/` untouched (Cursor link hook deferred to #20). Archive: [`archive/fresh-install/`](archive/fresh-install/). |
| | **Claude adapter (copy model)** | `install-claude.py` maps `.cursor/` → `.claude/` via copy; generates `CLAUDE.md`. Superseded by Approach A symlink. Archive: [`archive/claude-adapter/`](archive/claude-adapter/). |
| | **Approach A: host-runtime symlink** | `RUNTIME_ROOT = .cursor`, `link_dir`, symlink `.claude/agents` + `.claude/skills`, generate `CLAUDE.md`. Archive: [`archive/host-runtime-symlink/`](archive/host-runtime-symlink/) — merge `302772d`. Design: [`archive/host-runtime-symlink/2026-07-15-host-runtime-single-source-design.md`](archive/host-runtime-symlink/2026-07-15-host-runtime-single-source-design.md). |
| **20a** | **Cursor symlink spike** | PASS 2026-09-19: Cursor and Claude follow host `{agents,skills}` → `../workflow-runtime/...`. Gates Track 1. |
| **20b** | **Extract to `workflow-runtime/`** | Canonical agents/skills/rules under `workflow-runtime/`; committed `.cursor/` symlinks; `install_common.py`; both installers; machine-read path flips; smoke.yml runs installers before `test.py`. Design: [`2026-09-19-runtime-extract-and-delivery-options.md`](2026-09-19-runtime-extract-and-delivery-options.md). |
| **21** | **Path-resolution + rule-drift smokes** | `path_resolution` asserts runtime path strings resolve on disk; `rule_drift` asserts committed `.mdc` / installed `CLAUDE.md` match `install_common` renderers. (Scoped down from the wider discovery-contract row.) |
| **20c** | **Prose rewrite to neutral paths** | Agents, skills, `NICKI.md`, `PLAN.md`: `.cursor/{agents,skills,rules}` → `workflow-runtime/…`. Hooks / host-adapter dirs left as `.cursor/`. |
