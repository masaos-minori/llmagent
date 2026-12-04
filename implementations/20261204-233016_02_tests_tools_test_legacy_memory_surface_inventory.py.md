## Goal

Carry out the frozen row 2 change on `tests/tools/test_legacy_memory_surface_inventory.py` (Delete): The fence test deletes itself in the same commit as the four layers it enumerates; its own docstring states this.

## Scope
**Release unit**: DDL fence commit

Phase 1 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 2): Delete. Requirement: REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-09.

## Assumptions

- Verified at the current source: Step 2: the four enumerations assert presence, not absence, and the file states it is not INV-22 Agent-half evidence.
- Confirmed at HEAD: the four enumerations assert presence only, and the file states it is not INV-22 Agent-half evidence; the fence test self-deletes in the same commit as rows 1, 15-19, 30, 33.
- The cutover gate is a prerequisite, not a permission: INV-20 is `Not verified` and INV-21, INV-22 (Agent half) are `Partial`, so the caller-rewiring rows of this Plan are in scope and the gate is satisfied by the implementation cycle.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

Keep the fence test and invert its assertions: rejected, because its own docstring states it is deleted in the same commit as the four layers it enumerates.

## Implementation
### Target file
`tests/tools/test_legacy_memory_surface_inventory.py`

### Procedure
- The fence test deletes itself in the same commit as the four layers it enumerates; its own docstring states this.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: the four enumerations assert presence, not absence, and the file states it is not INV-22 Agent-half evidence.
- Related Tests (frozen row 2): `tests/tools/test_legacy_memory_surface_inventory.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

Revert the fence commit as a unit; the shape fingerprint change also requires the operator's Session DB to be restored, which is why the unit is atomic.

## Validation plan

- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py -q`.
- `uv run pytest tests/tools` after the fence test is deleted; the replacement scan test is row 107.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/tools/test_legacy_memory_surface_inventory.py` contains no reference to the retired names this row is responsible for, and AC-09 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The operator archive-and-recreate hand-off (UNK-02) and the generated documentation block owned by amem009.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Pending | — | — |  |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/tools/test_legacy_memory_surface_inventory.py`
