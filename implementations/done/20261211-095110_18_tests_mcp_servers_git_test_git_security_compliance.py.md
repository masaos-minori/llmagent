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
Add two cases to `TestRemoteAuthorizationViaHTTP` (`:2193`), which already builds a real repository and calls the live `/v1/call_tool` route: one asserting the reconciliation query runs against the requested remote when a second remote exists whose URL is not in `allowed_remote_urls`, and one asserting a matching SHA reported by that unauthorized remote does not satisfy the push postcondition. Landed at `tests/mcp_servers/git/test_git_security_compliance.py:2725` and `:2779` in the class (now `:2482`), with the shared real-remote builder at `:2685`. Both cases read the outcome the boundary reports (`error_code`, `write_outcome`), not message text. (Completed)

Line correction at implementation time: the procedure's citations are from revision `31b542d65`; at current HEAD the class is `:2482`, its `repo_dir` fixture `:2493`, and the two cited cases `:2544` and `:2577`. The premise that neither cited case reaches the query path holds.

Method deviation: the mutating write cannot run against an accepted remote identity form without a connection, so `format_output._run_git_write` is neutralized, and the query is answered from the real refs each bare repository actually carries, keyed by identity, so an unknown remote cannot answer. A permissive double would have reported a match for any remote, which is what the procedure rules out; here the second case's assertion is that the verdict reads the authorized remote's earlier SHA even though the unauthorized one reports the expected SHA. The first case asserts the URL the query was given.

Companion fixes in this file (the row's red baseline): five cases failed against the signatures this Plan's code rows changed, and were converted, not deleted — `_attach_captured_facts` (`:140`) now carries `merge_in_progress` and `rebase_in_progress` as the facts the pull rule reads, and its stale `remote_ref_shas` parameter was dropped because the field is deleted by the reconciliation row; `test_git_pull_detached_head_allowed` (`:459`) passes on the captured facts; `test_push_postcondition_cannot_be_bypassed` (`:1051`) reads the Stage 7 call with `requested_remote` and `query_timeout`; `TestLiveCallToolAuthorization.mock_pipeline_run` (`:1425`) keeps the pipeline signature in sync. `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` is 81 passed.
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
| 1 | Add the test cases described in Implementation | Completed | 20261212-021050 | 20261212-021050 | Two cases landed in `TestRemoteAuthorizationViaHTTP` (`:2482`) at `:2725` and `:2779`, with the shared real-remote builder at `:2685`; both read the outcome the boundary reports. Citation corrections and the Method deviation recorded in the Implementation section, and the five red baseline cases in this file were converted there. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-021050 | 20261212-021050 | File 81 passed; ruff format and check clean. Full suite (-n logical, toolchain deselections): 21 failed / 19327 passed / 1 skipped — the 17 out-of-scope reds registered in `tools/known_test_failures_baseline.txt` naming the gitreview006 issue, plus 4 reds from the untracked fence file `tests/tools/test_legacy_memory_surface_inventory.py` excluded from the commit. diff-cover on changed lines: 96% (gate 90). Two flaky deadline-race pins exposed under parallel execution in `tests/mcp_servers/git/test_git_service_dispatch.py::TestDispatchContextPins` were stabilized by raising the two near-success write deadlines from 1.0 to 3.0 per `_stub_git`'s guidance; three consecutive runs pass. Two coverage-fill cases added to `tests/mcp_servers/git/test_repository_state.py` closed the interrupted-pull unreadable-HEAD gap; the remaining uncovered changed lines are the `reconcile_write` other-tool fallback and the SIGKILL `OSError` handler, both under the passing gate. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Query credentials are `Needs confirmation` (UNK-02); the cases assume the recommended authorized-remote-only query | yes | 20261212 — Executed the recommended option: the query reads the already-configured authorized remote through its existing remote configuration, and the cases prove no other remote can answer; no credential is written into the record |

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
