## Goal

Carry out the frozen row 21 change on `tests/test_production_isolation.py` (Modify): Remove the `memory_jsonl_dir` production-path assertion.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 21): Modify. Requirement: REQ-002 (JSONL storage and its configuration key). Acceptance criterion: AC-02.

## Assumptions

- Verified at the current source: Step 3: `tests/test_production_isolation.py:52` asserts the retired key.
- Recorded at this cycle: the assertion reads the loaded `config/agent.toml` copy, so it fails with KeyError now that plan
  row 10 removed the key; the line was deleted. The retained path assertions in the same test (the four DB path keys behind
  `checked >= 2` and `sqlite_vec_so`) are unchanged. This file is the only assertion owner for the retired key: the plan's
  other consumer, `tests/agent/test_regression_jsonl_config.py`, is deferred to after its dependency rows.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/test_production_isolation.py`

### Procedure
- Remove the `memory_jsonl_dir` production-path assertion.
- Apply the change at `tests/test_production_isolation.py:52`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `tests/test_production_isolation.py:52` asserts the retired key.
- Related Tests (frozen row 21): `tests/test_production_isolation.py`.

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

- `tests/test_production_isolation.py` contains no reference to the retired names this row is responsible for, and AC-02 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-094152 | 20261205-094152 | Verified at source before edit: the retired-key assertion at :52 read the loaded config copy and failed with KeyError after plan row 10; the line was deleted. Retained path assertions unchanged. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-094152 | 20261205-094152 | No test was added: this row removes one assertion. Run of this file: 21 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-094152 | 20261205-094152 | Changed file: tests/test_production_isolation.py. ruff format/check clean; the file is outside the mypy gate scope (scripts/, tests/eventbus, tools). Validation plan run: 4 failed, 431 passed, 1 collection error, attributable to plan row 91 (own procedure document) and the deferred row 19. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-094152 | 20261205-094152 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/test_production_isolation.py`
