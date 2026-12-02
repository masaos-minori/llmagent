## Goal

Name `audit.sqlite` in the recovery-policy reference sentence of section 9 by link only, so the per-domain recovery comparison covers the seventh store without restating the policy or the runbook (REQ-006; row 6).

## Scope
**Release unit**: N/A: not part of a release unit (Phase 2 validates alone)

## Assumptions

- Section 9's existing reference sentence names ADR-008 Decision Detail #20 for the four platform databases and points to ADR-008's Recovery Policy Matrix for the full per-domain comparison; the `audit.sqlite` column added by row 1 is the policy source this sentence reaches by link.
- The runbook ownership stays with this document's own vocabulary; the audit store's operator resolution runbook lives in `docs/41_db/db_10_audit_store.md` (row 5) and is reached by link.

## Design decisions

- Link-only naming: no recovery steps, no state vocabulary, and no permission wording are written in this file for the audit store, because the inventory (row 4), the architecture document (row 5), and the ADR decision set (rows 1 and 3) own those statements.

## Alternatives considered

N/A: restating the recovery policy here would duplicate the ADR-owned decision, which the canonical-source rule of this document's own section forbids.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure
- Extend the section 9 recovery-policy reference sentence to name `audit.sqlite` as covered by ADR-008's Recovery Policy Matrix, citing the matrix by link only.
- Add the link to `docs/41_db/db_10_audit_store.md` for the audit store's operator resolution runbook, without writing any runbook steps here.

### Method
One-sentence extension in the existing reference style; no other section changes.

### Details
- Do not state the audit store as a current runtime target of `recover_corruption()`; the store is pending approval (NC-004 open), so the wording names the decision source, not an implemented behavior.

## Compatibility considerations

N/A: documentation only.

## Security considerations

N/A: no permission or authentication wording is stated in this file.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Docs consistency for the db domain | `uv run python tools/check_docs_consistency.py --domain db` | No finding |
| Docs structure, quality, Japanese-language gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_japanese.py` | No finding |
| Canonical source registry | `uv run python tools/check_canonical_source_registry.py` | No finding |

## Completion criteria

The section 9 reference sentence names `audit.sqlite` by link to the ADR-008 matrix and links the runbook to row 5's document, with no restated policy, and the validation plan reports no findings.

## Out of Scope

- Any recovery steps or runbook content for the audit store; the `audit_log_file` JSON-lines path; changes to `scripts/` or `deploy/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261202-234030 | Files: docs/41_db/db_07_api_and_operations-recovery-and-reference.md. Section 9.7 reference sentence extended to name audit.sqlite as covered by ADR-008 Recovery Policy Matrix, with the runbook reached by link to db_10; no recovery step, state vocabulary, or permission wording written here. audit.sqlite added to front matter related. No recovery step for the audit store is stated as current recover_corruption() behavior. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the db-domain checkers | Completed | 20261202-234040 | 20261202-234120 | Validation plan passes: check_docs_consistency --domain db, check_docs_structure (docs/41_db glob), check_docs_quality, check_docs_japanese, check_canonical_source_registry, and run_validation_gates.py. Coverage gate N/A: documentation-only change; replaced by run_validation_gates.py (no Step 4 row in this procedure). Order deviation: executed after rows 1, 3, 5 and 4 so the links to ADR-008, ADR-018, db_10, and db_08 resolve at validation time. |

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
- **Requirement ID**: `REQ-006` (recovery-policy reference sentence names the audit store by link)
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-213851
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
