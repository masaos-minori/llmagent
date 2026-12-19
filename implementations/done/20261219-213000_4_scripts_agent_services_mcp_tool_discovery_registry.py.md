## Goal
Read `config_dependent` by index in the registry builder and update the docstring that explains the default.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: line 109 at plan time and the docstring paragraph at line 135. Out of scope: every other line.

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.

## Design decisions
- After procedure 3 every entry reaching the builder carries the field, so the default is dead and the docstring would be wrong.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery_registry.py`

### Procedure
Two exact-text replacements, then the module and registry tests.

### Method
Run `uv run pytest tests/agent/services/test_mcp_tool_discovery.py tests/shared/test_runtime_tool_registry.py` and `uv run mypy`.

### Details
Replace `config_dependent=entry.get("config_dependent", False),` with `config_dependent=entry["config_dependent"],`. Replace the docstring sentence `` `config_dependent` is the exception: the fetch layer verifies its type when the entry carries it but does not require the field, so it is read with a default.`` with a sentence saying the fetch layer requires `config_dependent` and verifies its type, so it is indexed directly like the other required fields (restate the sentence so the line wrapping stays within the file's width).

## Compatibility considerations
N/A: test and fixture changes only.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Both test modules pass and `uv run mypy` reports no new error.
- `rg -n "config_dependent" scripts/agent/services/mcp_tool_discovery_registry.py` shows no default.

## Completion criteria
- The registry builder indexes `config_dependent` and its docstring matches.

## Out of Scope
- Any other line of the file.
- `scripts/agent/services/mcp_tool_discovery.py`, `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/http_lifecycle.py`, and `scripts/agent/startup_mcp_starter.py`.
- The drift and duplicate-owner fatal paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the defaulted read and its docstring sentence | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Run the two test modules and mypy | Completed | 20261219-215312 | 20261219-215312 |  |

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
- **Source issue**: issues/done/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212447_adrclean003_capability-element-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-213000
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_registry.py`
