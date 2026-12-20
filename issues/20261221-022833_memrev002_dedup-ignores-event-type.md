# Decide whether exact-hash dedup keys on event type or one canonical event per message

## Priority
Medium

## Summary
`_find_exact_hash_duplicate` compares only the normalized content hash, ignoring `event_type`, while `extract.py` produces one event per matching evidence group — all sharing the same message content. Multi-evidence extraction therefore collapses into one row whose surviving `event_type` is whichever group ran first, silently losing classification that retention periods and scoring depend on.

## Background
`scripts/agent/memory/ingestion.py` `_persist_event_with_dedup` calls `_find_exact_hash_duplicate`, whose comparison is `_normalized_hash(candidate.content) == key` with no type term; on a match it increments `recurrence` on the existing row and skips the new event. `scripts/agent/memory/extract.py` documents that every matching evidence group contributes one event. Reproduced at HEAD: one user/assistant pair produced 4 events (`failure`, `resolution`, `failure`, `investigation_result`); 3 shared the identical content hash; the store kept 2 rows, and the discarded types were unrecoverable. `event_type` is a CHECK-constrained canonical column that selects the retention period CASE in `scripts/db/episodic_retention.py` and drives the query-intent resolution boost in `scripts/agent/memory/scoring.py`. Separately, `extract.py` never sets `resolution_state`, so a `resolution`-typed row is stored `unresolved`, contrary to the state vocabulary in the memory data-model documentation.

## Problem
Distinct statements about the same exchange (a failure and its resolution) are deduped into a single event whose type is arbitrary first-writer order. Retention treats it with the wrong period, scoring resolves intent from the wrong type, and `recurrence` merges counts across semantically different statements.

## Reason for Change
The dedup scope decision (memc002) chose full-scope exact hashing deliberately, but the hash key was never reconciled with the multi-evidence extraction design; the collapse is data loss at the canonical store boundary, not a cosmetic dedup.

## Implementation Intent
Record the owner's decision first: (A) include `event_type` (and likely `resolution_state`) in the normalized-hash key so each type-classified statement dedups within its own class; or (B) declare one canonical event per message the intended shape and change `extract.py` to merge evidence groups into a single classified event. Route A preserves the current extraction shape; route B changes extraction. Either way the `resolution_state` population for `resolution`-typed events must be settled in the same decision so the stored row matches its type.

## Target Files or Areas
- `scripts/agent/memory/ingestion.py` (`_find_exact_hash_duplicate`, `_normalized_hash`)
- `scripts/agent/memory/extract.py` (evidence-group extraction, `resolution_state`)
- `tests/agent/memory/` ingestion and extraction tests

## Required Changes
- A recorded decision (A or B) with its recurrence-semantics consequence stated in the ingestion docstring.
- Under route A: the hash key includes the discriminating fields; a test shows a `failure` and a `resolution` event built from identical content both persist.
- Under route B: `extract.py` emits one classified event per message group; tests show evidence-group precedence is deterministic.
- `resolution_state` for `resolution`/`investigation_result` typed events matches the documented vocabulary.

## Constraints
- Existing rows are not rewritten by this issue; forward behavior only (migration is a separate owner decision if needed).
- The memc002 full-scope candidate window (via `iter_events`) unchanged.
- `recurrence` keeps its "identical statement repeated" meaning under whichever key is chosen.

## Acceptance Criteria
- Multi-evidence extraction persists the intended row count under the recorded decision, with a test locking the exact-hash behavior for the discriminating fields.
- Stored `resolution_state` no longer contradicts stored `event_type` for resolution-class events.

## Testing Expectations
Targeted pytest on the ingestion and extraction test modules; add the multi-evidence persistence case. No full-suite run.

## Documentation Impact
If the memory data-model or extraction documentation describes dedup semantics or the state vocabulary, align it with the recorded decision. No new page.

## Out of Scope
Dedup scan cost (issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md); near-duplicate/similarity relations beyond exact hash; existing-row migration.

## Dependencies
- `plans/done/20261208-105902_memc002_memory-contract-embedding-dedup.md` (landed) — the exact-hash scope this issue keys, not rescopes.
- `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md` (open) — its verified re-finalization cost result assumes whatever dedup key this issue records.

## Unresolved Questions
- Whether a type-blind or type-aware key was ever an explicit design choice (`Needs confirmation`: no prior issue or plan states it).

## AI Implementation Instruction
Write the decision record first and stop for owner confirmation before code changes. Implement only the chosen route; do not tune thresholds, the candidate window, or scoring weights.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-022833
- **Related target files**: `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/scoring.py`
