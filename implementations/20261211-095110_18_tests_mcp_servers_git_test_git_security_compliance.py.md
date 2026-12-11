## Goal
Prove that the reconciliation query consults only the authorized remote and never widens the authorized set, so the compliance surface covers the new query path (REQ-006, AC-6).

## Scope
**Release unit**: reconciliation component and its pins

## Assumptions
- Lightweight fill: a test-only standalone row; this module is named by no single code row as a companion, so it carries its own document.
- Query credentials are `Needs confirmation` (UNK-02); the cases assume the recommended option, that the query uses only the already-configured authorized remote through its existing remote configuration, and that no credential is written into the audit record.
- Phase 10 is listed by both of this Plan's units and this row is named by neither unit's reason, so the unit named here is the one whose component this row's cases read; `tools/append_plan_work_items.py` accepts either.
- The existing remote-authorization cases read the call boundary through the live route, so the new cases extend that class rather than the double-based ones, whose permissive doubles would report a match from any remote by default.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the completed policy-config-contract plan added the canonical-remote-identity cases to this module, and the tests-docs-sync plan re-checks coverage after this Plan.

## Design decisions
- One case per rule: which remote the query reads, and that a match reported by an unauthorized remote does not satisfy the postcondition.
- Real repository facts, because a double that answers any query cannot prove the restriction.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
Add two cases to `TestRemoteAuthorizationViaHTTP` (`:2193`), which already builds a real repository and calls the live `/v1/call_tool` route: one asserting the reconciliation query runs against the requested remote when a second remote exists whose URL is not in `allowed_remote_urls`, and one asserting a matching SHA reported by that unauthorized remote does not satisfy the push postcondition.
### Method
Use the class's existing `repo_dir` fixture (`:2202`) and `create_remote` so both remotes are real; the authorized URL is set through `git_server._cfg.allowed_remote_urls` as the existing cases at `:2255` do, and the assertion reads the outcome the boundary reports, not message text.
### Details
Current coverage: `test_pull_rejects_unauthorized_remote` (`:2255`) proves rejection at the authorization stage before any query, and `test_push_rejects_remote_changed_since_authorization` (`:2288`) proves the URL gate; neither reaches the query path, because no case has a second remote present at the time the postcondition runs.

## Compatibility considerations
The added cases run on the live route, so they depend on the query path the reconciliation row of this Plan adds; no existing assertion changes.

## Security considerations
N/A: test-only row; the cases strengthen the assertion that the authorized set is not widened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | The query reads only the requested remote, and a match from an unauthorized remote does not satisfy the postcondition |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The query path has one case per rule, both read from a real repository with two remotes.

## Out of Scope
The reconciliation component in `scripts/mcp_servers/git/repository_state.py` and the remote gate in `scripts/mcp_servers/git/git_ref_validation.py` (another row of this Plan, and a consumer read by the completed policy-config-contract plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Query credentials are `Needs confirmation` (UNK-02); the cases assume the recommended authorized-remote-only query | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (the query runs against the authorized remote only), AC-6
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
