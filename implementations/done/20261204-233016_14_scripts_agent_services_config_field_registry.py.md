## Goal

Carry out the frozen row 14 change on `scripts/agent/services/config_field_registry.py` (Modify): Remove the retired-key entries from `CONFIG_FIELD_REGISTRY`.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 14): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3: `:57`, `:58` import the retired-key validators; `:287-290` and `:294` are the two entries (`memory_retention_days`, `memory_max_pinned`); `memory_jsonl_dir` has no entry.
- Corrected this cycle: the recorded `:43`, `:250` do not reproduce; the validator imports are at `:57`, `:58` and the entries at `:287-290`, `:294`. `memory_jsonl_dir` has no registry entry, so this row removes two entries, not three.

## Design decisions

- The retired keys are refused by config validation rather than defaulted, so the rejected-key test asserts refusal after the change instead of acceptance.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure
- Remove the retired-key entries from `CONFIG_FIELD_REGISTRY`.
- Apply the change at `scripts/agent/services/config_field_registry.py:57`, `scripts/agent/services/config_field_registry.py:58`, `scripts/agent/services/config_field_registry.py:287-290`, `scripts/agent/services/config_field_registry.py:294`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:57`, `:58` import the retired-key validators; `:287-290` and `:294` are the two entries (`memory_retention_days`, `memory_max_pinned`); `memory_jsonl_dir` has no entry.
- Companion test coverage: `tests/agent/services/test_config_reload_parity.py`.

### Companion test files
- `tests/agent/services/test_config_reload_parity.py`
  - Procedure: Remove the retired-key parity cases (frozen row 93, Modify).
  - Validation: `uv run pytest tests/agent/commands`, plus `uv run pytest tests/agent/services/test_config_reload_parity.py -q`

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

- `scripts/agent/services/config_field_registry.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-090421 | 20261205-090421 | Verified at source before edit: the two validator imports and the two CONFIG_FIELD_REGISTRY entries removed; memory_jsonl_dir has no registry entry, so this row removes two entries, not three. The corrected citation matches the source at edit time. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-090421 | 20261205-090421 | Companion tests/agent/services/test_config_reload_parity.py (plan row 93, Modify; no procedure doc, so its work is done in this cycle): the retired-key accepted-value cases, type-rule cases and the _MEMORY_LIVE fixture entries removed. No retired reference remains in that file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-090421 | 20261205-090421 | Changed files: scripts/agent/services/config_field_registry.py, tests/agent/services/test_config_reload_parity.py. ruff format/check, mypy clean on both; bandit no findings. Companion run: 207 passed. Validation plan run: 66 failed, 366 passed, 1 collection error, all attributable to pending plan rows 15, 16, 18, 20, 21 (the shared config fixture still carries the retired keys) and rows 32/43 (the prune_old_memories import chain). Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-090421 | 20261205-090421 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/services/config_field_registry.py`, `tests/agent/services/test_config_reload_parity.py`
