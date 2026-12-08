## Goal

Document the startup distinction between an unverified and a consistent RAG check and the single named policy point (`REQ-005`, `REQ-006`, `REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

The RAG consistency step of the startup description; do not edit any ADR.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the immutable RAG configuration object; the probes read the expected dimension through `get_embedding_dims()` as before.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so `tests/agent/test_startup_validation.py` is the companion of the startup procedure and `tests/db/test_rag_consistency.py` and `tests/db/test_recovery_drill.py` are their own procedures.
- Sequencing: the embedding-validation Plan (ragrem009) waits for this Plan and extends the all-row dimension check with the element rules; the vector-schema-mode Plan (memc001, done) already threads the session mode through the session paths of `recovery_verification.py` and `recovery_drill.py`, not the RAG ones.
- Approved behavior (ADR-004 Decision Group 2 item 7, approval records of 2026-12-04 and 2026-12-06): an unverified, timed-out or failed RAG consistency check is a warning, startup continues and no function is disabled. This procedure applies it and does not edit the ADR or write an approval.
- Statements: a timed-out, failed or unverified RAG consistency check is reported as a warning distinct from a consistent result, startup continues and no function is disabled (ADR-004 item 7); the decision lives in one policy point in the startup validation module; confirmed fatal findings stay fatal; the failure category and the safe diagnostic text are kept and a cancellation sets the run's stop event.

## Design decisions

- Reword the existing warning-path paragraph; no code symbols beyond the policy point's role.

## Alternatives considered

N/A: documentation.

## Implementation
### Target file
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Procedure
- Edit the RAG consistency step description.

### Method
- English text.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain agent`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The page states the distinction and the policy point and the checks pass.

## Out of Scope

- The ADR.
- Other pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-232701 | 20261208-232711 | Documentation-only cycle, verification-only: the page edit already landed in commit 6597320da; stale check clean; unverified-versus-consistent startup distinction and the named policy point documented. Files: docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261208-232701 | 20261208-232711 | check_docs_consistency.py --domain agent: no issues found; run_validation_gates.py: no failing gate on this file |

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
- **Requirement ID**: `REQ-005`, `REQ-006`, `REQ-008` (startup distinction and policy point)
- **Source issue**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-152819
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
