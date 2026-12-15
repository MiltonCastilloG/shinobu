# Analysis queue
Project: jung-tr6-b · Slug: analysis-queue-tr6b · Base: tr4/base-b · Build: split
Source: task row 2.12 (analysis-queue)

## Overview
Today, uploading a session or assigning one from the Inbox makes the therapist wait until its analysis is done. Analyses should run in the background instead: one at a time, in the order they were asked for, and never twice for the same session. The therapist gets an answer at once, sees the session as Pending, and can leave. A session left unfinished by a crash is picked up again by itself. A failed one waits for the therapist to press Retry.

What an analysis does, and the text it is given (only the transcript and the therapy type), stays the same. Everything else about uploads works as before: txt and docx files, the required date, the fee saved with the session, the session list, reading a finished analysis, and uploading again after a delete.

## Scenarios
- S1: Given a patient When the therapist uploads a session Then the response returns at once with the session `pending` And its analysis finishes in the background, so it later reads `complete`
  - the analysis fails → the session ends `failed`
  - several sessions waiting → analyzed one after the other, in order
  - the same session asked for again while waiting or running → analyzed once
  - the session is deleted while its analysis runs → it stays deleted, and the next one still runs
- S2: Given an Inbox session When the therapist assigns it to a patient Then the response returns at once with the session `pending` And it is analyzed in the background
  - on the Inbox page → the card goes away and the confirmation shows, as before
- S3: Given sessions with a patient left `pending` by a crash When the server starts or a sync run begins Then each is analyzed, once
  - already waiting or running → not analyzed twice
  - failed, deleted, or without a patient → left alone
  - the app is loaded without starting the server → nothing is analyzed
- S4: Given a failed session with a patient When `POST /api/sessions/:id/retry` is called Then it returns at once with the session `pending` and no error message And it is analyzed again
  - missing or deleted → 404 "Session not found"
  - no patient → 409 "Session has no patient"
  - not failed, including a second call while pending → 409 "Only failed sessions can be retried"
  - no error ever contains the calendar event's title
- S5: Given the patient page When the therapist uploads a session Then "Uploaded! Your analysis will be ready in a few minutes" shows And they stay on the page, with the new session listed as Pending
  - while the upload is being sent → no "Uploading…" text
- S6: Given a failed session When the therapist clicks Retry on the patient page or on the session page Then it goes back to Pending / "Analysis in progress…"
  - the request fails → an alert shows and the session stays Failed
- S7: Given a pending session on the patient page or the session page When its analysis finishes Then the page shows it as complete or failed without a reload, checking every 3 seconds
  - nothing pending, or the therapist leaves the page → it stops checking
