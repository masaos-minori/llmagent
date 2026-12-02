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

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit line 294 cited "Derived Stores Outside the Four
  Domains", which is not a heading in ADR-008; the actual heading is "Stores Outside the Four Platform Domains", and
  the citation was corrected to it. The count statement was scoped with the term platform database as
  the canonical inventory defines it, and the existing link to that inventory was kept. Positions
  recorded at procedure generation are pre-change positions; they are replaced by this cycle.
- Citation accuracy for this chapter: ADR-008 is cited once in `docs/90_deployment/deployment_01_deployment.md`, at
  the edited paragraph, so no other occurrence needed correction; the whole docs tree was searched and no other
  occurrence of the wrong heading name remains.
- Guard block: the paragraph is outside the `AUTO-GENERATED` block (guard comments at lines 357 and 365), and the
  diff for this file is one line, so no hand edit exists inside generated content. The explanation for why `mdq.sqlite`
  is absent from the generated table (the table covers only the three paths from the DB config module) was not edited.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 29216 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain deployment` and
  `--domain db`, `check_canonical_document_prose.py`, `check_adr_structure.py`, `check_adr_invariant_matrix.py`,
  `check_adr_reference.py`, `check_adr_authority.py`, `check_metadata_field_policy.py`, `check_docs_quality.py`,
  `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`, `run_validation_gates.py`, and
  `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports one warning in
  `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its scope.
  `check_adr_preservation.py` reports findings carried from the earlier ADR cycle, not from this row: ADR-008 is not
  changed by this procedure, and the recorded sentence-level mappings for its `Decision` change, the added test
  citation, and the DD-26 attribution are in the ADR-008 procedure's Verification findings. Coverage gate: N/A —
  documentation-only cycle, no test step.
  `tests/deploy/test_init_db_schema_gate.py` passes unchanged (9 passed); the inventory path string in
  `deploy/init_db.sh` that it asserts is not changed by this row, and `deploy/init_db.sh` and `deploy.sh` were not
  edited. No test file was added.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | ADR-008 heading citation | `docs/90_deployment/deployment_01_deployment.md` | 294 | Corrected to "Stores Outside the Four Platform Domains"; no occurrence of the wrong name remains in `docs/` |
  | count statement | `docs/90_deployment/deployment_01_deployment.md` | 294 | Qualified with the scoped term `platform database` as `db_08` defines it |
  | responsibility statement | `docs/90_deployment/deployment_01_deployment.md` | 294 (edited paragraph) | Added at the start of the paragraph, naming this chapter's own concern (deployment and provisioning facts) only |
  | `AUTO-GENERATED` guard block | `docs/90_deployment/deployment_01_deployment.md` | 357-365 | Confirmed unchanged; the edit is outside the block |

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-094417 | 20261202-094417 | responsibility statement at the head of the edited paragraph, the ADR-008 heading citation corrected to Stores Outside the Four Platform Domains, and the count statement scoped as the canonical inventory defines platform database; the existing inventory link kept and the generated guard block untouched |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-094417 | 20261202-094417 | named checkers pass at 29216 bytes within the default ceiling; check_adr_preservation findings are carried from the ADR-008 cycle and not from this row; the one content-policy warning is in a file outside this row's scope; test_init_db_schema_gate.py passes unchanged (9 passed); coverage gate N/A |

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
