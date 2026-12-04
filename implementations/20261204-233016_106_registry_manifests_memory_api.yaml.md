## Goal

Carry out the frozen row 106 change on `registry/manifests/memory_api.yaml` (Modify): Remove the manifest entries of the deleted modules.

## Scope
**Release unit**: generated-reference boundary

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 106): Modify. Requirement: REQ-013 (the symbol manifest inventory). Acceptance criterion: AC-13.

## Assumptions

- Verified at the current source: Step 3 predictable fallout check: the manifest lists 80 files, so a module deletion drifts `generate_reference_table.py --check`; amem009 owns the generated block itself.

## Design decisions

- Only the manifest entries change; the guarded documentation block is amem009's row, so this document does not write the generated block.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`registry/manifests/memory_api.yaml`

### Procedure
- Remove the manifest entries of the deleted modules.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 predictable fallout check: the manifest lists 80 files, so a module deletion drifts `generate_reference_table.py --check`; amem009 owns the generated block itself.
- Related Tests (frozen row 106): `tests/tools/test_generate_reference_table.py`.

## Compatibility considerations

The generated reference block is regenerated only by `tools/generate_reference_table.py` and stays amem009's row, so the manifest change alone leaves a recorded drift until that cycle lands.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The unit must be reverted together with amem009's regeneration, otherwise the generated-block check reports drift again.

## Validation plan

- `uv run python tools/generate_reference_table.py --manifests` then `uv run python tools/generate_reference_table.py --check`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `registry/manifests/memory_api.yaml` contains no reference to the retired names this row is responsible for, and AC-13 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The guarded documentation block, which is amem009's row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — |  |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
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
- **Requirement ID**: REQ-013 (the symbol manifest inventory)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `registry/manifests/memory_api.yaml`
