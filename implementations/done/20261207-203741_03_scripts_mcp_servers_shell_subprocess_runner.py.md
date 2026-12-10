## Goal
Remove the `SubprocessRunner` constructor parameter that nothing reads, and keep the module responsibility statement as the current import fact (REQ-006, REQ-007, REQ-012).

## Scope
**Release unit**: runner constructor state

One parameter removal plus the module docstring wording. The two construction sites — `scripts/mcp_servers/shell/shell_service.py:309` (plan row 1) and `tests/mcp_servers/shell/test_subprocess_runner.py:29` (plan row 11) — are updated in the same commit, so this row cannot be validated alone.

## Assumptions
- Caller analysis re-run at the recorded revision (`f2606be795e4`): `timeout_sec` is a parameter at line 26, the constructor stores the other four values only (lines 31-35), and the timeout value used at lines 76 and 82 comes from the per-call parameter of `run_subprocess` (line 59). No other construction site exists in `scripts/` or `tests/`, so the parameter has no reader (REQ-006).
- `uv run vulture scripts/ --min-confidence 80` reports no finding in the shell scope at the recorded revision; the removal cannot create a new unused definition because no name is left unreferenced. The single remaining repository-wide vulture finding is plan shellmcp001's row.
- The cross-reference narrative the plan cites at lines 43-47 sat inside the method named kill_timed_out_process at the recorded revision. That method is plan shellmcp002's row and has landed, so it is gone: the surviving kill path is `_kill_timed_out_process` (`scripts/mcp_servers/shell/subprocess_runner.py:202`), called from line 162. Nothing on that path remains to reword here, so the finding is recorded and no edit is made. The Phase 2 step that says "state the module responsibility without the cross-reference narrative" is read as the module docstring only, which the conservative reading leaves unchanged.
- The module docstring's dependency-direction statement names `shared.protocols.shell`, which exists as `scripts/shared/protocols/shell.py`, so REQ-002 is satisfied today; the module does not import that file, it imports `shell_service_static_helpers.py` for `make_preexec`. Whether the statement must be restated as the actual import is Needs-Confirmation; the conservative reading is that the plan leaves it unchanged.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_docstrings.py` reports no new violations with 260 grandfathered entries.
- The recorded identifier inventory showed no provenance marker in this file at `f2606be795e4`. The landed shellmcp002 row added nine requirement and acceptance citations (the `__init__` contract statement, `run_subprocess`, the typed-record docstring, the read-task comment, the timeout docstring, and the kill docstring), so the strip is this row's scope under AC-2. `UNK-01` and `UNK-06` are unknown markers, not one of AC-2's four kinds, so they stay; the standalone resolution date inside `UNK-01` is removed per REQ-001.

## Design decisions
- Removal is scoped to the parameter alone. The constructor keeps the four values it stores, because they are read at lines 76, 82, and 91, so the signature change is the smallest that satisfies REQ-007.
- The parameter is positional-by-keyword at every call site, so removal is a signature change the tests observe; that is why the helper update is in the same commit rather than a later phase.

## Alternatives considered
- Keep the parameter and store it as an attribute with a default: rejected, because that adds state the plan proves unnecessary and would change the timeout semantics for calls that pass no per-call timeout, which REQ-012 forbids.
- Remove the parameter here and update the test helper in a later phase: rejected, because the release unit `runner constructor state` exists precisely to keep the two phases together.

## Implementation
### Target file
`scripts/mcp_servers/shell/subprocess_runner.py`
### Procedure
1. Delete the `timeout_sec: int` parameter from `__init__` at line 26; the stored attributes at lines 31-35 are unchanged.
2. Keep the module docstring's responsibility statement; change nothing in it unless the owner confirms that the dependency-direction line must name the module actually imported, `shell_service_static_helpers.py`.
3. No kill-path docstring remains to edit: the method the plan named was removed by plan shellmcp002's row, and the surviving kill docstring belongs to that row, so it is not reworded here.
4. Apply the argument removal at `scripts/mcp_servers/shell/shell_service.py:309-312` and the helper change at `tests/mcp_servers/shell/test_subprocess_runner.py:29-36` in the same commit as this row.
### Method
Signature change by deletion only; no control-flow, no new symbol, no rename.
### Details
- Caller-analysis note (REQ-006): the search `rg -n 'timeout_sec' scripts/mcp_servers/shell tests/mcp_servers/shell` returns the parameter declaration, the per-call parameter, its two uses, and the two construction sites; no attribute and no other reader exists.
- The caller-analysis search must be re-run before the edit, as Phase 1 requires, and the result recorded as the note.
- The two kill-path pins in the test module stay, because plan shellmcp002's row owns them.
### Companion test files
N/A: the plan lists `tests/mcp_servers/shell/test_subprocess_runner.py` as this row's related test, but that row carries its own responsibilities — the helper change and two heading rewrites — so it is a document of its own (plan row 11) rather than a companion here.

## Compatibility considerations
- Both construction sites must change in the same commit; applied alone the shell service call and the test helper pass an argument the constructor no longer accepts.
- No public API beyond the constructor signature changes; the class is imported by `scripts/mcp_servers/shell/shell_service.py:55` and `tests/mcp_servers/shell/test_subprocess_runner.py:23`.
- `importlinter` contracts read import statements, not signatures, so the import-layer contract is unaffected.

## Security considerations
- No security behavior changes. Timeout enforcement already comes from the per-call value, so the removal does not weaken the kill path or the resource limits applied by `make_preexec`.

## Rollback considerations
- Revert the parameter together with the two construction sites; reverting this row alone leaves the caller passing a nonexistent argument.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/subprocess_runner.py`, `uv run mypy scripts/mcp_servers/shell/subprocess_runner.py`.
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, with no assertion weakened.
- `uv run vulture scripts/ --min-confidence 80` — no new unused definition.
- Full `rules/toolchain.md` sequence, including `uv run diff-cover` against the shell scope.

## Completion criteria
- The parameter is gone, both construction sites compile and pass, the caller-analysis note is recorded, and no kill-path pin is changed (REQ-006, REQ-007, REQ-012, AC-3, AC-4).

## Out of Scope
- The duplicate kill paths on this file and the `ShellService` wrapper, which plan shellmcp002 rows 6 and 7 own.
- The argument construction for the isolation options, which plan shellmcp005 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Applies only after plans shellmcp001 to shellmcp005 land; the module docstring change is Needs-Confirmation. Executed at execution HEAD: the parameter is gone, 9 marked lines rewritten, `UNK-01` kept with its resolution date removed per REQ-001, and the module docstring header left unchanged under the conservative reading that resolves the Needs-Confirmation. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | The helper change is plan row 11, executed in the same commit as this row. The helper change is plan row 11, executed in the same change set as this row, including the second construction site found at execution HEAD. The helper change is plan row 11, executed in the same change set as this row, including the second construction site found at execution HEAD and the helper in `tests/mcp_servers/shell/test_shell_outcome_mapping.py`, which the plan did not record. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Cannot be validated alone; the release unit requires phases 2 and 3 together. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings, `check_docstrings.py` reports no new violation and this file's entry stays, `vulture scripts/ --min-confidence 80` reports no finding in the shell scope; 19 passed for the test module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan. No `docs/*.md` row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The dependency-direction statement is left as the current import fact, and the kill-path narrative belongs to plan shellmcp002's row; whether the module docstring needs any edit needs owner confirmation. | Yes | 20261210: executed with the conservative reading, the plan leaves the module docstring unchanged, so its baseline entry stays and the baseline row does not move for this file. The nine citations the landed shellmcp002 row added were stripped, which AC-2 covers. |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-006, REQ-007, REQ-012
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`
