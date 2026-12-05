## Goal

Carry out the frozen row 91 change on `tests/agent/commands/test_agent_cmd_config.py` (Modify): Remove the retired-key display assertion.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 91): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-04, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 9 measured references, including the display of `memory_jsonl_dir`.
- Verified at HEAD: 23 memory references remain, in five places — the `MemoryStatus` import (`:19`), the `_make_ctx` fixture lines that named the memory slot row 58 removed (`:67-70`), the aggregate-rows constants and helpers (`:218-260`), the four `TestStatsAggregateMemoryRows` cases, the retired-key fixture line and the `test_memory_jsonl_dir_prints_as_logical_identifier` case. The aggregate display half was removed in the earlier cycle recorded in the member 15 note of `failure_log.md`, so the whole aggregate block here has no producer and is removed; the retained `ctx.stats.stat_memory_consistency_failures = 0` fixture line and the retained `TestPrintMemorySettings` cases are kept. `types.SimpleNamespace` became unused with the block and is dropped.
- Coverage note: the retained `Memory inconsist.` display row and the `StatsViewModel` memory fields have no test consumer, at master or here.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_config.py`

### Procedure
- Remove the retired-key display assertion.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 9 measured references, including the display of `memory_jsonl_dir`.
- Related Tests (frozen row 91): `tests/agent/commands/test_agent_cmd_config.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_config.py -q`.
- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/commands/test_agent_cmd_config.py` contains no reference to the retired names this row is responsible for, and AC-04, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-164338 | 20261205-164338 |  retired-key display assertion removed (test_memory_jsonl_dir_prints_as_logical_identifier, the last case in the file, plus its retired fixture line at :355). Rewrote the retired-shape block: TestStatsAggregateMemoryRows and its helpers/constants (:218-260) have no producer after the aggregate display half was removed in the member 15 cycle, so the block is deleted; the _make_ctx memory fixture lines :67-70 named the slot row 58 removed and are dropped; types.SimpleNamespace became unused and is removed. Retained: the stat_memory_consistency_failures fixture line, TestPrintMemorySettings, the other fixtures |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-164338 | 20261205-164338 |  no separate companion test - this file is its own companion (frozen row 91) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-164338 | 20261205-164338 | tests/agent/commands/test_agent_cmd_config.py 50 passed (5 cases removed). tests/agent/commands 390 passed, 1 failed, 1 error; the failure is the amem009 documentation table case, the error is row 92. Gates clean except the recorded amem009 generate_reference_table --check drift. Coverage note: the retained Memory inconsist. display row and StatsViewModel memory fields have no test consumer unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-164338 | 20261205-164338 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/commands/test_agent_cmd_config.py`
