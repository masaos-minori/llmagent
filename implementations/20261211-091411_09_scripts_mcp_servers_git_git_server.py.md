## Goal
Report the condition code in the MCP result and as the audit `error_code` instead of assembling `[DENIED]` text at the call boundary (REQ-005, code in the response and the record).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `_emit_audit_event()` already accepts `error_code` (`:195-231`), so this row changes only what value is passed, not the audit contract.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; the audit-exactly-once plan changes the emission path after this row.

## Design decisions
- The call boundary reads the code from the typed rejection, so it never reconstructs a reason from message text.
- The human-readable detail stays in the result as detail, not as the contract field.

## Alternatives considered
- Keeping `[DENIED]` text for clients and adding a code field only to the audit record: rejected, that leaves two authorities for the same rejection.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`
### Procedure
In `call_tool`, replace the four `[DENIED]` text assemblies with the code from `GitPolicyError`, and pass that code as `error_code` to `_emit_audit_event()`.
### Method
Use the code field the errors row defines; keep the validation and disabled-tool rejections mapped to `validation_error` and `tool_disabled`, which are already registered.
### Details
The audit `target`/`path_identifier()` identity and the exactly-once emission rules are other plans' rows; this row changes only the reported value.

### Companion test files
- `tests/mcp_servers/git/test_mcp_git.py`
  - Procedure: read the condition code in the response and the persisted `error_code` instead of `[DENIED]` text.
  - Validation: `uv run pytest tests/mcp_servers/git/test_mcp_git.py`.

## Compatibility considerations
Clients that matched `[DENIED]` in the message must read the code; this is the documented contract change, and the message text remains as detail.

## Security considerations
Fail-closed classifications (`tool_disabled`, `validation_error`) are unchanged; no user data is added to the code field.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Response and audit record carry the same code |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass; module stays under its 32768 B ceiling |

## Completion criteria
The MCP result, the audit record, and the test read the same registered code for the same rejection.

## Out of Scope
Audit emission semantics (the audit-exactly-once plan) and the outcome vocabulary (the write-outcome-evidence plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan (companion) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-005` (stable condition codes read by clients and tests)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_mcp_git.py`
