## Goal

Retarget `TestConfigIsolationValidation::test_falsy_own_config_file_raises_error` to expect
`ConfigIsolationError` (REQ-004); the test name must stay unchanged because ADR-002 INV-01 cites it
by name (line 228).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/test_mcp_server_base.py` is modified by this document.

## Assumptions

- The class and the raise are retargeted by rows 1-2 documents; this test pins the new pairing.
- `ConfigIsolationError` is defined by the row-1 procedure (`scripts/shared/config_errors.py`); the
  import in this file must name it (add to the existing `shared.config_errors` import).

## Design decisions

- Change only the expected class in `pytest.raises(...)` (line 136) and the import; the `match`
  string, the test name, and the docstring stay (ADR-002 citation invariant).

## Alternatives considered

N/A: fixed by the Plan decision (name-preserving retarget).

## Implementation
### Target file
`tests/mcp_servers/test_mcp_server_base.py`

### Procedure
1. Add `ConfigIsolationError` to the file's import of `shared.config_errors`.
2. Change `pytest.raises(ConfigPermissionError, match="Config Isolation")` at line 136 to
   `pytest.raises(ConfigIsolationError, match="Config Isolation")`.
3. Keep the test name and the `match` string unchanged. Update the docstring (line 120) class
   name to `ConfigIsolationError` (verification correction: after the raises retarget the docstring
   must name the class the test expects, per the Plan Goal that the error names its actual condition).

### Method
Two-line change (import, raises class); nothing else in the file.

### Details

- The `restrict_to()` test group (including the group at line 360) still expects
  `ConfigPermissionError` and is untouched.

## Compatibility considerations

N/A: ADR-002 INV-01 name citation preserved by the no-rename constraint.

## Security considerations

N/A: test-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_server_base.py`; then `uv run python
  tools/run_validation_gates.py` (docs checker covers the ADR-002 cited test path existence).

## Completion criteria

- The test expects `ConfigIsolationError` under the unchanged name and passes; the ADR-002 cited
  path still resolves.

## Out of Scope

- Rows 1, 2, 4-6.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the import and `pytest.raises` as described | Completed | — | — | Lands with rows 1-2 ADR-002 INV-01 citation verified at adr_02_01_002 line 228; test name and match string unchanged. Deviation: the falsy test's import is function-local (line 122), not the module-level line 22; retargeted the local import to keep it used. The unchanged docstring still names ConfigPermissionError (procedure-mandated); flagged as semantic staleness. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Targeted pair: 39 passed; gates pass; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20205 passed/1 skipped; diff-cover 100% (20 lines, 0 missing). Correction applied at batch close: docstring line 120 class name updated to ConfigIsolationError (procedure Step 3 amended during verification; the earlier no-change mandate contradicted the Plan Goal). |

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
- **Requirement ID**: `REQ-004` (falsy tests expect the new class)
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-002308_mcpstartrev001_config-error-semantics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080803
- **Related target files**: `tests/mcp_servers/test_mcp_server_base.py`
