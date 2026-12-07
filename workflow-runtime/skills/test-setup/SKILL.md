---
name: test-setup
description: "Give a registered project a standalone test harness and Shinobu the test block (run_one, run_all, test_file) it needs. Leaves project changes uncommitted. Black sheep; parent-only."
---

# Test Setup

Give one registered project what Shinobu's loop needs to run there: a working test runner with a small, standalone harness **in the project**, and a `test:` block **in Shinobu's registry**. The two never mix. The project must not know Shinobu exists.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Project | Yes | A key under `projects:` in `shinobu-workspace.yaml` |

Work in the project's clone, `<workspace>/<path from the registry>` (usually `projects/<name>`), never in a task worktree.

When any of these is true, return the question in `open_questions` and stop, changing nothing:

- the project is not registered;
- it already has a `test:` block (ask whether to replace it; never overwrite);
- the clone has uncommitted changes (`git status --porcelain` is not empty);
- the project's language or runner is one you cannot set up with confidence.

## Standalone rule

Everything you write into the project uses only the project's own language, runner, dependencies and code. Never reference `scenarios.json`, `current-task/`, Shinobu, the workspace, or this skill — in code, config, comments, or scripts. The project, tests included, must keep working if Shinobu is removed.

## Procedure

```
Task Progress:
- [ ] Survey the project
- [ ] Set up the runner and harness
- [ ] Choose test_file, run_one, run_all
- [ ] Prove it with a throwaway file
- [ ] Write the test block
- [ ] Report
```

### Step 1: Survey

Read the manifest(s), lockfile, existing config, and existing tests. Note the language, package manager, workspace layout (monorepo packages, separate front end and back end), what the product talks to across a boundary (HTTP APIs, an LLM, a database, the clock, the file system), and any runner already in use.

An existing runner and existing tests stay. Do not migrate, move, or rewrite them. Add only what is missing.

### Step 2: Runner and harness

The pattern below comes from a project whose functional tests work well. Apply it in the project's own terms and at the project's own scale: a small project gets a small harness.

- **Runner.** The ecosystem's usual runner (Vitest for Vite/TypeScript, pytest for Python, and so on), installed as a dev dependency with the project's package manager. If the project already has one, keep it.
- **A root `test/` folder for test support only:**
  - `setup` — loaded before every test file; resets shared state between tests (fakes, flags, mocks).
  - **Fakes at the boundaries.** One fake per external boundary the product crosses: an in-memory fake for the HTTP API the front end calls, a stub for the LLM client, an in-memory database where the product uses one. Default to success; failures are switched on per test with a small flag (`setLlmFlags({ failProfile: true })`), never by editing the fake.
  - **Canned data** — fixtures and the exact error strings tests assert on, in one place.
  - **Helpers** for repeated arrangement (create a record, build a form, render a page with its providers).
- **An import alias** for `test/` (e.g. `@<project>-test`) so test files import support without long relative paths.
- **Runner config** that loads `test/` setup, sets the right environment per layer (DOM for UI, node for backend), and includes the test files at the location you choose in Step 3. When the project has distinct layers, give each its own config.
- **One run-all script** in the manifest (e.g. `"test": "vitest run"`, or one that runs each layer's config in turn) so `run_all` is a single command.
- **An empty suite passes** (Vitest `passWithNoTests: true`, or the runner's equivalent), so the suite is green before the first task adds a case.

Write domain: test support, runner config, the manifest's test scripts and dev dependencies, and the lockfile the package manager updates. Do not edit product code. If the harness cannot work without a product change (for example, the API client cannot be replaced from outside), stop and return the question.

### Step 3: Choose the Shinobu side

- **`test_file`** — where each task's test file goes, with `{slug}`: e.g. `tests/{slug}.test.ts`, or `ui/src/__tests__/{slug}.functional.test.tsx` when the project is layered. It must sit where the runner config's include pattern picks it up. Each task file holds a `cases` array and one loop naming each test `<id>: Given <given>, when <when>, then <then>` at the top level (see `red-implementation`).
- **`run_one`** — runs one case of one file. Contains `{test_file}` and `{case}`, **unquoted**: both are filled in shell-quoted, and `{case}` becomes the name regex `(^| )<id>: Given `. E.g. `pnpm exec vitest run {test_file} -t {case}`. Run it from the project root.
- **`run_all`** — the whole suite, used as written. E.g. `pnpm test`.

### Step 4: Prove it

1. Get the filled commands exactly as the loop will fill them:

   ```bash
   python3 workflow-runtime/skills/test-setup/scripts/write-test-block.py fill \
     --run-one '<run_one>' --test-file '<test_file>' --slug black-sheep-smoke --case smoke-one
   ```

2. Write the throwaway file at the returned `test_file`: a `cases` array with two cases, `smoke-one` and `smoke-two`, in red-implementation's shape. `smoke-one` imports something from `test/` through the alias and asserts on it, proving setup and alias; `smoke-two` asserts something trivially true.
3. Run the filled `run_one` from the project root. It must run **exactly one** test, `smoke-one`, and pass.
4. Run `run_all`. It must pass and include both smoke cases.
5. Delete the throwaway file. Run `run_all` again. It must still pass.

Any check fails → fix the harness and repeat from 3, at most 3 rounds. Still failing → return the question with the last output; do not write the block.

### Step 5: Write the test block

```bash
python3 workflow-runtime/skills/test-setup/scripts/write-test-block.py write \
  --project <name> --run-one '<run_one>' --run-all '<run_all>' --test-file '<test_file>'
```

The script validates the placeholders, inserts the block as text so the registry's comments are kept, and restores the file if it would not parse as intended. Never edit `shinobu-workspace.yaml` yourself.

### Step 6: Report

Leave every project change **uncommitted**: the user reviews and commits. Confirm `git status` shows no throwaway file.

## Return

```json
{
  "open_questions": [],
  "summary": "tetris-clone-frp: Vitest + root test/ harness (setup, fetch fake, fixtures, @tetris-test alias), passWithNoTests; test block written. Proof: run_one ran 1 test (pass), run_all pass before and after removing the smoke file. Uncommitted: package.json, pnpm-lock.yaml, vitest.config.ts, test/setup.ts, test/fakeApi.ts."
}
```

The summary lists the files changed, the block written, and each proof command with its result.
