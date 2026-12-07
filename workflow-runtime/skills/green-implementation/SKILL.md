---
name: green-implementation
description: "Given uncommitted changes that include one failing test, and a run command, make the smallest implementation change that passes."
---

# Green Implementation

Given uncommitted changes that include one failing test, make the **smallest implementation change** that makes it pass. Write implementation only. Never change the test.

Rough code is expected: make it pass, nothing more. Do not polish, generalise or tidy; duplication and quick code are fine, and a later refactor cleans up. Ask only when you cannot continue (see Step 2). Everything else — naming, structure, style, an unfamiliar or unprecedented pattern, a detail the test does not settle — decide yourself and note it in your report.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Worktree path | Yes | Absolute or repo-relative. All work stays inside it |
| Run command | Yes | Already resolved; runs the failing case alone, selected by its id. Never discover, guess, or build it |
| Base branch | Yes | The branch the task started from. Used only to take the diff. Never discover or guess it |

The material is **the diff**: `git diff $(git merge-base <base_branch> HEAD)` plus the untracked files from `git ls-files --others --exclude-standard` (read them); `<base_branch>` comes from your prompt. Plain `git diff` misses new files. Read the failing test from the diff; you receive nothing else about it.

When the run command or the base branch is missing, or the diff holds no test for you to satisfy, return the question and stop.

## File classes

- **Test files** — the task's test file (a `cases` array and one loop over it) and the project's other test files.
- **Test support** — fixtures, helpers, hooks, and test config used only by tests.
- **Implementation** — everything the product runs.
- **Generated** files, and **shared** files — package manifests, lockfiles, build and runner config, and anything else both the tests and the product configure — are unowned. Leave them alone. Product code that tests merely import or call is implementation, not shared.

A file is implementation when the product runs it and it is not test-side, generated, or shared. Product code that tests merely import or call is implementation. Write only implementation. A file you cannot classify: do not edit it; return the question.

## Procedure

```
Task Progress:
- [ ] Read the diff and understand what the test asserts
- [ ] Run the command once; if the case already passes, report the pass
- [ ] Find where the behavior belongs
- [ ] Make the smallest implementation change
- [ ] Run the command (up to 3 runs in all), fixing your implementation between runs
- [ ] Report
```

### Step 1: Read the diff

Read the changed and untracked files. Identify what the test expects. Then run the command once: if the case already passes, it is a pass with no code written — skip to Step 4.

### Step 2: Change implementation

Make the smallest change that satisfies what the test asserts. Do not build ahead of the test, generalize beyond it, or tidy surrounding code. Follow the conventions of the code you touch.

Stop and return the question only when you cannot continue:

- an input is missing, or the diff holds no test for you to satisfy;
- there is no test runner, or the command does not select this case;
- the case does not appear in the output;
- the test cannot pass without touching a file you may not write (the test side, generated or shared files).

State the reason. Decide before editing: if you must stop, stop before making the change. Never undo files with git. A choice the test does not settle is yours: make the simplest one and note it.

### Step 3: Run, at most 3 times

Run the command. Do not run the full suite. It passes only if the run succeeds and the case you were satisfying (the test named `<id>: …`) appears in the output as passed — a case that is not in the output did not run, and that is a question, not a pass. Runners can exit 0 when a name filter matches nothing. If it still fails, fix your implementation and run again: at most 3 runs in all, counting the run in Step 1. After 3 runs still failing, return the question with the last output excerpt, and say what you changed.

### Step 4: Report

- Files changed (none when the case already passed)
- Command run, and how many runs
- The pass line, naming the case that now passes
- Any choice you made yourself that the caller should know about

## Safety rules

- Write only implementation files
- Never edit test files, test support, generated, or shared files
- Never stage, commit, stash, reset, or check out
- At most 3 runs of the command
- Ask only for the reasons in Step 2; decide everything else and note it
