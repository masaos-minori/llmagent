# Populate canonical event timestamps so retention age and recency scoring work

## Priority
Medium

## Summary
`MemoryExtraction` never sets `event_time`, `created_at`, or `updated_at`; the write path binds all three explicitly, so the schema's `NOT NULL DEFAULT (strftime(...))` never fires and every production row stores empty strings. Both time-dependent consumers are therefore dead: the episodic retention age rule computes `NULL` for every extracted row, and the documented 0.2 recency scoring boost never applies.

## Background
`scripts/agent/memory/extract.py` `_make_event` constructs `EpisodicEvent` without `event_time`/`created_at`/`updated_at`; `scripts/agent/memory/models.py` `EpisodicEvent` defaults all three to `""`; `scripts/agent/memory/write_ops.py` `_build_event_params` binds them explicitly in the upsert, overriding the `NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` in `scripts/db/schema_sql.py`. Verified consequence: `scripts/db/episodic_retention.py` `_PROTECTION_SQL` ages rows with `julianday('now') - julianday(event_time)` — a low-importance resolved control row with an explicit old `event_time` was selected while an identical extracted row was not (NULL age never satisfies the threshold). `scripts/agent/memory/scoring.py` `score` guards the empty value (`recency_boost(...) if event.event_time else 0.0`), so identical events score 1.05 vs 1.23 with a recent `event_time`. `scripts/agent/memory/store.py` `iter_events` documents `event_time DESC, event_id DESC` as the keyset-stable order; with a constant empty value the ordering is degenerate. `extract.py` also never sets `resolution_state`, so every extracted row is `unresolved` and additionally fails the retention state-protection predicate today — the age-rule effect is latent until a resolved row exists, but the scoring and ordering effects are live now.

## Problem
The episodic retention policy's age clause can never reclaim agent-extracted rows, the retrieval scoring silently loses its recency component for every extracted event, and the store's documented keyset ordering is not what rows actually have. Two documented mechanisms are inert in production while their code and docs present them as live.

## Reason for Change
The timestamp columns, the retention age CASE, and the recency factor are all shipped, documented contracts (the retention age clock is the `amem005` policy design); the extraction write path silently breaks all three with empty-string bindings that also defeat the schema default.

## Implementation Intent
Write a real canonical timestamp at extraction: either `_make_event` stamps `event_time`/`created_at`/`updated_at` (UTC, matching the schema default format) or the write path omits the three columns so the schema `DEFAULT` fires. Decide once and apply it at the single write boundary. The `resolution_state` default question is owned by issues/20261221-022833_memrev002_dedup-ignores-event-type.md (it determines what retention can ever select) and is out of scope here except where a timestamp decision interacts with it.

## Target Files or Areas
- `scripts/agent/memory/extract.py` (`_make_event`) and `scripts/agent/memory/models.py` (`EpisodicEvent` defaults)
- `scripts/agent/memory/write_ops.py` (`_build_event_params`, `_EPISODIC_UPSERT_SQL`)
- `tests/agent/memory/` extraction and write-path tests
- `scripts/db/episodic_retention.py` (consumer, reference only)

## Required Changes
- Extracted rows carry a non-empty `event_time` (and `created_at`/`updated_at`) in the schema's canonical format.
- A test asserts a saved extracted row reads back a parseable timestamp, and an age-eligibility test shows a low-importance old resolved row is selectable by `select_deletable_events` only when its `event_time` is populated.
- A scoring test asserts the recency boost applies to an extracted event.

## Constraints
- The schema default stays as the defense for rows written by other paths (importer rows).
- `updated_at` semantics (upsert refresh) must be stated in the write path docstring whichever route is chosen.
- `iter_events` ordering stays `event_time DESC, event_id DESC` — with real timestamps it becomes meaningful, no re-sorting change.
- The recency helper's unchanged-contract note in `scoring.py` stays.

## Acceptance Criteria
- A saved extracted event reads back `event_time != ''`.
- Retention selection and recency scoring tests demonstrate the previously inert behavior now engages.
- Existing memory tests stay green.

## Testing Expectations
Targeted pytest on the extraction, write-path, and scoring test modules plus one retention-selection assertion. No full-suite run.

## Documentation Impact
If the memory data-model or retention documentation presents event timestamps as populated, confirm the wording stays accurate after the fix; no new page.

## Out of Scope
`resolution_state` population semantics (issues/20261221-022833_memrev002_dedup-ignores-event-type.md); retention period tuning and protection thresholds (settled in `amem005`); recency window (`recency_days`) tuning.

## Dependencies
- `plans/done/20261201-211818_amem003_episodic-core-recovery.md` and `plans/done/20261202-235450_amem005_episodic-retention-policy.md` (landed) — the age-clock design this fix restores.
- `scripts/db/schema_sql.py` `episodic_events` defaults — the contract the write path currently overrides.

## Unresolved Questions
- Whether retention is intended to reclaim agent-extracted rows at all, given the state-protection predicate currently excludes them (`Needs confirmation`, owner decision tied to issues/20261221-022833_memrev002_dedup-ignores-event-type.md; the fix is needed either way for scoring and ordering).

## AI Implementation Instruction
Choose one write boundary (extract-time stamping is the leading option), implement it in `extract.py`/`models.py`/`write_ops.py` consistently, and add the three assertions above. Do not change the retention SQL or the recency helper.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-022832
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/models.py`, `scripts/agent/memory/write_ops.py`, `scripts/db/episodic_retention.py`
