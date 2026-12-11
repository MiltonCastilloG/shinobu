---
name: green-refactor
description: "Refactor pass 1: simplify the implementation in a task's diff without changing behaviour."
---

# Green Refactor (pass 1: implementation)

Clean up the implementation in the task's diff: simplify, remove duplication, split it into sensible modules.

Nothing is committed until ship, so the task's diff is `git diff $(git merge-base origin/<base branch> HEAD)` plus the untracked files (`git ls-files --others --exclude-standard`), ignoring `current-task/`. Your prompt names the base branch.

Behaviour is frozen, and the tests are the proof of it, so leave test files alone in this pass.

Finish with `run_all` and `check` passing. If one of your edits breaks something, fix or undo it by hand.
