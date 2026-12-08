## Goal

Record each probe outcome in the report, derive the overall state, and make `is_consistent()` false whenever a required probe is unverified or the schema drifted (`REQ-001`, `REQ-002`, `REQ-004`).

## Scope
**Release unit**: typed probe results with their characterization tests

`check_rag_consistency`, `is_consistent`, the issue builders and `_CHECKS`. The report fields are added by the models procedure.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Approved behavior (ADR-004 Decision Group 2 item 7, approval records of 2026-12-04 and 2026-12-06): an unverified, timed-out or failed RAG consistency check is a warning, startup continues and no function is disabled. This procedure applies it and does not edit the ADR or write an approval.
- Severity of the new findings (decision recorded here, `Needs confirmation` non-blocking): `url_count_unverified` (new) and `schema_mismatch` are DEGRADED findings (`repair_action` `rerun_check` and `archive_and_recreate` (new)), so startup still continues with a warning and no confirmed finding changes severity (`REQ-007`); making the drift FATAL would change behavior and needs the owner's approval.
- Order is preserved: new `_CHECKS` entries are appended after the existing probe-class entries so `summarize_issues` and the recovery summary keep their order.
- The comment claiming `_safe_url_count_query()` records its own failure is wrong today and is corrected.

## Design decisions

- `check_rag_consistency` unpacks the new probe results: `dimension_mismatch` and `affected_dimension_chunk_ids` (new) from the dimension check; `unverified_url_probes` (new) from the URL probes; the schema probe result maps `unknown` to `unknown_schema = 1` and `drift` to `schema_mismatch = True`.
- `_derive_overall_state(report)` (new): `inconsistent` when a confirmed (non-unverified) finding exists, else `unavailable` when any probe is unverified, any diagnostic error exists or the read smoke test failed, else `verified`; the field is set through `dataclasses.replace` where `findings` are set.
- New `_CHECKS` rules: `not report.unverified_url_probes` (DEGRADED) and `not report.schema_mismatch` (DEGRADED); the dimension finding message includes the count and the sample ids.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`scripts/db/rag_consistency.py`

### Procedure
- Update `check_rag_consistency` for the new probe return values and recording.
- Add `_derive_overall_state` (new) and the two issue builders; extend `_CHECKS`.
- Correct the stale comment and the docstrings.

### Method
- `is_consistent` keeps its single-source rule: all `_CHECKS` clean.

### Details
- Do not change the severity of any existing finding.
- The module is 19567 B; the additions stay under the 32768 B gate (check with `uv run python tools/check_module_size.py`).

## Compatibility considerations

Reports with an unverified URL probe or drift are now not consistent (previously a clean-looking report or an exception); consumers that read `is_consistent` follow.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db tests/agent/test_startup_validation.py tests/agent/services/test_rag_index_integrity.py` at the end of the release unit.

## Completion criteria

- Every probe outcome is recorded; `overall_state` (new) and `is_consistent` agree; no existing severity changed.

## Out of Scope

- Startup policy (startup procedure).
- `shared/schema_fingerprint.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Verification-only cycle: change already landed in commit 6597320da; stale check clean; per-probe outcome recording, _derive_overall_state, structured findings for drift and untyped-probe failure, _CHECKS order unchanged. Files: scripts/db/rag_consistency.py |
| 2 | Add or update tests per Validation plan | Completed | 20261208-232701 | 20261208-232711 | No test change by this procedure. Targeted run: tests/db/test_rag_consistency.py 97 passed, tests/agent/test_startup_validation.py 34 passed, tests/agent/services/test_rag_index_integrity.py 9 passed |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (record outcomes, overall state, `is_consistent`)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `scripts/db/rag_consistency.py`
