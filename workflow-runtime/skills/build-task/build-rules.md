# Build rules

Every build sheep follows these: red, green, refactor and build.

**Read first.** All of `spec.md` (format: [task-format.md](../plan-task/task-format.md)), whatever your job: the tests say what must pass, the spec says why and what shape to build. Then the project's own `CLAUDE.md` / `AGENTS.md`, if it has them; they aren't loaded for you. Don't read `log.md`.

**The diff.** Nothing is committed until ship, so the task's work is `git diff $(git merge-base origin/<Base> HEAD)` plus the untracked files (`git ls-files --others --exclude-standard`), ignoring `current-task/`. `Base` is in `spec.md`'s header.

**Real tests.** Tests go through the project's real entry points (the real `App`, real module paths). A clause about what the user sees is checked on what is visible. Prove that each mock binds: a mock of the wrong path silently tests nothing.

**Finish clean.** Unless your skill says otherwise, you are done when `run_all` and `check` both pass (ignoring any `disputed` case your prompt names). If you weren't given `check`, skip it and say so. If a failure looks like a flake, re-run once before calling it red. A test that was already skipped isn't a failure.

**Git.** Work only in the worktree. Never commit, merge or push; ship does that. Never stash, reset or check out: the tree holds the whole task's uncommitted work.

**Log and reply.** When done, append your skill's one line to `log.md` and reply in a few sentences: what you did, and any choice worth knowing.

**Blocked.** Red, green and build never ask questions: decide yourself and say what you decided. Refactor asks (`- refactor: paused | questions`, ending with `Questions:`) only if a cleanup would change behaviour, and resumes from the worktree when re-spawned with answers. If something outside the task makes the work impossible (a missing path or command, a broken install), log `- <step>: stopped | <reason>` and end your reply with it.
