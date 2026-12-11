## Goal
Correct the ADR-018 status mentions in ADR-012: `REQ-004` (implemented status; the audit record is appended through the audit client, not a JSON-lines record), `REQ-005` (protected text unchanged beyond the accepted items).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `## Data Ownership and Persistence` paragraph (line 159) and the Related ADRs item (line 213).
- Out of scope: Decisions 5-7 and every passage the gitreview007 Plan edits (decision statements), the Approval Record, Known Deviations.

## Assumptions
- `scripts/mcp_servers/audit.py` (module docstring) appends every MCP server's record through the audit client; no JSON-lines wording exists under `scripts/mcp_servers/git` or in that helper.
- Compatible overlap with the gitreview007 Plan: it edits decision statements 5, 6, and 7 of this ADR; this document edits only the Data Ownership paragraph and the Related ADRs item. Re-read the file before editing.
- Expected `check_adr_preservation.py` result: one ERROR for the Related ADRs item and one WARNING for the changed `## Data Ownership and Persistence` section (accepted; sentence-level mapping in the change report).

## Design decisions
- Keep "Decision Details #7 and #10 govern its content (repository identity and the pre- and post-condition snapshots)".
- State that where audit evidence is stored is owned by ADR-018, which is `Accepted` and implemented.

## Alternatives considered
N/A: status wording only; the Plan fixed the approach (state current behavior, cite `scripts/audit_store/` and db_10).

## Implementation
### Target file
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

### Procedure
1. Line 159: replace the sentence "In the current implementation each call produces one JSON-lines record through the shared MCP audit helper (`scripts/mcp_servers/audit.py`)." with one saying the shared MCP audit helper (`scripts/mcp_servers/audit.py`) appends each call's record through the audit client; replace "which is `Accepted` but not implemented; it does not change the content rules of this ADR" with "which is `Accepted` and implemented; it does not change the content rules of this ADR".
2. Line 213: change the Related ADRs item parenthetical to `` `Accepted`, implemented``.

### Method
- Edit the two lines in place; leave the first sentence of line 159 ("Not applicable in the DB sense ...") unchanged.

### Details
- Line 213 is a list item compared by exact text; change only the parenthetical status.

## Compatibility considerations
- Compatible: no heading, front matter, or reference changes.

## Security considerations
N/A: documentation text only; no approval wording is added and no unapproved decision is described as approved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py` exit 0.
- `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`: the only findings are those named in Completion criteria.
- `uv run python tools/check_docs_content_policy.py --strict` and `uv run python tools/generate_adr_authority.py --check` exit 0.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- ADR-012 describes ADR-018 as implemented, no longer calls the audit record a JSON-lines record of the shared helper, and keeps the Decision Details #7 and #10 sentence; the only `check_adr_preservation.py` findings are the Related ADRs item ERROR and the Data Ownership section WARNING (`REQ-004`, `REQ-005`).

## Out of Scope
- Any Decision, Invariant, Approval, Known Deviation, `Current Decision Approval`, front matter, or H2 text; the registry row work; files other than the target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Data Ownership paragraph (line 159) and the Related ADRs item (line 213) | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261210-093032_adrstat001_audit-writer-status-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090640_adrstat001_audit-writer-status-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092912
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
