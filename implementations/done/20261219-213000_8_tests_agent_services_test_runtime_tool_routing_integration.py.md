## Goal
Add `config_dependent` to the two inline tool entries of `_http_with_tools` that omit it.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the two inline dicts with `"policy_version": "2.1"` (lines 307 and 325 at plan time). Out of scope: the `RuntimeTool(...)` keyword constructions (lines 91, 111, 182, 200), which construct the dataclass directly.

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.

## Design decisions
- Only the two dicts that go through discovery validation need the field; the dataclass has a default.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/agent/services/test_runtime_tool_routing_integration.py`

### Procedure
Insert `"config_dependent": False,` after each of the two `"policy_version": "2.1",` lines.

### Method
Exact-text insertion; run the module.

### Details
In `_http_with_tools` add `                    "config_dependent": False,` after the `"policy_version": "2.1",` of `visible_tool` and of `hidden_tool`.

## Compatibility considerations
N/A: test and fixture changes only.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_runtime_tool_routing_integration.py` passes before and after procedure 3.
- `uv run ruff check` reports no finding for the file.

## Completion criteria
- Both discovery entries declare `config_dependent`; the module passes with the rejection in place.

## Out of Scope
- Any other line of the file.
- `scripts/agent/services/mcp_tool_discovery.py`, `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/http_lifecycle.py`, and `scripts/agent/startup_mcp_starter.py`.
- The drift and duplicate-owner fatal paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the field to the two entries | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Run the module | Completed | 20261219-215312 | 20261219-215312 |  |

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
- **Related target files**: `tests/agent/services/test_runtime_tool_routing_integration.py`
