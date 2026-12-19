## Goal
Reject a non-string capability element and an absent `config_dependent` in the entry validator, make `config_dependent` Required in `ValidatedToolEntry`, and update the docstrings that say the opposite.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: `ValidatedToolEntry` (lines 50-82 at plan time), the docstrings of `_validate_entry` (line 135) and `_entry_optional_field_error` (line 273), and `_entry_optional_field_error` itself. Out of scope: schema checks, `_warning_entry`, and every other function.

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.
- The 33+ fixtures were completed by procedures 1, 7, and 8; run them first.

## Design decisions
- A small private helper `_capabilities_error` (new) takes the capability checks (list, then string elements) out of `_entry_optional_field_error` so that function's complexity does not rise (baseline B (6)).
- Finding text follows the existing style: `{server_key}: tool {name!r} ...`; the findings stay warnings and escalate to FATAL for a required server through the existing path.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery_fetch.py`

### Procedure
Apply the replacements below in order, then run the two new tests (they must pass) and the whole module.

### Method
Exact-text edits; run `uv run pytest tests/agent/services/test_mcp_tool_discovery.py`, `uv run mypy`, `uv run ruff check`, and `uv run radon cc scripts/agent/services/mcp_tool_discovery_fetch.py -s` once.

### Details
(1) In `ValidatedToolEntry` delete the line `    config_dependent: NotRequired[bool]` and add `    config_dependent: bool` after `    policy_version: str`; change the last sentence of its docstring to `capabilities`, when present, is a list of `str`, checked by `_entry_optional_field_error`. (2) In `_validate_entry`'s docstring replace `No check is added\n    by the type: `capabilities` elements are not checked today, only that the field is a list.` with a sentence saying `_entry_optional_field_error` also requires `config_dependent` and checks that `capabilities` is a list of `str`. (3) Rewrite the `_entry_optional_field_error` docstring paragraph about `config_dependent` to say it is Required, an absent field is rejected, and a present value must be an actual `bool`. (4) In the function, before the loop add `if "config_dependent" not in entry: return f"{server_key}: tool {name!r} is missing config_dependent"`; replace the trailing capabilities block by `return _capabilities_error(server_key, server_url, name, entry.get("capabilities"))`. (5) Add `_capabilities_error(server_key, server_url, name, capabilities: object) -> str | None`: None when `capabilities is None`; `"capabilities must be a list"` (the existing message, unchanged) when not a list; `f"{server_key}: tool {name!r} on server {server_url!r}: capabilities must contain only strings"` when any element is not a `str`; else None.

## Compatibility considerations
A producer entry without `config_dependent`, or with a non-string capability, is now rejected instead of defaulted; measured in the Plan: 0 of 90 producer tools do so.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` passes, including the two new tests and `test_malformed_capabilities_produces_warning_not_fatal` unchanged.
- `uv run mypy` reports no new error; `uv run ruff check` reports no finding.
- `uv run radon cc scripts/agent/services/mcp_tool_discovery_fetch.py -s` shows `_entry_optional_field_error` at B or better.
- `rg -n "not checked today|absent field" scripts/agent/services/mcp_tool_discovery_fetch.py` returns no stale statement.

## Completion criteria
- Absent `config_dependent` and a non-string capability element produce findings; a valid entry registers.
- `config_dependent` is Required in `ValidatedToolEntry`; no docstring contradicts the code.

## Out of Scope
- Any other line of the file.
- `scripts/agent/services/mcp_tool_discovery.py`, `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/http_lifecycle.py`, and `scripts/agent/startup_mcp_starter.py`.
- The drift and duplicate-owner fatal paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make `config_dependent` Required and update the three docstrings | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Add the absent-field rejection and `_capabilities_error` (new) | Completed | 20261219-215312 | 20261219-215312 |  |
| 3 | Run the module, mypy, ruff, and radon | Completed | 20261219-215312 | 20261219-215312 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212447_adrclean003_capability-element-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-213000
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_fetch.py`
