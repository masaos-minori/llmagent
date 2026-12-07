## Goal
Add the shell posture checks this Plan introduces to the startup-validation table, so the documented check set matches the set the startup flow emits (REQ-003, REQ-005, REQ-007, REQ-008, REQ-009).

## Scope
**Release unit**: fail-closed posture set
One source Markdown document. Documentation-only; the table is source Markdown, not generated output.

## Assumptions
- The existing shell rows (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md:38-39`) cover `server.sandbox_backend` and `server.sandbox_binary`, which are unchanged; the table gains rows for contract coverage, CWD policy, execution identity, and the aligned backend and value contracts.
- Check ids must equal the literals declared in `scripts/shared/security/posture_contract.py` (row 8) and emitted by `validate_shell_security` (row 4), so the document is written from the same source, not from an assumed name.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` rejects Migration Notes wording inside an active section.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Keep the existing table columns (Setting, Server, Check id, Result when the setting is unsafe) and add rows in the shell group, so the table's grouping by server stays intact.
- Each new row states the failure result, since these checks are fail-closed and a `failed` check blocks Agent startup.

## Alternatives considered
- Describe the new checks in prose instead of the table: rejected, because the table is the single place the documented check set is listed, and a prose-only statement would not appear in the comparison the Agent validator performs.

## Implementation
### Target file
`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`
### Procedure
1. Add one row per new shell check to the startup-validation table after `server.command_allowlist` (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md:40`), in the order the startup flow emits them.
2. For each row name the setting, the server, the check id, and the result when the setting is unsafe: an allowlisted entry without a contract entry, an invalid or absent CWD policy, an execution identity that cannot be applied or is root, and a declared value contract or backend set that disagrees with the service.
3. Keep the existing `not_applicable` wording for settings that can be absent, since only a `failed` result blocks startup.

### Method
Table-row additions in an existing table; no heading or section changes, so the structure and table-format rules apply unchanged.

### Details
- Executed 2026-12-08. Five rows were added to the startup-validation table in the shell group, in the emission order row 4 defines: `server.resource_limits` (the declared value contract, which the table did not list before), `server.path_composition`, `server.cwd_policy`, `server.allowlist_contract_coverage`, `server.execution_identity`. Each row names the setting, server, id, and failure result with the reason code row 1 pins. Gate results: `check_docs_quality.py`, `check_docs_consistency.py --domain mcp`, `check_docs_content_policy.py --strict`, `generate_reference_table.py --check`, and `check_docs_structure.py` report no finding for this file.
- The check ids are namespaced `server.*` and unique, which `tests/shared/test_security_posture_contract.py` (row 13) enforces; the document must use the same names.
- The cross-reference to `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` and to `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` stays as it is.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_security_validation.py` (row 19) and `tests/mcp_servers/shell/test_shell_health_posture.py` (row 20) pin the emitted ids; the document must name the same ids, otherwise the documentation and the pins disagree.

## Security considerations
- A check that is enforced but not documented cannot be verified by an operator reading the fail-closed policy (REQ-010, AC-8).

## Rollback considerations
N/A: revert the commit together with the checks it documents (rows 4, 8).

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/generate_reference_table.py --check`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The startup-validation table lists every shell check this Plan introduces, with the failure result for each (REQ-003, REQ-005, REQ-007, REQ-008, REQ-009, AC-8).

## Out of Scope
- Declaring the check ids (row 8) and emitting them (row 4).
- The reason-code vocabulary section (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, row 29).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: five rows added to the startup-validation table in the shell group in emission order; docs quality, consistency, content-policy, reference-table, and structure gates pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; documentation-only row, no test. Executed 2026-12-08: five rows added to the startup-validation table in the shell group in emission order; docs quality, consistency, content-policy, reference-table, and structure gates pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: five rows added to the startup-validation table in the shell group in emission order; docs quality, consistency, content-policy, reference-table, and structure gates pass. |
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
- **Requirement ID**: REQ-003, REQ-005, REQ-007, REQ-008, REQ-009 (the checks the startup-validation table lists)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`
