## Goal
- Remove the dead `rag_query` read side from `SessionPersister`: `_rag_summary`, the `rag_query_count` and `rag_stage_outcomes` summary keys, the `rag_summary` partial-section label, and the `rag_stage_outcomes` term of the sensitive-fields warning (`REQ-001`: no rag_query read; `REQ-002`: warning for `artifacts` only), together with the two companion test files that pin them (`REQ-003`).

## Scope
**Release unit**: session-summary-rag-removal

- In scope: `scripts/agent/session_persister.py` and its companions `tests/agent/test_session_persister.py` and `tests/agent/test_repl.py`.
- Plan Implementation steps 1, 2 and 3 are covered by this one document; they form the release unit because the tests of steps 1 and 2 assert behavior that exists only after step 3, and step 3 breaks them until they are updated.

## Assumptions
- No `scripts/` code writes a `rag_query` entry: `rg 'kind="rag_query"' scripts` is empty (Plan Problem). The writer was removed deliberately in `846dc93bd` (2026-07-14); the owner chose removal of the read side for this Plan.
- Imports in `session_persister.py` stay used after the removal: `orjson` (summary dump) and `format_sqlite_error` (lines for the save failures and `_workflow_counts`) are still referenced; confirm with `ruff check` rather than by hand.
- Overlap judgment (from the Plan): the flowrev005 item edits only the summary `timestamp` line of this file and its round-trip test; the flowrev018 item edits only the workflow-store registration test in `test_repl.py`. Both are compatible with this change; re-read line numbers by content, not by number.

## Design decisions
- `partial_sections` stays and keeps its meaning for `workflow_counts`; only the `rag_summary` pair is removed from its tuple.
- The warning keeps one code path: `if artifacts:` with a message naming `artifacts` only, so the argument list shrinks to one value.

## Alternatives considered
- N/A: the Plan records the rejected alternatives (restore a writer; keep the reader and fix only the docs).

## Implementation
### Target file
`scripts/agent/session_persister.py`

### Procedure
1. Update `tests/agent/test_session_persister.py` and `tests/agent/test_repl.py` first (they fail until step 3, as the release unit declares).
2. Remove the read side from `scripts/agent/session_persister.py`.
3. Run the persister and REPL tests together.

### Method
- In `scripts/agent/session_persister.py`, locate by content:
  - delete the method `SessionPersister._rag_summary` in full (the block that filters `e.get("kind") == "rag_query"`);
  - in `persist_session_diagnostics`, delete the call `rag_query_count, rag_stage_outcomes, rag_skipped = self._rag_summary(session_id, deadline)`;
  - reduce the `partial_sections` comprehension to the single pair `("workflow_counts", workflow_skipped)`;
  - delete the `"rag_query_count"` and `"rag_stage_outcomes"` keys of the `summary` dict;
  - change `if artifacts or rag_stage_outcomes:` to `if artifacts:` and reduce the warning to `"Session diagnostics contain sensitive fields (artifacts=%d) that will be filtered before persistence"` with the single argument `len(artifacts)`.
- Keep the message text starting with `Session diagnostics contain sensitive fields` so the existing "sensitive fields" assertion still matches.

### Details
- After the edit `rg -n "rag_query|rag_stage_outcomes|_rag_summary|rag_summary" scripts/agent/session_persister.py` must return nothing.
- Do not touch `scripts/agent/diagnostic_store.py` or `scripts/agent/config_dataclasses.py` (store-level redaction stays; Plan UNK-01).

### Companion test files
- `tests/agent/test_session_persister.py`
  - Procedure: remove `"rag_query_count"` and `"rag_stage_outcomes"` from the expected summary key set; in the spent-deadline test expect `partial_sections == ["workflow_counts"]` and drop `rag_summary` from the warning assertion (rename the test to say one read group); in the read-order test drop the `_rag_summary` patch and its `rag.call_args` assertion; delete `test_fetch_error_labels_rag_summary_and_logs_once` and `test_malformed_payload_counts_and_is_reported`; add one assertion that a persisted summary carries neither `rag_query_count` nor `rag_stage_outcomes` and no `rag_summary` partial section.
  - Validation: `uv run pytest tests/agent/test_session_persister.py -q` passes after the source edit.
- `tests/agent/test_repl.py`
  - Procedure: delete `test_warns_when_rag_stage_outcomes_present`; in `test_warns_when_artifacts_present` remove the `args[2] == 0  # rag_stage_outcomes count` assertion; remove the now-unneeded `repl._diagnostic_store.fetch.return_value` lines of the artifacts and no-warning tests only if nothing else reads them (check by running the tests).
  - Validation: `uv run pytest tests/agent/test_repl.py -q` passes after the source edit.

## Compatibility considerations
- New `session_summary` rows lack two keys; old stored rows keep them and nothing reads them back. The diagnostic-store API and every other counter are unchanged.

## Security considerations
- N/A: no secret handling or trust boundary change; the `artifacts` redaction path and the store-level redaction set stay as they are.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent -q`
- `uv run ruff check .`, `uv run mypy scripts`, `uv run lint-imports`, `uv run bandit -r scripts/agent/session_persister.py -c pyproject.toml`
- `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- The `rg` check in Details returns nothing, and a persisted summary has neither removed key (`REQ-001`).
- The warning fires for non-empty `artifacts` only and names `artifacts` only (`REQ-002`).
- The tests of the removed behavior are gone or reduced and the new absent-keys assertion passes; `uv run pytest tests/agent -q` and the validation commands are clean (`REQ-003`).

## Out of Scope
- Restoring a writer; the diagnostic-store storage layer and the default sensitive-field set; `tests/agent/test_diagnostic_store.py`; other `session_summary` counters; the documentation (procedure 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the read side from `scripts/agent/session_persister.py` | Completed | 20261217-152037 | 20261217-153212 | Files: tests/agent/test_session_persister.py, tests/agent/test_repl.py, scripts/agent/session_persister.py; stale check clean; baseline tests/agent 5789 passed removed _rag_summary, summary keys, rag_summary label, warning term; rg check empty |
| 2 | Update the companion tests in `tests/agent/test_session_persister.py` and `tests/agent/test_repl.py` | Completed | 20261217-153212 | 20261217-153212 | tests updated: -3 tests (5789 -> 5786 in tests/agent), absent-keys assertion added |
| 3 | Run the validation sequence (`rules/toolchain.md`) and `uv run pytest tests/agent -q` | Completed | 20261217-153212 | 20261217-153212 | ruff/mypy/bandit/lint-imports/vulture clean; gates Pass except detect_stale_references (expected: procedure names the removed symbols, gate covers open procedures only); full suite 19885 passed; diff-cover 100% |
| 4 | N/A: documentation is covered by the separate procedure for the observability doc | Completed | 20261217-153212 | 20261217-153212 | N/A: no docs/00_index.md task-scope mapping for session_persister.py; docs covered by the separate procedure 04 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (no rag_query read), `REQ-002` (warning for artifacts only), `REQ-003` (tests follow the removal)
- **Source issue**: issues/20261216-195218_agentobs001_rag-query-diagnostics-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-144121_agentobs001_rag-query-diagnostics-writer.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-151419
- **Related target files**: `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_repl.py`
