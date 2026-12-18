## Goal
- Retire the patched-vocabulary engine test and the imports only it uses (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the test `test_gate_skips_a_row_in_the_shared_no_auto_retry_set`, the `workflow_engine` module import and the `NO_AUTO_RETRY_OUTCOMES` import. `monkeypatch` is a fixture argument, not an import.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (the store seam), 02 (the constructed-row test and its mutation check), 03 (retire the patched engine test while the engine filter still exists), then 04 (delete the engine-side filter); one commit. The flowrev008 procedures land first (the function deletion and the test helpers); flowrev013 and flowrev019 edit other functions of the same module afterwards.
- Step 3a re-run at HEAD: the store filter, the engine filter, the shared vocabulary and the patched engine test are as the Plan describes. Overlap judgments (Step 2): flowrev002, 007, 008, 013, 017, 019 edit other regions of the engine, the store module and the two test files; compatible, locate by content.
- Verified discrepancy carried from the Plan: an `outcome_unknown` row never satisfies the SQL clause for `interrupted`, so the reachable input for the surviving filter is a row value handed to the pure seam, not a database row.


## Design decisions
- Delete the test together with the two imports so ruff F401 stays green; the surviving store filter is pinned by document 02.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_engine.py`

### Procedure
1. Delete the test. 2. Remove the two imports after confirming no other use. 3. Run the file and ruff.

### Method
- `from agent.workflow import tool_call_state_ops, workflow_engine` becomes `from agent.workflow import tool_call_state_ops` only if `tool_call_state_ops` is still used after the flowrev008 retargeting; otherwise remove the line.
- Remove `from shared.write_outcome import NO_AUTO_RETRY_OUTCOMES`.

### Details
- `rg -n "NO_AUTO_RETRY_OUTCOMES|workflow_engine\." tests/agent/workflow/test_workflow_engine.py` shows no remaining use of the removed names.

#### Findings

- `test_gate_skips_a_row_in_the_shared_no_auto_retry_set` deleted with the engine filter still in place, as the
  procedure prescribes; `monkeypatch` was a fixture argument, so no import was needed for it.
- Confirmed before removal: the imported `workflow_engine` name was used only by that test's `monkeypatch.setattr`. The
  two remaining occurrences in the file are string patch targets
  (`patch("agent.workflow.workflow_engine.asyncio.sleep")`, now lines 317 and 500) and do not use the imported name, so
  the import became `from agent.workflow import tool_call_state_ops` only.
- `tool_call_state_ops` was kept because the file is still using it: the flowrev008 file-local helper maps each pending
  key through `tool_call_state_ops.get_tool_call_state`, and other tests call the module directly.
- `from shared.write_outcome import NO_AUTO_RETRY_OUTCOMES` removed; no remaining use of the name in the file.
- Validation: `uv run pytest tests/agent/workflow tests/agent/test_tool_loop_guard.py -q` green (339 passed,
  1 deselected — the same as the pre-change baseline: +1 new store test, -1 retired engine test); `uv run ruff check`
  clean with F401 active; `mypy scripts/agent/workflow` clean; `tools/check_docstrings.py` OK;
  `tools/check_mock_patch_targets.py` no findings.
- Batch F full validation sequence (`uv run python tools/run_validation_gates.py --full --base origin/master`): every
  gate passes, including the filtered full pytest run, `diff-cover` at 100% on the 10 changed `scripts/` lines,
  `pre-commit`, `check_workitem_structure.py --archived-status`, `check_docs_structure.py` link reachability, and
  `generate_reference_table.py --check` with no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/agent/test_tool_loop_guard.py -q`; `uv run ruff check`; `uv run mypy scripts/agent/workflow`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The test and its two imports are gone and the file passes (`REQ-003`).

## Out of Scope
- Other engine tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the test and the two imports | Completed | 20261218-170136 | 20261218-170136 | Test retired while the engine filter still existed; the workflow_engine and NO_AUTO_RETRY_OUTCOMES imports removed, tool_call_state_ops import kept. |
| 2 | Run the file, ruff and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-170136 | 20261218-170136 | File green and ruff F401 clean; no remaining use of the removed names. Targeted validation green as in procedure 01. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-135106_flowrev006_no-retry-rule-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204511_flowrev006_no-retry-rule-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192447
- **Related target files**: `tests/agent/workflow/test_workflow_engine.py`
