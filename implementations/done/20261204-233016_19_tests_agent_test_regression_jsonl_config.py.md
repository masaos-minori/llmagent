## Goal

Carry out the frozen row 19 change on `tests/agent/test_regression_jsonl_config.py` (Modify): Rewrite the JSONL-config regression, which pins `memory_jsonl_dir`.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 19): Modify. Requirement: REQ-002 (JSONL storage and its configuration key). Acceptance criterion: AC-02.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 31 references; amem001 classifies it as Rewrite.
- Corrected this cycle: the count does not reproduce — 46 lines carry the retired references at master and at HEAD, in nine cases.
  The Rewrite classification is what the deferral made impossible, not what the row can do now.
- Recorded at this cycle: nine cases, of which seven import `JsonlMemoryStore` (plan row 22), `MemoryType` (row 33),
  `JsonlFormatError` (row 31) and `MemoryEntry` (row 34), all removed by rows later than this one, so this file is a
  collection ImportError through `scripts/agent/memory/__init__.py` -> `store.py` -> `db.maintenance.prune_old_memories`
  (rows 32 and 43). The two remaining cases call the post-init JSONL-directory check that plan row 11 removed under the
  caller decision recorded in the failure log. Caller decision 2026-12-05: this rewrite runs after rows 22, 31, 33 and 34
  complete, so the file is not rewritten now.
- Verified at HEAD when the deferral lifted: the file is a collection ImportError, and all nine cases have no producer — the
  seven read the JSONL store, the retired exception, the retired type, and the retired entry DTO (rows 22, 31, 33, 34), the two
  factory-and-path cases read the retired JSONL path resolver (row 30) and the store class, and the two config cases call the
  post-init directory check that row 11 removed while asserting the retired configuration key that row 2 removed. Nothing in the
  file reads a retained producer, so no case carries unique coverage to re-point.
- Corrected this cycle: the frozen Modify responsibility cannot be carried out as a rewrite, because the rewritten subject does
  not exist. The file is removed as a whole, following the rows 22-25 precedent for a test whose subject is deleted.
- Accepted `detect_stale_references` finding for this row: `source_missing` for its own target, which is deleted by the row.
- Plan gap (handled in this cycle): `tools/test_taxonomy_baseline.txt:115` keeps an entry for the deleted file. The taxonomy gate
  reports no findings for a baseline entry whose module is gone, and the earlier whole-file test deletions of this plan left the
  baseline untouched, so the entry stays as a historical record.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/test_regression_jsonl_config.py`

### Procedure
- Rewrite the JSONL-config regression, which pins `memory_jsonl_dir`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 31 references; amem001 classifies it as Rewrite.
- Related Tests (frozen row 19): `tests/agent/test_regression_jsonl_config.py`.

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

- `tests/agent/test_regression_jsonl_config.py` contains no reference to the retired names this row is responsible for, and AC-02 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-174110 | 20261205-174110 |  deferral lifted - rows 22, 30, 31, 33, 34, 11 and 2 are complete and all nine cases have no producer, so the frozen Modify cannot be a rewrite and the file is removed as a whole per the rows 22-25 precedent. Count corrected: 46 lines at master, not 31. Plan gap handled here: tools/test_taxonomy_baseline.txt:115 keeps the entry for the deleted file; the taxonomy gate reports no findings for a baseline entry whose module is gone, so it stays as a historical record |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-174110 | 20261205-174110 |  no producer remains, so retained coverage is confirmed through the Validation plan set - 430 passed (config dataclasses, builders, removed-key rejection, field types, production isolation, cmd_config) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-174110 | 20261205-174110 | gates clean except the recorded amem009 generate_reference_table --check drift and the accepted source_missing finding for this row deleted target unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-174110 | 20261205-174110 | No `docs/` file is modified by this row; amem009 owns the generated block |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Seven of the nine cases import symbols that plan rows 22, 31, 33 and 34 delete; this row is earlier than them, so the file cannot be rewritten without a second pass. Caller decision 2026-12-05: run the rewrite after those rows. | Yes | 2026-12-05 |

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
- **Related target files**: `tests/agent/test_regression_jsonl_config.py`
