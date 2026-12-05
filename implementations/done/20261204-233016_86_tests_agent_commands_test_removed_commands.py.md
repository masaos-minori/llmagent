## Goal

Carry out the frozen row 86 change on `tests/agent/commands/test_removed_commands.py` (Modify): Add `/memory` to `_REMOVED_REJECTION_NAMES` so the removed name dispatches as unknown.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 86): Modify. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 3 predictable fallout check: `:129-135` pins the removed-name tuple and does not list `/memory`, so the issue's unknown-`/memory` criterion has no test today.
- Verified at HEAD: `:129-136` reproduces and the tuple is the only shape this file asserts about the retired names; the frozen "rewrite the assertions that read the retired shape" clause has nothing left to rewrite, because the 12 failures recorded before row 78 were `CommandRegistry` construction errors from the row 73 pair, cleared when the `/memory` `CommandDef` went, and no memory-named assertion exists in the file. The change is the tuple entry only.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/commands/test_removed_commands.py`

### Procedure
- Add `/memory` to `_REMOVED_REJECTION_NAMES` so the removed name dispatches as unknown.
- Apply the change at `tests/agent/commands/test_removed_commands.py:129-135`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 predictable fallout check: `:129-135` pins the removed-name tuple and does not list `/memory`, so the issue's unknown-`/memory` criterion has no test today.
- Related Tests (frozen row 86): `tests/agent/commands/test_removed_commands.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_removed_commands.py -q`.
- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/commands/test_removed_commands.py` contains no reference to the retired names this row is responsible for, and AC-05 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-163836 | 20261205-163836 |  /memory added to _REMOVED_REJECTION_NAMES between /db and /note. Verified at HEAD: the tuple is the only shape the file asserts about retired names, so there was nothing else to rewrite - the 12 failures recorded before row 78 were CommandRegistry construction errors from the row 73 pair, cleared at row 78 |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-163836 | 20261205-163836 |  no separate companion test - this file is its own companion (frozen row 86); the three parametrized cases now cover /memory: dispatch returns False, the name is absent from completion and from /help |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163836 | 20261205-163836 | tests/agent/commands/test_removed_commands.py 32 passed. tests/agent/commands 338 passed, 3 failed, 2 errors; remaining red state is rows 87, 91, 92 and the amem009 documentation table. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163836 | 20261205-163836 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-005 (the `/memory` command route)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/commands/test_removed_commands.py`
