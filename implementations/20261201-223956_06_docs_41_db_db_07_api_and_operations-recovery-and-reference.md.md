## Goal

State this document's canonical responsibility for recovery procedures, failure classification, and runbooks, reach the store inventory through a link, and name the stores outside the four domains in the recovery-drill coverage (`REQ-003` responsibility statement, `REQ-005` scoped counts, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the persistence-domain policy statement (line 83) and the recovery-drill section (section 12).

## Assumptions

- Step 3a verification (2026-12-01): line 83 states per-domain recovery policy and cites ADR-008 Decision Details #20; section 12 confirms the drills cover rag, session, and workflow, and that `eventbus.sqlite` is verified by `python -m eventbus.db_tools verify` (line 180).
- Plan decision D5: the change names the two stores outside the four domains instead of implying domain coverage; the drill coverage itself is not changed.
- This document contains no code-fence spacing defect: lines 150 and 170 are closing fences preceded by content lines, and `tools/check_docs_quality.py` reports no finding, so no formatting edit is made here.

## Design decisions

- The responsibility statement is one sentence naming recovery procedures, failure classification, and runbooks as this document's concern; the inventory facts are reached by link.
- Drill coverage wording distinguishes the drilled domains from the stores outside the domains, per plan decision D5.

## Alternatives considered

N/A: docs-only single-file change; the alternative of restating the inventory here is the condition `REQ-004` forbids.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for recovery procedures, failure classification, and runbooks.
2. Replace the store inventory reference in the persistence-domain policy paragraph with a link to `docs/41_db/db_08_active_databases.md`, keeping the scoped count term.
3. In section 12, state that the drill runs the three domain targets and that the stores outside the four domains are handled by their owning service, naming `eventbus.sqlite` and `mcp_dedup.sqlite`.

### Method

- Documentation-only change; `tests/db/test_recovery_drill.py::test_all_domains_drill_passes_and_live_dbs_untouched` must pass unchanged, so the drill command and domain names cannot change.
- The ADR-008 citation at line 83 stays as a link; only the inventory restatement is delegated.

### Details

- The DB Recreation Procedure section (section 11) keeps its per-store steps; only the inventory facts are delegated.

## Compatibility considerations

N/A: no test asserts this document's wording beyond the drill behavior it describes.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_07_api_and_operations-recovery-and-reference.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/db/test_recovery_drill.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The document carries its responsibility statement and reaches the inventory by link (`AC-003`).
- No five-attribute detail is restated here (`AC-004`).
- Its count statements name their scope and the drill coverage names the stores outside the domains (`AC-005`).

## Out of Scope

- The fence-spacing claim the Issue suspected, which does not exist at source; the drill harness code; new tests; the Agent persistence refocus (`dbdocs002`).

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
- **Requirement ID**: `REQ-003` (responsibility statement), `REQ-005` (scoped counts), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
