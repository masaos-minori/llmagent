## Goal
State that a shell allowlist entry requires an argument-shape contract entry, so the deny-all statement is complete (REQ-003, REQ-009).

## Scope
**Release unit**: fail-closed posture set
One source Markdown document, the MCP security model. Documentation-only.

## Assumptions
- The existing shell row of the access-control table (`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:38`) is correct for the code default, so it is not rewritten; the missing statement is the contract requirement.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` rejects Migration Notes wording inside an active section.
- The canonical execution contract is owned by `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (row 25), so this document points to it rather than restating the contract.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Add one sentence to the shell paragraph of the access-control section: an allowlisted base name without a contract entry is denied, and an allowlist entry is not by itself a safety guarantee.
- Keep the table unchanged, since the deny-all column already records the code default.

## Alternatives considered
- Change the shell table row to say "deny-all unless a contract entry exists": rejected, because the table column reports the code default, which stays deny-all, and the condition belongs in prose with the cross-reference.

## Implementation
### Target file
`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`
### Procedure
1. Add the contract-entry requirement to the shell entry of the access-control table's prose, with the cross-reference to `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`.
2. State that the startup check reports allowlist-contract drift as a posture failure, so the disagreement is observable before bind (REQ-003, AC-8).

### Method
Prose addition in an existing section; the table is not modified, so the table-format rules of `check_docs_quality.py` are unchanged.

### Details
- Executed 2026-12-08. Two bullet additions in the Command Allowlist (shell-mcp) section: the contract-entry requirement with the relative cross-reference to the Execution contract in mcp_04_02, and the startup-drift statement naming `server.allowlist_contract_coverage`. The table is unchanged, as planned. Gate results: `check_docs_quality.py`, `check_docs_consistency.py --domain mcp`, `check_docs_content_policy.py --strict`, and `check_docs_structure.py` report no finding for this file.
- Cross-references stay as relative links to the neighboring documents, the style the file already uses.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The statement must match the code behavior added in rows 3 and 4, so the document and the code land in the same release unit.
- No generated block in this file, so `generate_reference_table.py --check` reports no drift from this row.

## Security considerations
- An allowlist entry reads as permission; the document must state that the contract is what decides execution (REQ-003, AC-2).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/generate_reference_table.py --check`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document states that the code default is deny-all and that an allowlisted entry requires a contract entry (REQ-003, REQ-009, AC-2, AC-6).

## Out of Scope
- The startup-check table (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, row 27).
- The canonical execution contract (row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the contract-entry requirement and the startup-drift statement added to the shell paragraph with the cross-reference, table unchanged; docs quality, consistency, content-policy, and structure gates pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; documentation-only row, no test. Executed 2026-12-08: the contract-entry requirement and the startup-drift statement added to the shell paragraph with the cross-reference, table unchanged; docs quality, consistency, content-policy, and structure gates pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the contract-entry requirement and the startup-drift statement added to the shell paragraph with the cross-reference, table unchanged; docs quality, consistency, content-policy, and structure gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - this row is the documentation change. the documentation change this row describes; docs gates pass (2026-12-08). |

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
- **Requirement ID**: REQ-003 (allowlisted entry requires a contract entry), REQ-009 (deny-all code default and declared key set)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`
