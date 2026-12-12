## Goal
Make the allowlist assertion in `test_failure_reports_the_count_and_not_the_roots` unconditional over the full root set, including the empty entry (REQ-002; AC-2).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the unconditional form it requires is delivered through the completed policy-config-contract plan's conversion of the same site, so validating this row alone certifies nothing.

## Assumptions
- The conversion at `:91-96` is owned by the completed policy-config-contract plan's own row (`implementations/20261211-091411_16_tests_mcp_servers_git_test_git_security_validation.py.md`), which replaces the conditional message assertion with per-root assertions through the typed result's reason and code; per this Plan's Out-of-Scope, this row aligns that conversion and does not re-execute it.
- Reading the completed row, its per-root typed assertion covers the empty entry by construction, so the unconditional full-set form required here is satisfied by that conversion; this row carries no remaining edit unless the landed form skips an entry.
- The module carries no size ceiling (`tools/check_module_size.py` covers `scripts/` only).

## Design decisions
- Keep this row as an alignment gate rather than a second conversion: re-asserting through a message substring would recreate the pattern the completed row removes, and AC-5 requires the recorded contract shape as the assertion source.

## Alternatives considered
- Keeping the `if root:` guard: rejected — AC-2 admits no conditional assertion, and the guard silently skips the empty entry at `:95`.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_validation.py`
### Procedure
Read the landed form of `test_failure_reports_the_count_and_not_the_roots` (`:91-96`) before editing. Confirm every root in the fixture set (a canonical root, an empty entry, a non-canonical root) is asserted unconditionally through the typed result's reason and code. If a guard remains that skips the empty entry, add the per-root assertion for it; otherwise this row records the alignment and changes nothing. No other site in the module is edited.
### Method
Alignment read using the module's existing `_results` helper; no new imports. No test is renamed or reordered.
### Details
Sites at HEAD `31b542d65`: conditional guard at `:95`, test at `:91-96`. The cross-stage normalization case named by the completed row is not added twice here.

## Compatibility considerations
The self-validation checker name server.repo_allowlist_resolvable stays; only the assertion form changes. The completed row's added case and this row read the same root list, so the positive and negative stages read one fixture.

## Security considerations
No production behaviour changes; the assertion becomes stricter and no longer skips a root.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_validation.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_validation.py` | No `if root:` guard remains; every root is asserted through the typed reason and code |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
AC-2 holds for the module: every test function carries an unconditional assertion over the full root set.

## Out of Scope
The cross-stage normalization case owned by the completed policy-config-contract row; the `[DENIED]`-text conversion, which reports zero pins in this module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | Alignment read: the landed `test_failure_reports_the_count_and_not_the_roots` asserts the typed status and reason for the full root set, asserts absence for both roots that carry text, and names the empty entry as the counted entry; no `if root:` guard remains, so the row changes nothing. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | No new test needed; the module run (20 passed) is the regression confirmation. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Module run and detect_stale_references pass; no source file changed on this row. |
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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_git_security_validation.py`
