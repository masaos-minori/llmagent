## Goal
Convert the conditional and disjunctive pins in the compliance module into unconditional typed-rejection and recorded-payload assertions, convert the `git_pull` dry-run pin that the pull plan invalidates, drop the obsolete dispatch side-effect-disabling `autouse` fixture, and isolate the direct `_cfg` mutation (REQ-001, REQ-003, REQ-005, REQ-009; AC-1, AC-3, AC-5, AC-9).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: its assertions read the contracts the sibling plans deliver, so the module cannot be certified apart from the documentation rows and the sibling rows.

## Assumptions
- The condition codes are read from the closed vocabulary in `scripts/shared/error_codes.py` (`validation_error` and `tool_disabled` are already members); this row asserts the recorded `error_code`, not response text, and registers nothing.
- The `[DENIED]`-text-to-code conversion in this module, the `refspec` case conversion at `:933,1075`, and the disjunctive assertion at `:940` inside the `:933-940` block are owned by the completed policy-config-contract plan's own row (`implementations/20261211-091411_19_tests_mcp_servers_git_test_git_security_compliance.py.md`); this row converts only the disjunctive assertion at `:861`, follows the existing `records()` pattern at `:43-45`, and aligns the sibling-owned sites by reading their landed form, not by re-converting them.
- The `autouse` fixture at `:48-66` is obsolete because the completed dedup plan removed the Git write tools from the retryable set, so `dispatch` no longer classifies these calls as side-effecting and the duplicate cache no longer replays results.
- The `git_pull` dry-run pin at `:401-430` becomes invalid by the pull plan's model change: with the `dry_run` field removed from `GitPullRequest` and the `extra` policy in place, a `dry_run` argument is a typed argument-validation rejection.
- The live-HTTP cases that make sequential side-effecting calls set distinct `x-idempotency-key` headers already at `:936,1078`, so removing the fixture is safe.

## Design decisions
- Conditional stage-order assertions at `:989,1035,1081` become unconditional: the pipeline records every stage for a dispatched write call, so the recorded order is the contract and the `if len(recorded_stages) >= 4` guard would let a missing stage pass silently.
- The conditional branch-name assertion at `:1685-1689` is split into per-case unconditional assertions, one for the refspec-shaped name and one for the protected branch, so each case pins its own rejection code.
- The disjunctive assertion at `:861` is replaced by a recorded-payload assertion on the recorded outcome and the condition code; a test passes on the recorded contract shape only. The `:940` assertion inside the sibling-owned `:933-940` block is left to that plan's conversion and confirmed against its landed form.

## Alternatives considered
- Keeping the disjunctive `is_error or "rejected" in str(body)` shape: rejected — AC-5 requires the recorded payload as the assertion source, and the disjunctive shape certifies neither contract.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
- Replace the `if len(recorded_stages) >= 4:` guards at `:989,1035,1081` with unconditional stage-order assertions on the full recorded sequence.
- Split the conditional assertion block at `:1685-1689` into two unconditional per-case assertions.
- Replace the disjunctive assertion at `:861` with a recorded-payload assertion through `records()` on the recorded outcome and condition code. Do not re-convert `:933-940` or `:1075`: read the landed form of the completed policy-config-contract row and confirm those sites assert the typed `validation_error` rejection, completing the unconditional form only if a guard remains.
- Convert `test_git_pull_dry_run_skips_dirty_and_detached_checks` at `:401-430` into a typed-validation-rejection case: assert the recorded `error_code` `validation_error` for a `git_pull` call that passes a `dry_run` argument, and drop the `"[DRY RUN]"` text assertion.
- Delete the `autouse` fixture `_disable_dispatch_duplicate_cache` at `:48-66`; keep the audit-client fixture at `:28` and state its scope in the docstring.
- Move the direct `git_server._cfg` mutation at `:604-624` into a new isolated per-test fixture `_isolated_config (new)` that injects a config not shared with the service under test, following the restore discipline described by the existing helper comment at `:69-73`.
### Method
In-place assertion replacement using the module's existing `client`, `monkeypatch`, and `records()` patterns; one new fixture; no new imports beyond the existing audit fixture imports. No existing test is reordered or renamed except the dry-run case converted above.
### Details
Sites at HEAD `31b542d65`: conditional asserts `:989,1035,1081` and `:1685-1689`; disjunctive asserts `:861,940`; `refspec` args `:933,1075`; dry-run pin `:401-430` (`"[DRY RUN]"` text assertion at `:429`); `autouse` fixtures `:28` and `:48-66`; `_cfg` mutation `:604-624`; module is 2689 lines and carries no size ceiling.

## Compatibility considerations
The `[DENIED]`-text pins in this module are converted by the completed policy-config-contract plan's own rows; this row reads the module before editing and touches only the sites listed above. Order dependence recorded in the fixture comment at `:62-66` is removed with the fixture; the order-independence run is the gate (AC-9). Sibling plans' pins in this module are read, not edited.

## Security considerations
None added: the changes remove pre-approval and contingent assertions; no real network or socket access is introduced.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | No conditional assert, no disjunctive text assert, no `git_pull` dry-run pin, no `[DENIED]`-text pin remains |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every test function in the module carries an unconditional assertion that reads the recorded contract payload or the typed rejection, the obsolete fixture is gone, configuration is isolated per test, and the module passes in isolation and in shuffled order.

## Out of Scope
The condition-code registration and the `[DENIED]`-text conversion owned by the completed policy-config-contract plan; the pull contract pins owned by the pull plan; the other test modules, which are separate rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Part of the declared release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This document is the test row. |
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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-005`, `REQ-009`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
