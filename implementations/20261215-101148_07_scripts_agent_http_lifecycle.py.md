## Goal
Delete `HttpServerLifecycleManager.get_process_snapshot` and the `asdict` import (`REQ-005`), after its two test files are migrated to `get_process_info` (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the method, the unused `from dataclasses import asdict`, and the two companion test files. Not in scope: `get_process_info`, `_build_snapshot`, and the capability resolver edits of another Plan in this file.

## Assumptions
- `asdict` is used only at `:241` (`rg -n asdict scripts/agent/http_lifecycle.py`); `:248` uses `get_process_info`, not the dict.
- Companion tests: `TestSnapshotLogicalIdentifier` reads dict keys at `tests/agent/test_http_lifecycle.py:541-561`, and `tests/agent/test_http_lifecycle_integration.py:603-619` and `:1836-1842` use the dict accessor.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans and on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Migrate the tests to attribute access on `ProcessInfoSnapshot` before deleting the accessor, so the deletion cannot break collection.

## Alternatives considered
Keeping the dict accessor as a documented serialization surface was rejected: no consumer, manifest entry, or document names it.

## Implementation
### Target file
`scripts/agent/http_lifecycle.py`

### Procedure
1. In `tests/agent/test_http_lifecycle.py`, make `_seed` return `mgr.get_process_info("test")` and the three tests assert `snap.stderr_log`. 2. In `tests/agent/test_http_lifecycle_integration.py`, delete `test_get_process_snapshot_returns_info` and `test_get_process_snapshot_none_for_unknown`, and change the retained-record test to `info = mgr.get_process_info("test")` asserting `info.termination_outcome`; fix its docstring. 3. Delete `get_process_snapshot` and the `asdict` import from the source. 4. Run the tests.

### Method
Keep `get_process_info`. After the edit `rg -n "get_process_snapshot|asdict" scripts/agent/http_lifecycle.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py` returns no match.

### Details
`get_process_info` tests at `tests/agent/test_http_lifecycle_integration.py:622-640,1823-1827` stay unchanged.

### Companion test files
- `tests/agent/test_http_lifecycle.py`
  - Procedure: Make `_seed` return `get_process_info("test")` and assert `.stderr_log` in the four logical-identifier tests that use it.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle.py` passes.
- `tests/agent/test_http_lifecycle_integration.py`
  - Procedure: Delete the two dict-accessor tests and move the retained-record assertion to `get_process_info(...).termination_outcome`; correct the docstring that names the asdict snapshot.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_integration.py` passes.

## Compatibility considerations
N/A: the dict accessor has no remaining consumer.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
Revert the commit; the accessor and tests return together.

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py`
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent tests/agent`
- `uv run pytest tests/agent`

## Completion criteria
- No `get_process_snapshot` or `asdict` remains in the manager or its two test files (`REQ-004`, `REQ-005`).
- All migrated tests pass with the same assertions on the field values.

## Out of Scope
- The redundant cast, the `cfg` parameter, and the uninterpreted probe in `mcp_status.py` (separate Plans).
- `ProcessInfoSnapshot` field set (including making `termination_outcome` an enum).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Migrate `tests/agent/test_http_lifecycle.py` to `get_process_info` and attribute access (companion) | Pending | — | — |  |
| 2 | Delete the dict tests and migrate the retained-record test in `tests/agent/test_http_lifecycle_integration.py` (companion) | Pending | — | — |  |
| 3 | Delete `get_process_snapshot` and the `asdict` import in `scripts/agent/http_lifecycle.py` | Pending | — | — |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — |  |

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
- **Requirement ID**: `REQ-004`, `REQ-005` (migrate tests, then delete the dict accessor)
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095035_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101148
- **Related target files**: `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`
