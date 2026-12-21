## Goal
- Remove the deleted test file from the `tools/check_suppression_justification.py` allowlist (REQ-004).

## Scope
**Release unit**: Code and inventory deletion

- In scope: the single allowlist entry `:80` (`ROOT_DIR / "tests" / "db" / "test_db_store_impl.py"`) inside `DEFAULT_ALLOWLIST` (`:41`); no other entry.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 7.
- `docs/00_index.md` task-scope mapping: N/A, tool inventory entry; no `docs/` file is edited by this procedure.

## Assumptions
- The allowlist names a file deleted by Plan row 1 (test row, covered by row 1's document), so the entry removal lands in the same commit as that deletion.
- No test pins the allowlist contents: `tests/tools/test_check_suppression_justification.py` tests the allowlist behavior generically (skips an allowlisted file), not the production entry set (verified at HEAD 2026-12-21).

## Design decisions
- Delete the entry; the checker logic is unchanged. `TOOL_DESCRIPTIONS.md` needs no update: the tool's described behavior does not change, only one inventory entry inside it.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`tools/check_suppression_justification.py`

### Procedure
- Delete the `DEFAULT_ALLOWLIST` entry at `:80`. Keep the set formatting of the surrounding entries unchanged.

### Method
- Inventory entry removal only; no tool logic change.

### Details
- HEAD entry `:80`: `    ROOT_DIR / "tests" / "db" / "test_db_store_impl.py",`
- `tests/tools/test_check_suppression_justification.py` is the Plan row's Related Tests reference, not a companion: it is not a row of the Plan's Implementation Target Files, so it is not modified by this procedure; it tests the allowlist behavior generically and pins no entry set.

## Compatibility considerations
- N/A: one allowlist entry; no public contract change.

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_suppression_justification.py` — Pass, no stale entry (AC-004).
- `uv run pytest tests/tools/test_check_suppression_justification.py -q` — green.
- `uv run python tools/run_validation_gates.py` — Pass (`tools/`↔`TOOL_DESCRIPTIONS.md` drift check sees no change).

## Completion criteria
- The allowlist contains no entry for the deleted test file, the tool passes, and its tests stay green (AC-004).

## Out of Scope
- The deletion of `tests/db/test_db_store_impl.py` itself (Plan row 1, companion row covered by row 1's document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: tools/check_suppression_justification.py (DEFAULT_ALLOWLIST entry :80 deleted; set formatting unchanged; no tool logic change) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | checker Pass, no stale entry; tests/tools/test_check_suppression_justification.py green; gates Pass; end-of-batch full suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-004` (inventories stop referencing the deleted files)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `tools/check_suppression_justification.py`
