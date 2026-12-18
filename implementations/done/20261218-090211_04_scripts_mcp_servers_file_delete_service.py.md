# Implementation Procedure: `scripts/mcp_servers/file/delete_service.py`

## Goal

Repoint `scripts/mcp_servers/file/delete_service.py`'s formatter import from the deleted `mcp_servers.file.delete_formatter` to `mcp_servers.file.formatters`, relocating the line after the `delete_models` import block so ruff's isort rules stay satisfied (Plan REQ-003, REQ-007).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- One import-line move; the two call sites and their `formatted: str =` annotations are unchanged (Plan Constraints bullet 3).

## Assumptions

- Execution order: after procedures 01-02 (`formatters.py` must exist and the old module is already deleted, so between 02 and this member the module does not import). This member restores importability of the delete side.
- Anchors re-verified at HEAD `fb1815a31` (post-`mcpsrvrev004`): the formatter import is still at `:51`; the `from mcp_servers.file.delete_models import (...)` block spans `:52-58`; the `ToolArgs` import has become `from mcp_servers.models import ToolArgs` at `:59` (004 landed — exactly the "004 first" state the Plan's Background import-order analysis anticipated); call sites `:322`/`:336` unchanged.
- isort order after the edit: `mcp_servers.file.common` (`:45`) < `mcp_servers.file.delete_models` (`:52`) < `mcp_servers.file.formatters` (new line between `:58` and `:59`) < `mcp_servers.models` (`:59`) — satisfies ruff `I` (`pyproject.toml:110`).

## Design decisions

- Relocation (not in-place rename) is forced by isort: `formatters` sorts after `delete_models`, so the line moves from `:51` to immediately after the block's closing `)`.

## Alternatives considered

- Keeping the line at `:51` with the new module name: rejected — `file.delete_models` would then sort after `file.formatters` and `ruff check` would fail the `I` rules (Plan Design 4).

## Implementation
### Target file
`scripts/mcp_servers/file/delete_service.py`

### Procedure

1. Delete the line `from mcp_servers.file.delete_formatter import DeleteFileFormatter` (`:51`).
2. Insert `from mcp_servers.file.formatters import DeleteFileFormatter` after the closing `)` of the `from mcp_servers.file.delete_models import (...)` block (`:58`), i.e. immediately before `from mcp_servers.models import ToolArgs` (`:59`).

### Method

- Token anchors: `from mcp_servers.file.delete_formatter import DeleteFileFormatter` (delete target); `from mcp_servers.models import ToolArgs` (insert-before anchor). Verify the enclosing block token `from mcp_servers.file.delete_models import (` sits directly above the insert point.
- Do not touch: `from shared.write_outcome import APPLIED_AUDIT_FAILED` (`:33`), the `ToolArgs` import line (owned by `mcpsrvrev004`), the `fmt_delete_file`/`fmt_delete_directory` bodies (`:308-338`) including `DeleteFileFormatter.format_file_result(result)` (`:322`) and `DeleteFileFormatter.format_directory_result(result)` (`:336`), and `get_dispatch_table` (`:341`).

### Details

- Net line count unchanged (one delete, one insert); the dispatch table and all handler logic are untouched.

## Compatibility considerations

- `delete_server`'s import chain now loads `mcp_servers.file.write_models` transitively through `formatters`; the config-isolation guard (`tests/mcp_servers/test_config_isolation_import.py`) asserts only on `*_server` modules and their toml loads, and the models classes load config only inside their `load` classmethods (`delete_models.py:49`, `write_models.py:52`) — verified in the Plan Background, re-witnessed end-of-unit.

## Security considerations

- N/A: import move only; auth middleware, posture gates, and audit stamping untouched.

## Rollback considerations

- N/A: revert the single 016 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_delete_formatter.py tests/mcp_servers/file/test_delete_service.py -q` -> green (delete-side importability restored; write side stays red until procedure 05 — batch mode).
- `uv run ruff check scripts/mcp_servers/file/delete_service.py` -> clean (isort order witness).
- End-of-unit: AC-1 sweeps (`rg -n "delete_formatter|write_formatter" scripts` empty; `rg -n "from mcp_servers.file.formatters import" scripts/mcp_servers/file` reports the two service imports) and the full-suite/gates run after procedure 09.

## Completion criteria

- The module imports `DeleteFileFormatter` from `mcp_servers.file.formatters` in isort position after the models block, contains no `delete_formatter` token, and its two call sites and dispatch table are byte-identical.

## Out of Scope

- The new module (01), the deletions (02-03), the write-side re-point (05), the new test (08), baseline rows (09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the import line per Procedure/Method/Details | Completed | 20261218-090211 | 20261218-094048 | REQ-003, REQ-007; after procedures 01-02 Files: import line re-point (delete: relocated after models block; write: in place) |
| 2 | Run delete-side witnesses (`test_delete_formatter.py` + `test_delete_service.py`) + ruff on the file | Completed | 20261218-094048 | 20261218-094048 | Suite-wide run covered by procedure 05 and the end-of-unit run ruff/mypy/lint-imports clean; tests/mcp_servers/file 488 passed/4 skipped (importability restored) |
| 3 | Static gates covered by the end-of-unit run after procedure 09 | Completed | 20261218-100421 | 20261218-100421 | Batch mode: single full-suite/gates run at end of the release unit Batch mode (release unit): full-suite/gates at end of unit; end-of-unit: full suite 19919 passed/1 skipped; coverage diff-cover 100% (fail-under=90); file dir 493 collected; tests/mcp_servers 4802 collected |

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
- **Requirement ID**: REQ-003 (import repointed), REQ-007 (isort-valid statics)
- **Source issue**: `issues/20261214-174016_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-093511_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-090211
- **Related target files**: `scripts/mcp_servers/file/delete_service.py`
