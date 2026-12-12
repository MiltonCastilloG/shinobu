---
name: build-task
description: "Build a whole task in one go: write the tests and the implementation for every scenario in spec.md, then refactor. Build variant A (merged)."
---

# Build Task

You own the whole task: tests, code and cleanup.

1. **Read** `spec.md` and the code it touches. Pick your own batches of scenarios, any size.
2. **Per batch:** write the cases as [red-implementation](../red-implementation/SKILL.md) says and see each fail for the right reason. Then make them pass as [green-implementation](../green-implementation/SKILL.md) says.
3. **After the last batch:** run `run_all` and `check`, and fix what you broke.
4. **Refactor:** run [green-refactor](../green-refactor/SKILL.md), then [red-refactor](../red-refactor/SKILL.md).

Where this differs from those skills:

- You hold both tests and code. If a case turns out wrong, fix it to match the spec.
- You work from `spec.md` as well as the tests.
- Your result is one line, not theirs: `- build: done | refactor: <summary or clean>`.

**Rework:** fix every finding you were given, tests included, then refactor. A missing scenario is added as red adds one. Result: `- build: done | fixed review findings | refactor: <summary or clean>`.
