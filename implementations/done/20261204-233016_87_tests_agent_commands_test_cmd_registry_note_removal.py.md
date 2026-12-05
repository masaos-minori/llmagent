## Goal

Carry out the frozen row 87 change on `tests/agent/commands/test_cmd_registry_note_removal.py` (Modify): Replace the `len(memory_cmds) == 1` pin, which is the assertion that fails first.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 87): Modify. Requirement: REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-05, AC-09.

## Assumptions

- Verified at the current source: Step 3 predictable fallout check: `tests/agent/commands/test_cmd_registry_note_removal.py:158` pins the old count.
- Verified at HEAD: `:158` reproduces, and the other retired-shape assertion is the dispatch pin in `TestMemoryCommandGuard` (`:122-126`), which is the second failing case. Both are rewritten to the removal behavior rather than deleted, and the file docstring that said `/memory` remains functional is corrected. The `self.services.memory` / `self.services_required.memory` fixture lines (`:30`, `:32`) named the slot row 58 removed and had no consumer left, so they are dropped here.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/commands/test_cmd_registry_note_removal.py`

### Procedure
- Replace the `len(memory_cmds) == 1` pin, which is the assertion that fails first.
- Apply the change at `tests/agent/commands/test_cmd_registry_note_removal.py:158`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 predictable fallout check: `tests/agent/commands/test_cmd_registry_note_removal.py:158` pins the old count.
- Related Tests (frozen row 87): `tests/agent/commands/test_cmd_registry_note_removal.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_cmd_registry_note_removal.py -q`.
- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/commands/test_cmd_registry_note_removal.py` contains no reference to the retired names this row is responsible for, and AC-05, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-164002 | 20261205-164002 |  :158 pin replaced by the removal assertion (test_memory_still_registered -> test_memory_no_longer_registered, len == 0, and the prefix line dropped with the retired shape); the second retired-shape assertion is the dispatch pin at :122-126, rewritten to assert dispatch returns False; file docstring corrected. The memory fixture lines :30 and :32 named the slot row 58 removed and had no consumer, so they are dropped. Retained fixtures (_Ctx config, _Mcp, _PatchedCommandRegistry) unchanged |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-164002 | 20261205-164002 |  no separate companion test - this file is its own companion (frozen row 87) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-164002 | 20261205-164002 | tests/agent/commands/test_cmd_registry_note_removal.py 10 passed. tests/agent/commands 340 passed, 1 failed, 2 errors; the failure is the amem009 documentation table case in test_command_def_sync.py, the errors are rows 91 and 92. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-164002 | 20261205-164002 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/commands/test_cmd_registry_note_removal.py`
