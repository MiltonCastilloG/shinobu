# Shinobu 2.0: build tasks

Date: 2026-12-10  
Design: [`SHINOBU_2.0.md`](SHINOBU_2.0.md) (source of truth). This page only cuts it into work.  
Status: chunks 1–4 built (2026-12-10); their live "done when" checks wait for chunk 5's sandbox.  
Goal: a runnable 2.0 on Claude Code, in both build variants, then Test Run 3 on jung 2.12, as fast as possible.

## Ground rules

- **Work on `main`**, in place.
- **Dead code stays.** 1.0 files (`loop.py`, `routing.json`, `update-status.py`, `bootstrap-context.py`, `sheep-status`, `sheep-start`, `sheep-spec`, `sheep-scenarios`, `sheep-green-refactor`, `sheep-red-refactor`, `sheep-sync`, `sheep-archive`, `sheep-integrate`, `sheep-close`, `sheep-fallback`, old docs and smokes) are left untouched. 2.0 doesn't call them. If a 1.0 smoke in `test.py` breaks only because a skill it checks was rewritten, drop it from `MODULES` with a comment; don't fix it.
- **Reuse by reference.** New skills point at existing ones ("follow `sync-task` steps 3–4") instead of copying their text. Where an old skill speaks JSON, the new one says "write it into `spec.md` / `log.md` instead".
- **Claude only.** `install.py` renders all three hosts from one source, but only Claude is tested this round.
- **No JSON anywhere new.** State is `spec.md` (the contract) and `log.md` (the record). Sheep return short prose, ending with `Questions:` only when blocked.

## Contracts (shared by every chunk)

- **`spec.md` and `log.md`:** the shapes, log lines and next-step rules in the design doc's "spec.md and log.md" section. Paths: `<worktree>/current-task/spec.md` and `log.md`. Plan writes `spec.md`, and only red (or build, in variant A) may append scenarios to it afterwards, in rework. Every sheep reads all of `spec.md` and appends one line to `log.md`. Only Shinobu, review and ship read `log.md`.
- **Test commands:** `shinobu-workspace.yaml` `projects.<p>.test` gains two optional keys, `run_file` (the task's test file, all cases) and `check` (lint + typecheck). For jung: `run_file: pnpm test:task {test_file} --reporter=verbose`, `check: pnpm check && pnpm typecheck`. Without `run_file`, sheep fall back to `run_one` per case; without `check`, they skip it and say so.
- **What Shinobu packs into every sheep:** workspace root, worktree (absolute path), the `spec.md` and `log.md` paths, the test commands with `{slug}` filled in. In rework, the review findings routed to that sheep; mixed findings route to red and go to both red and green. On a re-spawn, the user's answers. Plan instead gets the task in the user's words, the spec Shinobu settled in conversation, project, slug and build mode.
- **Frontmatter:** every new or edited sheep gets `omitClaudeMd: true`. Because that also hides the managed project's own `CLAUDE.md`, every sheep reads the project's `CLAUDE.md` / `AGENTS.md` itself if present.

## Chunks

| # | Chunk | Depends on | Parallel with |
|---|---|---|---|
| 1 | Plan sheep and test keys | none | 2, 3, 4 |
| 2 | Build side: red, green, refactor (B) and build (A) | none | 1, 3, 4 |
| 3 | Review and ship | none | 1, 2, 4 |
| 4 | Flat Shinobu: instruction file and playbook | none | 1, 2, 3 |
| 5 | Sandbox smoke and Test Run 3 setup | 1–4, 7 | none |
| 6 | Test Run 3 | 5 | none |
| 7 | Unconstrained agents (runs before 5) | 1–4 | none |

Graph: `{1, 2, 3, 4} → 7 → 5 → 6`. File ownership keeps 1–4 apart (`skills/` = `workflow-runtime/skills/`, `agents/` = `workflow-runtime/agents/`):

| Chunk | Owns |
|---|---|
| 1 | `agents/sheep-plan.md`, `skills/plan-task/`, `skills/plan-task/task-format.md`, `skills/start-task/scripts/create-worktree.py`, `shinobu-workspace.example.yaml`, local `shinobu-workspace.yaml` |
| 2 | `skills/red-implementation/`, `skills/green-implementation/`, `skills/green-refactor/`, `skills/red-refactor/`, `skills/build-task/`, `agents/sheep-red.md`, `agents/sheep-green.md`, `agents/sheep-refactor.md`, `agents/sheep-build.md` |
| 3 | `skills/review-execution/`, `agents/sheep-review.md`, `skills/ship-task/`, `agents/sheep-ship.md` |
| 4 | `workflow-runtime/rules/shinobu-default.md`, `agents/shinobu.md`, `install_common.py` / `install.py`, `tests/smoke/rule_drift.py`, generated `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/shinobu-default.mdc` |

---

### Chunk 1: Plan sheep and test keys

**Goal:** one spawn that turns a settled spec into a worktree holding `spec.md` and `log.md`.

- `skills/start-task/scripts/create-worktree.py` (1-line fix): in `resolve_project()`, change `if not registry_ref_ok or registry_branch != detected:` to `if not registry_ref_ok:` so a valid `default_branch` in `shinobu-workspace.yaml` (such as `tr3/base-a` / `tr3/base-b`) is honoured instead of silently overridden by `origin/HEAD`.
- `skills/plan-task/task-format.md` (new): the `spec.md` and `log.md` templates and the log rules, copied from the design doc. Every other skill points here.
- `skills/plan-task/SKILL.md` (new):
  1. **Worktree.** If `worktrees/<project>-<slug>` exists, reuse it. Otherwise run `start-task/scripts/create-worktree.py` from the workspace root, as `start-task` describes. Ignore the `status.json` it scaffolds, except its `scope.base_branch`, which is `spec.md`'s `Base:` (the script's output doesn't carry it).
  2. **Resume.** If `log.md` ends with `plan: paused`, continue from it with the answers.
  3. **Read the code** enough to name real modules, entry points, callers and existing tests, plus the project's `CLAUDE.md` / `AGENTS.md`.
  4. **Write `spec.md`**: header, the spec as packed (filling small gaps with stated defaults), scenarios as one-sentence Gherkin lines tagged with requirement ids (use `scenario-maker`'s split rules for how many), and the design notes. Every requirement appears in at least one scenario. Never edit project source/tests or run git commits/pushes.
  5. **Log** `plan: done` in `log.md`, or `plan: paused | questions` and end with `Questions:`.
- `agents/sheep-plan.md` (new): 1.0 sheep shape plus `omitClaudeMd: true`; runs `plan-task`.
- `shinobu-workspace.example.yaml`: document `run_file` and `check`. Add both to `project-jung` in the local `shinobu-workspace.yaml`.

**Done when:** an ad-hoc `sheep-plan` spawn on a small task in a registered project (e.g. `tetris-clone-frp`) creates the worktree and a `spec.md` and `log.md` that match the format, every requirement covered, the log ending `plan: done`. A second spawn with the same slug reuses the worktree. Remove it afterwards with `black-sheep-cancel-worktree`.

**Left undone:** `spec-maker`, `scenario-maker`, `sheep-start/spec/scenarios` stay as 1.0 (still usable ad-hoc). `test-setup` doesn't learn the new keys yet; they're added by hand.

---

### Chunk 2: Build side (both variants)

**Goal:** build sheep that work on all scenarios at once. B is three spawns; A is one spawn composed from B's skills.

Every build sheep: reads all of `spec.md` (green and refactor too: the tests say what, the spec says why and what shape) and the project's `CLAUDE.md` / `AGENTS.md`; tests through real entry points; re-runs a failure that looks like a flake once before calling it red; finishes with `run_all` + `check` passing (red excepted: its cases must fail); never runs git commits, merges, or pushes (git belongs to `ship`); appends its line to `log.md`. These shared rules live in `skills/build-task/build-rules.md`.

- `skills/red-implementation/SKILL.md`, rewritten for **all scenarios**: one case per scenario into the test file, grouped as red sees fit. Each must fail for the right reason, or be logged as already passing. Run with `run_file`. Never touch implementation. Existing tests that a contract change breaks are red's to update, since green can't. In rework, add or fix only the cases review named; a new scenario is appended at the end of `spec.md`'s Scenarios. Log `red: done | <n> cases, <k> already passing`.
- `skills/green-implementation/SKILL.md`, rewritten: build toward `spec.md`'s design until every case passes, then `run_all` + `check` until clean. Never edit tests or `spec.md`. Rough code is fine. In rework, fix the findings named. Log `green: done`.
- `skills/green-refactor/SKILL.md` and `skills/red-refactor/SKILL.md`: small edits so they read as pass 1 (implementation, behaviour frozen) and pass 2 (tests: cosmetic, abstraction, modularity; case strings, inputs and assertions keep their meaning) of one agent. Drop their JSON outputs and their "stop on any failure, no retry" rule in favour of the flake retry.
- `agents/sheep-red.md`, `agents/sheep-green.md`: new inputs (all of `spec.md`, not one scenario), prose return, `omitClaudeMd: true`.
- `agents/sheep-refactor.md` (new): runs pass 1 then pass 2 in one context. Logs `refactor: done`.
- `skills/build-task/SKILL.md` (new), Variant A: read everything, pick batches freely; per batch write cases (as red), make them pass (as green); after the last batch `run_all` + `check`, then the two refactor passes. In rework, fix all findings. Logs `build: done`.
- `agents/sheep-build.md` (new): runs `build-task`, `omitClaudeMd: true`.

**Done when:** on a worktree with a hand-written three-scenario `spec.md` (or chunk 1's output): ad-hoc red → green → refactor ends green with `run_all` + `check` clean and three log lines; separately, `sheep-build` on a fresh copy reaches the same end.

**Left undone:** `sheep-green-refactor.md`, `sheep-red-refactor.md` stay as dead agents.

---

### Chunk 3: Review and ship

**Goal:** an independent review that logs a verdict, and one ship spawn from commit to close.

- `skills/review-execution/SKILL.md`, rewritten (read-only on project code — never edits source or tests, only appends to `log.md`):
  1. `run_all` + `check`, flake retry once.
  2. The diff against `spec.md`: every requirement built, every scenario has a passing case that really checks it.
  3. One user-visible path through the real entry point (an existing UI or request test, or a throwaway script outside the diff).
  4. Categorize findings by severity: `[blocking]`, `[major]`, `[minor]`, `[nit]`.
  5. Log, in `log.md`:
     - If any `blocking` or `major` finding exists: `review: changes → red | green | build` followed by one indented line per finding (`red` for a missing or wrong test, `green` for an implementation bug in B, `build` in A). Findings never go to the user.
     - Otherwise: `review: pass` (optionally followed by indented `[minor]` / `[nit]` non-blocking suggestions).
- `agents/sheep-review.md`: new inputs, prose return, `omitClaudeMd: true`.
- `skills/ship-task/SKILL.md` (new), by reference to the 1.0 skills (owns all git operations after acceptance):
  1. **Gate.** The last non-indented verdict line of `log.md` must be `review: pass`, not counting `ship: paused` lines after it (so a stopped ship can resume); otherwise stop and say so.
  2. **Archive.** Copy `spec.md` and `log.md` to `<project root>/docs/archive/<slug>/`.
  3. **Mark Done.** If `spec.md` has a `Source:` task row, mark that row Done in the source file.
  4. **Commit** the task's changes, updated source doc, and the archive (`sync-task` step 3, single pass — never `current-task/`).
  5. **Merge** `origin/<base>` (`sync-task` step 4). On a conflict, stop with `Questions:` per `conflict-resolution`.
  6. **Test** `run_all` + `check`, flake retry once. If red, stop; don't push. Any stop after the gate logs `ship: paused | questions`; the re-spawn skips what git shows is done.
  7. **Push** the feature branch, then **integrate** into `<base>` (`integrate-task`).
  8. **Close:** remove the worktree and its `global-status.json` entry (`close-task` / `close-scope`, explicitly overriding `close-scope`'s 1.0 archive prereq of `report.json`/`report.md`/`scenarios.json` with 2.0's `spec.md` + `log.md`). Report `ship: done | merged to <base>` in the prose return (do not write a dead `ship: done` line to `current-task/log.md` right before deleting the worktree).

  No consent prompts inside ship: the user's `sync` was the approval.
- `agents/sheep-ship.md` (new): runs `ship-task`, `omitClaudeMd: true`.

**Done when:** ad-hoc `sheep-review` on chunk 2's worktree logs a verdict with routed findings; ad-hoc `sheep-ship` on a sandbox repo with a local bare remote goes from commit to close, and refuses when the last log line isn't a pass.

**Left undone:** `sheep-sync/archive/integrate/close` stay as dead agents; their skills are used by reference.

---

### Chunk 4: Flat Shinobu

**Goal:** when the user addresses Shinobu, the main Claude session *is* Shinobu: she settles the spec with the user, spawns sheep directly, and edits only when the user asks.

- `workflow-runtime/rules/shinobu-default.md`, rewritten **lean**:
  - **Line 1:** "If you are a subagent running from an agent file (`sheep-*`, `black-sheep-*`), ignore the rest of this file and follow your agent file."
  - **Opt-in kept:** addressed by name, this session becomes Shinobu. Read `workflow-runtime/agents/shinobu.md` once and follow it until `stop shinobu`. No Shinobu subagent, no `Host:` header.
  - **Ad-hoc:** the sheep list becomes `sheep-plan`, `sheep-red`, `sheep-green`, `sheep-refactor`, `sheep-build`, `sheep-review`, `sheep-ship`. `sheep-ship` needs an explicit yes when ad-hoc.
  - **Black sheep:** unchanged in spirit: outside the workflow, spawned by the main session only when the user asks.
  - **Worktrees:** unchanged.
- `workflow-runtime/agents/shinobu.md`, rewritten as the **playbook**:
  - **Edits:** no tool limits. In a task's worktree she edits only when the user asks, never taking over a sheep's work on her own, then appends `fix: <what> → <next step>` to `log.md` (rules in the design doc's "Shinobu can edit, when the user asks"). Outside a task, a normal chat.
  - **Start:** take project, slug and build mode (default `split`; `merged` if the user says so) from the user's words. Settle the spec with the user in conversation, reading the code with Read/Grep if needed. Then spawn plan with the settled spec.
  - **Continue:** find the worktree in `global-status.json`, read `log.md`, take the next step from its last line (rules in the design doc), spawn that sheep.
  - **Loop:** keep spawning until review passes, with no prompts in between. After each sheep, one short line to the user.
  - **Questions:** a sheep ending in `Questions:` → ask with AskUserQuestion → re-spawn the same sheep with the answers.
  - **Acceptance:** on `review: pass`, give the review summary and say `sync` ships it. On `sync`, spawn ship only if the last line is a pass; if the user says something changed outside, run review first.
  - **Caps:** a sheep that returns nothing useful is re-spawned once, then reported. After 3 review rounds, ask the user.
- `install_common.py`: adjust the substitutions for the new wording; run `python3 install.py` to regenerate `CLAUDE.md`, `GEMINI.md` and the Cursor rule.

**Done when:** `python3 install.py` and `python3 test.py` run clean (update the `rule_drift` smoke if it pins old wording); a fresh session in the workspace root answers `shinobu what's next` as Shinobu using Read only; a real sheep's transcript shows no `CLAUDE.md` content. The `archive_side_effects` smoke is dropped: it checked 1.0 wording in `shinobu.md`.

**Left undone:** the `agent`-setting Extra; Cursor and Antigravity checks. `README.md` and `docs/RUNTIME.md` still describe 1.0.

---

### Chunk 5: Sandbox smoke and Test Run 3 setup

**Goal:** one end-to-end pass per variant on a toy task, then the Test Run 3 environments. Runs alone: a fix may touch any chunk's files.

- **Sandbox:** a tiny Python package with a local bare remote, under `worktrees/` (gitignored), registered as `sandbox` with `run_all: python3 -m pytest -q`, `run_file: python3 -m pytest -q {test_file}`, `check: python3 -m pyflakes .` (or `true`), `test_file: tests/test_{slug}.py`.
- **Smoke:** in a new Claude Code session, `shinobu start sandbox <small task>` (split) and again `merged`, each through `sync` to done. Fix what breaks.
- **Test Run 3 setup**, jung **2.12 `analysis-queue`** from jung `5535804` (`main` just before 2.12 merged):
  - **Base branches** `tr3/base-direct`, `tr3/base-a`, `tr3/base-b` from `5535804`, pushed to jung's origin so each run's ship can integrate. **Stop and get the owner's yes before pushing.**
  - **Clones:** `projects/jung-tr3-a` and `projects/jung-tr3-b`, registered like `project-jung` with their own base branch; copy `.env` files from `projects/project-jung`, `pnpm install`. Don't touch `projects/project-jung` (it has uncommitted UI work).
  - The **direct** clone lives outside the Shinobu workspace (e.g. `~/repositories/jung-tr3-direct`), so it doesn't load Shinobu's `CLAUDE.md` from a parent folder.
  - **Slugs:** `analysis-queue-tr3a`, `analysis-queue-tr3b`.
  - **Baseline:** on each base, record `pnpm test:all`, `pnpm check`, `pnpm typecheck` results, so pre-existing red isn't blamed on a run.

**Done when:** both sandbox tasks complete `ship` (reported `ship: done`, merged on the sandbox `main`, worktree closed); Shinobu edited nothing she wasn't asked to (grep the transcript), and one fix requested after `review: pass` was logged and reviewed again before ship; the three clones sit on their bases with a recorded baseline.

---

### Chunk 6: Test Run 3

- **Bypass permissions** in all three sessions.
- **Same model** for all three sessions (`claude-sonnet-5-5`, as in Test Runs 1 and 2). Run them **one after another**, not side by side.
- **Prompts:** the same 2.12 sentence, quoted verbatim.
  - Direct, in its clone: "Do task 2.12 (docs/TASKS_02.md line 51) on `tr3/base-direct`. Commit and push when done."
  - B: `shinobu start jung-tr3-b 2.12 analysis-queue-tr3b`.
  - A: `shinobu start jung-tr3-a 2.12 analysis-queue-tr3a merged`.

  Answer Shinobu's spec questions, say `sync` at acceptance, nothing else.
- **Measure** with the `test-run` skill, all three sessions as subjects, into `docs/TEST_RUNS/TEST_RUN_4.md` (note: an untracked `docs/TEST_RUNS/TEST_RUN_3.md` already exists for the nicki vs Antigravity report — do not overwrite it; rename/commit it first if you prefer `CASE_1_TEST_3.md`). Compare active time, cost, spawns per sheep, stops, rework rounds, and quality requirement by requirement against 2.12 (real entry points, lint and typecheck, base green after merge, no outside rescue, whether Shinobu wrote anything herself).
- **Judge:** the fresh direct session is the baseline. Does B beat A on quality, and at what extra cost? Is either cheaper and better than 1.0's Test Run 2?

---

### Chunk 7: Unconstrained agents (runs before chunk 5)

**Goal:** no Shinobu file limits what an agent may do without a reason, so a run in bypass is never stopped by us. Design: "Permissions: run in bypass".

Runs alone, after 1–4: it touches files they own.

- **Sheep files:** no `tools`, `disallowedTools` or `permissionMode` in any 2.0 agent's frontmatter.
- **Cursor:** remove the `preToolUse` entry from `.cursor/hooks.json`, so `enforce-agent-tools.sh` and `agent-permissions.json` no longer apply. Leave both files as dead code.
- **Antigravity:** stop writing `tools` grants in `install_common.py` (`ANTIGRAVITY_TOOLS_BY_AGENT`, `ANTIGRAVITY_DEFAULT_SHEEP_TOOLS`). Antigravity is untested this round, so check only that the generated files are well-formed.
- **Prompts:** in the 2.0 agents and skills, including the parts of 1.0 skills they reference, drop approval prompts and command bans that serve no purpose. Keep the design's gates (`sync`, acceptance, conflicts, black-sheep consent), role boundaries, and bans on force-push and on destroying the user's uncommitted work.
- **The user's own settings:** don't edit them. List any deny or ask rule in `.claude/settings*.json` that matches a command the 2.0 pipeline runs, and give the list to the user.
- **Smokes:** `agent_tools` and `black_sheep` check the limits being removed. Drop only those checks, with a comment.
- **Docs:** remove the README and `install.py` lines saying hosts enforce per-agent tool limits.

**Done when:** `python3 install.py` and `python3 test.py` run clean; no 2.0 agent, generated Antigravity agent or active hook carries a tool limit; every approval left in a 2.0 prompt names the gate it serves. Chunk 5's sandbox runs, in bypass, then show no permission prompt or denial caused by a Shinobu file.

---

## Open questions

- **Pushing `tr3/*` to jung's origin** (chunk 5) needs the owner's yes at that point. Without it, the runs stop before integrate.

## Deferred cleanup (after Test Run 3)

- Delete the 1.0 runtime: `loop.py`, `routing.json`, `update-status.py` and `current-task-update`, `bootstrap-context.py`, `validate-harness-stdout.py`, fixtures, the dead sheep, their smokes, and `create-worktree.py`'s `status.json` scaffold.
- Teach `test-setup` the `run_file` and `check` keys.
- Rewrite `README.md`, `docs/RUNTIME.md`, `docs/WORKFLOW-DIAGRAMS.md`, `docs/SHINOBU.md` for 2.0.
- Hosts: Antigravity `inheritCustomizations`; Claude's `agent`-setting Extra.
- Delete Cursor's unused `enforce-agent-tools.sh` and `agent-permissions.json`.
