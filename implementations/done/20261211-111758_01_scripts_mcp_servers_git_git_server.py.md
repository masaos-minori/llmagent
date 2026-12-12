## Goal
Make the Git call boundary emit through the shared exactly-once guard from one path that covers every outcome, add the unexpected-exception and failing-post-snapshot paths, and report `applied_audit_failed` for an applied write whose completion record was refused (REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3, AC-4).

## Scope
**Release unit**: guard and branch tests

## Assumptions
- The guard is adopted as it exists in `scripts/mcp_servers/audit.py` and is not modified; this row only builds one guard instance and emits from one place.
- The retired per-server wrapper stays retired: `tests/audit_store/test_removed_audit_names.py:23` pins the name, so this row must not reintroduce a wrapper.
- The completion-audit failure value is `applied_audit_failed` per the Plan's recommended option (UNK-01, unresolved); the value is already a member of `NO_AUTO_RETRY_OUTCOMES` in `scripts/shared/write_outcome.py`, so no retry-policy change is needed.
- The response field the value is reported on is the existing structured field of `scripts/mcp_servers/models.py` (`write_outcome`, `error_type`), not a new field.
- A guard refusal is reported on that field rather than propagated (UNK-03, `Needs confirmation`, proceeding with the recommended option), because the guard's contract is that a handler emitting from `finally` reports without raising over an in-flight exception.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the sibling Git MCP plans add their own cases to the test modules named here, and this row changes only the emission path.

## Design decisions
- One guard per call created after the request context is extracted, with the repository target type and the client the process is bound to, so exactly-once is enforced by the guard rather than by branch construction (AC-1).
- The seven per-branch appends become argument assembly for a single emission in a `finally` block; the branches keep computing the condition, target, and outcome values they already compute.
- The guard does not compute the persisted target identity, so the boundary keeps `path_identifier()` from `scripts/mcp_servers/audit.py` for the completion branch and the empty target for the rejection branches, matching the current record shape.
- A refused append is reported, not raised, because a handler that emits from `finally` must not raise over an in-flight exception; the shared counter continues to receive the count, so `/health` keeps publishing the audit-failure count.
- The unexpected-exception path reports the already registered code for an unclassified failure, `unexpected_error` at `scripts/shared/error_codes.py:127`, and the guard's outcome rule derives `error` from it.

## Alternatives considered
- Keeping the per-branch appends and adding one branch for the missing paths: rejected — AC-1 requires exactly-once to be structural, and eight appends can still diverge in what each assembles.
- Propagating the guard's refusal for a completion failure: rejected — the guard's documented contract is that a handler emitting from `finally` reports the refusal, and an audit-only failure must not fail a call whose effect already landed.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`
### Procedure
In `call_tool` at `scripts/mcp_servers/git/git_server.py:300`: build one guard instance from `scripts/mcp_servers/audit.py` with the bound client, the three request values, and the repository target type; replace the seven appends at `:312,325,339,356,373,389,440` with one emission in a `finally` that covers every path; add the catch-all unexpected-exception path and the failing-post-snapshot path so no path leaves the block before the guard emits; report `applied_audit_failed` on the structured response field when the completion append is refused for a call whose write landed, keeping the count reported through the shared counter. Remove the `build_event` and `append_event` imports from the `scripts/mcp_servers/audit.py` import block once no call site uses them, and add the guard import.
### Method
Each branch assembles the outcome, code, and detail values it already computes and hands them to the one emission; the only new branches are the catch-all exception path and the post-snapshot failure path, both of which set the outcome and code before the `finally` emits. The refusal is caught inside the `finally`, counted, and turned into the reported outcome for the landed-write path only, following the reference pattern in `tests/mcp_servers/shell/test_shell_audit_emission.py`.
### Details
Current shape at HEAD `31b542d65`: the emission helper at `:195-235` builds and appends one record and reports a refusal through the shared counter at `:230-235`; the dispatch `try` at `:411-428` catches only `WriteOutcomeError`, `GitPolicyError`, and `GitServiceError`, and there is no `finally`; the completion append is inside the post-snapshot `with` block at `:440-456`; the stored exceptions are re-raised after the block at `:457-462` and the success response is built at `:464-465`. Module is 21,131 B (module-size ceiling 32,768 B), radon grade A (3.31, 16 blocks); collapsing seven branches into one emission is expected to keep it at grade A.

Line drift recorded at execution (20261212), against the source as it now stands: `call_tool` is `scripts/mcp_servers/git/git_server.py:379`, the emission helper is `:244-301`, and `unexpected_error` is `scripts/shared/error_codes.py:143` rather than the recorded `:127`; the module is 26,547 B (637 lines) and radon reports grade A (3.26, 19 blocks), inside the 32,768 B ceiling. The seven cited call sites no longer exist; they are the single `finally` emission at `:538`.

Owner decisions recorded at execution:

- The helper `_emit_audit_event()` stays the boundary's single emission path and delegates to the guard through an optional `emission` argument, built from the call keywords when the caller supplies identifiers instead, because `tests/mcp_servers/test_no_legacy_audit_files.py:78` pins its keyword signature; the `build_event` and `append_event` imports are removed as the Procedure requires.
- The response is assembled after the emission, so a refused append for a landed write can still be reported; the landed-write evidence is the `LANDED_WRITE_OUTCOMES` set at `:224` (`APPLIED`, `PARTIALLY_APPLIED`) and the reported pair is the guard's typed refusal name `audit_unavailable` with `applied_audit_failed`, following the shell reference pattern.
- A path-resolution rejection is reached in the branch tests by patching `git_server._resolve_repo_path`, because `Path.resolve()` raises `ValueError` for an embedded NUL in Python 3.13 and never `OSError` for a permission or symlink-loop path, so the `except OSError` branch is otherwise unreachable.

### Companion test files
- `tests/mcp_servers/git/test_mcp_git.py`
  - Procedure: add `TestCallToolAuditBranches (new)` following the module's audit fixture at `tests/mcp_servers/git/test_mcp_git.py:28` and the record reader shape at `tests/mcp_servers/git/test_git_security_compliance.py:43`: one case per branch that asserts exactly one record per authenticated call, plus a case that forces the dispatch and the post-snapshot to raise an unexpected exception and asserts the record carries the unclassified-failure code, and a second-emission case that asserts the guard refuses and warns.
  - Validation: `uv run pytest tests/mcp_servers/git/test_mcp_git.py`

## Compatibility considerations
The single emission changes the record shape the existing per-branch assertions read, which is why the row is inside the declared release unit with its branch tests. `tests/audit_store/test_removed_audit_names.py` and the event-contract pins must pass unchanged. No other server's emission path changes (AC-6).

## Security considerations
The record content rules are unchanged: the persisted `requested_target` stays the masked form the local redaction produces, and the guard's own value validation still rejects a value outside the contract vocabularies, allow list, or size limit. No new credential, connection, or remote surface is opened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | One record per authenticated call for every branch, including an unexpected exception and a failing post-snapshot; a second emission is refused by the guard |
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | Record content stays free of raw arguments, payload text, credentials, and remote URLs |
| `scripts/mcp_servers/git/git_server.py` | Checker | `uv run python tools/check_module_size.py` | Module stays at most 32,768 B |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
One guard emits exactly one record for every authenticated Git call, no branch returns before the emission, a completion-append failure for a landed write reports `applied_audit_failed`, the size and radon grades stay within the recorded baseline, and the retired-name pin still passes.

## Out of Scope
The record-content row for applied writes (`tests/mcp_servers/git/test_git_security_compliance.py`, its own Plan document), the redaction row (`tests/mcp_servers/test_audit_redaction.py`), the two documentation rows, and the guard itself in `scripts/mcp_servers/audit.py`, which is a reference file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | Part of the declared release unit. One guard per call, one `finally` emission, catch-all unexpected-exception and failing-post-snapshot paths, refusal reported as `audit_unavailable` with `applied_audit_failed` for a landed write. |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | Companion tests: `TestCallToolAuditBranches` in `tests/mcp_servers/git/test_mcp_git.py`, one case per branch plus the second-emission refusal case and the refused-completion-append case; 46 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | ruff format and check, mypy, lint-imports, bandit, pre-commit, and the cited-ADR tests pass; full suite 22 failed against the 21-line baseline, the extra one being a load-flaky `tests/audit_store/test_writer_server.py::TestQueueAndThreading::test_only_the_worker_thread_touches_the_store` that passes serially and is not baselined; diff-cover 100% on changed lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082427_gitreview005_git-audit-exactly-once.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111758
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_mcp_git.py`
