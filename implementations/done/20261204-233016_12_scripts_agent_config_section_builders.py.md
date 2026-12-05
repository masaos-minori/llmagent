## Goal

Carry out the frozen row 12 change on `scripts/agent/config_section_builders.py` (Modify): Remove the reads of the retired keys.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 12): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-02, AC-04.

## Assumptions

- Verified at the current source: Step 3: `:256` reads `memory_jsonl_dir`; `_build_memory_config` maps each retired key to a field.
- Corrected at this cycle: the citation names only `:256`; the two other reads are at `:277` (`memory_retention_days`) and `:278` (`memory_max_pinned`), and the `_build_model` keyword lines that pass the local values are at `:317`, `:326`, `:327`. The reads and the keyword lines are removed together, otherwise the builder passes a keyword the dataclass no longer has.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- The retired keys are refused by config validation rather than defaulted, so the rejected-key test asserts refusal after the change instead of acceptance.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/config_section_builders.py`

### Procedure
- Remove the reads of the retired keys.
- Apply the change at `scripts/agent/config_section_builders.py:256`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:256` reads `memory_jsonl_dir`; `_build_memory_config` maps each retired key to a field.
- Companion test coverage: `tests/agent/test_config_builders.py`.

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: Drop the retired-key builder assertions (frozen row 17, Modify).
  - Validation: `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_regression_jsonl_config.py tests/shared/test_config_field_types.py tests/test_production_isolation.py tests/agent/commands/test_agent_cmd_config.py`, plus `uv run pytest tests/agent/test_config_builders.py -q`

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

- `scripts/agent/config_section_builders.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-04 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-085605 | 20261205-085605 | Verified at source before edit: reads at :256, :277, :278 and the _build_model keyword lines at :317, :326, :327 removed together; the plan citation named only :256, so the citation is recorded as incomplete. Retained memory keys and their defaults are unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-085605 | 20261205-085605 | Companion `tests/agent/test_config_builders.py` (plan row 17, Modify; row 17 has no procedure doc so its work is done in this cycle): retired-key entries in _MEMORY_DEFAULTS and the overrides dict, the jsonl_dir assertion, the two memory_retention_days rejection cases, the empty-string default case entry and assertion, and the two memory_max_pinned type-rule cases removed. No retired reference remains in the file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-085605 | 20261205-085605 | Changed files: scripts/agent/config_section_builders.py, tests/agent/test_config_builders.py. ruff format/check, mypy clean on both; bandit no findings. Companion run 25 failed, 89 passed: all failures are the field-registry validator reading a field removed by plan row 11 (config_validators.py:336), repaired by plan rows 13 and 14. Gates pass. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-085605 | 20261205-085605 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`
