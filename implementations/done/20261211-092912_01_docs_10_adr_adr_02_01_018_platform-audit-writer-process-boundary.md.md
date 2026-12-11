## Goal
Correct the two stale passages of ADR-018 so they match the code and `docs/41_db/db_10_audit_store.md`: `REQ-001` (drop the query-interface clause), `REQ-002` (Implementation References state the implemented status), `REQ-005` (protected text unchanged), `REQ-006` (record the one `docs/` search).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the closing clause of the opening paragraph (lines 44-50) and the `## Implementation References` paragraph (lines 371-376).
- Out of scope: Decision 10's registry-row sentence (still true), the Completion Checklist, all other sections.

## Assumptions
- `scripts/audit_store/maintenance_query.py` defines `run_query` (line 194) and db_10 line 27 states the read path is current behavior, so the clause "the audit query interface is not implemented" (line 50) is stale.
- `registry/component_mandatoriness.yaml` has no audit entry, so the registry row stays later work.
- Expected `check_adr_preservation.py` result for this file: one ERROR, the changed Implementation References item (exact-text set comparison). This is the accepted finding UNK-01 of the Plan; the change report carries a sentence-level mapping.

## Design decisions
- Express status through `scripts/audit_store/` and db_10, not a file inventory (`skills/DESIGN.md` Docs content policy).
- Keep the sentence structure of the opening paragraph; only the trailing clause changes.

## Alternatives considered
N/A: status wording only; the Plan fixed the approach (state current behavior, cite `scripts/audit_store/` and db_10).

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Procedure
1. In the opening paragraph, replace the trailing "; the audit query interface is not implemented." with a clause saying the read path of the audit query interface is current behavior, described in db_10.
2. Rewrite the Implementation References paragraph (the one beginning "The store-level module `scripts/audit_store/` exists (see db_10); the Writer process, the IPC surface,") to say that the store module, the Writer process, the IPC surface, the client call sites, and the query interface are implemented in `scripts/audit_store/` (see db_10), and that only the `registry/component_mandatoriness.yaml` row for the Writer is later work (Decision 10).
3. Run the one `docs/` search: `rg -n -i "not implemented" docs` restricted to lines naming "Audit Writer" or "ADR-018"; record each hit as fixed or intentionally kept in the change report (expected: ADR-001 and ADR-012 fixed by seq 02 and 03; ADR-013 Data Ownership, the ADR-008 2026-12-06 amendment record, and `security_01` line 125 intentionally kept; others as found).

### Method
- Write one claim per sentence in English; no commit history or dates other than those already in the ADR.
- Do not edit lines 363-367 (`Current Decision Approval` amendment) or Decision 10 text.

### Details
- Opening paragraph new clause: the read path of the audit query interface is current behavior (see db_10). Implementation References new paragraph: no "not implemented" or "later implementation issues own" wording remains.

## Compatibility considerations
- Compatible with `check_adr_structure.py`, `check_adr_authority.py`, and `check_adr_reference.py`: no heading, front matter, or reference target changes.

## Security considerations
N/A: documentation text only; no approval wording is added and no unapproved decision is described as approved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py` exit 0.
- `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`: the only findings are those named in Completion criteria.
- `uv run python tools/check_docs_content_policy.py --strict` and `uv run python tools/generate_adr_authority.py --check` exit 0.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- ADR-018 contains no statement that the Writer process, IPC surface, client call sites, or query interface is not implemented; the opening paragraph and Implementation References agree; the only `check_adr_preservation.py` ERROR is the Implementation References item; the `docs/` search result is recorded (`REQ-001`, `REQ-002`, `REQ-005`, `REQ-006`).

## Out of Scope
- Any Decision, Invariant, Approval, Known Deviation, `Current Decision Approval`, front matter, or H2 text; the registry row work; files other than the target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the opening paragraph clause and the Implementation References paragraph | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Run the ADR checkers, `check_adr_preservation.py`, the policy check, and the validation gates | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`, `REQ-006`
- **Source issue**: issues/20261210-093032_adrstat001_audit-writer-status-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090640_adrstat001_audit-writer-status-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092912
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
