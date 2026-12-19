## Goal

Add two unit tests to `tests/agent/test_retry_helper.py`: one asserting one masked warning record on a first-attempt failure followed by a successful retry (REQ-001, AC-1), and one asserting `_mask_secrets` is applied exactly once to the second-failure message (REQ-002, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/agent/test_retry_helper.py` only; the helper behavior itself is Plan row 1's document.

## Assumptions

- Log assertions need propagation because `shared.logger.Logger` sets `propagate` to False. Step 3b correction (this cycle): the helper constructs its `Logger` at call time and `_configure_logger` re-disables propagation on every construction, so a `monkeypatch` of the propagation flag applied before the call is overwritten; the test instead patches `shared.logger.Logger` with a factory wrapper that re-enables propagation after construction (the posture-gate pattern `tests/mcp_servers/test_posture_gate_characterization.py` patches after an import-time construction, which does not apply to a call-time construction).
- If the startuprev003 plan renames the wrapper first, the patch target for the counting test follows the wrapper's name at execution time; the assertion counts calls, so either order is safe (Plan row 1's cross-plan judgement).

## Design decisions

- The first-failure test asserts through `caplog` one warning record with masked content, keeping the successful-retry return value as the existing behavior.
- The exactly-once test wraps `agent.shared.retry_helper._mask_secrets` with a counting wrapper and asserts the count is one for the second-failure message; it does not assert double-masked output values.

## Alternatives considered

N/A: two small tests; behavior is already specified by Plan row 1.

## Implementation
### Target file
`tests/agent/test_retry_helper.py`

### Procedure
Add two async test cases.

### Method
- `test_first_failure_logs_masked_warning` (new): call `retry_once_with_delay` with a function that fails once then succeeds; patch `shared.logger.Logger` with a factory wrapper that re-enables propagation on the constructed logger; assert exactly one warning record containing the masked first-failure text.
- `test_second_failure_masks_once` (new): patch `agent.shared.retry_helper._mask_secrets` with a wrapper that counts calls, trigger a second failure, assert the count is exactly one and the raised exception preserves its type.
- English-only docstrings; 88-character line limit.

### Details
- Keep the existing test classes unchanged; the new cases can sit in a new class for observability behavior.
- No dependency on real log files: the propagate patch keeps records in `caplog` only.

## Compatibility considerations

N/A: test-only change; existing exception-preservation and `skip_first_attempt` cases keep passing.

## Security considerations

N/A: the tests only verify that masking is applied.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_retry_helper.py` | Unit (new cases + existing cases) | `uv run pytest tests/agent/test_retry_helper.py` | Pass |
| New patch target | Static gate | `uv run python tools/check_mock_patch_targets.py` | Pass; the patch reaches the module-level wrapper called by the function under test |
| Changed test file | Fast gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

- Both new cases pass against the implementation of Plan row 1; every existing case in the file still passes.
- The counting assertion proves exactly-once masking; the `caplog` assertion proves one warning record.

## Out of Scope

- The implementation change in `scripts/agent/shared/retry_helper.py` (Plan row 1, covered by its own procedure document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two test cases per Procedure/Method/Details | Completed | 20261220-003446 | 20261220-003446 | Changed files: `tests/agent/test_retry_helper.py`; Step 3b correction: propagation patched through a `shared.logger.Logger` factory wrapper because the helper's per-call constructor re-disables propagation |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-075006 | 20261220-075006 | 17 passed; `check_mock_patch_targets.py` no findings; ruff clean; end-of-batch coverage run + diff-cover pending |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (first-failure warning observable), `REQ-002` (single masking proof)
- **Source issue**: issues/done/20261219-215116_startuprev004_retry-silent-first-failure.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-222557_startuprev004_retry-silent-first-failure.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-230449
- **Related target files**: `tests/agent/test_retry_helper.py`
