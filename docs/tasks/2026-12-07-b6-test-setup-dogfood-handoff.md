# B6 handoff — dogfood `black-sheep-test-setup` on tetris-clone-frp

**For:** whoever runs B6, whether you or a fresh session. The run itself is human-gated: you ask, the parent agent spawns the black sheep, and you review and commit.

**Reads:** [`test-setup/SKILL.md`](../../workflow-runtime/skills/test-setup/SKILL.md) (canon) · plan §4 B6 in [`2026-12-07-black-sheep-plan.md`](2026-12-07-black-sheep-plan.md) · [`SHINOBU.md` § Black sheep](../SHINOBU.md#black-sheep)

## Where things stand (2026-12-07)

- Black sheep B1–B5 are on `main` (`f9fe557`, pushed). The suite is green on 23 modules.
- Your local `CLAUDE.md` is regenerated with the Black sheep section, so the parent agent knows the parent-only rule.
- The `tetris-clone-frp` clone is on `master` at `cb832c8`, clean and level with `origin/master`.
- Its registry entry has **no `test:` block**.
- It has no runner: `package.json` `test` is the npm placeholder that exits 1, and the dev dependencies are only eslint and prettier.

## What the black sheep will meet

These are the likely places it will stop and ask. Have an answer ready.

| Fact | Why it matters |
|------|----------------|
| `package.json` has `"type": "commonjs"`, but all game code in `public/assets/js/**` is browser **ES modules** (`import`/`export`, loaded by `<script type="module">`). | The runner has to load ESM `.js` under a CommonJS package. Vitest handles that through Vite, but its config may need a `.mjs` name or an `.mts` file. Expect it to choose one, or ask. |
| Code is split into `game-logic/` (reducers, game loop, clock, input), `game-render/`, `lib/` (`redux.js`, `stream.js`, tetromino definitions), `config/`. | The pure logic (reducers, tetrominoes, selectors) is the natural first target, in a node environment. Rendering would need jsdom or canvas fakes. A small harness fits: `test/setup`, maybe a clock fake for `delay-clock.js`. |
| `api.js` makes network calls. | That is the boundary that needs a fake if a later task tests it. It isn't needed for the proof. |
| `pnpm-lock.yaml` and the `devEngines` field both say pnpm. | `run_one` / `run_all` should use pnpm, e.g. `pnpm exec vitest run {test_file} -t {case}` and `pnpm test`. |
| `current-task/` and `worktrees/` exist in the clone but are **not** gitignored there; the registry's `gitignore:` list isn't applied. | The clone is clean today only because both folders are empty or contain only ignored files. If the clean-clone check trips on them, that's this, not a real change. |

## Run

1. In this repo, on `main`, say to the parent agent (not Shinobu):

   > Run black-sheep-test-setup on tetris-clone-frp.

   No consent prompt is expected, because changes stay uncommitted.
2. Answer any `open_questions` it relays. Likely ones: the config file format under `"type": "commonjs"`, and where `test_file` lives, e.g. `tests/{slug}.test.js` or `public/assets/js/__tests__/{slug}.test.js`.
3. Read the summary. It must list the files changed, the `test:` block, and each proof command with its result.

## Check (done-when for B6)

Run these in `projects/tetris-clone-frp` unless noted:

- [ ] `git status` shows only harness changes: the manifest's test script and dev dependencies, the lockfile, runner config, and `test/`. **No product code under `public/` or `server.js` changed.**
- [ ] No Shinobu reference in the project: `git diff; git status --porcelain` files → `grep -rn -i "shinobu\|scenarios.json\|current-task"` finds nothing.
- [ ] No throwaway file is left: no path containing `black-sheep-smoke`.
- [ ] `pnpm test` passes on an empty suite.
- [ ] Back in the workspace, `shinobu-workspace.yaml` has a `test:` block under `tetris-clone-frp` with `{test_file}` and `{case}` in `run_one`, `{slug}` in `test_file`, and the file's comments intact.
- [ ] **Loop check:** commit the harness in the clone (your call: on `master` or a branch). Then run one small real task through Shinobu (`shinobu start …` on tetris-clone-frp) as far as the first red → green, and confirm `run_one` ran exactly one case.

## Report

Write `docs/tasks/<date>-black-sheep-dogfood-report.md` covering:

- the questions it asked, and whether each was legitimate;
- what it built;
- the proof output;
- anything in `test-setup/SKILL.md` that was wrong or missing.

Then flip the B6 row in [`tasks.md`](tasks.md) and record it in [`tasks-done.md`](tasks-done.md).

## If it goes wrong

- **The harness is bad:** the changes are uncommitted, so `git restore . && git clean -fd` in the clone discards them. Check with `git clean -nd` first. Then remove the `test:` block from `shinobu-workspace.yaml` by hand. The writer refuses to overwrite an existing block.
- **It edited product code:** that breaks the skill's write domain. Discard the change and record it in the report as a skill defect.

## Loose end

The branch `black-sheep` still exists locally and on `origin`. Both are fully merged; `git cherry` shows every commit is already on `main`. My attempts to delete them were denied, so run:

```bash
git branch -D black-sheep && git push origin --delete black-sheep
```
