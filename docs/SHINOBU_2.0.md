# Shinobu 2.0: flat Shinobu, fewer sheep, two build variants

Date: 2026-12-09  
Status: **plan**. 2.0 is built on `main`. Nothing here is built yet.  
Shinobu 1.0, the version Test Runs 1 and 2 measured, lives on the branch **`shinobu-1.0`**.  
Evidence: [`CASE_1_TEST_1_ANALYSIS.md`](../shinobu_test_runs/test-case-1/test_runs/case-1-test-1/CASE_1_TEST_1_ANALYSIS.md), [`CASE_1_TEST_2_ANALYSIS.md`](../shinobu_test_runs/test-case-1/test_runs/case-1-test-2/CASE_1_TEST_2_ANALYSIS.md). Step list it reshapes: [`NEXT_STEPS.md`](../shinobu_test_runs/test-case-1/NEXT_STEPS.md).

## Why

Test Runs 1 and 2 failed for two reasons that the step list in `NEXT_STEPS.md` only patches:

1. **Three tiers.** The parent spawns a fresh Shinobu subagent per message. Subagents can't spawn subagents, so `loop.py` starts a headless `claude -p` per red and green. That gives 62–75 cold starts per task at ~33k tokens each, $2.19 of Shinobu relays in TR2, and questions that go sheep → Shinobu → parent → user.
2. **One case at a time.** Red and green each saw one case. Nobody built the task's shape, and nobody ran the full suite where they could still fix it.

This redesign removes the middle tier and lets sheep work on every case at once. It plans **two build variants** so Test Run 3 can compare them.

---

## Shared core (both variants)

### Shinobu is the workflow, not a relay

- The session the user talks to runs Shinobu, through the host's instruction file. See "Where Shinobu runs".
- Shinobu spawns sheep directly with Task and asks the user directly (`AskUserQuestion`). No parent relay, no fresh Shinobu per message.
- **Two files are the state**, in `current-task/` in the worktree. `spec.md` is the contract: spec, scenarios, design notes. `log.md` is the record: Shinobu adds one line when each sheep finishes, and the last line says which step is next. No `status.json`, no `scenarios.json`, no JSON returns, and no `sheep-status`. See "spec.md and log.md".
- `loop.py` is retired: no per-case loop is left to drive. Shinobu edits directly only when the user asks (see "Shinobu can edit, when the user asks").

### Sheep

| Sheep | Job |
|---|---|
| **plan** | First runs `start-task/scripts/create-worktree.py` (pull, worktree, registry — honouring the registry's `default_branch` when that ref exists); on a retry plan reuses the worktree if it already exists. Then, inside that worktree, it yields `spec.md`: the spec Shinobu settled with the user, the scenarios, and short design notes (owning modules, changed contracts, affected callers and tests). Never edits project code or runs git commits/pushes. |
| *build* | **Variant A or B, below.** The only sheep that write project code or tests. No git commits, merges, or pushes. |
| **review** | Fresh context, never the builder. Read-only on project code (never edits source or tests). Checks `run_all` + `check`, the diff against the spec and scenarios in `spec.md`, and one user-visible path through the real entry point. Categorizes findings by severity (`blocking`, `major`, `minor`, `nit`) and returns its verdict, which Shinobu logs. `blocking` and `major` findings go back to the build side (`build` in A; `red` or `green` in B), not to the user; `minor` and `nit` are non-blocking suggestions. On a pass, Shinobu asks the user to approve with `sync`. |
| **ship** | Owns all git operations after acceptance. See "Sync is the approval". |

### Acceptance gates sync; sync is the approval

- **Acceptance is required for sync.** Shinobu refuses `sync` unless the last line of `log.md` is a review pass. If the user says something changed outside the pipeline, Shinobu runs review again first.
- **No consent prompt.** When the user says `sync` on an accepted task, that is the approval.
- After that, nothing asks again: archive `spec.md` + `log.md` → mark the task Done (if `Source:` names a task row) → commit → merge `origin/<base>` → `run_all` + `check` → push → integrate → close.
- Ship stops only on a real failure: a conflict, or red after the merge. It reports and waits; it doesn't push red.

### Gates every build sheep gets

- A `check` command (lint + typecheck) in the project's `test:` block.
- One automatic retry on a failure that looks like a flake, before calling anything red.
- Tests go through real entry points (`App`, real module paths), assert visible state for visual clauses, and prove that mocks bind.

### spec.md and log.md

Two Markdown files per task, in `current-task/` in the worktree, split by purpose: **the contract** and **the record**. Each project gets the same shape.

**`spec.md`: the contract.** Plan writes it. Red, green, build and review read all of it (green as context: it still builds what the tests ask for; review after a first look at the code). Refactor never does: it works from the tests and the code. After plan, nobody changes it, with one exception: red may append a missing scenario at the end of Scenarios.

```markdown
# <task title>
Project: <project> · Slug: <slug> · Base: <branch> · Build: split | merged
Source: <task row, if the user named one>

## Overview
What changes for the user and why. What stays the same. Defaults plan picked.

## Scenarios
- S1: Given … When … Then …
  - <edge case> → <what happens>
  - Tests to update: <test file>: <what changes>; …
- S2: …
  - Tests to update: none found
```

It says what the app does, not how to build it: no file names outside `Tests to update`.

**`log.md`: the record.** Append-only, one line per finished step, plus review's findings. Only Shinobu writes it, from the `Result:` line each sheep ends its reply with. Review and ship read it. Build sheep don't: Shinobu passes each one the findings routed to it when she spawns it.

```markdown
- plan: done
- red: done | 6 cases, 1 already passing
- green: done
- refactor: done
- review: changes → green
  - [blocking] <one line per finding>
  - [major] <one line per finding>
- green: done | fixed review findings
- refactor: done
- review: pass
  - [minor] <optional non-blocking suggestion>
  - [nit] <optional non-blocking suggestion>
```

- **Next step** is read off the last log line:
  - `plan` → `red` (split) or `build` (merged)
  - Variant B (`split`): `red` → `green` → `refactor` → `review` (always, including in rework)
  - Variant A (`merged`): `build` → `review` (no `green` or separate `refactor` sheep)
  - `review: changes → x` → `x` (`build` in A; `red` or `green` in B)
  - `fix: … → x` → `x`
  - `review: pass` → wait for `sync`
- A direct fix by Shinobu appends `fix: <what> → <next step>` (see "Shinobu can edit, when the user asks").
- A sheep that stops on questions returns `<step>: paused | questions`. Its answers come back in the re-spawn, and it resumes from the files.
- Ship copies both files (`spec.md` as what was built, `log.md` through `review: pass` as how it went) into the project's `docs/archive/<slug>/` before committing, and reports `ship: done | merged to <base>` in its prose return before closing the worktree.

---

### Context every build sheep gets

In both variants, red, green and build get the **whole `spec.md`**; for green that is context, and the tests decide what it builds. Refactor gets only the code and tests. No sheep sees only its own case.

## Variant A: one build sheep

Identical to Variant B except for the build: same plan, same review, same acceptance gate, same ship.

```
plan → build → review ⇄ build → acceptance → (user: sync) → ship
```

- **build** reads all of `spec.md`, and **picks its own batches**, with the same freedom red has in B (no size or `When` guardrail).
- Per batch: write the cases, show each one failing for the right reason, implement, run the batch.
- After the last batch: `run_all` + `check`, fix regressions, then tidy (implementation first, then tests cosmetically).
- **Spawns per task:** about 4 (plan, build, review, ship), plus one build per review round.
- **Gives up:** an independent test author. The only independent eyes are review.

## Variant B: split red / green / refactor

```
plan → red → green → refactor → review ⇄ (green | red) → acceptance → (user: sync) → ship
```

- **red: all tests.** Writes one lean functional case per scenario, titled with its Gherkin sentence, with edge cases as rows inside. It proves each case fails for the right reason, reports any case that already passes, and lists which test checks each requirement and which existing tests the change affects. It never touches implementation.
- **green: all implementation.** Makes all cases pass with the simplest code, working from the tests with `spec.md` as context, then `run_all` + `check` until clean. It may not edit test files.
- **refactor: one agent, two passes, in order.**
  1. Implementation: simplify, de-duplicate, modularize. Behavior frozen.
  2. Tests: cosmetic, abstraction, modularity only (shared helpers, fixtures, naming, file layout). **No behavioral change:** case strings, inputs and assertions keep their meaning. It stops if a test change would change what is checked.
  It runs `run_all` + `check` after each pass.
- **Review findings:** `blocking` and `major` findings trigger rework (`minor` and `nit` are non-blocking suggestions). A missing or wrong test goes to `red` (`red → green → refactor → review`). An implementation bug goes to `green` (`green → refactor → review`).
- **Spawns per task:** about 6 (plan, red, green, refactor, review, ship), plus 1–2 per review round.
- **Keeps:** tests written by an agent that hasn't seen the implementation.

## A vs B at a glance

| | A: one build | B: red / green / refactor |
|---|---|---|
| Spawns (no rework) | ~4 | ~6 |
| Test independence | none (review only) | red never sees code |
| Design coherence | one context holds tests + code | green sees all cases at once |
| Rework routing | always build | red or green by finding |
| Risk | builder writes tests that fit its code | handoffs lose context; red guesses APIs before they exist |

Both drop TR2's worst cost centres: per-case cold starts, per-message Shinobu, status subagents and consent loops.

---

## How to plan both

1. **Build the shared core once:** flat Shinobu, `plan` (calling `create-worktree.py`), `review`, `ship`, `spec.md` and `log.md` as the only state, `check` and flake retry.
2. **Add `build_mode: merged | split`** to the routing (per task, **default `split`**). Variant B reuses the existing red, green and refactor skills, rewritten for all cases at once. Variant A is a new `build` skill composed from the same instructions.
3. **Test Run 3:** same jung task and model, three runs: direct session, Shinobu A, Shinobu B. Judge against the Stage 4 criteria in `NEXT_STEPS.md`.

### What this replaces in `NEXT_STEPS.md`

| Step | Fate |
|---|---|
| 1 status script | Gone: `log.md` replaces status |
| 2 cold starts | Gone: no `claude -p`, `loop.py` retired |
| 3 Light Track | Dropped: one shape, plan decides how many cases |
| 4 design step | Inside `plan` |
| 5 coverage map | Review checks the diff against the spec in `spec.md` |
| 6 `run_all` + check in the loop | Green (B) / build (A) |
| 7 `loop.py reopen` | Not needed: review routes findings to red or green |
| 8 real entry points | Build-sheep gates |
| 9 post-merge gate | Ship + re-review on tree change |
| 10 refactor scope + retry | Refactor runs `run_all` + `check`, with retry |
| 11 spec default-first | Inside `plan` |
| 12 verify claims; consent | Sync is the approval |
| 13 archive records | Ship archives `spec.md` and `log.md`, verdicts included |
| 14 Test Run 3 | Unchanged, now three-way |

---

## Moving from 1.0

1.0 is frozen on the branch `shinobu-1.0`: code, docs and Test Runs 1–2. 2.0 artifacts differ (`spec.md` and `log.md` replace `status.json`, the spec JSON and `scenarios.json`; no `loop.py`), and nothing is migrated.

## Settled rows this reopens

From [`SHINOBU_NEXT_STEPS.md`](SHINOBU_NEXT_STEPS.md): Artifacts, Cases, Spec, Invocation, Consent, Red (one case), Final refactors (two serial sheep → one agent, two passes), Cursor (`scenarios.json` `done` flags), Loop, Loop implementation, Lifecycle sheep (`sheep-status`), and the project `CLAUDE.md` rule "fresh `shinobu` subagent per message".

## Decisions (2026-12-09/10)

1. **Build context:** red and green (and build in A) get the whole `spec.md`; green uses it as context and builds what the tests ask for. Refactor gets only the code and tests (2026-12-11, after Test Run 5).
2. **Variant A** differs from B only in the build. Review stays, batching has B's freedom, and acceptance is required before sync.
3. **Cost target:** the direct-session figure is a comparison point, not the goal. The goal is to cut cost while raising quality as far as possible. Today the workflow fails on both.
4. **Default `build_mode`: `split` (Variant B).** Hypothesis: B gives better quality at a higher cost in tokens. Test Run 3 tests this once both are built.
5. **Where Shinobu runs: in the host's instruction file, the same way on every host.** See below.
6. **`loop.py` is retired.** With one red for all tests and one green for all implementation, there is no per-case loop to drive. Shinobu 1.0, `loop.py` included, stays on the `shinobu-1.0` branch.
7. **`start` folds into `plan`.** Plan runs the existing `create-worktree.py` first, so the pipeline saves a spawn. The saving is the spawn, not the script. If plan pauses, it resumes inside the worktree it made. If it fails early, the empty worktree is reused on retry, or removed by `black-sheep-cancel-worktree`.
8. **`spec.md` and `log.md` are the only state** (2026-12-10). The contract and the record are separate files: nobody edits the contract after plan, and the log is append-only. No status file, no JSON artifacts, no JSON returns, no per-step commits. The last log line is where the task stands. The diff is the proof.
9. **The spec is settled in conversation.** Shinobu, in the main session, asks the user the product questions herself. Plan writes the result into `spec.md`. If plan finds a new question while reading the code, it returns it and Shinobu asks.
10. **Sheep answer in short prose.** A blocked sheep ends with a `Questions:` heading; Shinobu asks the user and re-spawns the same sheep with the answers.
11. **Black sheep stay outside the workflow.** The main session spawns one only when the user asks, never as a pipeline step. That holds when the main session is Shinobu.
12. **Test Run 3 runs on jung 2.12 `analysis-queue`.**
13. **Shinobu may edit** (2026-12-10; replaces "Shinobu has no write tools"). Only when the user asks, and an edit in a task's worktree is logged so it goes through review.
14. **Bypass permissions is the recommended way to run** (2026-12-10), and Shinobu adds no permission limits of her own. See "Permissions: run in bypass".
15. **Fewer, fuller scenarios in `task-format.md`** (2026-12-10, after Test Run 3). Plan merges scenarios that share a `When` using `And` / `But`, writes scenarios for new user-visible behaviour only (existing coverage is named in Design), and targets 3–6 scenarios (8 at most). Red writes one case per scenario checking every `And` and `But` (with soft assertions where supported) and no extra cases; review rejects a case that skips one.
16. **No questions between plan and acceptance, except refactor and review** (2026-12-10, after Test Run 3; refines 10). Red, green and build never ask the user; environment blockers log `<step>: stopped | <reason>`. Existing tests broken by the task's change are always in red's scope. When green finds a wrong or stale test, it logs `green: changes → red` once per task (and `green: done | disputed: <case>` for review to rule on if still wrong after red's reply). Refactor asks only if a cleanup would change behaviour, and review only on a spec contradiction or open product choice; Shinobu holds either until acceptance unless work cannot continue.
17. **Short plan with tests to update** (2026-12-11, after the short-plan red replay). `spec.md` is an Overview and Gherkin scenarios, with no requirement ids, Design section or implementation notes. Each scenario ends with a `Tests to update` row, or `none found`, from plan's search of every test. Red treats that row as a start and searches again. Review checks every changed old test against the scenarios. See [SHORT_PLAN_REPLAY.md](../shinobu_test_runs/test-case-1/test_runs/case-1-test-6/SHORT_PLAN_REPLAY.md).

## Where Shinobu runs

### Primary: the instruction file, the same way on every host

- Shinobu is the main session's instruction file, rendered by `install.py` from one source in `workflow-runtime/`.
- Keep that file **lean**: who Shinobu is, the routing rule, and a pointer to the playbook (`workflow-runtime/agents/shinobu.md`). The main session reads the playbook when a pipeline starts. Every subagent that inherits the instruction file then pays only for the lean part.
- Its first line tells a sheep to ignore the rest and follow its own agent file. This is a backstop on every host. It doesn't save tokens, but it stops role confusion.
- The main session spawns sheep with the host's own subagent tool.

### Hosts

| | Claude Code | Antigravity | Cursor |
|---|---|---|---|
| Instruction file | `CLAUDE.md` (also `CLAUDE.local.md`, parents up the tree) | `AGENTS.md` or `GEMINI.md` at the root or in `.agents/`, plus `.agents/rules/*.md` (frontmatter `trigger`: `always_on`, `model_decision`, `glob`, `manual`). Read in the workspace folder and its parents up to the repo root. Limits: 24 KB per file, 20k tokens in total. | `.cursor/rules/*.mdc` (today: `shinobu-default.mdc`) |
| Sheep definitions | `.claude/agents/*.md` | `.agents/agents/<name>.md` (global: `~/.gemini/config/agents/`) | `.cursor/agents/*.md` |
| How sheep are spawned | Task / Agent tool | `invoke_subagent`, nested up to 10 levels | Task tool; the agent also delegates on its own |
| Sheep frontmatter | `name`, `description`, `tools`, `model`, `omitClaudeMd`, … | `name`, `description`, `tools`, `mainAgent`, `subagent`, `model` (`inherit`, `flash`, `pro`), `commandExecutionPolicy`, `mcpServers`, `skills`, `plugins` | `name`, `description`, `model`, `readonly`, `is_background` |
| Does the instruction file reach sheep? | **Yes** by default (docs) | **Yes**: workspace rules (`GEMINI.md`) injected under `<user_rules>` (undocumented in official docs; **empirically confirmed 2026-12-10** on a `research` subagent) | **Unconfirmed**: the docs say subagents start clean; forum reports say rules often don't reach them |
| Keeping sheep clean | **`omitClaudeMd: true`**. Needs v2.1.271+ (installed: 2.1.337). **Tested 2026-12-10:** the main session and a plain subagent saw a CLAUDE.md marker, the `omitClaudeMd` subagent did not. | `inheritCustomizations: false` (forum; not in the official frontmatter table). It also strips the skills list and the subagent registry. Leaf sheep don't need the registry; whether they still find their skills by path is **to verify**. | **To verify** on a real run |
| Sheep tool limits | `tools` list | `tools` list (e.g. `read_file`, `edit_file`, `write_file`, `run_command`). A misspelled name may hang the subagent. | `readonly: true` (no edits, no state-changing shell); reported broken for plugin-shipped agents, works in `.cursor/agents/` |
| Hooks that can block a tool | `PreToolUse` (deny). Input carries `agent_type` inside a subagent or under `--agent`; it is absent in a plain main session. | `PreToolUse` with `decision: "deny"`, in `.agents/hooks.json`. Input has no agent field; `conversationId` *may* tell subagents apart (inference). | `preToolUse` in `.cursor/hooks.json` (today: `enforce-agent-tools.sh`, keyed on `subagent_type` / `agent_type`). Forum reports say some hooks stop firing between versions. |
| Main-agent mode (see Extra) | `agent` setting / `--agent` | `mainAgent: true` agent, picked in the CLI `/agents` panel or with `--agent`; the app's picker isn't documented | None known |
| Headless | `claude -p` | `agy -p` (`--print`), with `--agent` and `--output-format` | `cursor-agent -p` |

### Shinobu can edit, when the user asks

Shinobu has no tool limits: no hook, no restricted tool list. A ban would make every one-line fix a cold start, and would block edits in ordinary chats in the same folder too.

- **Outside a task:** a normal chat, no extra rules.
- **In a task's worktree:** she edits only when the user asks her to. She never takes over a sheep's work on her own; findings and failures still go to sheep.
- **After an edit in a worktree:** she appends `fix: <what> → <next step>` to `log.md`. The next step is the one that was already due, or `review` if the last line was a review pass or the fix settles review's findings. Several small fixes can share one line and one review.

Ship refuses unless the last log line is a review pass, so a logged fix can't ship unreviewed. The gap is a fix she forgets to log after a pass. Accepted for now: Test Run 3's transcripts show whether it happens, and a hook is added only if it does.

### Permissions: run in bypass

**Shinobu 2.0 recommends bypass permissions, for Shinobu and every sheep.** Permission blocks stopped two of nicki's last three runs mid-step, while Test Runs 1–2, run in bypass, recorded none.

- **The user turns it on.** On Claude Code, sheep inherit bypass from the main session, so no per-sheep setting is needed. Shinobu and `install.py` never change the user's permission settings. How to: `README.md`, "Turn on bypass permissions".
- **Role boundaries (bare minimum, sheep only):** Shinobu stays unrestrained and self-limits as an orchestrator (she edits in a worktree only when the user asks, never taking over a sheep's job). Sheep stay in their lane by clear role boundaries — `plan` creates the worktree and writes `spec.md`/`log.md` only; `build` (A) or `red`/`green`/`refactor` (B) handle code and tests; `review` is read-only on project code and only logs categorized suggestions (`blocking`, `major`, `minor`, `nit`); `ship` owns git. No host-level tool hooks or permission walls that block the pipeline.
- **What still stops a run:** the design's own gates (product questions, `sync`, conflicts), the user's deny and ask rules, and the host's own checks, such as Claude Code's on dangerous `rm`.
- **The risk:** a worktree is not a sandbox. The README says so next to the recommendation: prefer a container or VM, and back up real data.

### Extra: a main-agent mode

Build this after the primary path works. It replaces the instruction file with a real agent definition for the main session. It is not needed to limit her tools.

**Claude Code: the `agent` setting.**
- **Turn it on:** `"agent": "shinobu"` in the folder's `.claude/settings.local.json`, so it stays personal and untracked. Use `.claude/settings.json` if the whole team should get it. `claude --agent shinobu` does the same for one session and overrides the setting.
- **What changes:**
  - The agent's prompt replaces Claude Code's default system prompt.
  - Its `tools` and `model` apply to the main session.
  - Leave `tools` out, so she keeps every tool. If a list is ever set, it must include `Agent`, or she can't spawn sheep. `Agent(sheep-red, …)` can allow-list exactly which sheep it may spawn; that syntax only works for a main session started this way.
  - `initialPrompt` is auto-submitted as the first turn. It could run a "where are we?" read of `log.md`.
- **What stays the same:**
  - CLAUDE.md still loads. `omitClaudeMd` is ignored for the main session. Keep the lean CLAUDE.md as a pointer, or make it empty for this folder.
  - The startup header shows `@shinobu`.
- **Tested 2026-12-09/10** with a throwaway `probe` agent whose tools were Read and Glob, in the CLI and the desktop app. Both answered as the probe with only those tools. The probe folder has since been removed.

**Antigravity: a `mainAgent` custom agent.**
- **Turn it on:** `.agents/agents/shinobu.md` with `mainAgent: true` (the default), `subagent: false`, and no restrictive `tools` list. Pick it in the CLI `/agents` panel, or with `agy --agent shinobu`.
- **Unknowns:**
  - Whether the app can pick a main agent. Not documented.

**Cursor:** no documented way to make a custom agent the main chat agent. Stay on the instruction file.
