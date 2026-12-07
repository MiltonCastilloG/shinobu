# Black sheep — design

Date: 2026-12-06. Replaces the Stage 3 plan in [`SHINOBU_NEXT_STEPS.md`](../SHINOBU_NEXT_STEPS.md) ("audit, then `black-sheep-testing-scaffold`").

## Concept

**Sheep** work for the pipeline. Shinobu spawns them as steps, though most can also be spawned ad hoc.

**Black sheep** (`black-sheep-*`) work *for* the pipeline but are not *part* of it. They prepare or repair the ground the pipeline runs on.

- **Only the parent agent spawns them**, and only when the user asks. Shinobu never spawns a black sheep. No black sheep appears in `routing.json`, in a status `next_step`, or in `shinobu.md` as something to spawn. Shinobu may suggest one in a reply, e.g. "this project has no `test:` block; ask for black-sheep-test-setup".
- **Sheep contract.** A black sheep returns JSON with `open_questions` and `summary`. It stops and asks instead of guessing, and the parent puts its questions to the user with `AskUserQuestion`.
- **No pipeline state.** A black sheep never writes a task's `status.json`, and `sheep-status` never runs after one.
- **Consent.** Before spawning `black-sheep-cancel-worktree` or `black-sheep-install-project`, the parent gets an explicit yes that names the side effect. For cancel, the yes must name the task and say that the remote branch will be deleted. `black-sheep-test-setup` needs no yes, because it leaves its changes uncommitted.
- **Canon.** Each black sheep's skill is its canonical definition. The docs give a short description and link to the skill.

## Packaging

Each black sheep has a thin agent and one skill, like every other sheep (approach A):

| Agent | Skill | Script |
|---|---|---|
| `workflow-runtime/agents/black-sheep-test-setup.md` | `skills/test-setup/` | `test-setup/scripts/write-test-block.py` (`fill` resolves `run_one` with `loop.py`'s own code for the proof; `write` inserts the registry block. The harness work is judgment, and the proof step is its check) |
| `workflow-runtime/agents/black-sheep-cancel-worktree.md` | `skills/cancel-task/` | `cancel-task/scripts/cancel-task.py` |
| `workflow-runtime/agents/black-sheep-install-project.md` | `skills/install-project/` | `install-project/scripts/add-project.py` |

Destructive and registry work runs only through scripts, never through the model's free-form shell commands.

## The three black sheep

### `black-sheep-test-setup`

Gives a registered project a standalone test harness and gives Shinobu the `test:` block it needs to run the loop.

**Input:** a project name that is in `shinobu-workspace.yaml`.

1. Resolve `projects/<name>`. Stop if the clone has uncommitted changes (`git status --porcelain` is not empty). Stop and ask if the project already has a `test:` block.
2. Survey the language, the package manager, and any existing runner or tests. Keep an existing runner and existing tests. Add only the harness pieces that are missing.
3. Build a harness in the project's own terms. The pattern comes from JUNG, but the skill describes it in its own words and does not point at `projects/project-jung`, because `projects/` is gitignored:
   - the runner installed as a dev dependency;
   - a root `test/` folder holding setup, helpers, canned fixtures, and fakes for external boundaries (network, LLM, clock where relevant);
   - an import alias for `test/`;
   - a runner config that includes the test locations;
   - one run-all script in the manifest;
   - an empty suite that passes (e.g. Vitest `passWithNoTests`).
4. **Standalone.** Nothing written into the project references Shinobu, `current-task/`, `scenarios.json`, or the workspace. The project must keep working if Shinobu is removed. This is the same rule as red-implementation's.
5. Choose the Shinobu side:
   - `test_file`: a per-task pattern containing `{slug}`, e.g. `tests/{slug}.test.ts`;
   - `run_one`: contains `{test_file}` and `{case}`, unquoted. `loop.py` fills both, shell-quoted, and `{case}` is the name regex `(^| )<id>: Given `;
   - `run_all`: runs the whole suite.
6. **Prove it.** Write a throwaway cases-array test file at `test_file` for the slug `black-sheep-smoke`, in the shape red-implementation describes, with two cases. Fill `run_one` the way `loop.py` does and check that it runs exactly one case, which passes. Run `run_all` and check that it passes. Delete the throwaway file, then run `run_all` again and check that it still passes. If any check fails, report it in `open_questions` and do not write the block.
7. Add the `test:` block under the project's entry in `shinobu-workspace.yaml` with `write-test-block.py`. The script validates the placeholders, inserts the block as text so comments are kept, and re-parses the file to check it.

Project changes stay **uncommitted**, for the user to review and commit.

**Returns:** the files changed in the project, the `test:` block written, and each command run with its result.

### `black-sheep-cancel-worktree`

Destroys an ongoing task with no archive and no record.

**Input:** a task id (`<project>:<n>`) or `<project>/<slug>`.

`cancel-task.py --task <task_ref> [--workspace-root <dir>]` runs these steps in order:

1. Resolve the task in `global-status.json` to find its worktree path. Take the project's git root and remote from the registry, and capture the branch from the **project repo's** `git worktree list --porcelain`. If the ref matches no task, fail without deleting anything. If a worktree exists for the slug but no registry entry does, return the question and delete nothing.
2. Remote: if `git ls-remote --heads <remote> <branch>` finds the branch, run `git push <remote> --delete <branch>`. This always happens; the consent was given before the spawn.
3. Teardown: `close-scope/scripts/teardown-worktree.sh <ws> <wt> <project_git_root>` removes the folder, prunes the git worktree, and runs `branch -D`, all in the project's repo.
4. Unregister: `close-scope/scripts/unregister-global-status.sh`. If `active_task` pointed at this task, it moves to the next remaining task, as the script already does.
5. Regenerate `shinobu.code-workspace` with `<workspace_root>/scripts/generate-code-workspace.sh`, or skip when that script is absent.

Every step skips when its target is already gone. If a step fails, the script stops there. The registry entry is removed last, so a re-run can still resolve the task and finish the cancel. The script prints one JSON report.

**Prerequisite fix.** `teardown-worktree.sh` currently runs `worktree list`, `prune` and `branch -D` in the workspace's repo. A project worktree is registered in `projects/<project>`'s repo, so for every project except `shinobu` the branch and a stale registration were left behind; this affects `sheep-close` too. The script gains an optional `git_root` argument, falling back to the worktree's own repo and then the workspace root. close-scope passes the project root.

**Never touches:** `docs/archive/`, the default branch, or other worktrees and branches. There's no archive check: unlike close-scope §2, cancel never requires archive files.

**Returns:** the task id, the worktree removed, the local branch deleted, the remote branch deleted, and anything skipped.

### `black-sheep-install-project`

Adds a project to Shinobu.

**Input:** a git URL and an optional name (default: the repo name from the URL, without `.git`).

`add-project.py --url <url> [--name <name>]` runs these steps:

1. Stop if `shinobu-workspace.yaml` is missing (run `install.py` first), the name is already registered, or `projects/<name>` already exists.
2. Clone into `projects/<name>`. Detect the default branch from `refs/remotes/origin/HEAD`.
3. Detect the package manager from the lockfile: `pnpm-lock.yaml` → `pnpm install`, `package-lock.json` → `npm install`, `yarn.lock` → `yarn install`, none → `[]`. Run that install once in the clone, so `copy: node_modules` has something to copy into new worktrees.
4. Append the entry to the registry as text, so existing comments are kept. The entry has:
   - `url` and `path: projects/<name>`;
   - `git.default_branch` and `git.remote: origin`;
   - the default `copy` list (`.env`, `.env.*`, `node_modules`);
   - `post_create`;
   - the default `gitignore` list (`worktrees/`, `docs/archive/`);
   - **no** `test:` block.

If the clone or the install fails, report it and leave nothing registered.

**Returns:** the entry written, the install result, and a suggestion to run `black-sheep-test-setup` next.

## Ownership change

`global-status.json` now has two writers that remove tasks: `sheep-close` (via close-scope) and `black-sheep-cancel-worktree` (via cancel-task). Both use `unregister-global-status.sh`. The "Only sheep-close should call this" header comments in `unregister-global-status.sh` and `teardown-worktree.sh` widen to name cancel-task.

`shinobu-workspace.yaml` gains writers too: install-project adds entries, and test-setup adds `test:` blocks.

## Permissions (`.cursor/hooks/agent-permissions.json`)

| Agent | read | write | delete | shell |
|---|---|---|---|---|
| `black-sheep-test-setup` | ✓ | ✓ | ✓ (throwaway smoke file) | ✓ |
| `black-sheep-cancel-worktree` | ✓ | ✗ | ✗ | ✓ (runs its script) |
| `black-sheep-install-project` | ✓ | ✗ | ✗ | ✓ (runs its script) |

Every other key is `false`, the same as for the existing sheep.

## Tests

New smoke tests in `tests/smoke/`, registered in `test.py`:

- **`black_sheep.py`** — structure:
  - every `black-sheep-*` agent has its skill;
  - every agent's frontmatter `name` matches its filename;
  - every agent has a permissions entry;
  - no `black-sheep-*` appears in `workflow-runtime/skills/shinobu/routing.json` or in `workflow-runtime/agents/shinobu.md`.
- **`cancel_task.py`** — setup: a temp repo with a bare `origin`, a registered worktree whose branch has been pushed, and a temp `global-status.json` whose `active_task` is that task. Run `cancel-task.py`, then check:
  - the folder, the local branch and the remote branch are gone;
  - the registry entry is removed and `active_task` has moved;
  - a second run reports only skips;
  - an unknown ref exits non-zero and deletes nothing.
- **`install_project.py`** — setup: a local bare repo as the URL, holding a `pnpm-lock.yaml`; the install command stubbed out, e.g. through a `PATH` shim; and a temp registry that has comments. Check:
  - the entry is appended with the right `default_branch` and `post_create`;
  - the comments are preserved;
  - installing the same name again is refused and leaves the registry unchanged.
- **test-setup** — no smoke test. It is checked by dogfooding on a registered project with no `test:` block (e.g. `tetris-clone-frp`), reported in `docs/tasks/`.

## Doc changes

Each doc gets a short concept paragraph, a one-line description of each black sheep, and a link to its skill as canon.

- **`docs/SHINOBU.md`:** "Black sheep (later)" becomes "Black sheep". It covers the concept, the parent-only rule, consent, and the three one-liners.
- **`docs/SHINOBU_NEXT_STEPS.md`:** Stage 3 becomes these three black sheep. The "Test runner" and "Black sheep membership" rows are updated.
- **`docs/tasks/tasks.md`:** the Stage 3 row is updated to match.
- **`docs/OWNERSHIP.md`:** new Agents, Skills and Scripts rows, and the two-writer note for `global-status.json`.
- **`workflow-runtime/rules/shinobu-default.md`:** a new "Black sheep" section with:
  - the parent-only rule, and that Shinobu only suggests;
  - each black sheep's inputs;
  - the explicit-yes rule for cancel and install.

  Then re-run `install.py` to regenerate `CLAUDE.md` and `.cursor/rules/shinobu-default.mdc`, and commit the `.mdc`. The `rule_drift` smoke keeps them in sync.
- **`README.md`:** add a "Black sheep" row to the runtime table next to the Sheep row (line 14). Add one line beside the ad-hoc paragraph. Change line 118 to say that `sheep-close` and `black-sheep-cancel-worktree` remove entries from `global-status.json`.

## Out of scope

- Shinobu spawning black sheep, and any automatic chaining (install → test-setup).
- Registering an existing local repo without cloning it.
- Writing a `test:` block for a project that already has a runner, without the harness work. Test-setup handles that case anyway: it keeps the runner and adds only what is missing.
- Committing or pushing project changes from test-setup.
