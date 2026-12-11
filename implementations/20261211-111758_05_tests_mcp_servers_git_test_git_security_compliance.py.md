## Goal
Keep this module's compliance surface aligned with the single emission path, and add the write-call case that asserts no raw argument, payload text, credential, or remote URL enters the record (REQ-005, AC-5).

## Scope
**Release unit**: guard and branch tests

Phase 4 is also a member of `completion-failure policy`; this row is assigned to `guard and branch tests` because its assertion reads the record through the single emission path, not the completion-failure reporting.

## Assumptions
- This row gets its own document rather than being a companion, because row 1's document already has one companion (`tests/mcp_servers/git/test_mcp_git.py`) and a document carries at most one; the assertion here needs a decision of its own about which record forms are pinned, so it is not a companion by condition (3) either.
- The module's autouse audit fixture at `tests/mcp_servers/git/test_git_security_compliance.py:27` binds the client with the git server key, so an assertion reads the record the Git boundary actually writes.
- The record-content rule being pinned is the existing one; this row does not change what may enter a record, only that a write call is covered.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the sibling Git MCP plans add their own cases to this module, and the code row of this Plan changes only the emission path that this module reads.

## Design decisions
- The new case is a live call through `TestClient` against the call boundary, matching the module's live-write class at `tests/mcp_servers/git/test_git_security_compliance.py:1087`, because the compliance surface the row names is the one the boundary assembles, not the service layer's.
- The assertion is on the persisted record as the fixture exposes it, following the existing content pin `test_audit_records_no_raw_requested_path` at `tests/mcp_servers/git/test_git_security_compliance.py:726`, rather than on the masking helper.
- The case asserts absence of raw text rather than the presence of a specific hash, so it stays valid for both redaction forms the Plan pins in `tests/mcp_servers/test_audit_redaction.py`.

## Alternatives considered
- Extending the existing content pin at `tests/mcp_servers/git/test_git_security_compliance.py:726` to cover a write call: rejected — that case is a read call through a rejected path, and the write path is the one where an applied effect can be reported without a record.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
In `TestEmittedAuditLogContent` at `tests/mcp_servers/git/test_git_security_compliance.py:566`, add `test_an_applied_write_record_contains_no_raw_argument_payload_credential_or_remote_url (new)`: perform one write call through the module's `TestClient` fixture with a repository path, a branch argument, and a remote URL in the payload, then assert the persisted record holds the masked path form and the tool name only, and that no argument text, payload text, credential, or remote URL appears in any record field. Confirm the existing content pins at `:726` and the ordering pin at `:782` still pass unchanged through the single emission path.
### Method
The case uses the module's live-call fixtures at `:1087` (the client, the pre-snapshot stub, and the snapshot stub) so the boundary runs end to end, and reads the record through the autouse fixture's event list. The assertions are membership checks on the serialized record, so a value that entered through any field is caught.
### Details
Current shape at HEAD `31b542d65`: the module is 112,174 B (2,689 lines); `TestEmittedAuditLogContent` at `:566` has no write-call case, and the live write cases at `TestLiveCallToolAuthorization` at `:1087` assert only the response shape. The REQ-009 content cases at `:2477` and `:2537` cover the rejection path, not an applied write.

## Compatibility considerations
No existing assertion changes meaning, so the module's behavior lock for the compliance surface stays as it is. The row is inside the declared release unit because its assertions read the single emission path the code row creates.

## Security considerations
N/A: test only; the values are literal test paths and placeholder credentials, not production values.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | The applied write record contains no raw argument, payload text, credential, or remote URL; the existing content and ordering pins pass unchanged |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The module pins the record content for an applied Git write through the single emission path, and no existing case changed meaning.

## Out of Scope
The branch tests for the emission paths (`tests/mcp_servers/git/test_mcp_git.py`, the companion of the code row of this Plan), and the two redaction forms pinned in `tests/mcp_servers/test_audit_redaction.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Part of the declared release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test change. |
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
- **Requirement ID**: `REQ-005`
- **Source issue**: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082427_gitreview005_git-audit-exactly-once.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111758
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
