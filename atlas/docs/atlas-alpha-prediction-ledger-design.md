# Prediction Ledger - Design Spec

Date: 2026-07-29
Status: Approved, not yet implemented

## Context

The pre-registration pattern - write down a hypothesis or threshold
before looking at data - has been hand-built at least three separate
times as bespoke code in this repo: Form 4's sell-weight/cluster-N/
window numbers (`investigation.py`), the research_lab healing
mechanism's z-threshold/nudge-step/bound (`research_lab.py`), and
Phase 0a's Alpaca depth/fidelity thresholds
(`tools/measure_alpaca_capability.py`). This spec consolidates that
pattern into one shared mechanism before a fourth instance - the
tracked-traders panel, or any future signal source - gets built
bespoke again.

## Scope

**In scope**: signal/source classes that feed into confidence scoring
or reports - insider transactions (Form 4), wallet positions
(Hyperliquid, once/if it graduates beyond context-only), 13F (when
built), TradingView-sourced ideas (future), social source classes
(future, Phase 4), Office Hours prompt-version calibration.

**Explicitly out of scope for this task**:
- The research_lab healing mechanism's z-test/nudge parameters -
  different kind of pre-registration (strategy-parameter tuning, not
  signal-class calibration), already has adequate structural
  enforcement (`research_lab_revisions`). Leave as-is.
- Logging real Hyperliquid wallet-position predictions.
- Wiring TradingView ideas or social source classes (neither exists
  yet).
- Actual public hash-anchoring implementation.
- Rewiring `investigation.py`'s live scoring to read dynamically from
  the Ledger.

## Prior art investigated

- **`trader_tracker.py`**: `wilson_lower_bound(wins, n, z=1.96)` -
  conservative, sample-size-adjusted win-rate estimate. Reused
  directly by this design rather than reimplemented.
- **`research_lab_revisions`** (`database.py` SCHEMA, ~line 209): the
  append-only pattern - `BEFORE UPDATE`/`BEFORE DELETE` triggers that
  `RAISE(ABORT, ...)`. Reused verbatim for all three new tables.
- **Form 4's three pre-registered numbers** (`investigation.py`,
  dated 2026-07-26 in code comments):
  - `_SELL_WEIGHT = 0.30` - discretionary-sell discount vs buys.
  - `_CLUSTER_MIN_BUYERS = 3` / `_CLUSTER_WINDOW_DAYS = 30` - buy-
    cluster detection, currently flagged for visibility only,
    explicitly zero-weight "pending the Prediction Ledger."
  - The 10b5-1 exclusion rule (categorical: plan-based transactions
    excluded from scoring entirely).
- **`InvestigationEngine.WEIGHTS`** (`investigation.py`): the existing
  16-factor weight dict (e.g. `insider_activity: 1.0`). This is a
  *different* concept from Ledger graduation weight - the Ledger
  governs a capped adjustment *within* a factor's own score (same
  pattern as `_SELL_WEIGHT`), not the top-level per-factor multiplier.

## Schema

Three append-only tables, added to `database.py`'s `SCHEMA` string
(new tables, per existing convention - not `MIGRATIONS`, which is for
new columns on existing tables).

```sql
CREATE TABLE IF NOT EXISTS prediction_ledger_registrations (
    id INTEGER PRIMARY KEY,
    source_class TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    expected_direction TEXT NOT NULL,        -- e.g. 'positive', 'negative'
    resolution_horizon_days INTEGER NOT NULL,
    scoring_rule TEXT NOT NULL,              -- free text: how win/loss is judged
    graduation_n INTEGER NOT NULL DEFAULT 30,
    graduation_wilson_threshold REAL NOT NULL DEFAULT 0.5,
    weight_cap REAL NOT NULL DEFAULT 0.15,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS prediction_ledger_registrations_no_update
BEFORE UPDATE ON prediction_ledger_registrations
BEGIN SELECT RAISE(ABORT, 'prediction_ledger_registrations is append-only: UPDATE forbidden'); END;

CREATE TRIGGER IF NOT EXISTS prediction_ledger_registrations_no_delete
BEFORE DELETE ON prediction_ledger_registrations
BEGIN SELECT RAISE(ABORT, 'prediction_ledger_registrations is append-only: DELETE forbidden'); END;

CREATE TABLE IF NOT EXISTS prediction_ledger_predictions (
    id INTEGER PRIMARY KEY,
    registration_id INTEGER NOT NULL REFERENCES prediction_ledger_registrations(id),
    source_class TEXT NOT NULL,
    predicted_direction TEXT NOT NULL,
    predicted_prob REAL,                     -- nullable, 0..1, Brier only
    subject TEXT,                            -- e.g. symbol/wallet/filer, free text
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS prediction_ledger_predictions_no_update
BEFORE UPDATE ON prediction_ledger_predictions
BEGIN SELECT RAISE(ABORT, 'prediction_ledger_predictions is append-only: UPDATE forbidden'); END;

CREATE TRIGGER IF NOT EXISTS prediction_ledger_predictions_no_delete
BEFORE DELETE ON prediction_ledger_predictions
BEGIN SELECT RAISE(ABORT, 'prediction_ledger_predictions is append-only: DELETE forbidden'); END;

CREATE TABLE IF NOT EXISTS prediction_ledger_resolutions (
    id INTEGER PRIMARY KEY,
    prediction_id INTEGER NOT NULL REFERENCES prediction_ledger_predictions(id),
    won INTEGER NOT NULL,                    -- 0/1
    actual_outcome_note TEXT,
    content_hash TEXT NOT NULL,
    resolved_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS prediction_ledger_resolutions_no_update
BEFORE UPDATE ON prediction_ledger_resolutions
BEGIN SELECT RAISE(ABORT, 'prediction_ledger_resolutions is append-only: UPDATE forbidden'); END;

CREATE TRIGGER IF NOT EXISTS prediction_ledger_resolutions_no_delete
BEFORE DELETE ON prediction_ledger_resolutions
BEGIN SELECT RAISE(ABORT, 'prediction_ledger_resolutions is append-only: DELETE forbidden'); END;
```

**Why three tables, not two** ("registrations" + "predictions" as the
task's own language suggested): resolving a prediction can't be an
`UPDATE` on the prediction row without breaking append-only-ness.
Resolution becomes its own append-only row referencing the prediction
by id. Every table in the Ledger follows the identical insert-only
rule - no mutable-column special case anywhere, one uniform trigger
story to test six times over (2 triggers x 3 tables).

**Hash-anchoring hook**: every row across all three tables carries a
`content_hash` (SHA-256, computed in application code over the row's
canonical fields, before insert - not a DB trigger, since SQLite has
no built-in SHA-256). Nothing is sent anywhere; this task does not
implement anchoring. Later, anchoring means periodically publishing a
hash list or Merkle root over these columns - a separate, bigger
decision (which service, what cadence) flagged as future work, not
decided here.

## Module - `atlas_alpha/prediction_ledger.py`

Mirrors `trader_tracker.py`'s shape (dataclass + thin DB-backed class):

- `register(source_class, hypothesis, expected_direction, resolution_horizon_days, scoring_rule, graduation_n=30, graduation_wilson_threshold=0.5, weight_cap=0.15) -> registration_id`
- `log_prediction(registration_id, source_class, predicted_direction, predicted_prob=None, subject=None) -> prediction_id`
- `resolve(prediction_id, won, note=None) -> resolution_id`
- `graduated_weight(source_class) -> float`
- `brier_score(source_class) -> float | None`

`resolution_horizon_days` is informational only - it records what the
pre-registration declared as the expected resolution window, but
nothing in this module enforces it or auto-resolves a prediction at
that point. Resolution always happens via an explicit `resolve()`
call, whenever real-world outcome data becomes available.

### Graduation / weight formula

For a `source_class`, over all `(prediction, resolution)` pairs:

```python
from .trader_tracker import wilson_lower_bound

def graduated_weight(source_class: str) -> float:
    wins, n = _resolved_counts(source_class)   # helper query
    if n < graduation_n:                       # per-registration value, default 30
        return 0.0
    wilson_lb = wilson_lower_bound(wins, n)
    if wilson_lb <= graduation_wilson_threshold:   # default 0.5
        return 0.0
    return min(weight_cap, 2 * (wilson_lb - graduation_wilson_threshold))  # cap default 0.15
```

Confirmed defaults (2026-07-29): `graduation_n=30`,
`graduation_wilson_threshold=0.5`, `weight_cap=0.15`. `2 *` is the
scaling slope: a class that just clears the bar (`wilson_lb=0.5`)
starts near zero weight; a class at `wilson_lb=0.575` or higher hits
the 0.15 cap. 0.15 mirrors the scale of Form 4's own `_SELL_WEIGHT`
(0.30, a 70% haircut within its own narrow factor) scaled down for a
capped *addition* within a 16-factor score, where any single
graduated signal dominating would be wrong.

The `2 *` constant is a deliberate choice, not an incidental one: it
was picked specifically so the cap lands at `wilson_lb ≈ 0.575` -
close enough above the 0.5 bar that a class reaches full weight once
it's convincingly, not just marginally, better than chance, while
still being reachable without requiring an implausibly dominant win
rate. A shallower slope would leave even strong classes under-
weighted; a steeper one would let a barely-above-bar class hit the
cap too easily.

### Brier score

Diagnostic only - never gates or scales weight. Computed over rows
where `predicted_prob IS NOT NULL`:

```python
brier = mean((predicted_prob - won) ** 2)   # lower is better
```

Surfaces a class that's directionally right (clears Wilson) but badly
overconfident in its stated probabilities. Not wired into any report
or dashboard in this task - the function exists, callable, tested.

## Retroactive Form 4 registration

Three documentary registration entries, dated 2026-07-26 (matching
the existing code-comment dates in `investigation.py`), written once
this module exists:

| source_class | hypothesis (summary) | number(s) |
|---|---|---|
| `form4_sell_weight` | Discretionary insider sells predict less than buys; discount sells 70% relative to buys in net-flow scoring | `_SELL_WEIGHT = 0.30` |
| `form4_buy_cluster` | 3+ distinct non-plan insider buyers within 30 days signals coordinated conviction | `_CLUSTER_MIN_BUYERS=3`, `_CLUSTER_WINDOW_DAYS=30` |
| `form4_10b5_1_exclusion` | Scheduled 10b5-1 plan transactions carry no discretionary signal and must be excluded entirely, not discounted | categorical rule, no number |

This is documentary/historical registration only - `investigation.py`
is not modified to read from the Ledger dynamically. Only
`form4_buy_cluster` is a realistic future graduation candidate (the
other two are fixed policy choices, not hypotheses being tested
against resolved outcomes); with zero logged predictions its
`graduated_weight()` naturally stays `0.0` forever under the same
default rule, no special-casing required.

`form4_sell_weight` and `form4_10b5_1_exclusion` are registered
purely for auditability - a permanent, dated record of numbers
already governing live scoring - not because either is expected to
ever accumulate resolvable predictions of its own.

**Flagged as a separate future task** (not implied or started here):
rewiring `investigation.py`'s `InsiderActivityAdapter` to call
`graduated_weight("form4_buy_cluster")` and actually apply it once
real cluster predictions have been logged and resolved.

## Testing

Offline suite (`tests/test_prediction_ledger.py`):
- Schema creates cleanly; all three tables and six triggers exist.
- Each of the 6 triggers independently proven to raise on a direct
  `UPDATE`/`DELETE` attempt against a real inserted row - not just
  asserted to exist.
- `graduated_weight()`: returns `0.0` below `graduation_n`; returns
  `0.0` at or below `graduation_wilson_threshold` even with `n` met;
  returns a correctly-scaled nonzero value above the threshold;
  respects `weight_cap`.
- `brier_score()`: correct computation over mixed null/non-null
  `predicted_prob` rows; returns `None` when no predictions carry a
  probability; confirmed to have zero effect on `graduated_weight()`.
- `content_hash`: deterministic for identical input, differs for any
  changed field, present and non-empty on every inserted row.
- Form 4 retroactive entries: all three present, dated 2026-07-26,
  correct numbers, `form4_buy_cluster` confirmed at `0.0` weight with
  zero logged predictions.

No live-consumer wiring is tested, because none exists in this task.

## Acceptance criteria

- Full suite green (offline only).
- A real regression test proving append-only enforcement actually
  raises on update/delete, for all three tables.
- Form 4's three existing numbers present as real, dated entries.
- A test proving a source class stays at zero weight until its own
  graduation criteria are met, and moves off zero only when they are.
