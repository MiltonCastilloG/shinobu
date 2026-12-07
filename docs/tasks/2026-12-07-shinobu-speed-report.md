# Shinobu speed report: task 2.12 `analysis-queue` (project-jung)

Date: 2026-12-07. Investigation only; nothing in Shinobu, the project or the live task was changed.
All log times below are UTC as written in the JSONL (local time = UTC+1).

## 1. Summary

- **The hours are human waits, not machine work.** Wall time 00:33 → 11:03 = 10.5 h, of which **9 h 28 m** was one `AskUserQuestion` left open overnight (01:11:53 → 10:40:11). Active time was ~62 min for 15 of 32 cases.
- **Why it asked:** 7 of 15 reds (47%) found the case **already passing**. Shinobu then had to stop and ask. Each of these stops cost a red (~100 s), a Shinobu exit and respawn (36–79 s of bootstrap), and a human answer.
- **Per case, the machine cost is ~3.5 min, not 10+:** red median 103 s, green 46 s, `sheep-status` 20 s twice, and Shinobu's own time ~8 s per spawn. The test command is ~6% of sheep time (5.5 s per run).
- **`sheep-status` takes 20 s to do what takes 0.16 s.** That adds 7 min across 20 spawns (16% of sheep time).
- **Decided 2026-12-07 (`fewer-stops`):** no scenarios consent, already-passing is a normal outcome, red and green stop only when blocked and may retry up to 3 runs, rough code is fine. This removes the cause of the hours.
- **The model is not the issue:** every agent, the parent chat included, ran Sonnet (`claude-sonnet-5` / `claude-sonnet-5-5`), not a large model.

## 2. Sources

| Source | Found? | Notes |
|---|---|---|
| Parent chat | yes | `~/.claude/projects/-home-castlemill-repositories-shinobu/ddfb780e-….jsonl` (Claude Code) |
| Subagent transcripts | yes | `ddfb780e-…/subagents/agent-*.jsonl` + `.meta.json` (agentType, parent, description): 6 Shinobu sessions, 15 red, 8 green, 20 status |
| Start / spec / scenarios | yes | Earlier session `a71d70e5-…` (00:18–00:21) |
| Task worktree | yes | `worktrees/project-jung-analysis-queue`, still live (`current_step: green`, `next_step: red`). Read only; measured in a scratch copy. |
| scenarios.json | yes | 32 cases (the handoff said ~29). The test file holds 15 cases in 1240 lines / 37 KB. |
| Git on the task branch | no commits | Only the uncommitted diff. File mtimes weren't needed. |
| `scenario-sentence` branch / `gherkin-steps-worker-prompt.md` | **started, empty** | A worktree `../shinobu-sentence` exists on branch `scenario-sentence`, still at `47a6afc` (= `main`), with no commits yet. The prompt file wasn't found. |
| Cursor logs | not used | The run was in Claude Code. |
| Refactors, review, git tail | **never ran** | The loop is mid-way (15/32 cases), so this report has no numbers for them. |

**Reliability:** high for what was covered. Every tool call has a timestamp and every sheep has its own file and parent id. The thinking text is redacted (0 chars), so the split between thinking and writing comes from timestamp gaps and output tokens.

## 3. Measurements

### 3.1 Per step (build loop, 15 cases)

| Step | n | median | p90 | total |
|---|---|---|---|---|
| start (`a71d70e5`) | 1 | 22 s | – | 22 s (includes `post_create` pnpm install, so that is small) |
| spec | 1 | 52 s | – | 52 s |
| scenarios | 1 | 36 s | – | 36 s |
| red | 15 | 103 s | 194 s | 1794 s |
| green | 8 | 46 s | 63 s | 397 s |
| sheep-status | 20 (+2 in setup) | 20 s | 25 s | 421 s |
| loop.py (inside Shinobu) | – | <1 s | – | part of the gaps below |
| Shinobu own time between spawns | 6 sessions | gap ~8 s; **first gap 36–79 s** (bootstrap) | – | 651 s |
| Human answers (5 gates) | 5 | 63 s | – | 4.6 min + **9 h 28 m overnight** |
| refactors / review / tail | 0 | – | – | not reached |

Sheep total: 2612 s (44 min). Shinobu: 11 min. Human: 4.6 min, plus the overnight wait.

### 3.2 Typical red: `queue-one-at-a-time-fifo` (113 s, 12 tools)

```
+3s   Skill red-implementation                     (start-up ~3 s, ctx 33k before any work)
+6..+36s  9 reads: ls, package.json, vitest.tasks.config.ts, the whole test file (37 KB),
          find queue/, analysis-queue.ts, grep, current-task/, spec json, session-analysis.ts
+36→+101s  thinking + one Edit, 7319 output tokens         <- writing: 65 s (58%)
+103s Bash pnpm test:task … -t '(^| )queue-one-at-a-time-fifo'  -> 10 s incl. judging
+113s return
```
Reading takes 30 s (27%), writing 65 s (58%) and the test 10 s (9%). Every red re-reads `vitest.tasks.config.ts` and `ls tests`, which is the same every time; 13 of 15 do it. The median red writes 9.4k output tokens, because the cases are big: about 80 lines each.

### 3.3 Typical green: `queue-one-at-a-time-fifo` (40 s, 9 tools)

```
+2s  Skill green-implementation
+5..+9s  git diff / git status / read test file / read analysis-queue.ts
+12s pnpm test:task … (re-proves the failure red already proved)  <- wasted ~9 s
+28s Edit analysis-queue.ts (1153 tokens)
+30s pnpm test:task …  -> pass, +40s return
```

### 3.4 sheep-status: `Status update after red` (23 s)

```
+3s  cat current-task-update/SKILL.md ; cat status-format.md
+11s cat status.json
+15s Write tmp-sheep-status-summary.json
+18s python3 update-status.py --worktree … --json-path …   <- the actual job
+20s rm tmp file ; +23s return
```
`update-status.py` run 3× on a scratch copy took **0.16 / 0.16 / 0.18 s**. The subagent around it takes a median of 20 s, about 125× that.

### 3.5 run_one / run_all (scratch copy of the worktree, Vitest called directly)

| Run | Wall | Vitest Duration | Breakdown |
|---|---|---|---|
| run_one #1 (cold) | 4.30 s | 3.19 s | environment (jsdom) 1.98, transform 0.53, setup 0.36, import 0.34, **tests 0.14** |
| run_one #2 | 3.79 s | 2.70 s | env 1.61, transform 0.43, setup 0.27, import 0.31, tests 0.15 |
| run_one #3 | 4.00 s | 2.91 s | env 1.75 … tests 0.14 |
| run_all | 5.64 s | 4.61 s | 15 tests (1 failing, the loop's current state), tests 1.88 |

In the live logs a run through `pnpm` took 4.8–7.8 s (median ~5.5 s), so `pnpm` adds ~1.5 s. There were 41 test runs in all, totalling 150 s, about **6% of sheep time**. Most of a run is jsdom setup, but there is little to gain here. (In the scratch copy `pnpm` tried to reinstall because the path had changed, so the timings above call Vitest directly.)

### 3.6 Model and context

- Model: every assistant turn, in the parent and in all subagents, ran Sonnet. Every agent's `model: inherit` therefore resolved to Sonnet here.
- Context: every sheep starts at **~33k tokens** before its first tool call (system prompt, agent and tool definitions). Its peak is 63k for red, 48k for green and 42k for status. Shinobu peaks at 69k, with 6.4k output tokens per session.

## 4. Options

Base case = ~218 s for a normal case (red 100 + green 46 + 2×status 20 + 4 gaps × 8) and ~226 s for an already-passing case (red 100 + status 20 + Shinobu restart ~75 + gaps), assuming ~50% of cases already pass, as observed. That gives **29 cases ≈ 1.8 h** and **8 cases ≈ 30 min** of machine time, plus any human waits at the gates.

| Option | Saves @29 | Saves @8 | Change size / touches | Risk to two-consent, stop-and-ask | Verdict |
|---|---|---|---|---|---|
| **G1. Fewer stops**: **decided 2026-12-07, job `fewer-stops`**. Already passing: red reports it, green confirms the pass without writing code, `mark-done` runs. No scenarios consent. Red and green stop only when they can't continue, and may retry up to 3 runs. | ~14 restarts × 75 s ≈ **18 min + every human wait (observed 9.5 h)**, minus ~14 × 66 s ≈ 15 min for the extra green+status on already-passing cases | ~4 × 75 s ≈ **5 min + waits**, minus ~4 min | Small to medium: `shinobu.md`, red/green skills and agents, consent lines in docs | By design: one consent left (`sync`); real blockers still stop | **Decided. Do first.** |
| **A. Fewer cases** (`scenario-sentence`) | 29→8 ≈ **80 min** | – (already 8) | Prompt only (scenario-maker). Branch not found locally. | None | **Do** |
| **B. Status without a subagent**: Shinobu runs `update-status.py` (allow-list), or `loop.py` calls it | ~28 s × ~44 status calls ≈ **20 min** | ≈ **6 min** | Small: `shinobu.md` shell list + "after every sheep" lines; the `sheep-status` agent stays for manual use | Low. Shinobu writes status through a script, like `loop.py mark-done` already does. | **Do** |
| C. Cheaper model for light sheep | Already Sonnet. Haiku for status ≈ 20→~12 s ≈ 6 min; **0 if B is done** | ~2 min | One line per agent file. Claude Code accepts `haiku`/`sonnet`/`opus`/`inherit`/full ids; Cursor's values are unchecked. | None | Skip if B |
| D. Leaner sheep context: pack the test file path, config facts and spec excerpt into the prompt; green skips the re-run of the failure. ("Rough code is fine", decided under G1, already covers part of the write time.) | ~30 s/case (read) + some of the 65 s write ≈ **15–25 min** | ≈ **4–7 min** | Medium: red/green skills and the `routing.json` prompt fields | Low, as long as red still runs the case and judges it | Later, if needed |
| G3. Skip green when red reports already passing (Shinobu goes straight to `mark-done`) | ~14 × 66 s ≈ 15 min | ~4 min | Small: `shinobu.md` | None, but **conflicts with decision 2** (green confirms the pass) | Not now; revisit if already-passing stays common after A |
| E. Faster test command | ~2 s × ~3 runs/case ≈ 3 min | <1 min | Project config (not Shinobu) | None | **Skip**: the run is 6% |
| F1. Batch all cases (red all, green all) | Maybe 50–60% of the build | Same share | Large: `loop.py next` / `mark-done` semantics, routing, both skills | **Weakens "one case fails right":** many cases fail for the same reason (module missing); mark-done becomes all-or-nothing; one huge green is harder to review | No (YAGNI) |
| F2. Batch per group | 30–40% | Same | Large, plus grouping in scenarios.json | Same, milder | Not now |
| G2. Root cause of already-passing: green builds ahead of its case | Fewer wasted reds | – | Scenario ordering or wording; mostly covered by A | None | Comes with A |

## 5. Recommended order and target

**Target:** for an 8-case task, **under 45 min from the scenarios gate to the review yes**, with no human wait inside the build loop.

**Human decisions, 2026-12-07** (job `fewer-stops`, branch `fewer-stops`):

1. No consent at the scenarios gate. Shinobu shows the scenarios and goes on. The only consent left is the yes before `sync`.
2. Already passing isn't a problem. Red reports `already passing`, green confirms the pass without writing code, and `mark-done` runs as usual.
3. Red and green stop only when they can't continue: a missing input, no test runner, a run command that doesn't select the case, the case missing from the output, or a file they may not touch. Everything else they decide themselves and note in their summary.
4. Red and green may each make up to 3 runs, fixing their own test or implementation in between. After 3 runs they stop and ask, with the last output.
5. Rough code is fine. The refactor sheep clean it up.

This covers G1 completely, and the progress check-in (00:54) with it. It also takes part of D's write time.

**Order:**

1. **`fewer-stops`** (decisions above). This removes the hours: no gate inside the loop, and none at scenarios.
2. **A, `scenario-sentence`**: 2–5 functional cases, rarely 8. Fewer, broader cases should also mean fewer already-passing ones.
3. **B**: status through a script, not a subagent.

Estimate after 1–3: a normal case ≈ red 100 + green 46 + gaps 24 ≈ **170 s**. An already-passing case ≈ red 100 + green ~40 + gaps 24 ≈ **165 s**, with no restart and no human. So 8 cases ≈ **23 min**. Add refactors, review and tail (unmeasured; guess 5–10 min) for **~30–35 min**, which is under the target. Retries (up to 3 runs) add ~10–15 s per extra run, only where needed. Measure the next task before doing D or G3. Leave E, F and C.

**Merge timing:** don't merge `fewer-stops` while a task is between its scenarios step and `close`. Right now **all three tasks are in that window**:

| Task | Step |
|---|---|
| project-jung `analysis-queue` | green → red |
| project-jung `patient-list-sort` | scenarios → red |
| castlemill-landing `coming-soon-home-link` | red → red |

So it waits until they close, or until the human accepts the mixed rules for them.

## 6. Open questions for the human

Questions 1 and 2 of the earlier draft (is "already passing" a stop; keep the progress check-in) are answered by the 2026-12-07 decisions.

1. For already-passing cases, green costs ~66 s (green + status) to confirm what red just saw. Keep that as decided, or move to G3 later?
2. `scenario-sentence` has a branch and worktree but no commits yet. Is it in progress, and where is `gherkin-steps-worker-prompt.md`?
3. For B: should the status write live in Shinobu's allow-list, or inside `loop.py` (`mark-done` and a new `record` subcommand)?
4. Merge timing: should the three live tasks finish under the old rules, or is it OK to merge `fewer-stops` mid-task?
5. Do you use Cursor too? If so, its accepted `model:` values need checking before C.
6. Refactors, review and the git tail haven't run yet for 2.12. Time them on this task's tail or on the next small task.

---

## Appendix A: subagent timeline (UTC, from `ddfb780e-…/subagents`)

```
start     dur  1st-tool tools peakctx type          id      parent  description
00:33:09   50s  6s   9  68k shinobu        a4cd29e -       Shinobu start analysis-queue task
00:35:12   30s  4s   4  43k shinobu        a6bd389 -       Relay retry-on-failure feedback
00:36:28  433s  6s  16  53k shinobu        afc49c0 -       Confirm manual retry, resume scenarios gate
00:37:03  194s  2s  28  70k sheep-red      a6cae93 afc49c0 queue-runs-analysis-stores-complete
00:40:24   20s  2s   6  42k sheep-status   a89d7cf afc49c0 after red
00:40:53   66s  2s  15  48k sheep-green    ad16f1f afc49c0 queue-runs-analysis-stores-complete
00:42:09   27s  3s   7  47k sheep-status   a1307a3 afc49c0 after green
00:42:44   51s  2s  11  46k sheep-red      a01b4de afc49c0 queue-stores-failed-outcome  [ALREADY PASSES -> human gate]
00:44:51  563s  3s  32  82k shinobu        a6aa83d -       Mark scenario implemented, continue
00:45:56   21s  2s   7  42k sheep-status   a88e2a4 a6aa83d skip implemented
00:46:28  145s  2s  17  70k sheep-red      ab8b93c a6aa83d queue-refuses-no-patient
00:48:58   17s  3s   6  41k sheep-status   a21db7a
00:49:24   35s  2s  10  45k sheep-green    aa7dd44 a6aa83d queue-refuses-no-patient
00:50:08   18s  2s   6  42k sheep-status   a287edd
00:50:35   77s  2s  12  53k sheep-red      a974dfd a6aa83d queue-refuses-deleted
00:51:56   17s  3s   6  41k sheep-status   a3f321b
00:52:22   58s  7s  10  46k sheep-green    a871076 a6aa83d queue-refuses-deleted
00:53:28   18s  3s   6  42k sheep-status   aed64e0                [Shinobu returns: "28 remaining, continue?"]
00:55:59  686s  3s  29  69k shinobu        ad54995 -       Continue build loop
00:56:56  113s  3s  12  59k sheep-red      afbcb04 ad54995 queue-one-at-a-time-fifo
00:58:53   23s  3s   6  41k sheep-status   a67c22a
00:59:25   40s  2s   9  47k sheep-green    aae0f84 ad54995 queue-one-at-a-time-fifo
01:00:14   24s  3s   6  41k sheep-status   a9cb1af
01:00:47   70s  2s  10  51k sheep-red      ac79e65 ad54995 queue-dedupes-waiting
01:02:01   25s  2s   6  42k sheep-status   a32ff32
01:02:30   48s  2s   9  48k sheep-green    a2ac3b3 ad54995 queue-dedupes-waiting
01:03:24   18s  3s   6  41k sheep-status   a06e9c6
01:03:49   44s  2s   7  52k sheep-red      a19dfa6 ad54995 queue-dedupes-running
01:04:38   24s  3s   6  42k sheep-status   acf5caa
01:05:06   45s  2s   8  49k sheep-green    a3f101c ad54995 queue-dedupes-running
01:05:59   22s  3s   5  41k sheep-status   aa85351
01:06:28   53s  2s   9  53k sheep-red      a9c077c ad54995 queue-survives-error  [ALREADY PASSES -> gate]
01:08:09  215s  3s  14  55k shinobu        ae4299b -       Accept as passing, continue
01:09:28   18s  2s   6  41k sheep-status   a5cc798
01:09:54  103s  2s  11  63k sheep-red      a542c5c ae4299b queue-skips-deleted-while-waiting [ALREADY PASSES -> gate, open 9h28m]
10:40:16 1367s  5s  40  85k shinobu        ad805e2 -       Continue with standing auto-accept rule
10:41:18   22s  2s   6  41k sheep-status   a937554
10:41:50   85s  2s  13  60k sheep-red      acc3f19 ad805e2 queue-keeps-tombstone-deleted-while-running [ALREADY PASSES, auto]
10:43:30   18s  3s   5  40k sheep-status   a44cd7b
10:43:54  261s  2s  24  91k sheep-red      a4647c4 ad805e2 upload-responds-pending
10:48:22   63s  2s  15  61k sheep-green    abfb617 ad805e2 upload-responds-pending
10:49:34   19s  3s   7  42k sheep-status   a80fdf2
10:50:00   99s  2s  17  66k sheep-red      acd9e2e ad805e2 upload-analysis-completes-in-background [ALREADY PASSES, auto]
10:52:04   18s  3s   5  41k sheep-status   a3f6c9a
10:52:30  170s  2s  20  76k sheep-red      ac6d7d1 ad805e2 upload-validation-unchanged [ALREADY PASSES, auto]
10:55:30   31s  3s   5  41k sheep-status   ae59962
10:56:09  175s  9s  26  79k sheep-red      a1e38b2 ad805e2 upload-fee-snapshot-unchanged [ALREADY PASSES, auto]
10:59:12   21s  3s   6  41k sheep-status   a40a745
10:59:42  154s  3s  16  73k sheep-red      aeef3dc ad805e2 inbox-assign-responds-pending
11:02:21   42s  3s  10  62k sheep-green    a679df8 ad805e2 inbox-assign-responds-pending
```

Shinobu's own time (session time minus child sheep), with the gaps between spawns:
`afc49c0 74 s [36,6,10,9,9,5]` · `a6aa83d 157 s [65,11,5,10,8,9,5,8,8,27]` · `ad54995 137 s [57,5,9,9,9,4,4,7,7,5,4,7,8,4]` · `ae4299b 94 s [79,9,6]` · `ad805e2 189 s [62,9,15,7,7,9,7,25,7,10,8,9,8,5,0]`.

## Appendix B: human gates (parent chat)

| Asked | Answered | Wait | About |
|---|---|---|---|
| 00:35:49 | 00:36:24 | 35 s | retry design |
| 00:43:46 | 00:44:49 | 63 s | queue-stores-failed-outcome already passes |
| 00:54:20 | 00:55:57 | 97 s | "2 done, 28 remaining", continue? |
| 01:07:29 | 01:08:06 | 37 s | queue-survives-error already passes |
| 01:11:53 | 10:40:11 | **9 h 28 m** | queue-skips-deleted-while-waiting already passes; the human then set a standing auto-accept rule |

## Appendix C: commands used

- Transcript parsing: a Python script over `subagents/*.jsonl` (timestamps, `usage`, `tool_use` → `tool_result` deltas).
- Scratch copy: `tar --exclude=.git` of the worktree to `$SCRATCH/wt`, then `./node_modules/.bin/vitest run --config vitest.tasks.config.ts tests/analysis-queue.test.tsx -t '(^| )queue-one-at-a-time-fifo'` ×3, and `vitest run --config vitest.tasks.config.ts` ×1.
- `update-status.py --worktree $SCRATCH/wt --json-path sum.json --step green` ×3, against the scratch copy only.
