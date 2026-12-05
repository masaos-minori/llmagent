## Goal

Carry out the frozen row 105 change on `tests/tools/test_check_command_contracts.py` (Modify): Keep the contract check active for the removed name instead of asserting the exemption table.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 105): Modify. Requirement: REQ-005 (the `/memory` command route); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-05, AC-09.

## Assumptions

- Verified at the current source: Step 3 predictable fallout check: `tests/tools/test_check_command_contracts.py:155` asserts `/memory` is not contract-exempt.
- Verified at HEAD: the citation reproduces (`:154-155`). The procedure wording "keep the contract check active for the removed name" cannot be expressed against the current tool: `check_command_contracts` iterates only registered commands, so a name that is no longer registered is never checked and the membership assertion is vacuous. The surviving invariant, and the only coverage this case carries that no other case does, is that the table has no entries at all, so `test_live_agent_docs_match_the_registry` is not silently weakened by an added exemption; the case is re-pointed to that, following the row 88 precedent, and the retired name is no longer cited in the file.
- Plan gap (unplanned consumer handled in this cycle): `tools/check_docs_consistency.py:305-306` has no plan row and its exemption-table comment still named the removed command; the comment is corrected here. `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` still lists the removed command in the Built-in Command Index, which this tool does not scan (`_COMMAND_CHAPTER_DOCS` covers agent_07_07 to agent_07_10), so the recorded amem009 documentation red state is unaffected by this row.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/tools/test_check_command_contracts.py`

### Procedure
- Keep the contract check active for the removed name instead of asserting the exemption table.
- Apply the change at `tests/tools/test_check_command_contracts.py:155`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 predictable fallout check: `tests/tools/test_check_command_contracts.py:155` asserts `/memory` is not contract-exempt.
- Related Tests (frozen row 105): `tests/tools/test_check_command_contracts.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/tools/test_check_command_contracts.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/tools/test_check_command_contracts.py` contains no reference to the retired names this row is responsible for, and AC-05, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-171907 | 20261205-171907 |  citation reproduces (:154-155). The procedure wording cannot be expressed against the current tool - check_command_contracts iterates only registered commands, so a removed name is never checked and the membership assertion is vacuous; the case is re-pointed at the surviving invariant (the table has no entries) per the row 88 precedent. Plan gap handled here: tools/check_docs_consistency.py:305-306 comment named the removed command, corrected |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-171907 | 20261205-171907 |  no separate companion test - this file is its own companion (frozen row 105) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-171907 | 20261205-171907 | tests/tools/test_check_command_contracts.py 11 passed. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-171907 | 20261205-171907 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/tools/test_check_command_contracts.py`
