## Goal
Add the guard test that every `[server.*]` entry of the shipped catalog declares a string `required_capability`.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: one new test. Out of scope: every existing test and the module's fixtures.

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.

## Design decisions
- The test reads the repository file with `tomllib`, not the configured directory, so it checks the shipped catalog regardless of the test environment (`load_tool_catalog` resolves a configuration directory).

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/shared/test_tool_catalog.py`

### Procedure
Append one test function to the module.

### Method
`Path(__file__).resolve().parents[2] / "config" / TOOL_CATALOG_FILENAME` read with `tomllib.loads(path.read_text(encoding="utf-8"))`; the module already imports `tomllib`, `Path`, and `TOOL_CATALOG_FILENAME`.

### Details
Add `test_shipped_catalog_every_server_declares_required_capability` (new): load the shipped catalog, assert the `server` table is not empty, and assert for each key that `isinstance(entry.get("required_capability"), str)` and the value is non-empty, with the server key in the assertion message. The decision it records: the legacy `ready` fallback (D-6) stays for an unreadable catalog, and the shipped catalog never relies on it. Then temporarily confirm in the working copy that removing one `required_capability` line would fail the test, and restore the line (do not commit the removal).

## Compatibility considerations
N/A: test and fixture changes only.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_tool_catalog.py` passes.
- The test names every `[server.*]` that lacks the field when it fails.
- `uv run ruff check tests/shared/test_tool_catalog.py` reports no finding.

## Completion criteria
- The guard test passes on the shipped catalog and fails when a server loses `required_capability`.

## Out of Scope
- Any other line of the file.
- `scripts/agent/services/mcp_tool_discovery.py`, `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/http_lifecycle.py`, and `scripts/agent/startup_mcp_starter.py`.
- The drift and duplicate-owner fatal paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the shipped-catalog guard test | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Run the module and `ruff check` | Completed | 20261219-215312 | 20261219-215312 |  |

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
- **Source issue**: issues/done/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212447_adrclean003_capability-element-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-213000
- **Related target files**: `tests/shared/test_tool_catalog.py`
