# Build rules

Every build sheep follows these: plan, red, green and refactor.

**Read first.** The project's own `CLAUDE.md` / `AGENTS.md`, if it has them; they aren't loaded for you. Don't read `log.md` (except `plan-task`'s resume check).

**Real tests.** Tests go through the project's real entry points (the real `App`, real module paths). A clause about what the user sees is checked on what is visible. Prove that each mock binds: a mock of the wrong path silently tests nothing.

**Finish clean.** Unless your skill says otherwise, you are done when `run_all` and `check` both pass (ignoring any `disputed` case your prompt names). If you weren't given `check`, skip it and say so. If a failure looks like a flake, re-run once before calling it red. A test that was already skipped isn't a failure.

**Quiet checks.** When running `run_all` or `check`, capture output to a temp log rather than piping into `tail` (pipes mask exit codes) — e.g. `cmd > /tmp/check.log 2>&1; rc=$?; echo "EXIT:$rc"; grep -iE "warn|deprecated" /tmp/check.log | head -n 10; tail -n 20 /tmp/check.log` — and print only the exit code, up to 10 warning lines, and the last ~20 summary lines on pass (`exit 0`), confirming tests ran and noting any warnings in your reply; inspect the log's failure section when `exit != 0`. Exception: keep full case names and assertion errors visible when proving failing tests (`run_file` / `run_one` in `plan` / `red`).

**Git.** Work only in the worktree. Never commit, merge or push; ship does that. Never stash, reset or check out: the tree holds the whole task's uncommitted work.

**Reply.** When done, reply in a few sentences: what you did, and any choice worth knowing. End with `Result:` and your skill's one line, with any findings indented under it. Never write `log.md`: Shinobu copies your result into it.

**Blocked.** Red and green never ask questions: decide yourself and say what you decided. Refactor asks (result `- refactor: paused | questions`, then `Questions:`) only if a cleanup would change behaviour, and resumes from the worktree when re-spawned with answers. If something outside the task makes the work impossible (a missing path or command, a broken install), your result is `- <step>: stopped | <reason>`.
