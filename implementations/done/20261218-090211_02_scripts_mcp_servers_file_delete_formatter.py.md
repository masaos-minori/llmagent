# Implementation Procedure: `scripts/mcp_servers/file/delete_formatter.py`

## Goal

Delete `scripts/mcp_servers/file/delete_formatter.py` (1901 B) and retarget its companion characterization module `tests/mcp_servers/file/test_delete_formatter.py` to `mcp_servers.file.formatters`, keeping all 12 assertions byte-identical (Plan REQ-003, REQ-005).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- One file deletion plus the companion's two retarget lines; the module's replacement content was created by procedure 01.

## Assumptions

- Execution order: after procedure 01 (the new module must exist before the companion import is repointed). Until procedure 04 lands, `delete_service.py:51` still imports the deleted module, so suite-wide witnesses are deferred to procedures 04-05 (Plan Release units Reason: the deletions and retargets are atomic with the re-points in one commit).
- Companion eligibility (Plan rows 2+6): `test_delete_formatter.py` is named in exactly this row's `Related Tests` cell and needs no design decision of its own — only its docstring and import lines change.
- Anchor re-verified at HEAD `fb1815a31`: the file is unchanged since the Plan's evidence revision (`git log 377f13fd7..HEAD` empty); companion docstring module name at `:3`, import at `:10`, 12 call sites, audit assertions at `:104`/`:116`.

## Design decisions

- The characterization module keeps its file name and every assertion (Plan Design 5, Assumptions 4): its docstring line `:3` names the new subject module plus the tools it locks (`file_delete/directory_delete`), which is the layout the Plan prescribes.

## Alternatives considered

- N/A: the deletion is the Plan's frozen Path A; keeping a re-export shim would defeat AC-1 (`rg` must report no `delete_formatter` match in `scripts`).

## Implementation
### Target file
`scripts/mcp_servers/file/delete_formatter.py`

### Procedure

1. Delete the file (`git rm scripts/mcp_servers/file/delete_formatter.py` at commit time). Do not move or rename it; its classes live in `formatters.py` since procedure 01.

### Method

- Token witnesses that the moved content is present before deleting: `rg -n "class DeleteFileFormatter" scripts/mcp_servers/file/formatters.py` (1) and `rg -n "def _audit_warning" scripts/mcp_servers/file/formatters.py` (1) must already succeed from procedure 01.
- Do not touch: `delete_models.py`, `delete_service.py` (procedure 04), the baseline row (procedure 09).

### Details

- The file's 52 lines have no importers left in `scripts/` after procedure 04, and none in `tests/` after the companion retarget below; the census (`delete_service.py:51,:322,:336` only, verified in the Plan Background) is re-checked at execution time.

### Companion test files

- `tests/mcp_servers/file/test_delete_formatter.py`
  - Procedure: retarget the docstring at `:3` (`mcp_servers.file.delete_formatter` -> `mcp_servers.file.formatters`) and the import at `:10` (`from mcp_servers.file.formatters import DeleteFileFormatter`), repositioning that import line after the `delete_models` block because `file.formatters` sorts after `file.delete_models` (ruff `I001`); every other line, including the 12 call sites and the exact-string audit assertions at `:104`/`:116`, stays byte-identical.
  - Validation: `uv run pytest tests/mcp_servers/file/test_delete_formatter.py -q` -> 12 passed; `git diff` shows changes only on the docstring and import lines (no `assert` line in the diff).

## Compatibility considerations

- `rg -n "delete_formatter|DeleteFileFormatter" scripts` transiently still matches `delete_service.py:51` until procedure 04 repoints it; the AC-1 sweep runs end-of-unit after 04-05 (batch mode).

## Security considerations

- N/A: pure module move; the rendered strings are produced by procedure 01's copies and locked by the companion assertions.

## Rollback considerations

- N/A: revert the single 016 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_delete_formatter.py -q` -> 12 passed with unchanged assertions (AC-2, AC-5).
- `git diff -- tests/mcp_servers/file/test_delete_formatter.py` -> only `:3` and `:10` lines changed (REQ-005).
- End-of-unit: `rg -n "delete_formatter|write_formatter" scripts` empty (AC-1); full-suite/gates run after procedure 09.

## Completion criteria

- The file no longer exists, its companion module passes 12 green against `mcp_servers.file.formatters` with no assertion line touched, and the only `delete_formatter` references left anywhere are historical (docs/procedures/plans).

## Out of Scope

- The new module (01), the service import re-point (04), the write-side twin (03), the baseline row (09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file and apply the companion retargets per Procedure/Method | Completed | 20261218-090211 | 20261218-093858 | REQ-003, REQ-005; after procedure 01 Files: target module deleted (git rm) + companion test retarget |
| 2 | Run `test_delete_formatter.py` (12) as the retarget witness | Completed | 20261218-093858 | 20261218-093858 | Suite-wide witnesses deferred to 04-05 (import still broken mid-unit) 12/20 characterization tests green; ruff/format clean; isort reposition of companion import (Step 3b correction) |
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
- **Related target files**: `scripts/mcp_servers/file/delete_formatter.py`, `tests/mcp_servers/file/test_delete_formatter.py`
