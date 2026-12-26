# Store only the evidencing statement and keep symbols in the dedup key

## Priority
High

## Summary
Extraction stores the whole message once per matched type and chunk, and exact dedup treats different values as the same text.

## Background
`docs/23_agent/agent_11_01_memory-overview-and-modes.md` states that questions, requests, and assistant proposals are not persisted as durable rules.

## Problem
- Confirmed (reproduced): `scripts/agent/memory/extract.py` uses the assertion check only to classify, then stores the whole filtered text for every matched type and every chunk. A message holding two questions and one decision sentence was stored in full, and a message of two 500-character paragraphs produced one row per type and per chunk (10 rows for 5 types).
- Confirmed (reproduced): `_normalized_hash` in `scripts/agent/memory/ingestion.py` drops every non-alphanumeric character: `1.5` equals `15`, `x != y` equals `x = y`, and `-1` equals `1`, so a corrected value is not stored. Full-width and half-width forms (`Ａ１`, `A1`) stay different.
- Confirmed (reproduced): running the same extraction twice increments `recurrence`. In production this happens when a run is stopped by its deadline or fails part way, because `scripts/agent/session_persister.py` records the finalized marker only after a complete run.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Store the sentence or summary that made the event, one event per message with a primary type. Normalize only width and whitespace for dedup. Make reprocessing a source message idempotent.

## Target Files or Areas
- `scripts/agent/memory/extract.py`
- `scripts/agent/memory/ingestion.py`

## Required Changes
- Persist only the evidencing statement.
- Emit one event per source message.
- Keep symbols in the dedup key.
- Do not count the same source twice as recurrence.

## Constraints
Existing rows keep working with the new key, or the change states how they are treated.

## Acceptance Criteria
- A question or request next to a matching sentence is not stored.
- `1.5` and `15` produce two events.
- Re-running the same extraction leaves recurrence unchanged.

## Testing Expectations
Unit tests for extraction and dedup.

## Documentation Impact
Update the extraction rules in agent_11_01.

## Out of Scope
Changing the event taxonomy.

## Dependencies
issues/20261226-152532_memlife001_memory-state-lifecycle.md depends on the same files; fix memlife001 first.

## Unresolved Questions
- Whether to store a sentence or an LLM summary. The Plan records the recommended option (the evidencing sentences).

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- All claims hold.
- Added: width is not normalized by the dedup key.
- Added: `HistoryMessage` carries no message id, so an idempotent rerun needs a change on the persister side.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152533
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`
