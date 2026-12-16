# Build rules

Every build sheep follows these: plan, red, green and refactor.

**Read first.** The project's own `CLAUDE.md` / `AGENTS.md`, if it has them; they aren't loaded for you. Don't read `log.md` (except `plan-task`'s resume check).

**Real tests.** Tests go through the project's real entry points (the real `App`, real module paths). A clause about what the user sees is checked on what is visible. Prove that each mock binds: a mock of the wrong path silently tests nothing.

**Finish clean.** Unless your skill says otherwise, you are done when `run_all` and `check` both pass (ignoring any `disputed` case your prompt names). If you weren't given `check`, skip it and say so. If a failure looks like a flake, re-run once before calling it red. A test that was already skipped isn't a failure.

**Git.** Work only in the worktree. Never commit, merge or push; ship does that. Never stash, reset or check out: the tree holds the whole task's uncommitted work.

**Reply.** When done, reply in a few sentences: what you did, and any choice worth knowing. End with `Result:` and your skill's one line, with any findings indented under it. Never write `log.md`: Shinobu copies your result into it.

**Blocked.** Red and green never ask questions: decide yourself and say what you decided. Refactor asks (result `- refactor: paused | questions`, then `Questions:`) only if a cleanup would change behaviour, and resumes from the worktree when re-spawned with answers. If something outside the task makes the work impossible (a missing path or command, a broken install), your result is `- <step>: stopped | <reason>`.
