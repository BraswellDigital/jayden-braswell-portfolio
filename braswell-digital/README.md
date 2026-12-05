# Braswell Digital: case study

I'm the founder of Braswell Digital, an early-stage business that builds websites and AI phone answering for Memphis-area trades and logistics companies. This folder is a case study, not a code project. It covers the offer I designed and one data problem I diagnosed and fixed.

## The problem

Cold calling local businesses produced zero conversions. Before changing the pitch, I wanted to know whether the problem was the pitch or the list.

## What I did

1. **Diagnosed the cause.** The lead source ranked businesses by prominence, so the list was full of the largest operators. Those businesses already had websites and front-desk staff, so they were the least likely to need what I was selling. This is a sampling bias, not a pitch problem.
2. **Rebuilt the prospect list.** The new list has 106 leads across 31 trades, deduplicated by place ID. I verified web presence for 97 of them and found 41 with no website, which is the group the offer fits best.
3. **Designed an offer that respects the software vendor's terms.** The AI receptionist software does not allow resale. Under my proposed model, the client holds the software subscription and pays Braswell Digital setup and management fees instead.
4. **Built a landing page** and a proposed setup-plus-retainer pricing model.

## How it works

```mermaid
flowchart LR
    A[Lead source ranked by prominence] --> B[Largest operators dominate the list]
    B --> C[They already have websites and front desks]
    C --> D[Zero conversions]
    D --> E[Rebuild list: dedupe by place ID, verify web presence]
    E --> F[106 leads, 31 trades, 41 with no website]
```

## Stack

Business listing data, spreadsheet work, a landing page, and an AI phone answering platform used under its own terms.

## What is and is not here

- No code: the lead research scripts are not in this repo.
- No data: the prospect list contains business contact details, so it stays private.
- The counts above (106, 31, 97, 41) come from my own working records, which I have not published.
- No revenue figures. The business is early stage and I am not claiming any.

## What's next

- Publish a cleaned, sample-data version of the lead research scripts.
- Write up the call results once there are enough conversations to measure.
