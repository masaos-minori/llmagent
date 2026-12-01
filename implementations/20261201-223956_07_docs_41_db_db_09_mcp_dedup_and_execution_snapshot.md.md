## Goal

Qualify this document's statements about `mcp_dedup.sqlite` with the canonical vocabulary, reduce its two identity-stamp restatements to links, and name the scope of its store-count statement (`REQ-003` responsibility statement, `REQ-004` duplicates reduced to links, `REQ-005` scoped counts, `REQ-006` role term, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the store-count statement (line 35), the two identity-stamp restatements (lines 56 and 302), and the two disposable-cache descriptions (lines 192-193 and 308).

## Assumptions

- Step 3a verification (2026-12-01): lines 56, 65, and 302 record the identity stamp, attempt history, generation, and reconciliation evidence, while lines 192-193 and 308 describe the store as a disposable cache without the operational-state qualification; line 192's "disposable dedup-log cache" is an ad-hoc variant of the canonical term.
- Plan decision D2: the role term stays the canonical `disposable cache` defined by ADR-008 line 148; the qualification is added on the status axis, not by reclassifying the role.
- The identity-stamp value is stated once, in `docs/41_db/db_08_active_databases.md`; `PRAGMA user_version = 2` at lines 56 and 302 matches `scripts/shared/mcp_dedup_schema.py` (`_USER_VERSION = 2`).

## Design decisions

- The document keeps the facts it owns — the dedup store's own contract, refusal classes, and operator resolution — and delegates only the inventory attributes to a link.

## Alternatives considered

N/A: docs-only single-file change; the alternative of reclassifying the role contradicts an Accepted ADR (plan decision D2).

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for the dedup store's own contract.
2. Qualify the store-count statement at line 35 with the scoped term defined by `docs/41_db/db_08_active_databases.md` and add the link to that inventory.
3. Replace the identity-stamp restatements at lines 56 and 302 with a link to `docs/41_db/db_08_active_databases.md`, keeping the refusal classes and the operator resolution, which this document owns.
4. Use the canonical role term at line 192 instead of "disposable dedup-log cache", and qualify both disposable-cache statements (lines 192-193 and 308) with the operational-status and reconciliation-evidence attributes that lines 56-65 record.

### Method

- Documentation-only change; `tests/shared/test_mcp_dedup.py` must pass unchanged, so no dispatcher behavior may be reworded in a way that contradicts it.

### Details

- The link form used elsewhere in this document (`[agent_04_03](../23_agent/...)`) is the pattern to follow for the new inventory link.

## Compatibility considerations

N/A: no test asserts this document's wording; the dispatcher behavior is unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/shared/test_mcp_dedup.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The identity-stamp value appears in one place only (`AC-006`).
- The two disposable-cache statements carry the operational-state and evidence qualification (`AC-006`).
- The document carries its responsibility statement, reaches the inventory by link, and names its count scope (`AC-003`, `AC-004`, `AC-005`).

## Out of Scope

- The dispatcher implementation, the lease and terminal-evidence behavior, the Canonical Source Registry; new tests; the Agent persistence refocus (`dbdocs002`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-003` (responsibility statement), `REQ-004` (duplicate detail reduced to links), `REQ-005` (scoped counts), `REQ-006` (role term), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
