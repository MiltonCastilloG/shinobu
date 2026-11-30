# Shinobu workflow diagrams

Pictures of [`routing.json`](../workflow-runtime/skills/shinobu/routing.json) and the loop. Prose: [`RUNTIME.md`](RUNTIME.md). Who owns which skill: [`OWNERSHIP.md`](OWNERSHIP.md).

## 1. Pipeline

Each box is a step; `sheep-status` runs after every sheep except start and close. ✋ marks the two consents.

```mermaid
flowchart TD
    start --> spec --> scenarios
    scenarios -->|✋ build these?| red
    red --> green
    green -->|a scenario not done| red
    green -->|none left| GR[green-refactor]
    GR --> RR[red-refactor]
    RR --> review
    review -->|ready| acceptance
    review -.->|changes approved: jump| scenarios
    review -.->|spec wrong: jump| spec
    acceptance -->|✋ yes before sync| sync1[sync]
    sync1 --> archive --> sync2[sync]
    sync2 --> integrate --> close --> done
```

`sync` runs twice: routing sends `sync` to `archive`, and to `integrate` once the archive exists (`next_step_when_archived`).

## 2. One loop iteration

```mermaid
sequenceDiagram
    participant S as Shinobu
    participant L as loop.py
    participant R as sheep-red
    participant G as sheep-green
    participant St as sheep-status

    S->>L: next --worktree W
    L-->>S: scenario, feature_path, run_one, base_branch
    S->>R: scenario, worktree, run_one, feature path
    R-->>S: return JSON
    S->>St: --step red
    S->>L: next --worktree W
    S->>G: worktree, run_one, base_branch
    G-->>S: return JSON (no open_questions)
    S->>L: mark-done --id <scenario.id>
    S->>St: --step green
    St-->>S: next_step = red or green-refactor
```

If any sheep returns `open_questions`, Shinobu stops the iteration, asks the human, and re-spawns the same sheep. `mark-done` is skipped.
