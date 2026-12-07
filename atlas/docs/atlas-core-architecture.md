# Atlas Core - Architecture

## 1. The big picture

Atlas Core follows a **hexagonal / ports-and-adapters** architecture with a
lightweight **dependency-injection container** at its center.

```
                       ┌────────────────────────────────┐
                       │        Agents & Plugins        │  ← Atlas, Alpha,
                       │  (your code - NOT in the core) │    other agents...
                       └───────────────┬────────────────┘
                                       │ resolve()/register()
                       ┌───────────────▼────────────────┐
                       │        Container / Core        │  container.py
                       └───────────────┬────────────────┘
        ┌──────────┬──────────┬────────┼─────────┬───────────┬──────────┐
        ▼          ▼          ▼        ▼         ▼           ▼          ▼
     config      auth      memory  scheduling  notifs       ai       market
        ▼          ▼          ▼        ▼         ▼           ▼          ▼
   observability (logger · metrics · audit)   profiles   plugins   utilities
```

**Ports** are abstract base classes (`Database`, `AIProvider`,
`MarketProvider`, `Notifier`, `Embedder`, `PushBackend`, `Plugin`).
**Adapters** are concrete implementations (`SQLiteDatabase`,
`ClaudeProvider`, `YFinanceProvider`, `TelegramNotifier`, ...). Application
code depends only on ports, so adapters can be swapped without touching
callers - that is the entire PostgreSQL migration story, for example.

### Key decisions

| Decision | Rationale |
|---|---|
| Stdlib-only core | Installable anywhere, zero supply-chain surface, lazy optional imports |
| One DI container, no framework | ~100 lines, thread-safe, explicit, easy to debug |
| SQLite default, Postgres port | Right-sized for personal agents; growth path preserved |
| Injectable clock/sleep/stream | Deterministic tests; the integration suite runs in 20 ms |
| Fail-soft notifications | An alerting outage must never take the agent down |
| Append-only prompts & audit | Reproducibility: you can always answer "which prompt produced this?" |
| Hashed-bag-of-words embedder default | Semantic memory works offline; upgrade to real embeddings via the `Embedder` port |

## 2. Folder structure

```
atlas_core/
├── README.md                    # quickstart + API examples
├── ARCHITECTURE.md              # this file
├── MIGRATION_GUIDE.md           # SQLite→Postgres; porting agents onto Core
├── EXTENDING.md                 # future extension guide
├── CLAUDE.md                    # rules for AI coding assistants
├── .env.example                 # optional secrets template
├── requirements.txt             # empty core; optional extras commented
├── atlas_core/
│   ├── __init__.py              # exports Core, Container, __version__
│   ├── version.py
│   ├── container.py             # DI Container + Core facade (composition root)
│   ├── config/
│   │   └── manager.py           # layered ConfigManager
│   ├── auth/
│   │   ├── secrets.py           # SecretsManager (env > .env), redaction feed
│   │   └── keys.py              # APIKeyManager (salted hashes, one-time plaintext)
│   ├── memory/
│   │   ├── database.py          # Database ABC, SQLite/Postgres adapters, Migrator
│   │   ├── events.py            # EventLog
│   │   ├── semantic.py          # Embedder ABC, HashEmbedder, SemanticMemory
│   │   ├── snapshots.py         # versioned SnapshotStore
│   │   └── knowledge.py         # KnowledgeBase (facts + tags + semantic search)
│   ├── scheduling/
│   │   ├── scheduler.py         # Task, Scheduler (retry, async, injectable clock)
│   │   ├── health.py            # HealthMonitor (failures + staleness)
│   │   └── exporters.py         # export_cron, export_launchd
│   ├── notifications/
│   │   ├── base.py              # Notification, SendResult, Notifier ABC
│   │   ├── dispatcher.py        # severity routing + dedup window
│   │   ├── telegram.py          # TelegramNotifier
│   │   ├── email.py             # EmailNotifier (injectable SMTP factory)
│   │   ├── discord.py           # DiscordNotifier (webhook)
│   │   └── push.py              # PushBackend ABC, NtfyBackend, PushNotifier
│   ├── ai/
│   │   ├── base.py              # Message, AIResponse, AIProvider ABC, ProviderRegistry
│   │   ├── providers.py         # ClaudeProvider, OpenAIProvider, GeminiProvider
│   │   ├── prompts.py           # append-only PromptRegistry + PromptTemplate
│   │   ├── context.py           # ContextAssembler (priority packing w/ report)
│   │   └── conversation.py      # ConversationMemory (window + compaction)
│   ├── market/
│   │   ├── base.py              # Quote, Series, MarketProvider ABC (capabilities)
│   │   ├── cache.py             # TTLCache (memory→disk, stale-if-error)
│   │   ├── providers.py         # YFinance, CoinGecko, FRED, SEC adapters
│   │   └── registry.py          # capability routing + fallback + caching
│   ├── profiles/
│   │   ├── models.py            # UserProfile, Goal
│   │   └── store.py             # ProfileStore (upsert/load, audited)
│   ├── observability/
│   │   ├── structured.py        # StructuredLogger (JSON lines, redaction, error buffer)
│   │   ├── metrics.py           # MetricsCollector (counters/gauges/timers, p50/p95)
│   │   └── audit.py             # AuditTrail (DB-backed)
│   ├── plugins/
│   │   ├── base.py              # Plugin ABC (setup/teardown with container)
│   │   └── registry.py          # PluginRegistry (load, load_from_path, unload)
│   ├── devflow/                 # project intelligence (autonomous dev workflow)
│   │   ├── inspect.py           # RepoInspector → RepoSnapshot (git, files, deps, TODOs)
│   │   ├── state.py             # ProjectState + StateStore (.atlas/project.json)
│   │   ├── testrun.py           # structured test-suite runner
│   │   ├── validator.py         # architecture validator (recommendations only)
│   │   ├── health.py            # 0-100 health report across 8 categories
│   │   ├── docs.py              # renders PROJECT_STATE/HANDOFF/ROADMAP/CHANGELOG
│   │   ├── session.py           # session startup briefing / shutdown bookkeeping
│   │   └── __main__.py          # CLI: status|sync|validate|health|shutdown
│   └── utils/
│       ├── retry.py             # retry/aretry decorators, exp backoff + jitter
│       ├── timeutils.py         # tz-aware helpers, humanize, next_interval_run
│       ├── currency.py          # format/parse currency (k/m/b/t suffixes)
│       └── files.py             # atomic_write, ensure_dir, read/write_json
└── tests/
    ├── test_container_config.py
    ├── test_memory.py
    ├── test_scheduling.py
    ├── test_notifications_ai.py
    ├── test_market_profiles_auth.py
    ├── test_observability_utils.py
    └── test_integration.py      # boots a full Core end-to-end
```

## 3. Module documentation

### container.py - the composition root
`Container` is a thread-safe service locator: `register(key, factory,
singleton=True)`, `register_instance`, `resolve`, `get(key, default)`,
`has`, and an `override(key, instance)` context manager that makes test
substitution one line. Unknown keys raise `DependencyError` listing every
known key (debuggability).

`Core.create(env, config_overrides)` is the one-call bootstrap. It wires:
config → secrets → logger (with secret redaction) → database (+ migrations)
→ metrics → audit → events → semantic memory → snapshots → knowledge →
scheduler → notification dispatcher → plugin registry → profiles. Each is a
lazy singleton; nothing touches the network at boot.

### config/ - layered configuration
`ConfigManager` merges five layers, later wins:
`DEFAULTS → config.json → config.<env>.json → ATLAS_SECTION__KEY env vars
(with type coercion) → runtime overrides`. Dotted access (`get("a.b.c")`),
`require(key, validator=...)` for fail-fast validation, `section()`, and
`is_production`. Misconfiguration raises `ConfigError` at boot, not at 2 a.m.

### auth/ - secrets and API keys
`SecretsManager`: process env beats `.env` file; `known_values()` feeds the
logger's redaction so secrets can't leak into logs; `repr` never prints
values. `APIKeyManager`: issues `ak_...` keys, stores only salted SHA-256
hashes, verifies with `hmac.compare_digest` (constant-time), supports revoke
and prefix lookup. Plaintext is visible exactly once at issuance.

### memory/ - five kinds of remembering
- `Database` (port) with `SQLiteDatabase` (thread-local connections, WAL,
  dict rows, shared connection for `:memory:`) and `PostgresDatabase`
  (lazy `psycopg`, translates `?` placeholders). `Migrator` applies
  forward-only versioned migrations idempotently.
- `EventLog` - append-only timeline of everything the agent did.
- `SemanticMemory` - text memories with vector recall. Default
  `HashEmbedder` is deterministic and offline; swap in a real embedding
  API via the `Embedder` port without changing callers.
- `SnapshotStore` - versioned JSON state (portfolio, plans); `latest`,
  `get(version)`, `history`.
- `KnowledgeBase` - curated facts with tags, sources, and semantic search.

### scheduling/ - reliable recurring work
`Scheduler` holds `Task`s (interval, retries, exponential backoff, bounded
history, consecutive-failure count). The clock and sleeper are injected, so
tests are instant and deterministic. Sync functions and coroutines are both
supported. `HealthMonitor.report()` grades each task: unhealthy at 3
consecutive failures **or** staleness (> 2× interval since last run),
degraded on any recent failure; includes failure rate. `exporters.py`
generates correct crontab lines and launchd plists so the OS - not a Python
loop - can own wake-ups in production.

### notifications/ - alerting that can't hurt you
`Notification` (title/body/severity/dedup_key/metadata) → `Dispatcher`
routes by severity to registered `Notifier`s and suppresses duplicates
inside a monotonic-time dedup window. Telegram/Discord use stdlib urllib;
Email uses an injectable SMTP factory; Push is a `PushBackend` port with an
`ntfy.sh` reference backend. Every adapter is fail-soft: missing creds or a
down API return `SendResult(sent=False, detail=...)`, never an exception.

### ai/ - provider-agnostic intelligence
`AIProvider` port (`complete`, `acomplete` - default async wraps sync in a
thread) with Claude/OpenAI/Gemini adapters that normalize responses into
`AIResponse` (text, provider, model, token counts, raw). `ProviderRegistry`
routes by name with a default. `PromptRegistry` stores **append-only**
versioned templates (publishing an identical template does not bump the
version); `PromptTemplate.render` raises on missing variables.
`ContextAssembler` packs prioritized sections under a character budget and
reports exactly what was included/truncated/dropped. `ConversationMemory`
persists turns, serves a newest-first token-budget window, and `compact()`s
old turns into a summary turn.

### market/ - data with a memory
`MarketProvider` port declares `capabilities()` from
`{equity_quote, equity_history, crypto_quote, macro_series, filings}`.
Adapters: yfinance (lazy import), CoinGecko (free), FRED (key), SEC EDGAR.
`MarketRegistry` routes each call to the first capable provider and falls
back down the chain on failure. `TTLCache` is two-tier (memory → disk JSON)
with per-datatype TTLs and **stale-if-error**: if every provider is down,
you get yesterday's cached quote with `stale=True` rather than nothing.

### profiles/ - who the agent serves
Typed models with validation at the edges: `Goal.progress_pct` clamps
0-100. Domain-specific settings (risk tolerance, financial preferences,
etc.) belong to the app, not the core - apps store them in `UserProfile
.preferences` or their own tables. `ProfileStore` upserts/loads
JSON-serialized profiles and can audit every change.

### observability/ - structured logs, metrics, audit
`StructuredLogger` writes JSON lines with automatic secret redaction, keeps
the last 100 errors in memory for health endpoints, supports child loggers
with bound context, and can bridge stdlib `logging`. `MetricsCollector`:
counters, gauges, and a `timer()` context manager with p50/p95/max
summaries (bounded memory). `AuditTrail` is the DB-backed compliance
record: actor, action, subject, detail, timestamp - queryable.

### plugins/ - how agents attach
`Plugin` port (`name`, `setup(container)`, `teardown(container)`).
`PluginRegistry.load()` runs setup inside a try/except that wraps failures
in `PluginError`; `load_from_path("pkg.module:ClassName")` enables
config-driven plugin lists. This is the boundary that keeps agent logic
**out** of the core.

### devflow/ - project intelligence
The autonomous development workflow. Facts (`RepoInspector`) plus a single
source of truth (`.atlas/project.json`, managed by `StateStore`) are
rendered into PROJECT_STATE.md, HANDOFF.md, ROADMAP.md, and CHANGELOG.md -
generated files cannot drift from reality. `ArchitectureValidator` detects
circular imports (ignoring `TYPE_CHECKING` guards), layering violations,
oversized modules, god classes, unused modules, and duplicates -
recommendations only, never destructive. `generate_health_report` scores 8
categories 0-100 with an actionable agenda. `Session.startup()` produces a
two-minute briefing ending in a confirmation question; `Session.shutdown()`
runs the tests, refuses to mark objectives complete on regressions, bumps
semver, appends the changelog, regenerates all docs, and appends an
immutable record to `.atlas/sessions.jsonl`. Fully generic: Atlas,
other agents inherit it by pointing it at their repo root.

### utils/ - the sharp little tools
`retry`/`aretry` decorators with exponential backoff + jitter and an
injectable sleep (testable); tz-aware time helpers; currency formatting/
parsing incl. `1.5k`/`2m` suffixes and zero-decimal currencies (JPY);
`atomic_write` (tempfile + rename, so a crash can't half-write a file).

## 4. Data flow of a typical agent tick

```
scheduler.run_pending()
  └─ task fn (registered by an agent plugin)
       ├─ market.equity_quote("AAPL")        → TTLCache → provider chain
       ├─ ai.complete(messages)              → provider adapter → AIResponse
       ├─ semantic_memory.remember(...)      → embeddings table
       ├─ snapshots.save("state", {...})     → versioned row
       ├─ events.emit("tick.done", ...)      → timeline
       ├─ audit.record(actor, action, ...)   → compliance trail
       └─ notifications.notify(Notification) → dedup → severity routing → channels
metrics + structured logs wrap the whole thing; HealthMonitor grades it.
```

## 5. Security posture

- Secrets: env-first, redacted from all structured logs, never in `repr`.
- API keys: salted hashes only; constant-time verification.
- SQL: parameterized queries everywhere; no string interpolation.
- Files: atomic writes prevent corruption.
- Audit: immutable, timestamped, queryable trail of privileged actions.
