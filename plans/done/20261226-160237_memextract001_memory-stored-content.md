## Goal
- Store only the statement that made an event, one event per source message, keep values that differ only in symbols apart, and stop a rerun from counting the same message twice.

## Priority
High

## Scope
- **In-Scope**: Stored content, primary-type selection, the dedup key, and progress recording of extraction.
- **Out-of-Scope**: The event taxonomy; rewriting rows stored earlier; an LLM summary; exactly-once processing across a killed process within one message.
- **Dependencies**: The Issue asks for memlife001 first: the same extraction files and the source-order persistence it introduces.
  - **Depends on**: plans/20261226-160142_memlife001_memory-state-lifecycle.md | phase all | source-order persistence and the resolution match are prerequisites on the same functions

## Background
`docs/23_agent/agent_11_01_memory-overview-and-modes.md` states that questions, requests, and assistant proposals are not persisted as durable rules.

## Problem
- Confirmed (reproduced): `scripts/agent/memory/extract.py` uses the assertion check only to classify, then stores the whole filtered text for every matched type and every chunk. A message holding two questions and one decision sentence was stored in full, and a message of two 500-character paragraphs produced one row per type and per chunk (10 rows for 5 types).
- Confirmed (reproduced): `_normalized_hash` in `scripts/agent/memory/ingestion.py` drops every non-alphanumeric character: `1.5` equals `15`, `x != y` equals `x = y`, and `-1` equals `1`, so a corrected value is not stored. Full-width and half-width forms (`Ａ１`, `A1`) stay different.
- Confirmed (reproduced): running the same extraction twice increments `recurrence`. In production this happens when a run is stopped by its deadline or fails part way, because `scripts/agent/session_persister.py` records the finalized marker only after a complete run.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Keep the sentences that assert the primary type, choose one type by a fixed priority, normalize only width, case, and whitespace for dedup, and advance the finalized marker past each fully processed source message.

## Requirements
- `REQ-001`: The stored content MUST be the sentences of the message that assert the primary type, bounded by the content limit; questions, requests, and other sentences MUST NOT be stored.
- `REQ-002`: One source message MUST yield at most one event; the primary type is the first of `resolution`, `failure`, `decision_history`, `review_finding`, `investigation_result`, `work_result` that the message asserts; content chunking MUST be removed.
- `REQ-003`: A sentence that states the cause or fix as unknown (不明, unknown, not yet) MUST NOT count as resolution evidence.
- `REQ-004`: The dedup key MUST apply only NFKC width folding, lower-casing, whitespace collapsing, and removal of a trailing sentence terminator; every other symbol MUST stay significant.
- `REQ-005`: A rerun after a deadline stop or a failure part way MUST NOT reprocess source messages already persisted: the finalized marker advances per processed message, and a resumed suffix treats earlier turns as present.
- `REQ-006`: The extraction rules MUST be updated in the memory overview document.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/statement_filter.py` | Modify: add a function returning the asserting sentences and treat unknown-cause wording as non-evidence for resolution. | Only the evidencing sentence may be stored. | REQ-001, REQ-003 | `asserts`, `_NEGATED_AFTER` (checked in Step 3) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify `_try_extract_from_message` and `extract_memories`: one primary-type event, no chunking, source index per event, resumed-suffix flag. | Whole text is stored per type and chunk. | REQ-001, REQ-002, REQ-005 | `_split_content`, the type and chunk loops (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify `_normalized_hash` and `on_session_stop` to use the new key and report each processed source message. | The key drops symbols and progress is all or nothing. | REQ-004, REQ-005 | `_normalized_hash`, `deadline_spent` loop (checked in Step 2) | `tests/agent/memory/test_memory_lifecycle.py` | Verified |
| `scripts/agent/memory/services.py` | Modify the `on_session_stop` facade to pass the progress callback and resumed flag. | The persister reaches ingestion through this facade. | REQ-005 | `services.py` `on_session_stop` (checked in Step 3) | `tests/agent/test_session_persister.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify: add a read of the message ids after a marker. | `fetch_messages_after` returns only the high-water id. | REQ-005 | `fetch_messages_after` (checked in Step 3) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/session.py` | Modify: delegate the new id read. | The persister reads through `AgentSession`. | REQ-005 | `fetch_messages_after` delegation (checked in Step 3) | `tests/agent/test_session_persister.py` | Verified |
| `scripts/agent/session_persister.py` | Modify `persist_session_memories` and `persist_rows_before_coverage` to record the marker per processed message. | The marker is recorded only after a complete run. | REQ-005 | `record_memory_finalized_marker` calls (checked in Step 2) | `tests/agent/test_session_persister.py` | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify: content, primary type, and unknown-cause tests; update chunking tests. | Behavior changes. | REQ-001, REQ-002, REQ-003 | Existing extraction tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_lifecycle.py` | Modify: dedup key and rerun tests. | Behavior changes. | REQ-004, REQ-005 | `_persist` helper (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_persister.py` | Modify: partial-run marker tests. | Behavior changes. | REQ-005 | Existing persister tests (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: id read test. | New method. | REQ-005 | Existing repository tests (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the extraction bullet, the lifecycle rules, and the automatic extraction paragraphs. | They describe the old behavior. | REQ-006 | `Automatic extraction (on_session_stop)` paragraph (checked in Step 3) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/models.py` | `EpisodicEvent` stays unchanged. | REQ-002 |
| `tests/agent/memory/test_memory_extract_eval.py` | Evaluation set; its expectations follow the primary-type rule. | REQ-002 |
| `scripts/agent/context_payload.py` | In-turn caller of `persist_rows_before_coverage`. | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001): A message with two questions and one decision sentence stores only the decision sentence.
- `AC-2` (REQ-002): A long multi-type message yields one row.
- `AC-3` (REQ-003): `エラーの原因は不明です` yields a `failure`, not a `resolution`.
- `AC-4` (REQ-004): `timeout is 1.5` and `timeout is 15`, and `x != y` and `x = y`, produce two events each.
- `AC-5` (REQ-005): Running a deadline-stopped extraction again leaves the recurrence of processed rows unchanged.
- `AC-6` (REQ-006): The overview describes one evidencing statement per message.

## Tests
- REQ-001, REQ-002: stored content and row count; content over the limit is truncated once.
- REQ-003: Japanese and English unknown-cause sentences.
- REQ-004: symbol, sign, and width cases; trailing period still deduplicates.
- REQ-005: deadline after N events, then rerun; resumed suffix that starts with an assistant message.
- REQ-006: documentation gates.

## Documentation Impact
The memory overview document (REQ-006).

## Assumptions
- Sentences, not an LLM summary, are stored: deterministic, no LLM call on the shutdown path, and the text stays the author's.
- Rows stored earlier keep their content; a restatement may create one new row beside an old whole-message row.
- Compatible overlap with the open mypy-cleanup Plans (tmagent001, tmagent004): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): store the evidencing sentences. | N/A: decided | N/A: decided | False |
| UNK-02 | Whether the evaluation set in `test_memory_extract_eval.py` needs new expectations. | Not run against the new rule | If it fails during implementation, amend the Plan (fallout class) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/statement_filter.py` | Modify | Low | 1 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/extract.py` | Modify | Medium: stored content | 11 | High (92% single author) | not applicable (not deployed) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium: dedup behavior | 12 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/memory/services.py` | Modify | Low | 6 | High (95% single author) | not applicable (not deployed) |
| `scripts/agent/session_message_repo.py` | Modify | Low: additive read | 11 | High (92% single author) | not applicable (not deployed) |
| `scripts/agent/session.py` | Modify | Low | 14 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/session_persister.py` | Modify | Medium: marker advance | 17 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low | 6 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_lifecycle.py` | Modify | Low | 2 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_session_persister.py` | Modify | Low | 13 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_session_message_repo.py` | Modify | Low | 12 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 21 | High (100% single author) | not applicable (not deployed) |

## Design
`extract_memories` returns events with their source message index. `on_session_stop` calls a progress callback after each processed event; the persister maps the index to the message id and records it, so a stopped run resumes after the last processed message. A suffix after a marker greater than 0 is extracted with a prior user turn assumed and without the minimum-turn skip.

Residual: a process killed between the event write and the marker write counts that one message twice.

No schema change (`rules/persisted-schema-change.md` does not apply). Consumer scan: `extract_memories` is called by `ingestion.py`; `on_session_stop` by `services.py` and `session_persister.py`; fakes of these in tests must accept the new keywords. Module size: all below 32768 B.

## Implementation steps
1. **Phase 1: Content and type**
   - [ ] Add the asserting-sentence function and unknown-cause rule (REQ-001, REQ-003; `scripts/agent/memory/statement_filter.py`)
   - [ ] Emit one primary-type event per message (REQ-001, REQ-002; `scripts/agent/memory/extract.py`)
2. **Phase 2: Dedup key and progress**
   - [ ] Change the key and report progress (REQ-004, REQ-005; `scripts/agent/memory/ingestion.py`)
   - [ ] Pass the callback through (REQ-005; `scripts/agent/memory/services.py`)
   - [ ] Add the id read (REQ-005; `scripts/agent/session_message_repo.py`)
   - [ ] Delegate it (REQ-005; `scripts/agent/session.py`)
   - [ ] Record the marker per message (REQ-005; `scripts/agent/session_persister.py`)
3. **Phase 3: Tests and documentation**
   - [ ] Add extraction tests (REQ-001, REQ-002, REQ-003; `tests/agent/memory/test_memory_extract.py`)
   - [ ] Add key and rerun tests (REQ-004, REQ-005; `tests/agent/memory/test_memory_lifecycle.py`)
   - [ ] Add persister tests (REQ-005; `tests/agent/test_session_persister.py`)
   - [ ] Add the id read test (REQ-005; `tests/agent/test_session_message_repo.py`)
   - [ ] Update the overview (REQ-006; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)

### Release units
**Unit**: progress-marker | **Phases**: 1, 2, 3 | **Reason**: extraction returns source indexes that ingestion, the persister, and their tests consume together

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Memory | Unit/Integration | `uv run pytest tests/agent/memory tests/agent/test_session_persister.py tests/agent/test_session_message_repo.py` | All pass | Passed within the 1524-test baseline run at 20d0bf433 |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: The primary-type priority hides a second fact in the same message. → **Mitigation**: Accepted by the Issue (one event per message); priority puts state-changing types first.
- **Risk**: A per-message marker adds position rows. → **Mitigation**: At most one per persisted event, bounded by the per-session event limit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Content and type | Completed | — | 20261226-174117 |  |
| 2 | Dedup key and progress | Completed | — | 20261226-174117 |  |
| 3 | Tests and documentation | Completed | — | 20261226-174117 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-173020_01_scripts_agent_memory_statement_filter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-173020_02_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-173020_03_scripts_agent_memory_ingestion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173020_04_scripts_agent_memory_services.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173020_05_scripts_agent_session_message_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173020_06_scripts_agent_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173020_07_scripts_agent_session_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173020_08_tests_agent_memory_test_memory_extract.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-173020_10_tests_agent_test_session_persister.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-173020_12_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152533_memextract001_memory-stored-content.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160237
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/memory/statement_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/services.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/session.py`, `scripts/agent/session_persister.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_lifecycle.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_session_message_repo.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/statement_filter.py` | 1 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-003 | Problem, first item (primary-type priority consequence) | `scripts/agent/memory/statement_filter.py` | 1 | AC-3 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/extract.py` | 1 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/memory/extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-005 | Problem, third item | `scripts/agent/memory/extract.py` | 1 | AC-5 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-004 | Problem, second item | `scripts/agent/memory/ingestion.py` | 2 | AC-4 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `scripts/agent/memory/ingestion.py` | 2 | AC-5 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `scripts/agent/memory/services.py` | 2 | AC-5 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `scripts/agent/session_message_repo.py` | 2 | AC-5 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `scripts/agent/session.py` | 2 | AC-5 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `scripts/agent/session_persister.py` | 2 | AC-5 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_extract.py` | 3 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/memory/test_memory_extract.py` | 3 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-003 | Problem, first item (primary-type priority consequence) | `tests/agent/memory/test_memory_extract.py` | 3 | AC-3 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-004 | Problem, second item | `tests/agent/memory/test_memory_lifecycle.py` | 3 | AC-4 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `tests/agent/memory/test_memory_lifecycle.py` | 3 | AC-5 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `tests/agent/test_session_persister.py` | 3 | AC-5 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-005 | Problem, third item | `tests/agent/test_session_message_repo.py` | 3 | AC-5 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-6 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-173020 -->
