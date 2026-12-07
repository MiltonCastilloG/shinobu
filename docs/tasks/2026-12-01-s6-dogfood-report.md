# S6 dogfood report: `castlemill-landing`

**Date:** 2026-12-01. **Workspace:** `main` at `f258722`. **Project:** `main` at `b0d962d`.

**Current status:** setup is complete under addendum 1. `s6-fix` is merged. Part B is ready to start and has not run yet. See [Run after addendum 1](#run-after-addendum-1). Everything before that section describes the first run.

**First run: stopped at §4 step 3. Checks 3.1 and 3.2 both failed.** Shinobu was never started, so parts B and C did not run. The fix is the architect's call (§4 step 3, §5). No workaround was applied, and nothing in Shinobu was edited.

## Setup progress

| §4 step | State |
| ------- | ----- |
| 1. Install | Done, with the human's go-ahead (`npm ci`, then `npm install -D quickpickle@^1.11.2`) |
| 2. Green `main` | Gate passed: 32/32 tests, lint and format clean |
| 3. Gherkin runner | **Gate failed:** 3.1 ❌, 3.2 ❌, 3.3 ✅ |
| 4. `.gitignore` | Nothing to change: `current-task/` and `worktrees/` are already ignored (confirmed with `git check-ignore`) |
| 5. Workspace registry | Not done. The registry is unchanged and has no `test:` block |
| 6. Commit and push | Not done |

**Setup commits:** none. These changes are uncommitted in `projects/castlemill-landing`: `package.json`, `package-lock.json`, `vitest.config.ts`, `vitest.workspace.ts` (new) and `features/steps/index.ts` (new). The throwaway feature and its steps are deleted. Without them, tests (32/32), lint, format and `tsc --noEmit` pass.

`default_branch`: `origin/HEAD` is `origin/main`, which matches the registry's `main`.

## The runner

- **Plugin:** `quickpickle` 1.11.2 on `vitest` 1.6.1. Each `.feature` file runs as a Vitest test file. The current `@amiceli/vitest-cucumber` requires Vitest 5.
- **Name filter:** **regex, unanchored** (`vitest --help`: "Run tests with full names matching the specified regexp pattern").
- **Layout:** `vitest.workspace.ts` defines `unit` and `features` projects. `features/steps/index.ts` loads every `*.steps.ts(x)` file. The split is a precaution: step definitions loaded into unit tests could bypass the `vi.mock` calls in tests such as `ComingSoon.test.tsx`.
- **Final `test:` block:** none. This is the candidate that was checked, and it does **not** pass:

```yaml
test:
  run_one: "npx vitest run {feature} -t {title}"
  run_all: "npm test"
  features_dir: "features"
```

## §4 step 3 transcripts

The throwaway feature had two scenarios: `A visitor's way home (below the tagline)` and `Some other throwaway scenario`. Commands for 3.1, 3.2 and the control were built with `loop.py`'s own `_resolve_template`. Output is trimmed to result lines.

### 3.1 Exact title runs exactly one scenario: ❌ (runs none)

```text
$ npx vitest run features/zz-throwaway.feature -t 'A visitor'"'"'s way home (below the tagline)'
 ↓ |features| features/zz-throwaway.feature  (2 tests | 2 skipped)
 Test Files  1 skipped (1)
      Tests  2 skipped (2)
exit 0
```

### 3.2 Unmatched title exits non-zero: ❌ (exits 0)

```text
$ npx vitest run features/zz-throwaway.feature -t 'No such scenario title anywhere'
 ↓ |features| features/zz-throwaway.feature  (2 tests | 2 skipped)
 Test Files  1 skipped (1)
      Tests  2 skipped (2)
exit 0
```

Control, with a title that has no regex characters:

```text
$ npx vitest run features/zz-throwaway.feature -t 'Some other throwaway scenario'
 ✓ |features| features/zz-throwaway.feature  (2 tests | 1 skipped)
      Tests  1 passed | 1 skipped (2)
exit 0
```

### 3.3 `run_all` runs unit tests and features: ✅

```text
$ npm test
 ✓ |unit| ... (15 files, 32 tests)
 ✓ |features| features/zz-throwaway.feature  (2 tests)
 Test Files  16 passed (16)
      Tests  34 passed (34)
exit 0
```

### Diagnostics (hand-run, not applied as fixes)

| # | Command after `npx vitest run` | Result |
| - | ------------------------------ | ------ |
| D1 | `features/zz-throwaway.feature --passWithNoTests=false -t 'No such scenario title anywhere'` | 2 skipped, **exit 0** |
| D2 | `features/zz-throwaway.feature -t "A visitor's way home \(below the tagline\)"` | 1 passed, 1 skipped, exit 0 |
| D3 | `features/zz-throwaway.feature -t 'throwaway'` | **2 passed**, exit 0 |
| D4 | `features/nope.feature -t 'x'` | "No test files found", exit 1 |

## Checklist

### §4 step 3

- ❌ 3.1: the exact title ran 0 of 2 scenarios, because the parentheses were read as a regex group.
- ❌ 3.2: an unmatched title skipped everything and exited 0.
- ✅ 3.3: `npm test` ran both projects.

### §6 main run

All **not run** (blocked by the §4 step 3 gate): start, spec and scenarios; the loop; refactors; review; git tail.

### §7 edge cases

All **not run:** red hold, crash after the flip, missing test config.

## Questions and approval popups between "build these?" and the yes before `sync`

None recorded, because the run never started.

## Slow, noisy, or needing the human

- The only question during setup was the install go-ahead.
- `npm ci` took about 2 minutes.

## Top three findings

### 1. A title with regex characters selects no scenario

`loop.py` shell-quotes `{title}` but doesn't regex-escape it (`workflow-runtime/skills/shinobu/scripts/loop.py:76-78`). The quoting itself works: the apostrophe reaches Vitest. The parentheses are then read as a group (transcript 3.1). D2 shows that the same title, escaped by hand, runs exactly one scenario.

`shinobu-workspace.example.yaml` recommends this command shape for Vitest (`pnpm vitest run {feature} -t {title}`, line 69; also `pnpm test {feature} -t {title}`, line 91).

For the fix: only the plain parentheses case was tried. Escaping depends on the runner's filter syntax, and runners with literal filters must not receive escaped titles. Python's `re.escape` output was not tested against Vitest.

### 2. Escaping alone won't pass 3.2: zero scenarios run still exits 0

With the file found and no title match, Vitest 1.6.1 marks every test skipped and exits 0 (transcript 3.2). `--passWithNoTests=false` doesn't change this (D1). It covers missing test files (D4), not filtered-out tests. I found no option in the `vitest --help` lines I searched that fails a run when the name filter matches nothing; I did not search beyond them or check newer Vitest versions.

**Risk, inferred from the skill text and not observed:** `workflow-runtime/skills/green-implementation/SKILL.md:58-66` says to run the command once, treats "still fails" as the stop case and asks for "the pass line". It doesn't require that a scenario actually ran, so green could report success on a test that never ran, and `mark-done` would follow. The fix therefore likely needs a check that exactly one scenario ran, in addition to escaping.

### 3. The filter is unanchored, so one title can select several scenarios

`-t throwaway` ran both scenarios (D3). By the same rule, a title contained in another scenario's full name would run both, even after escaping. The two-scenario case with one real title inside another was not run separately.

## Other notes from setup

- **The 5 `dom.test.ts` failures:** caused by Node 26.13.0. Its global `localStorage` is `undefined` without `--localstorage-file`, and Vitest 1.6.1 doesn't replace an existing global with jsdom's. The fix is in `vitest.config.ts`: pass `--no-experimental-webstorage` to test workers when Node knows the flag. No test or app code changed. Tested only on Node 26.13.0.
- **`quickpickle` on this stack:** without `server.deps.inline`, all tests passed but the run reported an unhandled `ERR_MODULE_NOT_FOUND` for `pngjs/browser`. Inlining the package removed it.
- **`package.json`:** besides adding `quickpickle`, npm moved the existing `husky` line into alphabetical order.
- **Git hook:** `npm ci` ran `prepare: husky`, which set `core.hooksPath`. The pre-commit hook runs lint and format check, not tests, so expect it to run on commits made during Shinobu's git steps (not observed).
- **npm audit:** `npm ci` reported 27 vulnerabilities (11 moderate, 11 high, 5 critical) before `quickpickle` was added. Nothing was done about them. npm also warned that the install scripts of `esbuild`, `sharp` and `unrs-resolver` aren't covered by `allowScripts`.
- **Backlog #23:** the project has no `.cursor/` directory. Whether that matters was not tested.

## Run after addendum 1

**Setup (§4) is complete. Part B has not started.** At the time of setup, workspace `main` was still `f258722`.

**`s6-fix` merged** afterwards, at the human's request: merge commit `16becc0` on local `main` (not pushed). After the merge, `python3 test.py` passed in the workspace, and `.cursor/skills` and `.cursor/agents` are links into `workflow-runtime/`, so they show the merged files. The merged `loop.py` read the real registry with slug `coming-soon-home-link` (stand-in task folder) and returned `run_one: "npx vitest run features/coming-soon-home-link.feature --reporter=verbose"`.

| §4 step | State |
| ------- | ----- |
| 3. Runner gate (replaced) | ✅ All four checks |
| 4. `.gitignore` | No change needed (as in the first run) |
| 5. Registry | ✅ `test:` block added to the real `shinobu-workspace.yaml`; no other lines edited |
| 6. Commit and push | ✅ `39a82bc` pushed to the project's `main`; tree clean, level with `origin/main` |

**Setup commit:** `39a82bc` `test: add a Gherkin runner and fix tests on Node 26` (`package.json`, `package-lock.json`, `vitest.config.ts`, `vitest.workspace.ts`, `features/steps/index.ts`). One commit, because both changes edit `vitest.config.ts`. The husky pre-commit hook ran lint and format check, and both passed. After the push, `npm test` passed 32/32.

### Final `test:` block

```yaml
test:
  run_one: "npx vitest run {feature} --reporter=verbose"
  run_all: "npm test"
  features_dir: "features"
```

The runner is unchanged: `quickpickle` 1.11.2 on `vitest` 1.6.1. `run_one` has no name filter.

### Runner gate

The throwaway feature had two scenarios, with the first title `A visitor's way home (below the tagline)`. An environment variable, `ZZ_FAIL`, made one of them fail on purpose. For checks 1–4, the path was substituted with `shlex.quote`, as `loop.py` does it.

A first attempt at the failing runs was discarded: the shell didn't export `ZZ_FAIL` to the test process, so nothing was set to fail. The results below are from the rerun with it exported.

- ✅ **1. Runs every scenario; non-zero when one fails.**

```text
$ ZZ_FAIL=first npx vitest run features/zz-throwaway.feature --reporter=verbose
 × features/zz-throwaway.feature > Feature: zz-throwaway > Scenario: A visitor's way home (below the tagline)
   → Scenario finished with 1 errors:
the throwaway first check holds (#5)
expected 'first' not to be 'first' // Object.is equality
 ✓ features/zz-throwaway.feature > Feature: zz-throwaway > Scenario: Some other throwaway scenario
      Tests  1 failed | 1 passed (2)
exit 1
```

- ✅ **2. Exits 0 when both pass, listing both.**

```text
$ npx vitest run features/zz-throwaway.feature --reporter=verbose
 ✓ features/zz-throwaway.feature > Feature: zz-throwaway > Scenario: A visitor's way home (below the tagline)
 ✓ features/zz-throwaway.feature > Feature: zz-throwaway > Scenario: Some other throwaway scenario
      Tests  2 passed (2)
exit 0
```

- ✅ **3. A missing feature file exits non-zero.**

```text
$ npx vitest run features/zz-no-such.feature --reporter=verbose
No test files found, exiting with code 1
exit 1
```

- ✅ **4. Full titles appear, passing and failing,** apostrophe and parentheses included. Shown passing in check 2 and failing in check 1. With the other scenario failing instead:

```text
$ ZZ_FAIL=second npx vitest run features/zz-throwaway.feature --reporter=verbose
 ✓ features/zz-throwaway.feature > Feature: zz-throwaway > Scenario: A visitor's way home (below the tagline)
 × features/zz-throwaway.feature > Feature: zz-throwaway > Scenario: Some other throwaway scenario
      Tests  1 failed | 1 passed (2)
exit 1
```

These runs had piped (non-terminal) output. Failures also name the failing step and its line in the feature file.

**Step 5 gate:** the real `loop.py next` (workspace `main`, before `s6-fix`) read the edited registry, using a stand-in task folder in a scratch directory with slug `zz-throwaway`. It returned `run_one: "npx vitest run features/zz-throwaway.feature --reporter=verbose"` and `run_all: "npm test"`. That `run_one`, run as printed, listed both scenarios and exited 0.

The throwaway files were deleted before the commit. Tests (32/32), lint, format and `tsc --noEmit` then passed.

### Note: the path argument can match other files (not blocking)

Vitest keeps every collected file whose relative path **contains** the argument, **ignoring case** (`filterFiles` in Vitest's bundled `cli-api` chunk). With decoy files in place, `run_one` for `features/zz-throwaway.feature` ran 4 files and 7 tests:

| Decoy | Selected |
| ----- | -------- |
| `features/zz-throwaway.feature.bak` | No (not collected: it doesn't end in `.feature`) |
| `features/ZZ-Throwaway.feature` (differs only in case) | **Yes** |
| `features/zzsub/features/zz-throwaway.feature` (nested copy) | **Yes** |
| `src/features/zz-throwaway.feature.test.ts` (unit test) | **Yes** |

The decoys were deleted. The project had no other feature files at the time, so there's nothing for `features/coming-soon-home-link.feature` to collide with now.

### Checklist

§6 (including the three replaced loop items) and §7: all **not run**. No Shinobu questions or approval popups to record yet.

### To watch at `sync`

The husky pre-commit hook runs lint and format check on commits. It ran on the setup commit; it has not yet been observed on a Shinobu git step. The npm audit findings are out of scope.

### Host change: Part B runs in Claude Code

**Human decision (2026-12-01):** the first run is in Claude Code, not Cursor. Where the handoff says Cursor chat, popup or block, read the Claude Code equivalent. This run won't verify Cursor behavior, including its hooks and allowlist matching. Claude Code doesn't copy the Cursor hooks that enforce per-agent tool limits.

Checked before the run, not yet observed:

- **Nested agents:** the `shinobu` subagent has to start each sheep as a subagent of its own. Untested; `start` is the first place it's needed.
- **Expected block at `close`:** `close-scope` step 3 runs `git branch -D <branch>` (`workflow-runtime/skills/close-scope/SKILL.md:51`). The local `.claude/settings.local.json` denies `Bash(git branch -D*)`. The settings were not changed.

**Starting state:** workspace `main` at `16becc0`; project `main` at `39a82bc`, clean, with no extra worktrees; `global-status.json` has no tasks; `worktrees/` is empty.
