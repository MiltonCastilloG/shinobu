# Scenario format

**`scenarios.json`** — scenario-maker writes this schema. The same file is the scenario list and the loop cursor: one object per scenario, and `done` is the flag the loop reads and flips.

The caller packs the output path (usually `current-task/scenarios.json` under the worktree).

Scenarios define **what** to build as checkable behaviors. They do **not** name implementation steps or file paths.

`scenarios.json` is a **pipeline file, not test input**. No test imports it; it is archived when the task closes. Red copies each scenario's `id` and `scenario` into a case in the task's test file, where they become the test's name. The test file is what stays in the project.

## File structure

```json
{
  "meta": { "schema": "scenarios.v3" },
  "feature": {
    "title": "Order history",
    "as_a": "customer",
    "i_want": "to see my past orders",
    "so_that": "I can check what I bought and when"
  },
  "scenarios": [
    {
      "id": "history-lists-orders",
      "scenario": "Given a customer with three orders placed on different days And one of them is cancelled And another customer has an order When the customer opens the order history page Then the three orders are listed newest first And the cancelled order shows a Cancelled label And the other customer's order is not listed",
      "done": false
    },
    {
      "id": "history-filter-by-year",
      "scenario": "Given a customer with orders in 2025 and 2026 When the customer picks 2025 in the year filter Then only the 2025 orders are listed And they stay newest first",
      "done": false
    },
    {
      "id": "history-open-order",
      "scenario": "Given a customer with one order When the customer clicks that order in the history Then the order's detail page opens And it shows the items, the total and the delivery address",
      "done": true
    }
  ]
}
```

| Field | Required | Notes |
| ----- | -------- | ----- |
| `meta.schema` | Yes | Always `"scenarios.v3"` |
| `feature.title` | Yes | The feature, one line |
| `feature.as_a` / `i_want` / `so_that` | Yes | One set for the feature |
| `scenarios` | Yes | Array, **ordered by dependency** (prerequisites first) |
| `scenarios[].id` | Yes | Stable id — see Scenario ids |
| `scenarios[].scenario` | Yes | One plain Gherkin sentence — see Scenario sentence |
| `scenarios[].done` | Yes | `false` when written. Only the loop sets `true` — scenario-maker never does |

The file is valid JSON. Write no comments and no trailing commas.

No other fields. Do not add `title`, `given`, `when`, `then`, `order`, `depends_on`, `status`, or a per-scenario `spec` pointer.

## Scenario sentence

`scenario` is one line of plain text:

- No newlines.
- It starts with `Given `.
- It contains `When ` and then `Then `, in that order.
- `And ` / `But ` may follow any of the three.
- Each keyword is capitalised and followed by a space.
- No more than **five outcomes** from `Then` onwards: the `Then` clause plus up to four `And` / `But` clauses.

No step syntax, no placeholders, no tables. The test name is built as `<id>: <scenario>`, so it always starts with `<id>: Given `.

## Scenario ids

Each scenario has a stable id, like a spec requirement id: lowercase kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`), **unique** in the file. A single test is selected by the name prefix `<id>: Given `, so the pattern is strict. A caller packs **id + scenario** by reading one object — no prose parsing.

Do not reuse an id. Do not change an id after that entry is `done: true`.

## Order

The `scenarios` array order is the dependency order. Array position is the only ordering — there is no `order` field. Prerequisites come first, so the first `done: false` entry is always the next buildable scenario.

## Scenario rules

Scenarios are **functional**: each one exercises a whole piece of behaviour through what the product exposes, not one rule of one function.

- **Observable surface only.** A scenario is driven and checked through what a user or API client can see: a page, a request, a response. Never through an internal function or computed value. "When the patient's last session is determined" is not a scenario; "When the therapist opens the patient list" is.
- **One scenario per user-visible behaviour.** Fold its edge cases into the same sentence as extra `Given` / `And` setup and `And` outcomes, as long as they share the same `When`. For example: ordering by last session, deleted sessions ignored, Inbox sessions ignored and ties broken by name are all one scenario about the list's default order.
- **Size.** A small task usually needs 2–5 scenarios; a large one rarely more than 8. More than 8 almost always means unit-level scenarios: merge them before writing.
- **Coverage.** Every spec requirement must appear in some scenario's outcomes.

**Don't:** goal-shaped scenarios ("make the hero better"); scenarios driven through internals; skip a spec requirement; invent unstated product specifics.

## Split (before ordering)

Split a scenario only when:

- its `When` differs — a different user action; or
- the sentence would exceed **five outcomes** from `Then` onwards.

Otherwise merge: two scenarios with the same `When` are one scenario. Split or merge first, then order the result by dependency.

## No product open_questions

Scenarios are a transform of the spec, not an interview. scenario-maker raises **no product `open_questions`**. A spec too vague to yield testable scenarios is reported as `spec_incomplete` with `gaps`, and nothing is written.

## Amend

When the file already exists and any scenario has `done: true`: **append** each new scenario as a **new object with `done: false`** at the end of `scenarios`. Do not rewrite, reorder, flip back, or restyle any entry with `done: true`. Entries with `done: false` may be replaced only when **no** entry is `done: true` (first write / full rewrite).

An amend never edits the `feature` block or an existing id.

## Example of an amend

Given the example above, a new requirement arrives. The amend appends below `history-open-order` — it does not edit `history-open-order`:

```json
{
  "id": "history-download-invoice",
  "scenario": "Given a customer with a delivered order When the customer clicks Download invoice on the order's detail page Then a PDF invoice for that order downloads",
  "done": false
}
```
