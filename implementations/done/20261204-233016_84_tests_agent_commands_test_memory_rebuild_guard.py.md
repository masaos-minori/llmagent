## Goal

Carry out the frozen row 84 change on `tests/agent/commands/test_memory_rebuild_guard.py` (Delete): The test targets the deleted rebuild handlers.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 84): Delete. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-02, AC-05, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Remove classification, 11 measured occurrences.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/commands/test_memory_rebuild_guard.py`

### Procedure
- The test targets the deleted rebuild handlers.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Remove classification, 11 measured occurrences.
- Related Tests (frozen row 84): `tests/agent/commands/test_memory_rebuild_guard.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_memory_rebuild_guard.py -q`.
- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/commands/test_memory_rebuild_guard.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-05, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-163743 | 20261205-163743 |  whole-file Delete with git rm. Verified at HEAD: all 14 cases exercise MemoryRebuildOps, deleted at row 77; the file also imported agent.memory.models.MemoryImportResult, which no longer exists, so it could not collect |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-163743 | 20261205-163743 |  no companion test for this row - a test file is its own companion |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163743 | 20261205-163743 | tests/agent/commands 335 passed, 3 failed, 2 errors. Remaining red state is test_cmd_registry_note_removal.py (row 87), test_command_def_sync.py (the amem009 documentation table), test_agent_cmd_config.py (row 91) and test_agent_cmd_context.py (row 92). Gates clean except the recorded amem009 generate_reference_table --check drift; detect_stale_references reports source_missing for the deleted target unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163743 | 20261205-163743 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/commands/test_memory_rebuild_guard.py`
