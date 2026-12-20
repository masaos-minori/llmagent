## Goal

Add `ConfigIsolationError` (new) to `scripts/shared/config_errors.py` with the standard class
format and a Raised-by contract naming `MCPServer.run_http()` for the falsy `own_config_file`
state (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/config_errors.py` is modified by this document.

## Assumptions

- Base class `RuntimeError` (design choice recorded here): the condition is a process-state
  refusal, matching `ConfigPermissionError`'s family rather than the `ValueError` parse/read
  family; the Plan fixes the format but not the base class.

## Design decisions

- The class docstring uses the existing `Raised by:` list format naming only `MCPServer.run_http()`
  (the falsy branch) — exactly one raiser per the Plan's dependency analysis.
- Placed after `ConfigPermissionError` so the isolation-refusal classes read together.

## Alternatives considered

- Extending `ConfigPermissionError`: rejected — its Raised-by contract lists only `ConfigLoader`
  raisers and adding the falsy branch would violate the documented contract (Plan Background).

## Implementation
### Target file
`scripts/shared/config_errors.py`

### Procedure
1. Add `ConfigIsolationError` (new), `class ConfigIsolationError(RuntimeError)`, after
   `ConfigPermissionError`, with a one-line condition sentence ("Process started with a falsy
   `own_config_file`, so config isolation cannot be enforced") and a `Raised by:` list containing
   `MCPServer.run_http()`.

### Method
One class addition; no existing class is edited.

### Details

- No behavior change in this module; it is a definition-only addition consumed by the row-2 change.

## Compatibility considerations

- Existing consumers of `ConfigPermissionError` stay unchanged (Plan Design: `restrict_to()`,
  `test_config_permission_cross_server.py`, the `test_mcp_server_base.py` group at line 360).

## Security considerations

N/A: no trust boundary change; fail-closed behavior is unchanged (REQ-005).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Tests (after rows 2-4 land): `uv run pytest tests/mcp_servers/test_mcp_server_base.py
  tests/mcp_servers/test_config_isolation_fail_closed.py`.
- Gates: `uv run python tools/run_validation_gates.py`; import contract `uv run lint-imports`
  (baseline 10 kept, 0 broken).

## Completion criteria

- The class exists in the module in the canonical format with the single-raiser Raised-by contract;
  the retargeted tests pass.

## Out of Scope

- `ConfigLoader.restrict_to()` path; dedup bootstrap behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the class as described in Implementation > Procedure/Method/Details | Completed | — | — | Class added in canonical format after ConfigPermissionError; base RuntimeError per recorded design decision; single-raiser contract. UNK-01 resolved per memo3 instruction (proceed with recommended option); in-repo scan confirmed no caller relies on the default pairing. |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test files | Completed | — | — | Run after rows 2-4 land Targeted pair: 39 passed; gates pass; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20205 passed/1 skipped; diff-cover 100% (20 lines, 0 missing). |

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
- **Requirement ID**: `REQ-001` (new error class with Raised-by contract)
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-002308_mcpstartrev001_config-error-semantics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080803
- **Related target files**: `scripts/shared/config_errors.py`
