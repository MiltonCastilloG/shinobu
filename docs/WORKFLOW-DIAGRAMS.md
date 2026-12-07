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

## 2. The loop

```mermaid
sequenceDiagram
    participant S as Shinobu
    participant L as loop.py run
    participant R as sheep-red
    participant G as sheep-green

    S->>L: run --worktree W
    loop every pending case
        L->>R: scenario, worktree, run_one, test file (sheep_command)
        R-->>L: return JSON
        L->>L: status --step red
        L->>G: worktree, run_one, base_branch (sheep_command)
        G-->>L: return JSON (no open_questions)
        L->>L: flip done, status --step green
    end
    L-->>S: done, next_step = green-refactor
```

If a sheep returns `open_questions`, the run ends there with the position held and hands them to Shinobu. She asks the human and runs `loop.py run --answers …`, which re-packs that same sheep. No flip happens for a green that asked.
