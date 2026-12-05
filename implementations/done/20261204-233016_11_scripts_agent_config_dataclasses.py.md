## Goal

Carry out the frozen row 11 change on `scripts/agent/config_dataclasses.py` (Modify): Remove the `MemoryConfig` fields of the retired keys.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 11): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3: `:252` holds `memory_max_pinned` (`memory_jsonl_dir` at `:235`, `memory_retention_days` at `:250`); the dataclass is pinned by its test.
- Corrected this cycle: the recorded `:232` does not reproduce; `memory_max_pinned` is at `:252`, `memory_jsonl_dir` at `:235` and `memory_retention_days` at `:250`.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).
- Corrected at this cycle: the row cites only the three fields, but this same file also names them in the validator imports (the `validate_memory_max_pinned` and `validate_memory_retention_days` aliases), in the `MemoryConfig.__post_init__` calls that invoked them, and in the `AgentConfig` cross-field check for the JSONL directory, which was reached only through a wrapper that called nothing else. Decided by the caller at this cycle: the check, the wrapper, its call and the two imports are removed with the fields, because the file cannot remain consistent when the values they read no longer exist, and the `__post_init__` docstring is reworded because the cross-field sentence named only the removed check. No plan row owns them, so the plan gap is recorded in the failure log; the companion assertions are plan row 16's own procedure document.

## Design decisions

- The retired keys are refused by config validation rather than defaulted, so the rejected-key test asserts refusal after the change instead of acceptance.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
- Remove the `MemoryConfig` fields of the retired keys.
- Apply the change at `scripts/agent/config_dataclasses.py:252`, `scripts/agent/config_dataclasses.py:235`, `scripts/agent/config_dataclasses.py:250`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:252` holds `memory_max_pinned` (`memory_jsonl_dir` at `:235`, `memory_retention_days` at `:250`); the dataclass is pinned by its test.
- Related Tests (frozen row 11): `tests/agent/test_config_dataclasses.py`.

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

- `scripts/agent/config_dataclasses.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-085416 | 20261205-085416 | Verified at source before edit: fields at :235 (memory_jsonl_dir), :250 (memory_retention_days), :252 (memory_max_pinned), with their comments, removed. Plan gap decided by the caller at this cycle: the same file also named the fields in the two validator import aliases, in the MemoryConfig post-init calls, and in the AgentConfig cross-field check for the JSONL directory reached only through a wrapper that called nothing else; all were removed, and the post-init docstring reworded, because the file cannot stay consistent with fields that no longer exist. Recorded in the failure log. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-085416 | 20261205-085416 | Companion `tests/agent/test_config_dataclasses.py` is plan row 16 with its own procedure document, so no test change is made in this cycle; the assumption there records that the cross-field case at :318-325 must be dropped with the validator. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-085416 | 20261205-085416 | Changed file: scripts/agent/config_dataclasses.py. ruff format/check, mypy clean on this member file; bandit no findings. Companion run: 4 failed, 103 passed; every failure names a removed field and is repaired by plan row 16. `run_validation_gates.py` fast mode: all gates pass. Before the citation was reworded the stale-reference check reported the removed wrapper symbol as symbol_missing; the archived form describes the removal without citing a live symbol, and the check now passes for this document. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-085416 | 20261205-085416 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/config_dataclasses.py`
