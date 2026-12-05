# JobPilot: application tracker and answer library

An application tracker and answer library with paced automation and human approval. A browser assistant fills in forms from saved, truthful answers, but a person approves every submission.

## The problem

Applying to many part-time jobs means retyping the same facts, losing track of what was sent where, and sometimes contradicting yourself between forms. I wanted one source of truth for answers, one log of every application, and strict limits so automation never acts faster, or with less supervision, than a careful person would.

## What it does

- Keeps every application in one 16-column CSV: date, company, role, pay, hours, location, commute note, URL, status, follow-up date, promised hours, estimated weekly gross, weekly commute cost, weekly net of commute, guaranteed hours, and tuition benefit.
- Keeps an answer library: one saved, true answer per common question, so forms stay consistent.
- Keeps a lessons file of site quirks (forms that drop typed letters, stale listings, pages that block fetching), so the same mistake is not made twice.
- Runs under written rules (see [policy.md](policy.md)): paced submissions, approval before every submit, and hard stops for passwords, codes, CAPTCHAs and assessments.
- Compares jobs by weekly net pay after commute cost, not just hourly rate.

## How it works

```mermaid
flowchart LR
    A[Job posting] --> B{Fits criteria?}
    B -- no --> C[Log as skipped with reason]
    B -- yes --> D[Fill form from answer library]
    D --> E{Person approves this submission?}
    E -- no --> F[Hold, ask what to change]
    E -- yes --> G[Submit, then log row in tracker]
    G --> H[Follow-up date and email check]
```

## Stack

CSV and Markdown files, a browser assistant (Claude in Chrome) working from a written instruction file, and Python's `csv` module for safe edits to the tracker (back up first, assert exactly one matching row, assert every row has 16 fields).

This is a workflow, not a code library. There is no application code to run, so this folder ships the rules and the data format with made-up samples.

## Look at it with sample data

- [policy.md](policy.md): the rules the assistant works under.
- [sample_data/applications.sample.csv](sample_data/applications.sample.csv): made-up rows in the real 16-column format. Employers and numbers are invented.
- [sample_data/answers.sample.md](sample_data/answers.sample.md): made-up answer library entries.

## Results I can verify

Counted from the tracker on 5 December 2026:

- 119 applications and postings are logged in the tracker.
- 30 of them are marked as applied. The rest were skipped with a written reason, queued, or found and still being checked.
- The tracker format has not changed shape: every row has the same 16 fields.

I do not claim interview or job-offer numbers here.

## What's next

- Turn the safe CSV edit routine into a small tested Python module.
- Add a status report command that prints the five-line daily summary.
- Add a validation check for the rate limits so the log itself can prove they were followed.
