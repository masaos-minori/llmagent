## Goal

Carry out the frozen row 13 change on `scripts/agent/services/config_validators.py` (Modify): Remove the validators for the retired keys.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 13): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3: `:332` validates `memory_retention_days`, `:399` validates `memory_max_pinned`.
- Plan gap recorded at this cycle: the two functions are entries of `registry/manifests/agent_api.yaml` (`:1108-1109`, `:1139-1140`) and `registry/manifests/config_ownership.yaml` (`:165`, `:169`), and neither file has a row in the plan's target table, so `generate_reference_table.py --check` reports drift after this row. The plan assigns the regenerated block to amem009 (`plans/.../amem008` Assumptions, line 613: the generated block is never hand-edited), so no manifest or docs file is written in this cycle; the gate failure is recorded as the expected generated-reference boundary state.

## Design decisions

- The retired keys are refused by config validation rather than defaulted, so the rejected-key test asserts refusal after the change instead of acceptance.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/services/config_validators.py`

### Procedure
- Remove the validators for the retired keys.
- Apply the change at `scripts/agent/services/config_validators.py:332`, `scripts/agent/services/config_validators.py:399`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:332` validates `memory_retention_days`, `:399` validates `memory_max_pinned`.
- Related Tests (frozen row 13): `tests/agent/test_config_dataclasses.py`.

## Compatibility considerations

`config/agent.toml` is copied by the existing `deploy/deploy.sh:152` line, which needs no change; the retired keys must stay out of any instruction file read by the docs gates.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_regression_jsonl_config.py tests/shared/test_config_field_types.py tests/test_production_isolation.py tests/agent/commands/test_agent_cmd_config.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/services/config_validators.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-085822 | 20261205-085822 | Verified at source before edit: the two functions at :332-338 and :399-405 removed; `validate_diagnostics_retention_days` (a retained, different field) and the other memory validators unchanged. Module docstring claims re-read: no stale claim found. Plan gap recorded: the functions are manifest entries in agent_api.yaml and config_ownership.yaml, which have no plan row and are amem009 regenerated blocks. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-085822 | 20261205-085822 | No test change in this cycle: the related test tests/agent/test_config_dataclasses.py is plan row 16 with its own procedure document, and the retired-key builder cases in tests/agent/test_config_builders.py were removed at plan row 17 inside the cycle of plan row 12. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-085822 | 20261205-085822 | Changed file: scripts/agent/services/config_validators.py. ruff format/check, mypy clean, bandit no findings. Recorded red states: config_field_registry.py:57-58 cannot import the removed validators, so tests/agent/test_config_dataclasses.py is a collection ImportError until plan row 14; generate_reference_table.py --check reports agent_api.yaml drift (2 failed in tests/tools/test_generate_reference_table.py, 31 passed) for the amem009 generated-reference boundary. Gates otherwise pass. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-085822 | 20261205-085822 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/services/config_validators.py`
