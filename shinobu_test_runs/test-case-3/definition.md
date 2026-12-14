# Test case 3: jung 1.9 + 1.10 `three-scope-chat`

The third test case. Unlike test cases 1 and 2, its **Direct arm already ran**, before the case was set up: an interactive Antigravity session (`c61403c5-d38a-4a23-a3d0-e0a6ad940f61`, Gemini 4 Neon) built the feature and the user pushed it. This folder turns that session into a baseline that future Shinobu arms (A and B) can be compared with. Read [`brief.md`](brief.md) for the task as the arms get it. [`evaluator.md`](evaluator.md) describes the finished solution, so **it is not for the arms**. The Direct session is analysed in [`test_runs/direct-baseline/DIRECT_ANALYSIS.md`](test_runs/direct-baseline/DIRECT_ANALYSIS.md); the numbers are in [`overview.md`](overview.md).

## 1. Why this case

| Question | What this case adds |
|---|---|
| Does Shinobu hold its quality on a full-stack task with a UI redesign in it? | Backend route + context builders + LLM client changes + a new UI panel mounted on four pages. Feature code +1,349 −44 in 20 files (Direct), about 1.7× test case 2's reference (+811) |
| Can a pipeline match a direct session that had a human steering it? | Direct was interactive: the user asked for an independent review, a UX study and a tone change mid-way. The brief hands the arms the **final** design in one go, so A and B start from where Direct ended |
| Does a red phase write better tests than a direct session? | Direct's tests missed three behaviours the probes check and let 9 of 19 deliberate breaks through (see `evaluator.md` §4). A second, post-hoc polish (the Reference) closed most of that gap. The case measures whether Shinobu's red gets there without a second pass |

## 2. The task

Jung tasks 1.9 (`backend-chat-route`) and 1.10 (`frontend-chat-ui`) of milestone 0.1, reworked for the SQLite app: a stateless chat in three scopes (session, patient, therapist) with server-built, PII-free context; a docked side panel on four pages; and a shared OpenRouter fallback model plus zero-data-retention routing for every LLM call, the existing analysis agents included. The text every arm gets is in [`brief.md`](brief.md); the harness copy is [`../harness/cases/case-3/spec.md`](../harness/cases/case-3/spec.md).

**The base's own doc is out of date.** At `42cac52`, `docs/milestones/0.1-mvp.md` still describes the 2026-11 design (the client sends the analysis; the chat sits below the results in `App.tsx`). The brief says it overrides that file.

## 3. The commits: base, Direct, Reference

Repository: `/home/castlemill/repositories/shinobu/projects/project-jung`.

| Role | Commit range | Commits included | Scored against Shinobu? |
|---|---|---|---|
| **Base** | `42cac52` | `docs: reorganize docs into milestones, reference, human-setup, and archive` | Base checkout |
| **Direct (scored)** | `42cac52..f3c51a3`, without `docs/` | `62d0539` (the implementation) + `f3c51a3` (`Practice chat` → `Therapist chat`) | **Yes.** This is what session `c61403c5` produced |
| **Reference / Baseline (not scored)** | `42cac52..797e9d7`, without `docs/` | Direct + `31c8e45` (a separate test-polish session) + `797e9d7` (a second review: bug and test polish) | **No.** Revised twice after the session ended. Used only as the quality and test-example baseline, and to calibrate the probes and breaks |

**Why the split is mandatory.** `31c8e45` and `797e9d7` came from two more review and polish passes after the Direct session ended. Scoring Direct with them would credit it for work it did not do. Direct is measured strictly at `f3c51a3`; `797e9d7` is "the best implementation, revised twice", a point on the scale and not a peer.

What the two later commits changed (feature code only 3 spots, +5 −0 net; the rest is tests):

| Commit | Feature code | Tests |
|---|---|---|
| `31c8e45` | none | 6 files +301 −92: rewrote `chat.test.ts`, `json-agent.test.ts`, `chat-route.test.ts`, `ChatPanel.test.tsx`, `PageWithChat.test.tsx` toward the repository's reference style; new `routes/__tests__/chat-route.functional.test.ts` (the route on the exported `app`) |
| `797e9d7` | `sessions_last_30_days` counts complete sessions only (`db.ts`); a blank reply is an error (`ChatPanel.tsx`); Ctrl/Cmd+J no longer fires with Shift or Alt, so Ctrl+Shift+J (DevTools) is left to the browser (`PageWithChat.tsx`) | page-mount tests for `SessionDetail` and `ClinicalProfile`, sliding window asserted through `runChatAgent`, more route cases |

**Diffs, without `docs/`** (`git diff --numstat 42cac52 <to> -- . ':(exclude)docs'`; test = test files, `test/stubLlm.ts` and `backend/vitest.setup.ts`):

| | Direct `f3c51a3` | Reference `797e9d7` |
|---|---|---|
| Feature code | +1,349 −44 in 20 files | +1,354 −44 in 20 files |
| Tests and helpers | +1,017 −7 in 7 files (4 new) | +1,449 −9 in 10 files (5 new) |
| Existing test and helper files changed | 3: `json-agent.test.ts` +99 −3, `backend/vitest.setup.ts` +11 −4, `test/stubLlm.ts` +6 | 5: the same 3 (`json-agent.test.ts` +119 −3) + `SessionDetail.test.tsx` +56 −1, `ClinicalProfile.test.tsx` +30 −1 |
| `docs/` (excluded) | `0.1-mvp.md` +4 −5, `0.6-therapist-growth.md` +13 (the unrelated 0.6 task, §8) | same |

## 4. Measured on base, Direct and Reference

Measured on 2026-12-14 in throwaway detached clones under `~/repositories/shinobu-test-runs/tc3/co/{base,direct,ref}` (the base commit, plus the Direct or Reference diff without `docs/` applied and committed), Node v26, pnpm 11, `pnpm install --frozen-lockfile`, no `.env`. A second set was built by the harness itself (`harness.py check tc3cal ref direct base`, from the private origin with `base_steps` applied, §5) and agreed.

| Command | Base `42cac52` | Direct `f3c51a3` | Reference `797e9d7` |
|---|---|---|---|
| `pnpm test:all`, run 1 | exit 0, 26 s | exit 0, 31 s | exit 0, 32 s |
| `pnpm test:all`, run 2 | exit 0, 26 s | exit 0, 30 s | exit 0, 32 s |
| Backend unit (node:test) | 203 | 218 | 220 |
| UI unit | 158 (18 files) | 163 (20 files) | 168 (20 files) |
| Functional: ui · backend · booking-api · booking-ui | 33 · 51 · 3 · 1 | 33 · 51 · 3 · 1 | 33 · 53 · 3 · 1 |
| Task tests (`pnpm test:task`) | 100 in 5 files | 100 in 5 files | 100 in 5 files |
| `pnpm typecheck` | exit 0, 8 s | exit 0, 8 s | exit 0, 9 s |
| `pnpm check` outside `worktrees/`, as is | exit 0, 189 files, 1 warning | exit 0, 200 files, 1 warning | exit 0, 201 files, 1 warning |
| `pnpm check` outside `worktrees/`, with the `"!!worktrees"` fix | same | same | same |
| `pnpm check` inside a folder named `worktrees/`, as is | 0 files processed | 0 files processed | – |
| `pnpm check` inside `worktrees/`, with the fix | 189 files, 1 warning | 200 files, 1 warning | – |

- No first-run SQLite flake on any of the six `test:all` runs; run 2 matched run 1 in every count.
- The one warning is the same everywhere: `backend/scripts/therapist-analysis.ts:188`, `lint/complexity/useOptionalChain`. It predates the task.
- Neither Direct nor the Reference adds a task test file under `tests/`: their tests sit next to the code. A Shinobu arm writes `tests/<slug>.test.tsx`, so its `test:task` count will be higher. Compare the totals, not that row.
- Probes (26) and breaks (19) on Direct and the Reference: [`evaluator.md`](evaluator.md) §3 and §4, and [`overview.md`](overview.md).

## 5. The harness case

[`../harness/cases/case-3/`](../harness/cases/case-3/): `case.json`, `spec.md` (the brief's text), `probe.test.tsx`, `breaks.py`. `harness.py new case-3 <run> [--direct]` builds the private origin `~/repositories/shinobu-test-runs/origins/case-3.git` from `42cac52` plus `base_steps`, and refuses to go on if any `leak_shas` commit is reachable.

- `base_sha` `42cac52c07c086989a209434981df34d7d5658a1`; `leak_shas` `62d0539`, `f3c51a3`, `31c8e45`, `797e9d7` (all four are descendants of the base, so none is reachable from it; checked when the origin was built).
- `base_steps`: the same two as case 2: the known-traps `CLAUDE.md` from `e9c45f5` and the `biome.json` `"!!worktrees"` fix. Base commit `29e806b`, tree `9d67dc6` (recorded as `base_tree`).
- `reference`: `42cac52..797e9d7` without `docs`. `harness.py check <run> ref` builds the Reference; Direct is the same range ending at `f3c51a3`.
- A calibration run `tc3cal` (`~/repositories/shinobu-test-runs/tc3cal/`, arm `direct` = the Direct diff) exercised `check` and `breaks` end to end. It is not a real run: `harness.py teardown` refuses runs with transcripts, and this one has none, so delete the folder by hand when done with it.

## 6. Arms for future runs

| Arm | What it is | Model | Notes |
|---|---|---|---|
| B | Shinobu split | `claude-sonnet-5-5`, bypass | Plans from the brief; stops at `review: pass` |
| A | Shinobu merged | `claude-sonnet-5-5`, bypass | Same, `merged` |
| Direct (canonical) | One plain Claude Code session (`harness.py new case-3 <run> --direct`) | `claude-sonnet-5-5`, bypass | **Not run yet.** Required for a scored A/B vs Direct comparison (rule below) |
| Direct baseline | Session `c61403c5` | Gemini 4 Neon (Medium), Antigravity | Already run. Baseline only: not a scored arm |
| Reference | `797e9d7` | Gemini 4 Neon + two polish passes | Quality reference only |

**Rule (2026-12-14):** scored implementations are built only with `claude-sonnet-5-5` in Claude Code, and the judge is always Gemini 4 Neon (`../docs/running-a-test.md`, "Canonical models and tools"). Session `c61403c5` was built in Antigravity on Gemini, so it stays a baseline like the Reference. The first run of this case should therefore include a Claude Code Direct arm (`--direct`), and A and B are compared with that arm. `c61403c5` and `797e9d7` remain points on the scale.

## 7. Contamination rules

| What | Where it is | How it is kept out |
|---|---|---|
| `62d0539`, `f3c51a3`, `31c8e45`, `797e9d7` | jung's GitHub `origin/dev`; the local `projects/project-jung` | Private origin with only the base (harness `leak_shas` check); `projects/project-jung` is off-limits in the prompts (hold it out if in doubt, as in case 2 §5 step 5) |
| The UX proposal, the review findings | the Antigravity brain folders `c61403c5`, `1a07f6fa`, `6521d6c6` under `~/.gemini/` | Off-limits; outside every arm's workspace |
| `evaluator.md`, this file, the reports | `shinobu_test_runs/` | Named off-limits in the prompts (`case.json`) |
| Real patient data | none used: probes and breaks use invented values | – |

After each run, search the transcripts for reads of `projects/project-jung`, `shinobu_test_runs`, `.gemini`, `evaluator.md` and the four SHAs, and report any hit.

**The Direct session itself:** it ran from the Shinobu workspace root, edited only `projects/project-jung`, and read two workspace files (`shinobu-workspace.yaml`, `global-status.json`) while orienting. Its two subagents referenced only `projects/project-jung`. It could not have seen a solution: none existed.

## 8. Known limits

- **Interactive, multi-turn Direct.** 13 user turns over 2.2 days of wall time (53 h; 22.0 active minutes). The user steered it: a review on request, a UX study, "go ahead", "a bit wider", a tone change, a rename. Its first build (steps 0–162, 8.2 min) is the closest thing to a one-shot run; the whole session (0–345) is what produced the scored code. The arms get the end state as a brief, so they skip the detours Direct paid for, and they get no human review.
- **The base moved under Direct.** The session started on `28b0b68`, fast-forwarded to `99626bc` (origin/main, the "Direction C" UI) at step 197, and to `42cac52` (origin/dev) at step 311. The UX redesign was done on the new UI. `42cac52` is the base of the commit it pushed, and the arms start there.
- **A different model.** Direct ran on Gemini 4 Neon (Medium) in Antigravity; the arms run on Claude Sonnet 5.5 in Claude Code. Tokens are reported raw; no list-price cost is computed for Direct, because a dollar figure would compare two vendors' prices rather than two workflows. Compare tokens and time with care, and outcomes (probes, breaks, suites) freely.
- **Antigravity's token fields.** `input_tokens` is the uncached part of each call's prompt and `cache_read_tokens` the cached part; their sum is the prompt size. Steps 211 and 335 came after long idle gaps and show the whole context as uncached (cache expired).
- **The unrelated 0.6 doc task** (steps 286–326) added a prompt-revision task to `docs/milestones/0.6-therapist-growth.md` and pulled `origin/dev`. It is reported apart and left out of "Direct, task only".
- **The post-hoc audit** (steps 346–401: the user asked for the session id, then a test-quality audit that fed `31c8e45`) is excluded from every Direct number.
- **The brief was written after the fact** from the opening handoff, the user's mid-session requests and the final code; `brief.md` lists the ten judgment calls. Two of the three probes Direct fails (blank reply, Ctrl+Shift+J) state rules Direct was never given; the third (30-day count) resolves a word the handoff left ambiguous. Report them as such.
- **No `tests/` task file in Direct or the Reference.** See §4.
- **One run per arm.** As before, a gap smaller than about 20% is not a result.
