## Goal

Carry out the frozen row 102 change on `tests/integration/test_standard_config_integration.py` (Modify): Remove the retired-key assertions.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 102): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-02, AC-04, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, 3 measured references.
- Verified at HEAD: the 3 counted references are the two imports (`:27` the JSONL resolver, `:38` the retired prune) plus the pinned snippet; the file carries 12 retired lines in total, including the `_session_db` stand-in docstring and comment (`:129-130`, `:137`, `:141`) and the whole memory-path case (`:372-405`). `MemoryConfig` and `memory_min_importance` (`:26`, `:203-206`) are retained fields, so the retained case's parity assertion stays.
- Corrected this cycle: the case's subject is the retired JSONL resolver and the retired prune, so it is removed rather than rewritten; its unique coverage does not survive because both producers are gone. The `memories_vec` stand-in in `_session_db` has no purpose after the retired delete store is gone, so the stand-in block is removed and the docstring corrected.
- Plan gap (unplanned consumer handled in this cycle): `tests/integration/conftest.py` has no plan row and its `apply_session_schema` still split the script on the retired `memories_vec` DDL constant (`:138`, `:160`), which raises `ValueError` on runners without the extension. The constant is removed and the no-extension branch keeps the text before the canonical Vector statement, which is the last statement in the session DDL.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/integration/test_standard_config_integration.py`

### Procedure
- Remove the retired-key assertions.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, 3 measured references.
- Related Tests (frozen row 102): `tests/integration/test_standard_config_integration.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/integration/test_standard_config_integration.py -q`.
- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/integration/test_standard_config_integration.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-04, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-171149 | 20261205-171149 |  12 retired lines at HEAD, not 3. The memory-path case (:372-405) is removed because both its producers (the JSONL resolver and the retired prune) are gone; the memories_vec stand-in in _session_db is removed with the retired delete store; the two retired imports are dropped. Retained: MemoryConfig/memory_min_importance parity assertion. Plan gap handled here: tests/integration/conftest.py has no plan row and apply_session_schema still split on the retired memories_vec DDL constant (:138,:160), which raises ValueError without the extension; the constant is removed |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-171149 | 20261205-171149 |  no separate companion test - this file is its own companion (frozen row 102) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-171149 | 20261205-171149 | tests/integration/test_standard_config_integration.py 8 passed; tests/integration 151 passed 0 failed after the unplanned consumer tests/integration/test_orchestrator_integration.py (2 retired-shape cases removed, 4 memory fixture blocks and the _make_ctx fixture line dropped, the ephemeral-accumulation case re-pointed at the retained half). Gates clean except the recorded amem009 drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-171149 | 20261205-171149 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/integration/test_standard_config_integration.py`
