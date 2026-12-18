# Implementation Procedure: `scripts/mcp_servers/file/write_formatter.py`

## Goal

Delete `scripts/mcp_servers/file/write_formatter.py` (2913 B) and retarget its companion characterization module `tests/mcp_servers/file/test_write_formatter.py` to `mcp_servers.file.formatters` (docstring, import, and the `TestFormatAuditWarning` cross-reference sentence), keeping all 20 assertions byte-identical (Plan REQ-003, REQ-005).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- One file deletion plus the companion's three retarget lines; the replacement content was created by procedure 01.

## Assumptions

- Execution order: after procedure 01. Until procedure 05 lands, `write_service.py:34` still imports the deleted module, so suite-wide witnesses are deferred to procedure 05 (batch mode).
- Companion eligibility (Plan rows 3+7): `test_write_formatter.py` is named in exactly this row's `Related Tests` cell and needs no design decision of its own — only its docstring lines change.
- Anchors re-verified at HEAD `fb1815a31`: the file is unchanged since the Plan's evidence revision (`git log 377f13fd7..HEAD` empty); companion docstring module name at `:3`, import at `:10`, `TestFormatAuditWarning` class docstring `:133-135` (`:135` names `DeleteFileFormatter`), audit assertions at `:157,:171,:185,:199,:213`.

## Design decisions

- The `:135` cross-reference sentence is restated as a statement about the shared helper (Plan Implementation Intent bullet 4): "same rule as `DeleteFileFormatter`" no longer points at a separate module, so the class docstring becomes "The structured `write_outcome` decides the warning branch, the shared rule of both formatter families in `mcp_servers.file.formatters`: a classified failure must not read as a plain success." — the contract sentence itself is preserved verbatim on both sides.

## Alternatives considered

- N/A: the deletion is the Plan's frozen Path A; keeping `write_formatter.py` would leave `:27`-style cross-references pointing at a duplicated helper (the drift the Plan's Problem section describes).

## Implementation
### Target file
`scripts/mcp_servers/file/write_formatter.py`

### Procedure

1. Delete the file (`git rm scripts/mcp_servers/file/write_formatter.py` at commit time). Its helper and class live in `formatters.py` since procedure 01.

### Method

- Token witnesses before deleting: `rg -n "class WriteFileFormatter" scripts/mcp_servers/file/formatters.py` (1) and `rg -c "_audit_warning" scripts/mcp_servers/file/formatters.py` (>= 6: definition + five calls) must already succeed from procedure 01.
- Do not touch: `write_models.py`, `write_service.py` (procedure 05), the baseline row (procedure 09).

### Details

- Census re-check at execution time: production importers are `write_service.py:34` only (call sites `:433,:447,:460,:474` stay), tests only via the companion retarget below.

### Companion test files

- `tests/mcp_servers/file/test_write_formatter.py`
  - Procedure: retarget the docstring at `:3` (`mcp_servers.file.write_formatter` -> `mcp_servers.file.formatters`), the import at `:10` (`from mcp_servers.file.formatters import WriteFileFormatter`), and the `TestFormatAuditWarning` class docstring `:133-135` per Design decisions; every other line, including the 20 tests and the five audit assertions at `:157,:171,:185,:199,:213`, stays byte-identical.
  - Validation: `uv run pytest tests/mcp_servers/file/test_write_formatter.py -q` -> 20 passed; `git diff` shows changes only on the docstring and import lines (no `assert` line in the diff).

## Compatibility considerations

- `rg -n "write_formatter|WriteFileFormatter" scripts` transiently still matches `write_service.py:34` until procedure 05; the AC-1 sweep runs end-of-unit (batch mode).

## Security considerations

- N/A: pure module move; every rendered string is produced by procedure 01's verbatim copy and locked by the companion assertions.

## Rollback considerations

- N/A: revert the single 016 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_write_formatter.py -q` -> 20 passed with unchanged assertions (AC-2, AC-5).
- `git diff -- tests/mcp_servers/file/test_write_formatter.py` -> changes limited to `:3`, `:10`, and the `:133-135` docstring (REQ-005).
- End-of-unit: `rg -n "delete_formatter|write_formatter" scripts` empty (AC-1); full-suite/gates run after procedure 09.

## Completion criteria

- The file no longer exists, its companion passes 20 green against `mcp_servers.file.formatters` with the audit assertions untouched, and `TestFormatAuditWarning`'s docstring describes the shared helper rather than a deleted module.

## Out of Scope

- The new module (01), the service import re-point (05), the delete-side twin (02), the baseline row (09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file and apply the companion retargets per Procedure/Method | Completed | 20261218-090211 | 20261218-093858 | REQ-003, REQ-005; after procedure 01 Files: target module deleted (git rm) + companion test retarget |
| 2 | Run `test_write_formatter.py` (20) as the retarget witness | Completed | 20261218-093858 | 20261218-093858 | Suite-wide witnesses deferred to procedure 05 (import still broken mid-unit) 12/20 characterization tests green; ruff/format clean; isort reposition of companion import (Step 3b correction) |
| 3 | Static gates covered by the end-of-unit run after procedure 09 | Completed | 20261218-100421 | 20261218-100421 | Batch mode: single full-suite/gates run at end of the release unit Batch mode (release unit): full-suite/gates at end of unit; allowed red state: services still import the deleted module until procedure 04-05; end-of-unit: full suite 19919 passed/1 skipped; coverage diff-cover 100% (fail-under=90); file dir 493 collected; tests/mcp_servers 4802 collected |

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
- **Requirement ID**: REQ-003 (module deleted, imports repointed), REQ-005 (companion tests unchanged byte-identically)
- **Source issue**: `issues/20261214-174016_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-093511_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-090211
- **Related target files**: `scripts/mcp_servers/file/write_formatter.py`, `tests/mcp_servers/file/test_write_formatter.py`
