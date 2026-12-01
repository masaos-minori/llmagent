## Goal

Correct the ADR-008 section-name citation in this chapter and use the scoped count term defined by the canonical inventory, while keeping the deployment-domain statement about `mdq.sqlite` with its link (`REQ-002` controlled vocabulary, `REQ-003` responsibility statement, `REQ-005` scoped counts, `REQ-009` citation accuracy, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the `mdq.sqlite` paragraph at line 294.

## Assumptions

- Step 3a verification (2026-12-01): line 294 cites "Derived Stores Outside the Four Domains", which is not a heading in ADR-008; the actual heading is "Stores Outside the Four Platform Domains".
- Step 3a verification (2026-12-01): this document contains an `AUTO-GENERATED` guard block at lines 357-365 (the DB Path Reference table). Line 294 is outside that block, so the edit does not touch generated content; the block itself is not hand-edited.
- The generated table covers only the three `scripts/db/config.py` paths, which is why `mdq.sqlite` is absent from it; that explanation is the document's own concern and stays.

## Design decisions

- The responsibility statement names this chapter's own concern: deployment and provisioning facts, reached through a link for the inventory.

## Alternatives considered

N/A: docs-only single-paragraph change; the alternative of restating the inventory here is the condition `REQ-004` forbids.

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for deployment and provisioning facts.
2. Replace the ADR-008 heading name in the line-294 citation with "Stores Outside the Four Platform Domains".
3. Use the scoped count term from `docs/41_db/db_08_active_databases.md` in that sentence and keep the existing link to the canonical inventory.

### Method

- Documentation-only change; `deploy/init_db.sh` and `deploy.sh` are not edited, and the generated table between the guard comments is regenerated only by `tools/generate_reference_table.py`.
- `tests/deploy/test_init_db_schema_gate.py` asserts the inventory path string in `deploy/init_db.sh` stderr; that path is not changed by this row.

### Details

- No config key, port, or DB path reference is removed, so `tools/check_docs_consistency.py --domain deployment` continues to cross-check the same claims.

## Compatibility considerations

N/A: the generated block is unchanged, so no generator output drift is introduced.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/90_deployment/deployment_01_deployment.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain deployment` and `--domain db` — pass.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_authority.py` — pass with no ADR change.
- `uv run pytest tests/deploy/test_init_db_schema_gate.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- Every citation of the ADR-008 section name in this chapter matches the actual heading (`AC-004`, `REQ-009`).
- The count statement names its scope (`AC-005`), and the inventory is reached by link rather than restated (`AC-003`, `AC-004`).
- No hand edit exists inside the `AUTO-GENERATED` guard block.

## Out of Scope

- `audit.sqlite` implementation or its ADR; adding a Canonical Source Registry row; hand-editing the generated guard block; new tests; the Agent persistence refocus (`dbdocs002`).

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
- **Requirement ID**: `REQ-002` (controlled vocabulary), `REQ-003` (responsibility statement), `REQ-005` (scoped counts), `REQ-009` (ADR-008 heading citation), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
