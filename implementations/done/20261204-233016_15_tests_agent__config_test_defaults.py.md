## Goal

Carry out the frozen row 15 change on `tests/agent/_config_test_defaults.py` (Modify): Remove the retired-key defaults from the shared config test fixture.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 15): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 classifies this fixture as Rewrite for the retired keys.
- Corrected at this cycle: `memory_jsonl_dir` is not present in this fixture, so this row removes two entries
  (`memory_retention_days` at `:167`, `memory_max_pinned` at `:168`), not three, and the file has no assertion to rewrite.
- Plan gap recorded at this cycle (caller decision, 2026-12-05): `scripts/agent/commands/cmd_config_display.py` printed the
  retired key although the plan classifies that file as `not affected`, and `scripts/agent/commands/cmd_config_stats.py`
  imported a builder from the file plan row 75 deletes; neither file has a plan row, so the print pair and the aggregate
  Memory rows were removed there and the change is recorded in the failure log rather than as a row of this plan.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/_config_test_defaults.py`

### Procedure
- Remove the retired-key defaults from the shared config test fixture.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 classifies this fixture as Rewrite for the retired keys.
- Related Tests (frozen row 15): `tests/agent/test_config_dataclasses.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/_config_test_defaults.py -q`.
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_regression_jsonl_config.py tests/shared/test_config_field_types.py tests/test_production_isolation.py tests/agent/commands/test_agent_cmd_config.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/_config_test_defaults.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-092233 | 20261205-092233 | Verified at source before edit: the fixture had two retired-key entries (:167, :168); memory_jsonl_dir was absent, so the row removes two entries. No assertion in this file reads the retired shape. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-092233 | 20261205-092233 | This file is a shared fixture module with no tests, so the run collected 0 items. Dependent coverage comes from the Validation plan files; after the edit tests/agent/test_config_builders.py, tests/agent/test_removed_config_keys_rejected.py and tests/shared/test_config_field_types.py are green. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-092233 | 20261205-092233 | Changed file: tests/agent/_config_test_defaults.py. ruff format/check clean, mypy clean on this file, bandit not run (test fixture, outside the `scripts/` scope). Validation plan run: 10 failed, 422 passed, 1 collection error, attributed to plan rows 16, 21, 91 and the import chain of rows 32/43. Two out-of-plan files (cmd_config_display.py, cmd_config_stats.py) were changed under the caller decision recorded in the failure log. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-092233 | 20261205-092233 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/agent/_config_test_defaults.py`
