## Goal

Qualify the scoped rule sentence for the six stores in `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` so the audit store's schema-mismatch behavior is stated by the new ADR and row 5's document rather than by the shared-fingerprint list (REQ-007; row 8).

## Scope
**Release unit**: N/A: not part of a release unit (Phase 2 validates alone)

## Assumptions

- The scoped rule sentence is the one reading "The rule for the six stores, scoped as db_08 defines it … is ADR-008 Decision Detail #22" (line 70 as read 2026-12-02); the shared-fingerprint acceptance rule and the `mcp_dedup` identity-state list precede it in the same paragraph.
- `tests/tools/test_check_db_separation.py` asserts membership in the checker's six-store ownership inventory (`mcp_dedup` and `mdq` registered, live repository has no violations) and does not assert a store count; a documentation-only change cannot break it. The qualification must not read as changing the checker's scope.

## Design decisions

- The qualification is exclusion-by-scope wording: the audit store is outside the six-store scope `db_08` defines for the fingerprint rule, and its identity and refusal behavior is reached by link to `docs/41_db/db_10_audit_store.md` (row 5) and ADR-018 (row 3).
- No migration rule is stated for the audit store, consistent with the no-migration rule of this document; the archive-and-recreate behavior stays owned by row 5's runbook.

## Alternatives considered

N/A: extending the shared-fingerprint list to seven stores would change a checker-pinned scope, which the Plan records as out of scope.

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure
- In the scoped rule sentence, state that the audit store is outside the scope the sentence defines for the shared-fingerprint rule, and that its schema-mismatch and identity behavior is stated by the new ADR and by `docs/41_db/db_10_audit_store.md`, reached by link.
- Do not add the audit store to the per-store table rows that enumerate the fingerprint-validated stores.

### Method
One-sentence qualification in the existing scoped wording; no other rule text changes.

### Details
- Keep the scope phrasing traceable to `db_08`'s definition, so the count claim stays consistent with the db-domain checker; the audit store is named as an exception by scope, not by a new rule.

## Compatibility considerations

N/A: documentation only; `tools/check_db_separation.py` continues to verify six stores unchanged.

## Security considerations

N/A: no permission or authentication decision is stated here.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| DB separation rule for the six-store scope | `uv run pytest tests/tools/test_check_db_separation.py` | Pass; the qualification does not alter the checker's scope |
| Docs consistency for the db domain | `uv run python tools/check_docs_consistency.py --domain db` | No finding |
| Docs structure, quality, Japanese-language gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_japanese.py` | No finding |

## Completion criteria

The scoped rule sentence excludes the audit store from the fingerprint rule by scope and names the new ADR and row 5's document as its statement source, the six-store checker still passes, and the validation plan reports no findings.

## Out of Scope

- Changing `tools/check_db_separation.py`; adding migration or fingerprint rules for the audit store.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-234230 | 20261202-234245 | Files: docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md (section 8e). The scoped rule sentence keeps the six-store scope as the checker verifies it, and adds that audit.sqlite is outside that scope for the shared-fingerprint rule, with its schema-mismatch and identity behavior stated by ADR-018 and db_10 by link. No per-store table row was added. audit.sqlite and ADR-018 added to front matter related. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the db-domain checkers | Completed | 20261202-234250 | 20261202-234300 | Validation plan passes: tests/tools/test_check_db_separation.py (22 passed), check_docs_consistency --domain db, check_docs_structure (docs/41_db glob), check_docs_quality, check_docs_japanese. Coverage gate N/A: documentation-only change; replaced by run_validation_gates.py (no Step 4 row in this procedure). Order deviation: executed after rows 1, 3, 4, 6, and 7 so the links to ADR-018 and db_10 resolve at validation time. |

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
- **Requirement ID**: `REQ-007` (scoped schema-mismatch sentence qualification)
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-213851
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
