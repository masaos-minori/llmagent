## Goal

Carry out the frozen row 90 change on `tests/agent/commands/test_command_arg_parsing.py` (Modify): Remove the retired action parsing cases.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 90): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-04, AC-05, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, 2 measured occurrences.
- Verified at HEAD: the 2 occurrences are the two lines of one parametrize entry (`:52-53` inside `:50-54`), the only out-of-range rejection case in the file. Deleting the entry would drop the maximum-bound rejection coverage, so the retired usage string is re-pointed at the retained `/history [n]` bound (`scripts/agent/commands/cmd_context.py:187-189`, `maximum=200`), following the row 88 precedent of re-pointing a case at a retained command. The parser itself is generic and unchanged.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/commands/test_command_arg_parsing.py`

### Procedure
- Remove the retired action parsing cases.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, 2 measured occurrences.
- Related Tests (frozen row 90): `tests/agent/commands/test_command_arg_parsing.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_command_arg_parsing.py -q`.
- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/commands/test_command_arg_parsing.py` contains no reference to the retired names this row is responsible for, and AC-04, AC-05, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-164107 | 20261205-164107 |  the retired usage string in the out-of-range rejection entry (:52-53 within :50-54) is re-pointed at the retained /history [n] bound (maximum=200, scripts/agent/commands/cmd_context.py:187-189). Deleting the entry would have dropped the only maximum-bound rejection case, so the case is kept with a retained usage string, following the row 88 precedent |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-164107 | 20261205-164107 |  no separate companion test - this file is its own companion (frozen row 90) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-164107 | 20261205-164107 | tests/agent/commands/test_command_arg_parsing.py 30 passed. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-164107 | 20261205-164107 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/commands/test_command_arg_parsing.py`
