# Braswell Digital

I'm the founder of Braswell Digital, an early-stage business that builds websites and AI phone answering for Memphis-area trades and logistics companies. This folder describes the offer I designed and the prospect research behind it. It is a business write-up, not a code project.

## The offer

- **Websites** for local trades businesses that have none or have a weak one, with a landing page of my own as the working example.
- **AI phone answering** so a small shop does not miss calls while the crew is on a job.
- **Pricing:** a proposed setup fee plus a monthly retainer.
- **Structure built around the software vendor's terms.** The AI receptionist software does not allow resale, so the client holds the subscription in their own name and pays Braswell Digital for setup, scripting and ongoing management.

## Prospect research

I built the target list from business listing data and checked its quality before using it.

1. **Audited the lead source.** The source ranks businesses by prominence, so a list pulled from the top is dominated by the largest operators. Those already have websites and front-desk staff, which makes them the weakest fit for this offer.
2. **Rebuilt the list around the right segment.** The new list has 106 leads across 31 trades, deduplicated by place ID.
3. **Verified web presence.** I checked 97 of the 106 and found 41 with no website, the group the offer fits best.

```mermaid
flowchart LR
    A[Business listing data] --> B[Audit: ranking skews to large operators]
    B --> C[Rebuild list by trade, dedupe by place ID]
    C --> D[Verify web presence: 97 checked]
    D --> E[41 prospects with no website]
```

## Stack

Business listing data, spreadsheet work, a landing page, and an AI phone answering platform used under its own terms.

## What is and is not here

- No code: the research scripts are not in this repo.
- No data: the prospect list contains business contact details, so it stays private.
- The counts above (106, 31, 97, 41) come from my own working records, which are not published.
- No revenue figures. The business is early stage and I am not claiming any.

## What's next

- Publish a cleaned, sample-data version of the research scripts.
- Measure outreach results once there are enough conversations to report.
