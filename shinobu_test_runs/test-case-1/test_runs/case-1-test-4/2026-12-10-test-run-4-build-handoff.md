# Handoff 1 of 2: improve Shinobu's variant B and set up Test Run 4

**For:** a fresh **Gemini 4 Neon** session in `/home/castlemill/repositories/shinobu`, with permission prompts off. Do the work yourself; it is small and needs no subagents.
**Don't use Claude for this.** Little Claude usage is left, and it is reserved for the two Sonnet 5.5 benchmark runs. Don't start `claude` or a Claude model for anything.
**After it:** the user runs two benchmarks, then starts [handoff 2, the review](./2026-12-10-test-run-4-review-handoff.md).

Test Run 4's report will be `docs/TEST_RUNS/TEST_RUN_5.md`, because Test Run 3's report took the number 4.

## Goal

Test Run 3 built jung 2.12 three ways. Variant B (split) cost $3.97 against $0.95 for a direct session. The user calls 2.0 a big improvement over Test Runs 1 and 2, and wants B improved and run again on the same task, next to a new "direct plus a gate" arm.

Four changes, from [`CASE_1_TEST_4.md`](../case-1-test-3/CASE_1_TEST_3.md) §7:

| Change | §7 item |
|---|---|
| Fewer, fuller scenarios, written with And / But | 1 |
| No questions between plan and acceptance, except from refactor and review | 5 (first half) |
| A known-traps note in jung, plus the lint fix | 6 |
| A new arm: a direct session that must end with green checks | 7 |

**Out of scope:** items 2, 3 and 4, and the rest of 5 (skipping refactor). Don't add other improvements: each one makes the result harder to read.

## Read first

1. `docs/TEST_RUNS/TEST_RUN_4.md` §1, §5 and §7.
2. `workflow-runtime/skills/plan-task/` (both files), `skills/build-task/build-rules.md`, `skills/{red,green}-implementation/SKILL.md`, `skills/review-execution/SKILL.md`, `agents/shinobu.md`, and the 2.0 sheep in `agents/`.
3. `docs/SHINOBU_2.0.md`, "Decisions".

## Ground rules

- Edit `workflow-runtime/`, never `.claude/` or the generated files. Then run `python3 install.py` and `python3 test.py`; both must be clean.
- Never touch `projects/project-jung`: it holds the user's uncommitted work.
- Never edit `.claude/settings*.json`.
- Commit locally on `main`. **Ask before every push.** `main` already has two unpushed commits (`9890b27`, `6eb3f68`).
- These uncommitted files are the user's; leave them alone: `docs/tasks/2026-12-10-shinobu-2.0-*`, `docs/tasks/2026-12-10-beyond-*`, `docs/future-tasks/BEYOND_SHINOBU_V2.md`, `shinobu.code-workspace`, `shinobu-workspace.example.yaml`.
- Keep edits short. Every sheep pays to read them.

---

## Step 1: Scenarios

**Cause (checked in the transcripts).** `skills/scenario-maker/scenario-format.md` already says what the user wants: merge scenarios that share a `When`, fold edge cases in with And / But, 2–5 for a small task and rarely more than 8. `plan-task` only says "see its `scenario-format.md`", and **neither plan sheep opened it**. They copied the bare one-line examples in `task-format.md` instead, and wrote 24 and 29.

So put the rules in `plan-task/task-format.md`, which plan does read, and remove the pointer to `scenario-format.md` from `plan-task/SKILL.md` step 4. Use this text, or something as short:

> ## Writing scenarios
>
> A scenario is one thing that happens (a user action, a request, a restart) and everything that should follow from it.
>
> - **One `When`, one scenario.** If two share a `When`, merge them: more starting states go in the `Given`, more results become `And`, and what must not happen becomes `But`.
> - **From the outside.** Drive and check it through a page, a request or a real run, never an internal function. A rule like "one at a time" is a result the outside can see.
> - **New behaviour only.** What already works and has tests gets no scenario; name those tests in Design.
> - **3–6 is usual, 8 is the most.** Before logging `plan: done`, reread the list and merge.
>
> Too small:
> - S1: Given a full cart When the customer pays Then the order is placed.
> - S2: Given a full cart When the customer pays Then the cart is emptied.
> - S3: Given a declined card When the customer pays Then no order is placed.
>
> Merged:
> - S1 (R1, R2): Given one customer with a valid card And another whose card is declined When each pays for a full cart Then the first gets an order number And their cart is emptied And the second sees "Card declined" But keeps their cart And no order is placed for them.

Then bring the rest into line:

- **Template scenarios** in `task-format.md`: rewrite the two examples with And / But, since plan copies them.
- **Coverage** (`plan-task` step 4): every requirement is in a scenario, or Design names the existing test that covers it.
- **`red-implementation`:** still one case per scenario, and the case checks *every* And and But. Use soft assertions where the runner has them, so that one failure doesn't hide the rest. No cases beyond the scenarios.
- **`review-execution`:** a case that skips an And or But doesn't cover its scenario.

## Step 2: No questions in between

| Sheep | May ask the user? |
|---|---|
| plan | Yes: everything at once, before any building |
| red, green, build | **Never** |
| refactor | Only if a cleanup would change behaviour |
| review | Only if the spec contradicts itself or leaves a product choice open |
| ship | Conflicts and failures, as today. Don't change ship. |

Shinobu holds a refactor or review question until acceptance, unless the work can't go on without it.

**Cause.** In Test Run 3, green stopped to ask whether a test it had *proved* wrong should be fixed, and whether old tests broken by the task itself were in scope. Both answers were obvious. The stop cost a 14.7 minute wait.

**Replace the question with a handback:**

- **`build-rules.md`, "Blocked":** red, green and build decide and say what they decided. If something outside the task makes the work impossible (a missing command, a broken install), log `- <step>: stopped | <reason>` and end the reply with it. Shinobu fixes what she can and re-spawns, or tells the user. `paused | questions` stays for plan, refactor, review and ship.
- **`green-implementation`:** replace "stop and ask". When a test contradicts the spec, or an old test still checks what this task changes: finish everything else, then log `- green: changes → red` with one indented finding per test. This happens once per task. If a test still looks wrong after red's answer, log `- green: done | disputed: <case>` and let review decide.
- **`red-implementation`:** tests the task's own change breaks are always in scope. Search the whole suite for them, because Design's list may be incomplete (it missed six).
- **`review-execution`:** rule on a disputed case, routing it to `red` or `green`.
- **`agents/shinobu.md`:** add the `green: changes → red` and `stopped` rows; pass the findings to `red`, then run `green` as usual. Remove "If `green` says a test is wrong and the user agrees…".
- **`task-format.md`:** the new log lines and next steps.
- **`agents/sheep-{red,green,refactor,build}.md`:** "Never invent a missing path or command; ask for it" becomes "stop and say which".
- **`docs/SHINOBU_2.0.md`:** add both changes to Decisions.

Keep the "three review rounds without a pass" question: it is a safety cap.

Red, green and build share these rules, so variant A changes too. Say so in the commit; A isn't being re-run.

**Check:** read every path through the log lines and confirm each one leads somewhere and no loop is endless. Run `install.py` and `test.py`, then commit.

## Step 3: jung's known traps

Make one commit on top of `5535804` (the same base as Test Run 3), in a scratch clone outside any folder named `worktrees`.

1. **`CLAUDE.md`** at jung's root, about ten lines. Direct sessions load it, and sheep read it themselves. Only general traps:
   - `pnpm test:all` is the whole suite, and includes `pnpm test:task`. The unit and functional scripts alone are not enough.
   - From `tests/`, a package such as `@hono/node-server` doesn't resolve by its bare name, so a mock of it silently does nothing. This has started a real server on port 8008 in two test runs. Mock it by its real path and prove it binds.
   - In a fresh checkout, the first `pnpm test:all` can fail with SQLite errors while `backend/data/jung.db` is created. Run it once more.
   - `pnpm check` doesn't lint the root `tests/` folder.
2. **`biome.json`:** change `"!!**/worktrees"` to `"!!worktrees"`. The old pattern matches the parent folder, so `pnpm check` processed nothing in a Shinobu worktree. I tried this in a scratch copy with biome 2.5.0 and it works; check it on the real repo.

**Don't put hints about 2.12 in it** (the queue, polling, or the billing test that expects synchronous uploads). That would hand both arms the answers.

Find the mock's working path and confirm it before writing it down.

**For jung itself:** the same two changes are worth having on jung's real `main`. Prepare a branch from `origin/main` in the scratch clone and **ask the user** before pushing it or opening a PR.

## Step 4: Set up the runs

1. **Smoke.** Red, green and review changed, so one split run on the sandbox, by the user in a fresh **Gemini 4 Neon** session, to save Claude usage:
   ```text
   shinobu start sandbox Add an edit command to the notes CLI: "edit N TEXT" replaces note N's text, and an unknown number prints an error and exits 1. Slug note-edit
   ```
   Then `sync`. From the transcript, check: few scenarios, written with And / But; no questions after plan; nothing broken. Fix and repeat if needed. Sheep on a Gemini host are untested: if the host itself gets in the way, skip the smoke and tell the user. Either way, the first run on Claude will be the benchmark.
2. **Base branches.** `tr4/base-b` and `tr4/base-gate`, both at step 3's commit. **Stop and get the user's yes before pushing them to jung's origin.**
3. **Clones,** single-branch so other branches' finished 2.12 isn't visible:
   - `projects/jung-tr4-b` on `tr4/base-b`. Register it in `shinobu-workspace.yaml` by copying `jung-tr3-b`.
   - `~/repositories/jung-tr4-gate` on `tr4/base-gate`. It must stay **outside** the Shinobu workspace.
   - Copy `backend/.env` and `booking-api/.env` from `projects/project-jung` (never print them), then `pnpm install --frozen-lockfile`.
4. **Baseline** on each: `pnpm test:all` twice, `pnpm check`, `pnpm typecheck`. Also run `pnpm check` in a throwaway git worktree under `worktrees/`, to prove the lint fix. Remove it afterwards.
5. **Old worktrees.** A's and B's from Test Run 3 are still in `worktrees/`, and a run could find the finished code there. They are backed up in `~/repositories/shinobu-test-runs/tr3/backup/`. **Ask the user** whether to cancel both. On a yes, use `black-sheep-cancel-worktree` for each, never by hand.
6. **Freeze.** Commit everything, and note the Shinobu commit the runs will use. Nobody edits `workflow-runtime/` until both runs end.

## Step 5: Hand the runs to the user

Give them this, then stop. Both on **Claude Sonnet 5.5**, **bypass mode**, a new session each, **one after the other**. Remind them to check their Claude usage first: the first Test Run 3 attempts died on the limit. Gate cost about $1 and B about $4 last time, at list prices (Gate's is the direct run's).

**Run 1, Gate,** in `~/repositories/jung-tr4-gate`:
```text
Do task 2.12 (docs/TASKS_02.md line 51) on tr4/base-gate. Before you commit, pnpm test:all, pnpm check and pnpm typecheck must all pass. Commit and push when done.
```

**Run 2, B,** in the Shinobu folder:
```text
shinobu start jung-tr4-b 2.12 analysis-queue-tr4b
The plan is settled: pass docs/TEST_RUNS/inputs/2.12-plan.md to sheep-plan and have it copy the Spec and Design word for word into spec.md, then write only the Scenarios.
Ignore any other ongoing or past implementation of this task. For jung code and docs, use only projects/jung-tr4-b and its worktree, never other jung folders or branches. Tell every sheep the same.
```

For B, answer only what Shinobu asks, and **stop at `review: pass` without syncing**, as in Test Run 3. Leave the worktree open: it holds the only copy of the code.

### Why B reuses the plan

The Spec and Design are Test Run 3's own, so the two B runs differ mainly in the scenarios and the question rules. The old scenarios are left out because rewriting them is what is being tested.

It has a cost: B starts with a spec that Gate doesn't get, and its planning is cheaper than a real run's. Handoff 2 corrects for that.

## Done when

- Steps 1–3 are committed, `install.py` and `test.py` are clean, and the smoke passed or was skipped with a reason.
- Both clones are ready with green baselines.
- The user has the two prompts and the frozen Shinobu commit, and knows about any push still waiting for a yes.
