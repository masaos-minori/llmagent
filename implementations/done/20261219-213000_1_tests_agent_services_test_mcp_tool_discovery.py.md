## Goal
Add the failing tests for a non-string capability element and an absent `config_dependent`, convert the test that pins the old tolerance, and add `config_dependent` to every tool entry fixture of this module.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: `_tool_entry` (line 129 at plan time) and every inline tool dict with `"policy_version": "2.1"` that lacks `config_dependent` (33 occurrences at plan time), the test `test_absent_config_dependent_is_not_rejected_and_keeps_the_default` (line 3108), and two new tests. Out of scope: assertions of existing tests other than that one.

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.

## Design decisions
- Tests first: the two new tests fail before the code change (procedures 3 and 4); the fixture edit makes every other test of the module independent of the tolerance.
- `_tool_entry` gets `"config_dependent": False` so the 25 or so tests that use it pass; a test that needs the absent case deletes the key from the dict it built.
- The pinned tolerance is converted, not deleted: it becomes the absent-field rejection test.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/agent/services/test_mcp_tool_discovery.py`

### Procedure
Edit the helper and the inline dicts, convert the pinned test, add the two tests, and run the module.

### Method
Insert the field with a script that, for each line `"policy_version": "2.1",` with no `config_dependent` in the same dict, adds `"config_dependent": False,` at the same indentation; review the diff; run `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` before and after.

### Details
(1) In `_tool_entry` add `"config_dependent": False,` after `"policy_version": "2.1",`. (2) In every inline dict add the same line after `"policy_version": "2.1",` when absent. (3) Replace `test_absent_config_dependent_is_not_rejected_and_keeps_the_default` (class `TestStrictConfigDependentField`) by `test_absent_config_dependent_is_rejected_with_a_finding` (new): build `entry = _tool_entry("grep", [])`, `del entry["config_dependent"]`, run discovery as the neighbouring tests do (`ctx = self._ctx(monkeypatch, entry)`), assert `result.registry.all_tools() == []` and that exactly one finding from source `mcp_tool_discovery` names `grep` and `config_dependent`. (4) Add `test_non_string_capability_element_is_rejected_with_a_finding` (new) next to `test_malformed_capabilities_produces_warning_not_fatal`: one tool whose `capabilities` is `["filesystem.read", 7]`, built with `_tool_entry`, the same http mock and `_make_ctx({"fs": _server()}, http)`; assert no tool registered and one finding naming the tool and `capabilities`. (5) Run the two new tests and see them fail (the finding is missing) before procedure 3.

## Compatibility considerations
N/A: test and fixture changes only.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` shows only the two new tests failing before the code change and every test passing after procedures 3 and 4.
- `rg -c '"policy_version": "2.1"' tests/agent/services/test_mcp_tool_discovery.py` equals the count of `config_dependent` inside tool dicts (no inline dict lacks it).
- `uv run ruff check tests/agent/services/test_mcp_tool_discovery.py` reports no finding.

## Completion criteria
- The two new tests exist and fail before the code change; after it they pass.
- No existing test other than the converted one changed its assertion.
- Every fixture entry declares `config_dependent`.

## Out of Scope
- Any other line of the file.
- `scripts/agent/services/mcp_tool_discovery.py`, `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/http_lifecycle.py`, and `scripts/agent/startup_mcp_starter.py`.
- The drift and duplicate-owner fatal paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `config_dependent` to the helper and every inline tool dict | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Convert the pinned-tolerance test and add the non-string element test | Completed | 20261219-215312 | 20261219-215312 |  |
| 3 | Run the module (two new tests fail) and `ruff check` | Completed | 20261219-215312 | 20261219-215312 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/done/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212447_adrclean003_capability-element-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-213000
- **Related target files**: `tests/agent/services/test_mcp_tool_discovery.py`
