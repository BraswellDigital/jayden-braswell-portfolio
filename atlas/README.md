# Atlas: modular analytics platform

Atlas is my largest project: a set of Python repositories built around one idea, that a system which touches money, data and AI should back up its safety claims with automated tests instead of promises. The source code is private. This folder shows the architecture, a design spec and the verified test results.

| Repository | Role | Size | Tests |
|---|---|---|---|
| Atlas Core | Shared infrastructure: config, memory, scheduling, notifications, AI provider layer, market data, auth, observability, plugins | about 4,400 lines, standard library only | 93 |
| Atlas Alpha | Research-only market intelligence platform, including a paper-trading "arena" league. It never places trades | about 11,600 lines | 808 |

A third repository, a personal finance app, is also private.

## Architecture

```mermaid
flowchart TB
    subgraph Alpha[Atlas Alpha: research only]
        S[Source adapters: filings, prices, macro, news] --> V[Validation and scoring]
        V --> R[Risk engine: entry, stop, targets, sizing]
        V --> PL[Prediction ledger: pre-registered, append-only]
        PL --> ST[Statistics: Benjamini-Hochberg, Wilson bounds, Brier]
        F[Prompt-injection fence] --> V
        AR[Arena: paper trades tagged to hypotheses] --> PL
    end
    subgraph Core[Atlas Core: infrastructure]
        C[DI container] --> M[Memory and events]
        C --> SC[Scheduler]
        C --> N[Notifications]
        C --> AI[AI provider layer]
        C --> O[Metrics and audit log]
    end
    Alpha -->|publishes events| Core
```

Atlas Core follows a ports-and-adapters design with one dependency-injection container, so tests swap real services for fakes with one line. Atlas Alpha is built on top of it. The full write-up is in [docs/atlas-core-architecture.md](docs/atlas-core-architecture.md).

## What I'm proudest of

- **Research only, with automated safety checks.** Alpha is built to research and paper-trade, never to place real orders. Guardrail tests parse the code for order-shaped functions, check that no brokerage SDK is a dependency, and check that every outbound network call targets an allowlisted host. Each check is paired with a deliberately broken fixture that must fail, so the check is shown to catch violations. These checks reduce the risk but are not a formal proof.
- **Pre-registered predictions.** The prediction ledger makes me write a hypothesis down before looking at outcomes, and it is append-only. Results are measured with Benjamini-Hochberg multiple-comparison correction, Wilson confidence bounds and Brier scoring, so a lucky streak cannot pass as skill. The design is in [docs/atlas-alpha-prediction-ledger-design.md](docs/atlas-alpha-prediction-ledger-design.md).
- **Prompt-injection fence.** Text from outside (filings, news, posts) is fenced before it reaches a language model, and the fence has its own test suite.
- **Honest data handling.** Feeds that look stuck, late entries and failed network calls are detected and reported instead of silently filled in.
- **Standing rules written in code.** Alpha never issues bare buy or sell calls, uses official sources, and caps per-trade risk in code regardless of configuration.

## Results I can verify

Run on 6 December 2026 on clean copies of the private repositories:

- Atlas Core: 93 of 93 tests pass (about 0.1 seconds, no network needed).
- Atlas Alpha: 808 of 808 tests pass (about 80 seconds).
- 901 automated tests across the two repositories. The full test-by-test logs are in [results/](results/).

Nothing here is financial advice, and Atlas has not been used to trade real money.

## What's next

- Run the arena daily and publish its pre-registered results.
- Finish the dashboard.
- Add more official data sources behind the same adapter interface.
