# Shinobu 2.0: flat Shinobu, fewer sheep, two build variants

Date: 2026-12-09  
Status: **plan**. 2.0 is built on `main`. Nothing here is built yet.  
Shinobu 1.0, the version Test Runs 1 and 2 measured, lives on the branch **`shinobu-1.0`**.  
Evidence: [`TEST_RUN_1_ANALYSIS.md`](TEST_RUNS/TEST_RUN_1_ANALYSIS.md), [`TEST_RUN_2_ANALYSIS.md`](TEST_RUNS/TEST_RUN_2_ANALYSIS.md). Step list it reshapes: [`NEXT_STEPS.md`](TEST_RUNS/NEXT_STEPS.md).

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
- **Two files are the state**, in `current-task/` in the worktree. `spec.md` is the contract: spec, scenarios, design notes. `log.md` is the record: each sheep appends one line when it finishes, and the last line says which step is next. No `status.json`, no `scenarios.json`, no JSON returns, and no `sheep-status`. See "spec.md and log.md".
- `loop.py` is retired: no per-case loop is left to drive. Shinobu herself has no write tools (see "Shinobu needs no write tools at all").

### Sheep

| Sheep | Job |
|---|---|
| **plan** | First runs the existing `start-task/scripts/create-worktree.py`: pull, worktree, registry. That is 1.0's script, kept as is; on a retry plan reuses the worktree if it already exists. Then, inside the worktree, it writes `spec.md`: the spec Shinobu settled with the user, the scenarios, and short design notes (owning modules, changed contracts, affected callers and tests). |
| *build* | **Variant A or B, below.** |
| **review** | Fresh context, never the builder. Checks `run_all` + `check`, the diff against the spec and scenarios in `spec.md`, and one user-visible path through the real entry point. It appends its verdict to `log.md`. Findings go back to the build side, not to the user. On a pass, Shinobu asks the user to approve with `sync`. |
| **ship** | See "Sync is the approval". |

### Acceptance gates sync; sync is the approval

- **Acceptance is required for sync.** Shinobu refuses `sync` unless the last line of `log.md` is a review pass. If the user says something changed outside the pipeline, Shinobu runs review again first.
- **No consent prompt.** When the user says `sync` on an accepted task, that is the approval.
- After that, nothing asks again: commit (archive included) → merge `origin/<base>` → `run_all` + `check` → push → integrate → mark the task Done → close.
- Ship stops only on a real failure: a conflict, or red after the merge. It reports and waits; it doesn't push red.

### Gates every build sheep gets

- A `check` command (lint + typecheck) in the project's `test:` block.
- One automatic retry on a failure that looks like a flake, before calling anything red.
- Tests go through real entry points (`App`, real module paths), assert visible state for visual clauses, and prove that mocks bind.

### spec.md and log.md

Two Markdown files per task, in `current-task/` in the worktree, split by purpose: **the contract** and **the record**. Each project gets the same shape.

**`spec.md`: the contract.** Plan writes it. Every sheep reads all of it, green and refactor included: the tests say *what* must pass, but the spec and design say *why* and what shape to build. After plan, nobody changes it, with one exception: in rework, red may append new scenarios at the end of Scenarios.

```markdown
# <task title>
Project: <project> · Slug: <slug> · Base: <branch> · Build: split | merged
Source: <task row, if the user named one>

## Spec
What and why, in a few lines. Requirements as a short list (R1, R2, …). Defaults plan picked.

## Scenarios
- S1 (R1): Given … When … Then …
- S2 (R1, R2): …

## Design
Owning modules, changed contracts, callers and existing tests affected.
```

**`log.md`: the record.** Append-only, one line per finished step, plus review's findings. Shinobu, review and ship read it. Build sheep don't: Shinobu passes each one the findings routed to it when she spawns it.

```markdown
- plan: done
- red: done | 6 cases, 1 already passing
- green: done
- refactor: done
- review: changes → green
  - <one line per finding>
- green: done | fixed review findings
- review: pass
- ship: done | merged to main
```

- **Next step** is read off the last log line: plan → red (split) or build (merged); red → green; green → refactor, or → review in rework; refactor → review; build → review; review `changes → x` → x; review `pass` → wait for `sync`; ship → done.
- A sheep that stops on questions appends `<step>: paused | questions`. Its answers come back in the re-spawn, and it resumes from the files.
- Ship copies both files into the project's `docs/archive/<slug>/`: `spec.md` as what was built, `log.md` as how it went.

---

### Context every build sheep gets

In both variants, every build-side sheep (red, green, refactor, build) gets the **full spec, all scenarios and the design notes**. No sheep sees only its own case.

## Variant A: one build sheep

Identical to Variant B except for the build: same plan, same review, same acceptance gate, same ship.

```
plan → build → review ⇄ build → acceptance → (user: sync) → ship
```

- **build** reads the design notes and all scenarios, and **picks its own batches**, with the same freedom red has in B (no size or `When` guardrail).
- Per batch: write the cases, show each one failing for the right reason, implement, run the batch.
- After the last batch: `run_all` + `check`, fix regressions, then tidy (implementation first, then tests cosmetically).
- **Spawns per task:** about 4 (plan, build, review, ship), plus one build per review round.
- **Gives up:** an independent test author. The only independent eyes are review.

## Variant B: split red / green / refactor

```
plan → red → green → refactor → review ⇄ (green | red) → acceptance → (user: sync) → ship
```

- **red: all tests.** Writes a case for every scenario into the test file, grouped as it sees fit. It proves each case fails for the right reason, and reports any case that already passes. It never touches implementation.
- **green: all implementation.** Builds toward the design notes until all cases pass, then `run_all` + `check` until clean. It may not edit test files or `spec.md`.
- **refactor: one agent, two passes, in order.**
  1. Implementation: simplify, de-duplicate, modularize. Behavior frozen.
  2. Tests: cosmetic, abstraction, modularity only (shared helpers, fixtures, naming, file layout). **No behavioral change:** case strings, inputs and assertions keep their meaning. It stops if a test change would change what is checked.
  It runs `run_all` + `check` after each pass.
- **Review findings:** a missing or wrong test goes to red. An implementation bug goes to green. Then refactor runs again only if green changed code.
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

1. **Build context:** red, green and refactor (and build in A) get the full spec, all scenarios and the design notes.
2. **Variant A** differs from B only in the build. Review stays, batching has B's freedom, and acceptance is required before sync.
3. **Cost target:** the direct-session figure is a comparison point, not the goal. The goal is to cut cost while raising quality as far as possible. Today the workflow fails on both.
4. **Default `build_mode`: `split` (Variant B).** Hypothesis: B gives better quality at a higher cost in tokens. Test Run 3 tests this once both are built.
5. **Where Shinobu runs: in the host's instruction file, the same way on every host.** See below.
6. **`loop.py` is retired.** With one red for all tests and one green for all implementation, there is no per-case loop to drive. Shinobu 1.0, `loop.py` included, stays on the `shinobu-1.0` branch.
7. **`start` folds into `plan`.** Plan runs the existing `create-worktree.py` first, so Shinobu needs no shell and the pipeline saves a spawn. The saving is the spawn, not the script. If plan pauses, it resumes inside the worktree it made. If it fails early, the empty worktree is reused on retry, or removed by `black-sheep-cancel-worktree`.
8. **`spec.md` and `log.md` are the only state** (2026-12-10). The contract and the record are separate files: nobody edits the contract after plan, and the log is append-only. No status file, no JSON artifacts, no JSON returns, no per-step commits. The last log line is where the task stands. The diff is the proof.
9. **The spec is settled in conversation.** Shinobu, in the main session, asks the user the product questions herself. Plan writes the result into `spec.md`. If plan finds a new question while reading the code, it returns it and Shinobu asks.
10. **Sheep answer in short prose.** A blocked sheep ends with a `Questions:` heading; Shinobu asks the user and re-spawns the same sheep with the answers.
11. **Black sheep stay outside the workflow.** The main session spawns one only when the user asks, never as a pipeline step. That holds when the main session is Shinobu.
12. **Test Run 3 runs on jung 2.12 `analysis-queue`.**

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
| Does the instruction file reach sheep? | **Yes** by default (docs) | **Yes**: workspace rules injected under `<user_rules>` (forum report, Nov 2026; the docs don't say) | **Unconfirmed**: the docs say subagents start clean; forum reports say rules often don't reach them |
| Keeping sheep clean | **`omitClaudeMd: true`**. Needs v2.1.271+ (installed: 2.1.337). **Tested 2026-12-10:** the main session and a plain subagent saw a CLAUDE.md marker, the `omitClaudeMd` subagent did not. | `inheritCustomizations: false` (forum; not in the official frontmatter table). It also strips the skills list and the subagent registry. Leaf sheep don't need the registry; whether they still find their skills by path is **to verify**. | **To verify** on a real run |
| Sheep tool limits | `tools` list | `tools` list (e.g. `read_file`, `edit_file`, `write_file`, `run_command`). A misspelled name may hang the subagent. | `readonly: true` (no edits, no state-changing shell); reported broken for plugin-shipped agents, works in `.cursor/agents/` |
| Hooks that can block a tool | `PreToolUse` (deny). Input carries `agent_type` inside a subagent or under `--agent`; it is absent in a plain main session. | `PreToolUse` with `decision: "deny"`, in `.agents/hooks.json`. Input has no agent field; `conversationId` *may* tell subagents apart (inference). | `preToolUse` in `.cursor/hooks.json` (today: `enforce-agent-tools.sh`, keyed on `subagent_type` / `agent_type`). Forum reports say some hooks stop firing between versions. |
| Main-agent mode (see Extra) | `agent` setting / `--agent` | `mainAgent: true` agent, picked in the CLI `/agents` panel or with `--agent`; the app's picker isn't documented | None known |
| Headless | `claude -p` | `agy -p` (`--print`), with `--agent` and `--output-format` | `cursor-agent -p` |

### Shinobu needs no write tools at all

With `loop.py` gone, Shinobu only reads state, spawns sheep and asks the user:
- **Her tools:** Read, Grep, Glob, the subagent tool, and the ask-the-user tool. No Edit, no Write, no shell.
- **Everything that writes is a sheep.**
  - plan runs `create-worktree.py` (pull, worktree, registry) before anything else.
  - Each sheep appends its line to `log.md` before it returns.
  - ship refuses unless the last log line is a review pass.
- **Done flags go too.** A case is done when its test passes; review checks that.

Without a shell, there is no Bash hole: limiting her tools closes the gap completely.

### Gap: limiting Shinobu's tools

An instruction file can't remove tools. Without a limit, Shinobu could do the repair work herself, as the parent and outside agents did unrecorded in TR2. Each host needs its own mechanism:

| Host | Without the Extra | With the Extra |
|---|---|---|
| Claude | A `PreToolUse` hook that denies Edit, Write, NotebookEdit and Bash when `agent_type` is absent, i.e. in the main session. Docs-based, untested. | **Closed.** The agent's `tools` list holds only the tools above. |
| Antigravity | A `PreToolUse` deny hook. It can't tell Shinobu from a sheep without an agent field, so it's unreliable. | **Likely closed**, through a `mainAgent` agent with a `tools` list. Documented for the CLI; to verify in the app. |
| Cursor | **Open today.** `enforce-agent-tools.sh` only limits calls that carry a subagent name, and the main chat carries none, so it is allowed everything. Fix: invert it, so a call with no agent name gets Shinobu's limits. | No main-agent mode known; the inverted hook is the only route. |

**Catch with any folder-wide limit:** it applies to every session in that folder, including sessions that develop Shinobu itself. Develop Shinobu in a worktree under `worktrees/shinobu-<branch>`, which then needs its own settings without the limit, or give the hook an explicit bypass (e.g. an environment variable).

### Extra: a main-agent mode

Build this after the primary path works. It replaces "instructions plus a hook" with a real agent definition for the main session.

**Claude Code: the `agent` setting.**
- **Turn it on:** `"agent": "shinobu"` in the folder's `.claude/settings.local.json`, so it stays personal and untracked. Use `.claude/settings.json` if the whole team should get it. `claude --agent shinobu` does the same for one session and overrides the setting.
- **What changes:**
  - The agent's prompt replaces Claude Code's default system prompt.
  - Its `tools` and `model` apply to the main session.
  - Leaving `Agent` out of `tools` would stop it spawning sheep, so keep it in. `Agent(sheep-red, …)` can allow-list exactly which sheep it may spawn; that syntax only works for a main session started this way.
  - `initialPrompt` is auto-submitted as the first turn. It could run a "where are we?" read of `log.md`.
- **What stays the same:**
  - CLAUDE.md still loads. `omitClaudeMd` is ignored for the main session. Keep the lean CLAUDE.md as a pointer, or make it empty for this folder.
  - The startup header shows `@shinobu`.
- **Tested 2026-12-09/10** with a throwaway `probe` agent whose tools were Read and Glob, in the CLI and the desktop app. Both answered as the probe with only those tools. The probe folder has since been removed.

**Antigravity: a `mainAgent` custom agent.**
- **Turn it on:** `.agents/agents/shinobu.md` with `mainAgent: true` (the default), `subagent: false`, and a `tools` list without `edit_file`, `write_file` and `run_command`. Pick it in the CLI `/agents` panel, or with `agy --agent shinobu`.
- **Unknowns:**
  - Whether the app can pick a main agent. Not documented.
  - Whether `invoke_subagent` must be listed in `tools` for it to spawn sheep. To verify.

**Cursor:** no documented way to make a custom agent the main chat agent. Stay on the instruction file plus the inverted `enforce-agent-tools.sh`.
