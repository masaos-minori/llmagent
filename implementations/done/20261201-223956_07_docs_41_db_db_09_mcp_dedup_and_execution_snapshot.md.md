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

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit line 35 stated the store as "one of the six
  SQLite stores: a store outside the four platform domains" without naming the scope of `platform database`; lines 56
  and 302 restated the identity stamp with the value `PRAGMA user_version = 2`, which matches
  the source constant _USER_VERSION = 2 in the shared dedup schema module; line 192 used the ad-hoc variant "disposable dedup-log
  cache", and line 308 used the canonical term without the operational-status qualification. Positions recorded at
  procedure generation are pre-change positions; they are replaced by this cycle.
- `AC-006` is met for the value: `PRAGMA user_version = 2` now occurs once in `docs/`, in
  `docs/41_db/db_08_active_databases.md`. This document reaches it by link at both places, keeping the three-part
  handshake components it lists (identity row, `user_version`, installation marker), which are its own bootstrap facts.
- Role term: the canonical `disposable cache` is kept at both statements (Plan decision D2, ADR-008 line 148); the
  qualification is added on the status axis — operational state (owner leases) and reconciliation evidence
  (`call_attempt_history`), stated as archive-only because the store is never rebuilt from a source. The facts this
  document owns (lease and attempt-history behavior, refusal classes, `resolve_store` operator resolution) are not
  reworded, so no dispatcher behavior contradicts the tests.
- The responsibility statement is placed at the head of the `The Standalone mcp_dedup.sqlite Store` section, before
  the store-count statement, and names only this document's own concern. The refusal classes and operator resolution
  were kept, per the procedure's Design decisions.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 24876 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain db`,
  `check_canonical_document_prose.py`, `check_db_separation.py`, `check_metadata_field_policy.py`,
  `check_docs_quality.py`, `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`,
  `run_validation_gates.py`, and `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports
  one warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its
  scope. Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/shared/test_mcp_dedup.py` and `tests/shared/test_mcp_dedup_identity.py` pass unchanged (115 passed); no test
  file was added and no dispatcher, lease, or terminal-evidence behavior was reworded.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | `PRAGMA user_version = 2` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 56, 302 | Replaced by the link to `db_08`; the value remains stated once, in `db_08` |
  | `disposable dedup-log cache` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 192 | Replaced by the canonical term `disposable cache` with the status and evidence qualification |
  | `disposable cache` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 308 | Qualified with the operational-status and reconciliation-evidence attributes |
  | count statement | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 35 | Qualified with the scoped term `platform database` as `db_08` defines it |
  | responsibility statement | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 35 (section head) | Added at the head of the standalone-store section, naming this document's own concern only |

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-094203 | 20261202-094203 | responsibility statement at the head of the standalone-store section, the store-count statement scoped with platform database, the two identity-stamp restatements replaced by links to db_08, and both disposable-cache statements qualified on the status axis; refusal classes and operator resolution kept |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-094203 | 20261202-094203 | named checkers pass at 24876 bytes within the default ceiling; user_version = 2 now occurs once in docs (db_08); the one content-policy warning is in a file outside this row's scope; test_mcp_dedup.py and test_mcp_dedup_identity.py pass unchanged (115 passed); coverage gate N/A |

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
