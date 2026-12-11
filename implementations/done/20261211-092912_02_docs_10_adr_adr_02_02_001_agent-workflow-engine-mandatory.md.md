## Goal
Correct the ADR-018 status mentions in ADR-001: `REQ-003` (describe ADR-018 as implemented, keep INV-11's content rule), `REQ-005` (no protected text changes beyond the accepted Related ADRs item).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Implementation Notes bullet at line 225 and the Related ADRs item at line 273.
- Out of scope: the Approval Record (line 265 amendment text), invariants, Known Deviations.

## Assumptions
- `scripts/agent/tool_audit.py` line 311 appends `tool_approval` events through the audit client, so the audit log of Decision Detail 10 and INV-11 is the Writer path.
- Expected `check_adr_preservation.py` result: one ERROR for the changed Related ADRs item (accepted finding UNK-01; sentence-level mapping in the change report).

## Design decisions
- Keep the sentence "the content rule of INV-11 stays as stated here".
- Remove "future" and "not implemented" wording only.

## Alternatives considered
N/A: status wording only; the Plan fixed the approach (state current behavior, cite `scripts/audit_store/` and db_10).

## Implementation
### Target file
`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`

### Procedure
1. Line 225: rewrite so that the audit log of Decision Detail 10 and INV-11 is written through the Audit Writer boundary of ADR-018 (implemented; see `docs/41_db/db_10_audit_store.md`), and the content rule of INV-11 stays as stated here.
2. Line 273: change the Related ADRs item to `- ADR-018: Audit Writer Process Boundary (audit evidence storage; `Accepted`, implemented)`.

### Method
- Edit the two lines in place with the Edit tool; do not reflow neighbouring bullets.

### Details
- Line 273 is a list item compared by exact text: keep the leading `- ADR-018: Audit Writer Process Boundary (audit evidence storage;` prefix and change only the parenthetical status.

## Compatibility considerations
- Compatible: no ADR id, heading, or front matter changes.

## Security considerations
N/A: documentation text only; no approval wording is added and no unapproved decision is described as approved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py` exit 0.
- `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`: the only findings are those named in Completion criteria.
- `uv run python tools/check_docs_content_policy.py --strict` and `uv run python tools/generate_adr_authority.py --check` exit 0.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- ADR-001 describes ADR-018 as implemented with no "future boundary" or "not implemented" wording; the INV-11 sentence remains; the only `check_adr_preservation.py` finding is the Related ADRs item ERROR (`REQ-003`, `REQ-005`).

## Out of Scope
- Any Decision, Invariant, Approval, Known Deviation, `Current Decision Approval`, front matter, or H2 text; the registry row work; files other than the target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Implementation Notes bullet (line 225) and the Related ADRs item (line 273) | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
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
- **Requirement ID**: `REQ-003`, `REQ-005`
- **Source issue**: issues/20261210-093032_adrstat001_audit-writer-status-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090640_adrstat001_audit-writer-status-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092912
- **Related target files**: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
