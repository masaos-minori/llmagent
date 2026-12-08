## Goal

Isolate the startup severity decision for an unverified, timed-out or failed RAG consistency check into one named policy point that applies the approved warning-and-continue behavior (`REQ-005`, `REQ-006`, `REQ-007`).

## Scope
**Release unit**: typed probe results with their characterization tests

The RAG consistency stage handlers in `startup_validation.py`. Confirmed findings keep `_record_rag_findings` unchanged.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Approved behavior (ADR-004 Decision Group 2 item 7, approval records of 2026-12-04 and 2026-12-06): an unverified, timed-out or failed RAG consistency check is a warning, startup continues and no function is disabled. This procedure applies it and does not edit the ADR or write an approval.
- Verified: the timeout and exception handlers each add the warning inline; the cancellation handler sets the run's stop event before re-raising; `_classify_rag_failure` supplies the failure category; `tests/agent/test_startup_severity_classification.py` pins the ADR-cited classification and must stay green.
- The policy point maps a state (`unavailable` / `timed_out`) to a startup status; it names behavior only (warning, continue), not `failure_category` (`MCP-003` stays open).

## Design decisions

- `_rag_unverified_status(state: str) -> StartupCheckStatus` (new) is the single policy point: it returns WARNING for `unavailable` and `timed_out` (approved ADR-004 item 7) and is the only place to change if the decision changes.
- `_record_rag_unverified(pipeline, state, detail)` (new) calls the policy point and records the warning with the existing safe text (`... startup continues with RAG consistency unverified.`); the timeout and exception handlers call it with `timed_out` and `unavailable`.
- The stop event, `_classify_rag_failure` category and message wording are preserved.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`scripts/agent/startup_validation.py`

### Procedure
- Add the two helpers above the stage function.
- Replace the inline `pipeline.add_warning` calls in the `TimeoutError` and `Exception` handlers with `_record_rag_unverified` (new).
- Keep the `CancelledError` handler and `_record_rag_findings` unchanged.

### Method
- Use `OVERALL_TIMED_OUT` and `OVERALL_UNAVAILABLE` from `db.models` for the state names.

### Details
- The module is 12736 B; the additions are small.

### Companion test files
- `tests/agent/test_startup_validation.py`
  - Procedure: Add cases for each state under the approved policy: timeout -> warning, startup continues, the stop event is set; probe failure -> warning with the category; verified -> ok; a report with a fatal finding stays fatal; the policy point returns WARNING for `unavailable` and `timed_out`; cancellation sets the stop event and propagates.
  - Validation: `uv run pytest tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py`.

## Compatibility considerations

No behavior change: the same warning text and status; the decision now lives in one function.

## Security considerations

The diagnostic text stays safe (category and exception type, as before).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py`.

## Completion criteria

- The decision is one named function; startup behavior and the severity classification tests are unchanged.

## Out of Scope

- Making unverified results fatal.
- Editing the ADR.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Verification-only cycle: change already landed in commit 6597320da; stale check clean; named policy point _rag_unverified_status and _record_rag_unverified, warning-and-continue per ADR-004 item 7. Files: scripts/agent/startup_validation.py and companion tests/agent/test_startup_validation.py |
| 2 | Add or update tests per Validation plan | Completed | 20261208-232701 | 20261208-232711 | Companion tests: tests/agent/test_startup_validation.py 34 passed; tests/agent/test_startup_severity_classification.py 20 passed (classification must stay green) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-232701 | 20261208-232711 | ruff format/check clean, bandit no medium+ findings, mypy CI invocation shows no finding in this file. Batch verification run 287 passed; diff-cover N/A: no line changed by this cycle |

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
- **Requirement ID**: `REQ-005`, `REQ-006`, `REQ-007` (named policy point)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup_validation.py`
