# Short-plan red replay (after Test Run 6)

2026-12-11. One replay of red only, to see whether a shorter plan makes red find more of the old tests it must update. Not a full run.

## Setup

- **Same as Run 6:** project state at Run 6's `plan: done`, red's rules, Sonnet 5.5 medium.
- **Only change:** the plan. Run 6's plan (1,438 words, with a Design list of 8 test files to update) was replaced by a short one (564 words): an overview, then 7 Gherkin scenarios with edge-case rows. It had no requirement ids, no Design section and no file names. Saved as [inputs/short-plan-spec.md](inputs/short-plan-spec.md).
- **The plan was written by the orchestrating session, not by `sheep-plan`.**
- **Run with:** `workflow-runtime/skills/test-run/scripts/quick.py red --config ~/repositories/shinobu-test-runs/short-plan/quick.json`. Output in `~/repositories/shinobu-test-runs/quick/20261211-163317-red/`.
- **Check:** red's tests were copied onto Run 6's finished feature code (`~/repositories/shinobu-test-runs/short-plan/chk/`) and the suites run there. A test that fails against finished code is either an old test red should have updated or a broken new test. Either one would have meant a green → red handback.

## Results

| | Run 6 red (first pass) | Short-plan replay |
|---|---:|---:|
| Plan length | 1,438 words | 564 words |
| Old test files red should have updated but didn't | 7 | 3 |
| New test cases broken against finished code | 3 | 1 |
| Cases written, for 7 scenarios | 7 | 15 (3 already passing) |
| Active time | 5.9 min | 6.2 min |
| Output tokens / API calls | 37,443 / – | 38,420 / 37 |
| Cost | about $1.02 | $1.29 |

The costs are not directly comparable. `claude -p` replays seem to price cache writes at the 1-hour rate.

Suites against the finished code:
- backend unit: 0 fail
- UI unit: 133 pass
- functional UI: 31 pass
- functional backend: 3 fail, 36 pass (`patients-route` ×2, `therapist-profile-route` ×1)
- `test:task`: 2 fail, 93 pass (`referral-partners`, billing case; red's own S1 case)

## What was better

- **Red searched every test folder** for users of what the task changes. In Run 6 it stopped at the plan's list: 7 of the 8 test files it updated were in Design, and all 7 it missed were not.
- **It found** the `app`, `billing-route`, `inbox-assign-flow` and `App.test` updates without being told.
- **No test imports the queue module.** Every case is driven through a request or a page.
- **The failed-retry alert on the session page is really checked.** Run 6's test of it could not fail.

## What was not

- **Missed old tests:** `patients-route`, `therapist-profile-route`, and `referral-partners`. Red looked at `referral-partners` and wrongly dismissed it as "only upload and read dates and fees".
- **Its own S1 case is broken.** Its failure row expects an analysis that already finished to end `failed`, so the case fails 3 of 3 times.
- **Behaviour removal not in the plan.** The plan didn't say that uploading no longer opens the session. `PatientDetail.test.tsx` still passes the `onSessionUploaded` prop that Run 6's code removes, giving typecheck errors.
- **15 cases instead of one per scenario.** Edge-case rows became separate cases.
- **Red ran `git stash`**, which its rules forbid, and popped it straight away. All files came back.

## Verdict and follow-up

A shorter plan without a file list made red search for itself and miss fewer old tests (7 → 3). It was not enough on its own to avoid the handback. This is one replay with a plan written by hand, so the size of the effect is uncertain.

The user's call: quality matters most, so the plan should still name the tests to update, briefly, under each scenario. Red should treat that list as a start, not as complete. Rules changed the same day:
- **Plan:** overview plus Gherkin scenarios, each with a `Tests to update` line, or `none found`, from a search of every test.
- **Red:** checks that list and searches again.
- **Review:** checks every changed old test against the scenarios.

A full B run is needed to judge the change.
