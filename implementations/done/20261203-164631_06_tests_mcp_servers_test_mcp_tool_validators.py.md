## Goal

Add registry unit tests for the model-based validator path — lookup, registration, and the preserved
unregistered-tool skip — for REQ-001 (single validation authority) and AC-4 (unregistered tools keep
skipping).

## Scope
**Release unit**: N/A: not part of a release unit

- Test-only change in one file.

## Assumptions

- The symbols under test are `register_model_validator` (new) and `_MODEL_VALIDATORS` (new), created by the
  row-1 procedure (`scripts/mcp_servers/tool_validators.py`).
- The existing module calls `validate_tool_args()` directly, including the `shell_run` cases
  (`tests/mcp_servers/test_mcp_tool_validators.py:121`); those cases must stay green.
- Cross-plan overlap: none.

## Design decisions

- Use a throwaway strict model defined in the test module so the test does not import per-server model
  modules; the registry is exercised through the public helper only.

## Alternatives considered

- N/A: asserting through `CallToolRequest.validate_args()` would test row 5's behavior here, which
  `tests/mcp_servers/test_models.py` owns.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_tool_validators.py`

### Procedure

- Add a test class covering: a name registered through `register_model_validator` (new) resolves to its
  model; an unregistered name returns the no-op skip; the handwritten path still runs for names that have
  both.

### Method

- Assert the returned validated dump equals the model dump for a valid input, and that an extra key raises
  `ValueError` (the `ValidationError` subclass shape the handlers catch).

### Details

- Keep the registration tests isolated so they do not leave entries in the process-wide registry that later
  test modules read.

## Compatibility considerations

- N/A: test-only, no production contract change.

## Security considerations

- N/A: test-only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py`, then the full `uv run pytest`.
- `uv run ruff check`, `uv run mypy`

## Completion criteria

- A passing test proves the model path executes for a registered name, the unregistered skip is preserved,
  and the existing handwritten cases are unchanged.

## Out of Scope

- Wire-level HTTP tests (`tests/mcp_servers/file/test_call_tool_validation.py`, row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the model-based registry tests | Completed | 20261203-181808 | 20261203-181808 | Files: tests/mcp_servers/test_mcp_tool_validators.py; TestModelValidatorRegistry |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: tests/mcp_servers/test_mcp_tool_validators.py; fast gates pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001` (shared name-to-request-model registry), `AC-4` (unregistered tools keep skipping)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `tests/mcp_servers/test_mcp_tool_validators.py`
