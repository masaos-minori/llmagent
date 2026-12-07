## Goal
Make `tests/mcp_servers/shell/test_subprocess_runner.py` stop passing the removed constructor argument and state the two kill-path behaviors its section headings name (REQ-004, REQ-006, REQ-007).

## Scope
**Release unit**: runner constructor state

The helper change is the test half of plan row 3 and must land in the same commit as the parameter removal, so this row cannot be validated alone.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`): `_make_runner` is defined at lines 28-36 and passes `timeout_sec=30`; the plan records the value as 5, which is the only drift found in this row. The two section headings are at lines 45 and 65. The module docstring names the real repository path and carries no identifier, so REQ-003 is already satisfied here.
- `_make_runner` is the only test caller of the constructor, so the helper is the sole place the removed argument appears in the test module.
- The public-path pins at lines 48-62 are removed with plan shellmcp002's row. Applied before that row lands, this row rewrites the heading at line 45 while its pins remain; after that row lands the heading may disappear with the section, so the rewrite applies to the headings that survive. Which headings survive depends on the order the two plans land in and needs owner confirmation.
- The argument-contract assertions in this module are plan shellmcp005's row.
- The module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas, so no citation is required.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings.

## Design decisions
- Each heading names the termination behavior the section asserts — the unconditional process-group signal, and the policy-aware term-then-kill escalation with the wait — rather than the method name, which is the shape REQ-004 asks for.
- The helper change is a call-signature change, not a wording change, so it is recorded as part of the release unit that pairs it with plan row 3.

## Alternatives considered
- Keep the helper passing a value through a keyword default: rejected, because the parameter is proven unused and a default would keep the unused state alive, which REQ-007 forbids.
- Rewrite the heading of the section that plan shellmcp002 will delete: rejected as an unnecessary change, because the heading disappears with the section; the rewrite is applied only to the surviving headings.

## Implementation
### Target file
`tests/mcp_servers/shell/test_subprocess_runner.py`
### Procedure
1. Remove the `timeout_sec` argument from `_make_runner` at lines 28-36, in the same commit as plan row 3.
2. Rewrite the section heading at line 45 to state the behavior the section pins: the process group is signaled unconditionally, and an already-exited process is swallowed rather than raised.
3. Rewrite the section heading at line 65 to state the policy-aware escalation: the configured policy selects the signal, and a grace period escalates to the kill signal.
4. Change no assertion, no fixture, and no test name.
### Method
One helper-signature change plus two heading rewrites inside one test module; no marker, no assertion change.
### Details
- The caller-analysis note for plan row 3 names this helper as the only test caller; the same search result covers both rows.
- The two heading rewrites must not weaken any assertion, so the completion check is the recorded test count.
### Companion test files
N/A: this row is the test row for plan row 3's companion test responsibility, and plan row 3 records it as its related test; the responsibilities held here — the helper change and the heading rewrites — are this row's own, so the row carries its own document.

## Compatibility considerations
- The module cannot pass until plan row 3 lands, and plan row 3 cannot pass until this helper changes; that is why the two are one release unit.
- No other module constructs the runner, so no other test is affected.

## Security considerations
- The module pins the timeout escalation path that guarantees a runaway child is terminated; the heading wording must not describe a policy the code does not apply.

## Rollback considerations
- Revert the helper change together with plan row 3; reverting this row alone leaves the helper passing an argument the constructor no longer accepts.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_subprocess_runner.py`, `uv run mypy tests/mcp_servers/shell/test_subprocess_runner.py`.
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, with no assertion weakened.
- `uv run python tools/check_test_taxonomy.py` — no finding.
- Full `rules/toolchain.md` sequence, including `uv run diff-cover` against the shell scope.

## Completion criteria
- The helper matches the constructor without the removed parameter, the two headings state the behavior they pin, and no pin owned by another plan is deleted (REQ-004, REQ-006, REQ-007, AC-3, AC-4, AC-5).

## Out of Scope
- The duplicate kill paths and the pins that record them, which plan shellmcp002 owns.
- The argument-construction assertions, which plan shellmcp005 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Same commit as plan row 3; the surviving heading depends on which plan lands first, Needs-Confirmation. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row; no test is added or deleted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Cannot be validated alone; the release unit pairs this row with plan row 3. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/*.md` row in this plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The plan records the helper value as 5 while the file passes 30, and the heading at line 45 belongs to a section another plan removes; the surviving scope needs owner confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-006, REQ-007
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`
