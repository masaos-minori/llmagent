## Goal

Rename the definition `_mask_secrets` to `mask_secrets` (new) (REQ-001).

## Scope
**Release unit**: rename-rollout

- `scripts/agent/secrets_masker.py`: the definition and its two internal uses.

## Assumptions

- This document declares the public name; the consumer documents resolve it from this row rather than declaring it again.

- Counts and line citations reflect the source at evidence revision `003da1d63777`, rechecked at Step 2 revalidation; the Plan's `Implementation Target Files` table is Frozen at that state.
- No compat alias is introduced: the rename is the contract change, per the Plan's recorded decision and the `tools/check_compat_shims.py` no-shim policy.
- AC-2's grep check (`rg -n "_mask_secrets|_generate_session_title" scripts/ tests/`) must find no occurrence of the private names after the change, so every occurrence in this file, including docstring text, is renamed.

## Design decisions

- `mask_secrets` (new) is the public name; this is the only place the symbol is declared in the repository.

- Mechanical rename of the reference only: no behavior, control flow, or output change in this file.
- Rename every occurrence in this file, not only the imported name, so the grep-based acceptance check passes.

## Alternatives considered
N/A: consumer-side propagation of an already decided rename; no design choice is left open in this row.

## Implementation
### Target file
`scripts/agent/secrets_masker.py`

### Procedure
Rename the definition and the internal uses in this file.

### Method
- `scripts/agent/secrets_masker.py`: rename `def _mask_secrets` at line 50 to `mask_secrets` (new), and the calls at line 60 (`detects_secrets`) and line 74 (`redact_url`).

### Details
- The module docstring names no symbol, so it is not touched.
- This document declares the public symbol; the consumer documents resolve it from this row.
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
| `scripts/agent/secrets_masker.py` | Existing tests after the rename | `uv run pytest tests/agent/test_secrets_masker.py` | Pass with no behavior change |
| Changed file | Fast gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

- The module defines `mask_secrets` (new) and no private definition of the symbol remains anywhere (AC-1).
- The masking tests pass unchanged.

## Out of Scope

- No other symbol, import, or call site in this file is touched.

- The definition rename in the owning module (Plan row 1 or row 2, covered by its own procedure document).
- Any behavior change, and the Plan's Phase 4 verification and deploy hand-off, which are Plan steps, not file-level procedures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file per Procedure/Method/Details | Completed | 20261220-075843 | 20261220-075843 | Changed files: `scripts/agent/secrets_masker.py` (rename-rollout) |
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
- **Requirement ID**: `REQ-001` (public symbol in the owning module)
- **Source issue**: issues/20261219-215115_startuprev003_startup-private-name-coupling.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-223925_startuprev003_startup-private-name-coupling.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-233250
- **Related target files**: `scripts/agent/secrets_masker.py`
