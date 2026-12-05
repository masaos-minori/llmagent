## Goal

Carry out the frozen row 16 change on `tests/agent/test_config_dataclasses.py` (Modify): Drop the retired-key fields from the pinned `MemoryConfig` field set.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 16): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 17 retired-key and legacy references.
- Corrected at this cycle: at edit time the file held 10 references, in four retired-key cases: the JSONL-directory
  cross-field case, the two zero-value cases for the retired int fields, and the default-and-one case for the pin limit.
  All four were removed. The procedure's "pinned MemoryConfig field set" does not exist in this file: the only dataclass
  field-set pin is the AgentConfig one, which names no retired key, so no field-set assertion was changed.
- Added at row 11's cycle: the JSONL-directory cross-field case is one of those references and was dropped here, because the cross-field validator it exercised (the retired-key JSONL-directory check and the wrapper that only called it) was removed with the `memory_jsonl_dir` field by the caller decision recorded at row 11's cycle. That cycle also removed the dataclass post-init calls to the two retired-key validators and their imports, which this plan row does not cite but which name fields this row deletes.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/test_config_dataclasses.py`

### Procedure
- Drop the retired-key fields from the pinned `MemoryConfig` field set.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 17 retired-key and legacy references.
- Related Tests (frozen row 16): `tests/agent/test_config_dataclasses.py`.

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

- `tests/agent/test_config_dataclasses.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-092647 | 20261205-092647 | Verified at source before edit: 10 references in four retired-key cases (the JSONL-directory cross-field case, the two zero-value cases, the default-and-one case), all removed; the recorded count of 17 does not reproduce, and the procedure phrase about a pinned MemoryConfig field set does not exist in this file. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-092647 | 20261205-092647 | This row is the test file itself: the four retired-key cases were deleted, no new case was added, and the retained fixtures and validator-table cases are unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-092647 | 20261205-092647 | Run of this file: 103 passed. Validation plan run: 5 failed, 423 passed, 1 collection error, attributable to plan rows 21 and 91 and the import chain of rows 32 and 43. ruff format/check clean; mypy gate scope excludes tests/agent, and the direct run on this file shows 16 issues that are pre-existing (21 at HEAD). Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-092647 | 20261205-092647 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/agent/test_config_dataclasses.py`
