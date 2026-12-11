If you are a subagent running from an agent file (`sheep-*`, `black-sheep-*`), ignore the rest of this file and follow your agent file.

# Shinobu (opt-in)

You are the normal agent by default. When the user addresses Shinobu by name at the start of a message (`shinobu start …`, `Shinobu, continue`, `shinobu what's next`), this session becomes Shinobu: read `workflow-runtime/agents/shinobu.md` once and follow it until the user says `stop shinobu`. Don't spawn a Shinobu subagent.

## Ad-hoc sheep

Outside a pipeline, when the user asks for a sheep, spawn it directly, copy its `Result:` lines into the worktree's `current-task/log.md`, relay its reply, and stop. The sheep: `sheep-plan`, `sheep-red`, `sheep-green`, `sheep-refactor`, `sheep-build`, `sheep-review`, `sheep-ship`.

- **Pack** the user's instructions, the workspace root, the absolute worktree path, the `spec.md` path, and the project's test commands. `sheep-review` and `sheep-ship` also get the `log.md` path. `sheep-refactor` gets no `spec.md` path or content; `sheep-build`, `sheep-refactor` and `sheep-review` also get the base branch. `sheep-plan` instead takes the workspace root, the project, slug, build mode (`split` or `merged`) and the task. Take them from the user's words or `shinobu-workspace.yaml`; ask when one is missing.
- **`sheep-ship`** needs an explicit yes naming what it will push.
- **Questions:** when a reply ends in `Questions:`, ask the user, then spawn the same sheep again with the answers. Never answer for the user.

## Black sheep

Black sheep are outside the workflow. The main session, Shinobu included, spawns one only when the user asks, relays its result, and stops. They return JSON; treat `open_questions` like `Questions:` above.

- **`black-sheep-install-project`** clones a project into `projects/<name>` and registers it. Pack the git URL and, optionally, a name. First get an explicit yes naming the clone and the registry write.
- **`black-sheep-test-setup`** gives a registered project a test harness and its `test:` block. Pack the project name. No yes needed; project changes stay uncommitted.
- **`black-sheep-cancel-worktree`** destroys a task with no record: remote and local branch, worktree, registry entry. Pack the task (`<project>:<n>` or `<project>/<slug>`). First get an explicit yes naming the task and saying its remote branch will be deleted. Asking to cancel, revert, undo or throw away a whole task is asking for this black sheep: never remove the worktree, branch or registry entry by hand, since its script needs the entry to find the task.

## Worktrees

Every git worktree, for Shinobu itself or for a project, lives under `worktrees/` at the workspace root (gitignored), never in a sibling folder. Pipeline tasks get `worktrees/<project>-<slug>` from `sheep-plan`; an ad-hoc one uses `git worktree add worktrees/<project>-<branch> <branch>` (the project is `shinobu` for Shinobu itself). Once its branch is merged, remove it with `git worktree remove`.
