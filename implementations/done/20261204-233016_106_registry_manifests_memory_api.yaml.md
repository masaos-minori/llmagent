## Goal

Carry out the frozen row 106 change on `registry/manifests/memory_api.yaml` (Modify): Remove the manifest entries of the deleted modules.

## Scope
**Release unit**: generated-reference boundary

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 106): Modify. Requirement: REQ-013 (the symbol manifest inventory). Acceptance criterion: AC-13.

## Assumptions

- Verified at the current source: Step 3 predictable fallout check: the manifest lists 80 files, so a module deletion drifts `generate_reference_table.py --check`; amem009 owns the generated block itself.
- Corrected this cycle: the manifest lists 80 entries over 23 source files, not 80 files. 28 entries name symbols this plan removes: 15 from the six deleted memory module files, 13 symbol-level entries inside retained memory files. No entry is added, so the entry set only shrinks.
- Verified at HEAD: the manifest-vs-source direction is clean for `memory_api` once the entries are removed, so the remaining `--check` drift is the generated block (`docs/23_agent/agent_11_04_memory-module-reference-generated.md`), which amem009 owns; the gate stays red as this document's Compatibility section states.
- Deviation from the Validation plan: `--manifests` writes every manifest and re-renders the guarded docs, which would cross into amem009's row, so this row writes only `registry/manifests/memory_api.yaml` through `build_manifest` and `write_manifest` from `tools/_contract_manifests.py`.
- Plan gap (unplanned consumers handled in this cycle): `registry/manifests/agent_api.yaml` and `registry/manifests/config_ownership.yaml` have no plan rows and were stale for symbols this plan removed — 10 `agent_api` entries (the deleted command modules and handlers from rows 74-79, the removed command enum from row 79, the two removed validators from rows 10-14) plus the `PromptSetup` summary changed by the `scripts/agent/startup_prompt_setup.py` row, and 2 `config_ownership` entries for the two removed configuration fields. Both files are written in this cycle, so the remaining gate drift is documentation only.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-172450 | 20261205-172450 |  '80 files' corrected to 80 entries over 23 source files; 28 entries name removed symbols (15 from the six deleted memory module files, 13 symbol-level in retained files). Written through build_manifest/write_manifest because --manifests also re-renders the guarded docs, which is amem009's row. Plan gap handled here: agent_api.yaml and config_ownership.yaml have no rows and were stale for symbols this plan removed (10 and 2 entries), written in this cycle |
| 2 | Add or update tests per Validation plan | Completed | 20261205-172450 | 20261205-172450 |  no test change - the companion test is tests/tools/test_generate_reference_table.py (frozen row 106); 2 failed 31 passed, the failures are the live generated-block drift (amem009) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-172450 | 20261205-172450 | manifest-vs-source is clean for all three manifests; the remaining --check drift is the three generated documentation blocks (agent_13, agent_14, agent_11_04), recorded as the amem009 gate red state  generated-reference boundary end run: the manifest direction is clean for all three manifests; --check still reports the three generated documentation blocks (agent_13, agent_14, agent_11_04), which amem009 owns. The end-of-unit full suite for the same cutover is 7 failed 17537 passed 4 skipped, 6 amem009 documentation-scope cases plus one concurrency case that passes in isolation, diff-cover 97 percent (fail-under 90 passes) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-172450 | 20261205-172450 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
