# Store only the evidencing statement and keep symbols in the dedup key

## Priority
High

## Summary
Extraction stores the whole message once per matched type and chunk, and exact dedup treats different values as the same text.

## Background
`docs/23_agent/agent_11_01_memory-overview-and-modes.md` states that questions, requests, and assistant proposals are not persisted as durable rules.

## Problem
- Confirmed: `scripts/agent/memory/extract.py` uses the assertion check only to classify, then stores the whole filtered text for every matched type and every chunk. A message holding a question and an instruction was stored in full because of one closing sentence, and one message produced 12 rows (reproduced).
- Confirmed: `_normalized_hash` in `scripts/agent/memory/ingestion.py` drops every non-alphanumeric character: `1.5` equals `15` and `x != y` equals `x = y`, so a corrected value is not stored.
- Confirmed: re-running an extraction stopped by its deadline increments the recurrence of rows already processed.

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
- Whether to store a sentence or an LLM summary: 不明.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152533
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`
