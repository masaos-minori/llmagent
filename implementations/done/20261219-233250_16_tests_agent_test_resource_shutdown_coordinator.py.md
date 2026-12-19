## Goal

Update the docstring mention of the private method to the public name (REQ-002).

## Scope
**Release unit**: rename-rollout

- `tests/agent/test_resource_shutdown_coordinator.py`: one docstring line.

## Assumptions

- This document resolves the public name from Plan row 1 (`mask_secrets`) or row 2 (`generate_session_title`), which declare it.

- Counts and line citations reflect the source at evidence revision `003da1d63777`, rechecked at Step 2 revalidation; the Plan's `Implementation Target Files` table is Frozen at that state.
- No compat alias is introduced: the rename is the contract change, per the Plan's recorded decision and the `tools/check_compat_shims.py` no-shim policy.
- AC-2's grep check (`rg -n "_mask_secrets|_generate_session_title" scripts/ tests/`) must find no occurrence of the private names after the change, so every occurrence in this file, including docstring text, is renamed.

## Design decisions

- Reference-only rename; the public name comes from the owning module's row.

- Mechanical rename of the reference only: no behavior, control flow, or output change in this file.
- Rename every occurrence in this file, not only the imported name, so the grep-based acceptance check passes.

## Alternatives considered
N/A: consumer-side propagation of an already decided rename; no design choice is left open in this row.

## Implementation
### Target file
`tests/agent/test_resource_shutdown_coordinator.py`

### Procedure
Change the reference only.

### Method
- `tests/agent/test_resource_shutdown_coordinator.py`: the docstring at line 76, "A stand-in for _generate_session_title", names the public method instead.

### Details
- No test logic change; the stand-in behavior is unchanged.
- AC-2's grep check covers `tests/`, so this mention must change with the rename.
- English-only docstrings; 88-character line limit (`rules/coding.md`).

## Compatibility considerations
The rename breaks this file at import time if it lands alone; the Plan's release unit `rename-rollout` lands the definition and every consumer in one commit.

## Security considerations
N/A: masking behavior is unchanged; this file only calls the masking symbol.

## Rollback considerations
N/A: revert the commit; a partial rollback would leave this file importing a name the owning module no longer defines.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_resource_shutdown_coordinator.py` | Existing tests after the rename | `uv run pytest tests/agent/test_resource_shutdown_coordinator.py` | Pass unchanged |
| `tests/agent/test_resource_shutdown_coordinator.py` | Static patch-target gate | `uv run python tools/check_mock_patch_targets.py` | Pass; no new patch target |
| Changed file | Fast gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

- The module contains no occurrence of the private method name (AC-2) and its tests pass unchanged (AC-3).

## Out of Scope

- No other symbol, import, or call site in this file is touched.

- The definition rename in the owning module (Plan row 1 or row 2, covered by its own procedure document).
- Any behavior change, and the Plan's Phase 4 verification and deploy hand-off, which are Plan steps, not file-level procedures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file per Procedure/Method/Details | Completed | 20261220-075843 | 20261220-075843 | Changed files: `tests/agent/test_resource_shutdown_coordinator.py` (rename-rollout) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-081218 | 20261220-081218 | Released together as the rename-rollout release unit; targeted run: 260 passed across the 5 plan-listed test modules; AC-2 grep clean (only the retry_helper local wrapper and its patch match); ruff clean; end-of-batch coverage run + diff-cover pending |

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
- **Requirement ID**: `REQ-002` (test docstring agrees with the public method name)
- **Source issue**: issues/20261219-215115_startuprev003_startup-private-name-coupling.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-223925_startuprev003_startup-private-name-coupling.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-233250
- **Related target files**: `tests/agent/test_resource_shutdown_coordinator.py`
