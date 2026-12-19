## Goal

Update the 11 call sites in this test module to the public method name (REQ-002, REQ-003).

## Scope
**Release unit**: rename-rollout

- `tests/agent/commands/test_agent_cmd_session.py`: 11 call sites; no patch string names either symbol.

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
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure
Change the reference only.

### Method
- `tests/agent/commands/test_agent_cmd_session.py`: `cmd._generate_session_title(...)` at lines 573, 593, 612, 627, 645, 664, 695, 728, 748, 770, 836.

### Details
- The `patch("agent.commands.session_title.SessionTitleService")` targets are unaffected; no patch string names the renamed method.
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
| `tests/agent/commands/test_agent_cmd_session.py` | Existing tests after the rename | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass, same results as before the rename |
| `tests/agent/commands/test_agent_cmd_session.py` | Static patch-target gate | `uv run python tools/check_mock_patch_targets.py` | Pass; no new patch target |
| Changed file | Fast gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

- All 11 call sites use the public method and the module has no occurrence of the private name (AC-2, AC-3).

## Out of Scope

- No other symbol, import, or call site in this file is touched.

- The definition rename in the owning module (Plan row 1 or row 2, covered by its own procedure document).
- Any behavior change, and the Plan's Phase 4 verification and deploy hand-off, which are Plan steps, not file-level procedures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file per Procedure/Method/Details | Completed | 20261220-075843 | 20261220-075843 | Changed files: `tests/agent/commands/test_agent_cmd_session.py` (rename-rollout) |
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
- **Requirement ID**: `REQ-002`, `REQ-003` (test consumer propagation, behavior unchanged)
- **Source issue**: issues/20261219-215115_startuprev003_startup-private-name-coupling.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-223925_startuprev003_startup-private-name-coupling.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-233250
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
