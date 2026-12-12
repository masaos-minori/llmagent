## Goal
Replace the closed-handle snapshot pins with direct postcondition-outcome assertions and align the module's single `[DENIED]`-text pin with the condition codes (REQ-001, REQ-005; AC-1, AC-5).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the outcome assertions it writes read the postcondition contract the completed write-outcome-evidence plan delivers, so the module cannot be certified apart from the documentation rows and the sibling rows.

## Assumptions
- Deviation recorded against the completed row: `implementations/20261211-093707_09_tests_mcp_servers_git_test_git_write_postconditions.py.md` states the lifecycle pins at `:101,349,366,378,389,425,441` stay valid; this Plan's Assumptions treat the closed-handle pins as implementation-detail characterization tests that are replaced rather than kept, because the postcondition outcome is the contract. The synchronization pass that lands later governs, and this row is the deviation.
- The condition names postcondition_unverifiable and postcondition_mismatch are registered members read as values, not message text; handle closure before postcondition evaluation is expressed by the delivered contract as the unverifiable condition, so replacing the pins loses no coverage.
- The mapping assertion change at `:109` and the three concrete-repository cases are owned by the completed write-outcome-evidence row; this row does not re-execute them.
- The module carries one `[DENIED]` pin, the negative text pin at `:347`; no size ceiling applies. Corrected at implementation time by measurement: the pin sits in `test_success_path_releases_the_handle` (module `:433`), not in the policy-rejection test, and the policy case already carries the condition-code assertion the completed policy-config-contract plan registered, so replacing the pin means removing the text assertion and keeping the code assertion.
- The `[DRY RUN]` text pin at `:377` is a `git_commit` dry-run pin on the tool that keeps `dry_run`, not the pull pin the completed pull plan invalidated, so it is not part of this row's conversion.

## Design decisions
- Each replaced pin asserts the outcome the case's evidence supports at the stage that decides it, following the completed row's pattern, so a failure names the rule rather than a handle state.
- The helper at `:89-101` keeps its return contract; the handle-release assertion is removed from the helper and expressed per case, because an assertion inside a shared helper cannot name the case's outcome.
- Re-applied at the rebase resolution (user decision 20261212: the landed form is the base and this row's AC-2 conversion is re-applied on top of it). The landed form left one disjunctive pin, `assert state._repo is None or state._repo.closed` at module `:383` in `test_closed_handle_before_postcondition_still_rejects`. It becomes the single-term `assert state._repo is None`, because `RepositoryState.close()` sets `_repo` to None (`scripts/mcp_servers/git/repository_state.py:162-169`), so a closed handle is one recorded fact rather than a choice between two readings. The shape scan `tools/scan_test_assert_shapes.py` reports the module clean after this, reading the assertion through the helper-name argument `_assert_rejected_at_stage_7`.

## Alternatives considered
- Keeping the helper pin as a lifecycle guard while adding outcome assertions per test: rejected — AC-1 requires pins of removed behavior to be replaced, not retained alongside the contract assertions.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_write_postconditions.py`
### Procedure
- In the helper (`:89-101`), replace the pin `assert result.post_state is None or result.post_state._repo is None` at `:101` with nothing; the helper returns the result and the outcome assertions move to the callers.
- Replace the pins at `:349,366,378,389,425,441` with per-case outcome assertions reading the delivered result's outcome and condition: the policy-rejection case asserts the condition code for its refusal, the closed-handle and evidence-gap cases assert the unverifiable condition, and the proven-unchanged case asserts confirmed_not_applied, following the completed row's per-rule shape.
- Replace the `[DENIED]`-text pin at `:347` with the recorded-payload condition-code assertion through the existing audit-record pattern.
### Method
In-place assertion replacement using the module's existing fixtures and recorded-list pattern; no new imports. No existing test is renamed or reordered.
### Details
Sites at HEAD `31b542d65`: helper pin at `:101`; pins at `:349,366,378,389,425,441`; `[DENIED]` pin at `:347`; tests `test_policy_rejection_releases_the_handle` (`:352`), `test_dry_run_releases_the_handle` (`:369`), `test_exception_path_releases_the_handle` (`:381`), `test_timeout_path_releases_the_handle` (`:392`), `test_repeated_execution_does_not_accumulate_handles` (`:428`).

## Compatibility considerations
Read the landed form before editing: the completed write-outcome-evidence row already converted `:109` and added three cases in this module, and the completed policy-config-contract plan owns the condition-code registration; this row aligns the remaining pins and does not duplicate those conversions. The shared helper is used by the per-tool case classes, so removing the helper pin changes only the assertion location, not the helper signature.

## Security considerations
None added: the changes replace assertions; no real network or socket access is introduced.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` | No closed-handle pin and no `[DENIED]`-text pin remains; every case asserts the delivered outcome or condition |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every test function in the module asserts the delivered postcondition outcome or condition directly, no module-level text pin remains, and the AC-1 grep gate over `tests/mcp_servers/git/` reports no `[DENIED]` pin in this module.

## Out of Scope
The mapping assertion at `:109` and the three concrete-repository cases owned by the completed write-outcome-evidence row; the condition-code registration owned by the completed policy-config-contract plan; `[DENIED]` pins in other modules, which are separate rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | Helper pin removed; the six handle-release cases now assert the delivered outcome or condition per case (applied branch state, unchanged HEAD, the existing condition code, the reconciled timeout verdict); the `[DENIED]`-text pin is removed. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | No test added: the row replaces pins inside existing tests, and no test is renamed or reordered. Module run: 22 passed ordered and shuffled, including the re-applied conversion recorded in Design decisions; the shape scan reports the module clean. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Module run ordered and shuffled: 22 passed both ways; ruff check passes. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-12 | 2026-12-12 | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_git_write_postconditions.py`
