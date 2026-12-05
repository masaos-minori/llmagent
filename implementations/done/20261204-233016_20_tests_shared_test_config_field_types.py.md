## Goal

Carry out the frozen row 20 change on `tests/shared/test_config_field_types.py` (Modify): Replace the `memory_max_pinned` `strict_int` case with a retained key.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 20): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3: `tests/shared/test_config_field_types.py:110` uses the retired key as a `strict_int` case.
- Recorded at this cycle: this is the only retired-key reference in the file (one, not the scan-counted plural). The path
  string was re-pointed at `memory.memory_fts_limit`, a retained memory-section key whose rule is `RULE_INT`, so the case
  still exercises the same bool rejection inside the memory section.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/shared/test_config_field_types.py`

### Procedure
- Replace the `memory_max_pinned` `strict_int` case with a retained key.
- Apply the change at `tests/shared/test_config_field_types.py:110`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `tests/shared/test_config_field_types.py:110` uses the retired key as a `strict_int` case.
- Related Tests (frozen row 20): `tests/shared/test_config_field_types.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_regression_jsonl_config.py tests/shared/test_config_field_types.py tests/test_production_isolation.py tests/agent/commands/test_agent_cmd_config.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/shared/test_config_field_types.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-094046 | 20261205-094046 | Verified at source before edit: the single retired-key reference at :110 was the bool-rejection path string; re-pointed at memory.memory_fts_limit, a retained memory-section key with the RULE_INT type rule, so the case still tests the same path inside the memory section. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-094046 | 20261205-094046 | No test was added: the procedure replaces one case path. Run of this file: 124 passed, unchanged from before the edit. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-094046 | 20261205-094046 | Changed file: tests/shared/test_config_field_types.py. ruff format/check clean; mypy gate scope is scripts/, tests/eventbus and tools, so this file is outside it. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-094046 | 20261205-094046 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/shared/test_config_field_types.py`
