## Goal

Create the retired-name scan test that keeps the documentation from naming an error kind without a raise site: assert `CommandParseError` is absent from the scan roots after the removal, and that every command-layer error kind the documentation names has a raise site (REQ-005, T-2).

## Scope
**Release unit**: decision, the two source removals, the docs row, and the two tests

Frozen row 5 of `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`. One file is created: this test module. It is named by rows 1 and 3, so it is not a companion of either and gets its own document. The test asserts the post-removal state, so it lands in the same commit as the class removal and the docs row (the Plan's Assumptions).

## Assumptions

- Step 3a re-verified the pattern against current source at HEAD `345ed8980`: `SCAN_ROOTS` is `scripts`, `config`, `deploy`, `tools` at `tests/tools/test_removed_memory_surface_scan.py:37`; `docs/` is kept out of the scan roots and scanned separately by `find_retired_name_hits_in_docs`, which skips lines accepted by `tools/_docs_consistency_lib.py` `is_historical_line` (the Plan previously listed `docs/` as a scan root, corrected 2026-12-20).
- The scan reads repository text only and imports nothing from `scripts/`, as the pattern does; the name set is the single symbol `CommandParseError`, so the pattern's exclusions for historical build artifacts and baseline files inside the scan roots do not apply to this scan.
- Raise-site check: `CommandValidationError` at `scripts/agent/commands/utils.py:80-88`, `scripts/agent/commands/cmd_session.py:196-206`, and `scripts/agent/commands/registry.py` handlers; `CommandDispatchError` through `UnknownSubcommandError` raised at `scripts/agent/commands/cmd_mcp.py:431`; after the removal the docs row names exactly these three, so the docs-side test asserts the names listed in the `[usage]` row equal the classes with a `raise` site under `scripts/agent/commands/`.
- Taxonomy: `tests/tools/` is outside the classified areas, and the pattern module carries no `pytestmark`, only per-test `repo_scan` marks (`tests/tools/test_removed_memory_surface_scan.py:157,211`); the new module follows the same style, with the requirement citation in the module docstring, so no `tools/test_taxonomy_baseline.txt` entry is needed.
- The new test file is not pinned by any count: `tests/agent/commands/test_command_modules_import.py` scans `scripts/agent/commands/` only (checked 2026-12-20).

## Design decisions

- The scan test follows the retired-symbol pattern rather than extending `tests/tools/test_removed_memory_surface_scan.py`: that module's name set is the memory surface retired by ADR-008, and mixing an unrelated retired name into it would move its requirement citation; a separate module keeps each scan traceable to its own decision.

## Alternatives considered

- Assert only tuple membership in the companion test and skip the docs-side scan: rejected, REQ-005 requires the docs-side guarantee that no documentation names an error kind without a producer, which the tuple test cannot state.

## Implementation
### Target file
`tests/tools/test_command_error_kind_scan.py` (new)

### Procedure

Create the module following the pattern's structure: module docstring with the requirement citation (`REQ-005`, plan `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`), `REPO_ROOT` from `Path(__file__).resolve().parents[2]`, `SCAN_ROOTS` as the four roots, the single scan name `CommandParseError`, and three `repo_scan` tests, following the pattern module's split of the repository scan from the docs scan:

1. Absence scan: walk the scan roots for text files, skip cache directories, and assert no line carries the retired name.
2. Docs absence scan: scan `docs/` separately with `is_historical_line` skips, as the pattern's `find_retired_name_hits_in_docs` does.
3. Producer check: read the `[usage]` row, collect the error-kind names it lists, and assert each name has a `raise` site under `scripts/agent/commands/` through the `exceptions.py` class hierarchy, so a listed base class is satisfied by a raised subclass (`CommandDispatchError` through `UnknownSubcommandError`); the retired name must not appear in the row. The row is located by its list-item prefix rather than by line number, so the pin does not break when the row moves.

The test reads repository text only and imports nothing from `scripts/`.

### Method

Read-only repository scan test, `repo_scan` marked, no imports from `scripts/`, so it cannot execute production code and stays deterministic.

### Details

- The producer check uses the raise sites confirmed at HEAD `345ed8980`; a future error kind without a producer fails the test deliberately, which is the intent recorded in the Plan's Risks.
- The module has no `pytestmark`; only the `repo_scan` marks, matching the pattern module.

## Compatibility considerations

- The test asserts the post-removal state; it must land in the same commit as `scripts/agent/commands/exceptions.py` (row 1), `scripts/agent/commands/registry.py` (row 2), and the docs row (row 3), per the Plan's single-commit release unit.
- Plans, issues, and implementations are outside the scan roots, so this pass's own documents citing the removed name are allowed by the pattern.

## Security considerations

- N/A: read-only file scan.

## Rollback considerations

- N/A: revert the commit; the test lands with the removals and the docs row as one release unit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Retired-name scan | `uv run pytest tests/tools/` | Green; no `CommandParseError` hit in the scan roots or the live docs lines (REQ-005, T-2) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green (REQ-006, T-4) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes; the new module needs no taxonomy baseline entry (REQ-006) |

## Completion criteria

- The scan test passes and `CommandParseError` is absent from the scan roots and the live documentation (AC-5).
- Every error kind the `[usage]` docs row names has a raise site in the command layer (AC-5).

## Out of Scope

- The removals themselves (rows 1 and 2) and the docs row edit (row 3); the tuple-content contract test (row 4, covered by the row 2 document).
- Extending the memory-surface scan module; any change to `tools/_docs_consistency_lib.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the scan test module per Implementation > Procedure (REQ-005) | Completed | 20261220-235440 | 20261221-000143 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes; three `repo_scan` tests as recorded in Implementation > Procedure |
| 2 | Tests per Validation plan | N/A | — | — | N/A: this document is the test itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the gates named in the Validation plan | Completed | — | 20261221-000143 | Scan module green when run directly (3 passed); docs consistency green; gates pass including taxonomy (no baseline entry needed); full filtered suite + diff-cover pass once for the plan group |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no documentation content change; the docs row is handled by the row 3 document |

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
- **Requirement ID**: `REQ-005` (retired-name scan test following the pattern)
- **Source issue**: `issues/20261220-114231_cmdrev006_command-parse-error-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-205635
- **Related target files**: `tests/tools/test_command_error_kind_scan.py`
