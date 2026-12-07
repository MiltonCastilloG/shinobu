# Black sheep — build plan

**Design (binding):** [`../future-tasks/2026-12-06-black-sheep-design.md`](../future-tasks/2026-12-06-black-sheep-design.md). This plan lists the jobs, the order they run in, which files each job may write, and when each job is done. It does not reopen the design.

**Reads:** [`SHINOBU.md`](../SHINOBU.md) · [`OWNERSHIP.md`](../OWNERSHIP.md) · [`red-implementation/SKILL.md`](../../workflow-runtime/skills/red-implementation/SKILL.md) (the cases-array shape and the Standalone rule) · [`loop.py`](../../workflow-runtime/skills/shinobu/scripts/loop.py) (how `run_one` is filled).

---

## 1. Amendments to the design, found while planning

These are already applied to the design doc.

| # | Amendment | Why |
|---|-----------|-----|
| A1 | `teardown-worktree.sh` takes the git root from the worktree's own repo, not from the workspace root. | A project worktree (`worktrees/<project>-<slug>`) is registered in `projects/<project>`'s repo. The script ran `git worktree list`, `prune` and `branch -D` in the workspace repo, so for every project except `shinobu` it left the branch and a stale registration behind. This affects close today. |
| A2 | Cancel is `cancel-task.py`, not `.sh`. | It has to read the registry YAML (the project path and remote). Python with PyYAML matches `add-project.py` and the other registry scripts. |
| A3 | Cancel order: resolve → remote delete → teardown → unregister → regen. | The registry entry is the only way to find the task again. Removing it last means a re-run after any failed step can still resolve the task and finish. |
| A4 | Test-setup writes the `test:` block through `test-setup/scripts/write-test-block.py`. | The design says registry writes go through scripts. The model still makes all the harness decisions; the script only inserts and validates the block. |
| A5 | Install does not regenerate `shinobu.code-workspace`. *(Found during B2.)* | That file lists only `worktrees/`, so an install never changes it. |
| A6 | `write-test-block.py fill` resolves `run_one` by importing `loop.py`'s function. *(Found during B4.)* | The proof then fills commands with the loop's own code, not a copy that could drift. |

---

## 2. Job graph

```text
B1  teardown git-root fix
 │
 ├──────────┬──────────┐
B2 install  B3 cancel  B4 test-setup        ← parallel, disjoint write domains
 └──────────┴──────────┘
 │
B5  wiring: permissions, test.py, structure smoke, rule, docs
 │
B6  dogfood test-setup (human-run)
```

B1 runs first because B3 depends on it and it is the only change to an existing pipeline script. B2 does not need B1, but running it after B1 keeps one green baseline.

---

## 3. Write domains

A job may create, modify or delete files only inside its own domain. Shared files (`test.py`, `agent-permissions.json`, the rule, docs) belong to B5 alone.

| Path | B1 | B2 | B3 | B4 | B5 |
|------|----|----|----|----|----|
| `workflow-runtime/skills/close-scope/scripts/teardown-worktree.sh` | ✎ | — | — | — | — |
| `workflow-runtime/skills/close-scope/SKILL.md` | ✎ | — | — | — | — |
| `tests/smoke/teardown_project_repo.py` | ✎ | — | — | — | — |
| `workflow-runtime/agents/black-sheep-install-project.md`, `skills/install-project/**` | — | ✎ | — | — | — |
| `tests/smoke/install_project.py` | — | ✎ | — | — | — |
| `workflow-runtime/agents/black-sheep-cancel-worktree.md`, `skills/cancel-task/**` | — | — | ✎ | — | — |
| `tests/smoke/cancel_task.py` | — | — | ✎ | — | — |
| `workflow-runtime/agents/black-sheep-test-setup.md`, `skills/test-setup/**` | — | — | — | ✎ | — |
| `tests/smoke/test_block.py` | — | — | — | ✎ | — |
| `close-scope/scripts/unregister-global-status.sh` (header comment only) | — | — | — | — | ✎ |
| `teardown-worktree.sh` (header comment only, after B1) | — | — | — | — | ✎ |
| `test.py`, `.cursor/hooks/agent-permissions.json`, `tests/smoke/black_sheep.py` | — | — | — | — | ✎ |
| `workflow-runtime/rules/shinobu-default.md`, `.cursor/rules/shinobu-default.mdc` | — | — | — | — | ✎ |
| `README.md`, `docs/SHINOBU.md`, `docs/SHINOBU_NEXT_STEPS.md`, `docs/OWNERSHIP.md`, `docs/tasks/tasks.md`, `docs/tasks/tasks-done.md` | — | — | — | — | ✎ |

Until B5, a worker runs its own smoke directly:

```bash
python3 -c "from pathlib import Path; from tests.smoke import <module>; <module>.run(Path('.'))"
```

---

## 4. Jobs

### B1 — teardown uses the worktree's own repo

**Scope**
- `teardown-worktree.sh <workspace_root> <worktree_path> [git_root]`. When `git_root` is given, use it. Otherwise, if the worktree folder exists, use `git -C <wt> rev-parse --path-format=absolute --git-common-dir`, then its parent. As a last resort, fall back to the workspace root, as today.
- Capture the branch from *that* repo's `worktree list --porcelain` **before** `rm -rf`.
- close-scope `SKILL.md` §3: pass the project's git root (the registry `path`, resolved) as the third argument.

**Not in scope:** any change to close's order or prerequisites.

**Done when**
- New smoke `teardown_project_repo.py` passes. Fixture: a temp workspace that is itself a git repo, plus a separate project repo with a worktree under `<ws>/worktrees/`. Run the script with and without `git_root`. Check that the folder is gone, the project repo has no registration for it, and the branch is gone from the project repo.
- `python3 test.py` is green.

### B2 — `black-sheep-install-project`

**Scope**
- `skills/install-project/scripts/add-project.py --url <url> [--name <n>] [--workspace-root <dir>]`. The default root is the repo containing the script.
- Name: default from the URL (strip the path and `.git`). It must match `^[a-z0-9][a-z0-9-]*$`; otherwise exit non-zero.
- Refuse, exit non-zero and change nothing when:
  - the registry is missing;
  - the name is already registered;
  - `projects/<name>` exists.
- `git clone`, then the default branch from `symbolic-ref refs/remotes/origin/HEAD` (fallback: the clone's current branch).
- Lockfile → `post_create`: `pnpm-lock.yaml` → `pnpm install`, `package-lock.json` → `npm install`, `yarn.lock` → `yarn install`, none → `[]`. Run the install in the clone. If the clone or the install fails, remove the clone, exit non-zero, and register nothing.
- Append the entry as text at the end of the file, indented under `projects:`, with the fields in design §install step 4. Re-parse with PyYAML and check the entry. On a mismatch, restore the original bytes and exit non-zero.
- Print exactly one JSON line: `{status, name, path, url, default_branch, post_create, install, errors}`.
- `SKILL.md`:
  - inputs;
  - "run the script, never hand-edit the registry";
  - stop-and-ask cases;
  - the return shape;
  - "suggest black-sheep-test-setup next".
- Agent `black-sheep-install-project.md` in the existing sheep frontmatter style, with a description line `"Black sheep. Parent-only. Skill: install-project."`. Its body says: a black sheep, spawned only by the parent agent after an explicit yes; never by Shinobu; never writes `status.json`.

**Done when** smoke `install_project.py` passes. Fixture:
- a local bare repo (default branch `trunk`, with a `pnpm-lock.yaml`) as the URL;
- a `PATH` shim `pnpm` that writes a marker file;
- a temp registry with comments and one existing entry.

Checks:
- the entry is appended with `default_branch: trunk` and `post_create: [pnpm install]`, and the marker exists;
- every original comment line is still present, byte for byte;
- a second run with the same name exits non-zero and leaves the registry unchanged;
- a bad URL exits non-zero and leaves no `projects/<name>`.

### B3 — `black-sheep-cancel-worktree`

Depends on B1.

**Scope**
- `skills/cancel-task/scripts/cancel-task.py --task <ref> [--workspace-root <dir>]`. `<ref>` is `<project>:<n>` or `<project>/<slug>`.
- **Resolve:**
  - Find the task in `global-status.json` → worktree path. Read the project's `path` and `git.remote` from the registry.
  - Capture the branch from the project repo's `worktree list --porcelain`. That works even when the folder is gone and the entry is `prunable`.
  - If the ref matches no task, exit non-zero and delete nothing.
  - With `<project>/<slug>`: if no task matches but `worktrees/<project>-<slug>` exists, print `status: "question"` and delete nothing.
- **Order (A3):**
  1. Remote delete: `ls-remote --heads <remote> <branch>`; if found, `push <remote> --delete <branch>`.
  2. Teardown: `teardown-worktree.sh <ws> <wt> <project_git_root>`.
  3. Unregister: `unregister-global-status.sh <ws> <id>`.
  4. Regen: run `<workspace_root>/scripts/generate-code-workspace.sh` if it exists, otherwise `skip`.

  Each step skips when its target is already gone. If a step fails, stop there and exit non-zero, so a re-run resumes.
- Print one JSON line: `{status, task_id, worktree, branch, remote_branch, steps: {remote, teardown, unregister, regen}, errors}`. Each step is `done` / `skip` / `failed`.
- `SKILL.md`:
  - inputs;
  - "run the script, never rm or git by hand";
  - no archive and no record;
  - never touches `docs/archive/`, the default branch, or other worktrees;
  - the return shape.
- The agent, like B2's.

**Done when** smoke `cancel_task.py` passes. Fixture:
- a temp workspace;
- a project repo with a bare `origin`;
- a task worktree whose branch has been pushed;
- `global-status.json` with that task as `active_task` plus one other task;
- a registry naming the project.

Checks:
- the folder, the local branch, the remote branch and the project-repo registration are all gone;
- the entry is removed and `active_task` is now the other task;
- a second run with the same ref exits non-zero with "no such task";
- with the registry entry kept but the folder already deleted, a run finishes with teardown `skip` and the rest `done`;
- an unknown ref changes nothing;
- the slug-only folder case returns `question` and deletes nothing.

### B4 — `black-sheep-test-setup`

**Scope**
- `skills/test-setup/SKILL.md`, the canon:
  - inputs;
  - the clean-clone and existing-block stops;
  - survey;
  - the harness pattern in its own words (the design's bullet list, with JUNG named as the origin but no path to it);
  - the Standalone rule;
  - choosing `test_file` / `run_one` / `run_all` (placeholders, quoting, the `(^| )<id>: Given ` name regex);
  - the two-case proof with the exact steps from the design;
  - "leave project changes uncommitted";
  - the return shape.
- `skills/test-setup/scripts/write-test-block.py --project <n> --run-one <s> --run-all <s> --test-file <s> [--workspace-root <dir>]`:
  - Validate: `run_one` contains `{test_file}` and `{case}`, and `test_file` contains `{slug}`.
  - Refuse when the project is missing or already has a `test:` key.
  - Insert the block as text at the end of that project's entry, indented to match. Re-parse and check, restoring on a mismatch.
  - Print one JSON line.
- The agent, like B2's, with the extra note that it writes only inside `projects/<name>`, plus the registry through the script.

**Done when**
- Smoke `test_block.py` passes. Fixture: a temp registry with comments and three projects. Insert into the middle project and check that:
  - the parsed `test` matches;
  - the other entries are unchanged;
  - the comments are kept;
  - a second insert is refused;
  - a `run_one` without `{case}` is refused;
  - an unknown project is refused.
- The proof steps in `SKILL.md` match `loop.py`'s fill exactly: same placeholders, same quoting.

### B5 — wiring and docs

Depends on B2, B3 and B4.

**Scope**
- `agent-permissions.json`: three keys per the design table. Every other key is `false`.
- `test.py`: register `teardown_project_repo`, `install_project`, `cancel_task`, `test_block` and `black_sheep`.
- `tests/smoke/black_sheep.py`:
  - each `black-sheep-*.md` has `name:` equal to its filename, an existing `skills/<skill>/SKILL.md` named in its description, and a permissions key;
  - no `black-sheep-` string appears in `skills/shinobu/routing.json` or `agents/shinobu.md`;
  - the enforce hook allows `Shell` for each black sheep.
- Header comments in `unregister-global-status.sh` and `teardown-worktree.sh` name cancel-task alongside sheep-close.
- `workflow-runtime/rules/shinobu-default.md`: a "Black sheep" section, then run `python3 install.py` and commit the regenerated `.mdc`. The `rule_drift` smoke must pass.
- Docs per the design's "Doc changes" section, plus a black sheep entry in `tasks-done.md`.

**Done when**
- `python3 test.py` is green on all modules.
- `grep -rn "testing-scaffold" docs/ workflow-runtime/` finds nothing outside `docs/archive/`.

### B6 — dogfood test-setup (human-run)

Depends on B5.

**Checklist**
1. Pick a registered project with no `test:` block (`tetris-clone-frp`), with a clean clone.
2. Ask the parent agent for black-sheep-test-setup on it.
3. Check:
   - the project diff is uncommitted and contains no Shinobu reference (`grep -rn -i "shinobu\|scenarios.json\|current-task" <diff files>` finds nothing);
   - the `test:` block is present;
   - `run_all` passes;
   - no `black-sheep-smoke` file is left.
4. Run one real Shinobu task on it through the first red → green, to confirm `run_one` selects the case.
5. Write `docs/tasks/<date>-black-sheep-dogfood-report.md`.

---

## 5. Risks

| Risk | Mitigation |
|------|-----------|
| B1 changes the close path for live tasks (`castlemill-landing:1` is open). | B1's smoke covers both the project-repo and workspace-repo cases. Don't close the live task until B1 is merged. |
| Text-appending to a hand-edited registry breaks the YAML. | Re-parse after every write and restore the original bytes on a mismatch (B2, B4). |
| Remote branch deletion is irreversible. | The parent's explicit yes names the remote branch. The script deletes only the exact branch captured from the task's worktree. |
| test-setup, which is judgment-driven, edits product code. | The skill keeps it to test files, test support, the runner config and dev dependencies. Leaving changes uncommitted means the user reviews every edit. |
