## Goal

Document the typed probe outcomes, the all-row dimension check and the overall verification state (`REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

The consistency-check descriptions of the page; intent and constraints only.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Statements: each probe returns success, mismatch or unverified and a failed probe is never an empty clean result; every stored vector is checked for the dimension rule with a mismatch count and a bounded sample of chunk ids; schema drift (`schema_mismatch`) is distinct from a probe that could not run (`schema_unverified`); the report carries an overall state (`verified`, `inconsistent`, `unavailable`, `timed_out`) and `is_consistent` is false whenever a required probe is unverified.

## Design decisions

- Replace the probe-failure-as-diagnostics wording; add one short subsection.

## Alternatives considered

N/A: documentation.

## Implementation
### Target file
`docs/21_rag/rag_05_07-rag-index-consistency-checks.md`

### Procedure
- Edit the page as above; remove statements that a failed probe yields an empty result.

### Method
- English text; `skills/DESIGN.md` docs content policy.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain rag`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The page matches the code and the checks pass.

## Out of Scope

- Other pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Documentation-only cycle, verification-only: the page edit already landed in commit 6597320da; stale check clean; the page matches the code and the statements that a failed probe yields an empty result are removed. Files: docs/21_rag/rag_05_07-rag-index-consistency-checks.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261208-232701 | 20261208-232711 | check_docs_consistency.py --domain rag: no issues found; run_validation_gates.py: no failing gate on this file |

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
- **Requirement ID**: `REQ-008` (typed results, all-row dimension check, overall state)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`
