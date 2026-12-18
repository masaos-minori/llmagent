# Implementation Procedure: `scripts/mcp_servers/file/formatters.py`

## Goal

Create `scripts/mcp_servers/file/formatters.py` as the single owner of the file family's LLM-facing result text: `_audit_warning()` verbatim from `write_formatter.py` (cross-reference sentence restated), `WriteFileFormatter` verbatim, and `DeleteFileFormatter` with its two inlined audit branches rewritten as helper calls, every rendered string byte-identical (Plan REQ-001, REQ-002).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- Creation only: this document adds the new module; the two source modules and their baseline rows are removed by procedures 02, 03 and 09 in the same commit, and the service imports are repointed by 04-05.

## Assumptions

- Execution order: this document runs first in the unit (seq 01). The old modules still exist while it lands, so the 32 characterization tests stay green throughout this member (they import the old modules, not the new one).
- Anchors re-verified at HEAD `fb1815a31`: `delete_formatter.py` (1901 B, 52 lines) and `write_formatter.py` (2913 B, 77 lines) unchanged since the Plan's evidence revision (`git log 377f13fd7..HEAD` on both files is empty), so the Plan's verbatim ranges (`write_formatter.py:24-32`, `:35-77`; `delete_formatter.py:20-52`) still resolve exactly.
- Docstring gate compliance (Plan REQ-004): `tools/check_docstrings.py` requires a module docstring that starts with the repository-relative path, contains exactly one em dash (`EM_DASH = "\u2014"`, `:40`; split must yield exactly 2 parts, `:107-114`), and carries a description of at least `MIN_DESC_LENGTH` chars. Both source modules carry `missing separator` precisely because their first docstring line is the bare path; the new docstring therefore puts the em dash on the first line (`scripts/mcp_servers/file/formatters.py — Output formatters for file-mcp operations.`) and uses only the `→` arrow (not an em dash) in the `Dependency direction:` / `Import from here:` lines that mirror the source shape (`delete_formatter.py:6-7`, `write_formatter.py:6-7`).

## Design decisions

- Plan Design 1: byte-identity is proven by the unchanged 32 characterization assertions, not by f-string reasoning; the rewrite is exactly the Plan's mechanical equivalence (the helper's `""` branch reproduces the plain return, its leading-space form reproduces the concatenation's space).
- Plan Design 2: helper home is the file package (`formatters.py`), not `shared/`; the new module mirrors the two source modules' internal convention (shebang, path-first docstring with the two direction lines).
- Plan Design 3: class names, method names, and `@staticmethod` shapes stay; only the two delete audit branches change.

## Alternatives considered

- N/A: the Plan froze Path A (one file-family owner module); Path B variants (`delete_service.py`-inline formatters, `shared/` helper home) were rejected in the Plan's Assumptions 1-2.

## Implementation
### Target file
`scripts/mcp_servers/file/formatters.py` (new)

### Procedure

1. Header: `#!/usr/bin/env python3`, then the module docstring: first line `scripts/mcp_servers/file/formatters.py — Output formatters for file-mcp operations.` (one em dash), blank line, `Dependency direction: mcp_servers.file.formatters → mcp_servers.file.write_models, mcp_servers.file.delete_models`, `Import from here:  from mcp_servers.file.formatters import WriteFileFormatter, DeleteFileFormatter` (shape copied from the two deleted modules' `:6-7`).
2. Imports, in isort order that keeps `ruff check` clean: `from __future__ import annotations`; `from typing import Literal`; `from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome` (as `write_formatter.py:14`); `from mcp_servers.file.delete_models import (DeleteDirectoryResponse, DeleteFileResponse)` (as `delete_formatter.py:14-17`); `from mcp_servers.file.write_models import (CreateDirectoryResponse, EditFileResponse, MoveFileResponse, WriteFileResponse)` (as `write_formatter.py:16-21`).
3. `def _audit_warning(write_outcome: WriteOutcome | Literal[""]) -> str:` copied verbatim from `write_formatter.py:24-32` (including the `f" ({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"` literal at its `:31` and the `return ""`), except the docstring's cross-reference sentence: `Same rule as \`DeleteFileFormatter\`: \`write_outcome\` drives the branch and a display field never does.` becomes `Shared rule for both formatter classes in this module: \`write_outcome\` drives the branch and a display field never does.` (the `A classified failure must not read as a plain success.` sentence stays).
4. `class WriteFileFormatter` copied verbatim from `write_formatter.py:35-77` (all four `@staticmethod` methods, their docstrings, and the five helper calls at source `:44,:54,:56,:66,:76`).
5. `class DeleteFileFormatter` from `delete_formatter.py:20-52`: class docstring (`:21`) and both method docstrings (`:25-29`, `:41-44`) carried over verbatim; dry-run branches (`:30-31`, `:45-46`) unchanged; the two-step applied path in each method (branch `:32-36` + plain return `:37`, and `:47-51` + `:52`) collapses to a single return: `format_file_result` -> `return f"Deleted: {result.path}{_audit_warning(result.write_outcome)}"`; `format_directory_result` -> `return f"Directory deleted: {result.path}{_audit_warning(result.write_outcome)}"`.

### Method

- Copy-then-collapse: steps 3-4 are byte-level copies from the two source files read in full first; step 5 deletes exactly two `if result.write_outcome == APPLIED_AUDIT_FAILED:` branches and their parenthesized concatenations (source `:32-36`, `:47-51`) plus the two trailing plain returns (`:37`, `:52`), replacing each pair with the single helper-composed return.
- Do not touch: the `APPLIED_AUDIT_FAILED` name stays imported (the helper body uses it); after the collapse the delete methods no longer reference it directly.

### Details

- Equivalence table (Plan Design 1): old `f"Deleted: {path} " + f"({APPLIED_AUDIT_FAILED}: ...)"` == new `f"Deleted: {path}" + " ({APPLIED_AUDIT_FAILED}: ...)"` (helper's leading space); old plain return == new `f"Deleted: {path}" + ""`; dry-run strings untouched.
- The module is ~4500 B against the 32768 B size gate (`check_module_size.py:43`); `pyproject.toml` coverage omits only `*_server.py` entry points, so this module is measured, not omitted.

## Compatibility considerations

- Additive member: while procedures 02-05 have not landed, both old modules and the new one coexist; no import breaks and the suite stays green.
- `scripts/mcp_servers/file/__init__.py` holds no aliases (`:5-6` is the isolation comment), so nothing package-level needs updating.

## Security considerations

- N/A: rendering text only; auth middleware, posture gates, and audit stamping are untouched. The `applied_audit_failed` wording itself must not change (Plan Out-of-Scope bullet 2).

## Rollback considerations

- N/A: revert the single 016 commit; until 02-03 land the new module is unreferenced and deletable alone.

## Validation plan

- `uv run ruff check scripts/mcp_servers/file/formatters.py` and `uv run mypy scripts/mcp_servers/file/formatters.py` -> clean (member-local witnesses).
- `uv run pytest tests/mcp_servers/file/test_delete_formatter.py tests/mcp_servers/file/test_write_formatter.py -q` -> 32 passed unchanged (behavior lock still on the old modules at this point).
- `uv run python tools/check_docstrings.py` -> no new finding naming `formatters.py` (docstring gate witness).
- End-of-unit: full AC sweeps and the full-suite/gates run after procedure 09.

## Completion criteria

- `formatters.py` holds exactly one occurrence of the literal `audit record not written; do not retry` (inside `_audit_warning`), both classes with their six public static methods, the restated helper docstring sentence, and a separator-compliant module docstring; every copied method is byte-identical to its source except the two collapsed delete returns.

## Out of Scope

- Deleting the two source modules (02-03), service import re-points (04-05), the new test (08), baseline rows (09), and the characterization test retargets (companions of 02-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module per Procedure/Method/Details | Completed | 20261218-090211 | 20261218-093642 | REQ-001, REQ-002 Files: scripts/mcp_servers/file/formatters.py |
| 2 | Run ruff/mypy/check_docstrings on the new file + 32 characterization tests unchanged | Completed | 20261218-093642 | 20261218-093642 | Member-local witnesses ruff/mypy clean; 32 characterization tests green unchanged; check_docstrings OK (no formatters finding) |
| 3 | Static gates covered by the end-of-unit run after procedure 09 | Completed | 20261218-100421 | 20261218-100421 | Batch mode: single full-suite/gates run at end of the release unit Batch mode (release unit): full-suite/gates run at end of unit after procedure 09; end-of-unit: full suite 19919 passed/1 skipped; coverage diff-cover 100% (fail-under=90); file dir 493 collected; tests/mcp_servers 4802 collected |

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
- **Requirement ID**: REQ-001 (single owner), REQ-002 (byte-identical rendering), REQ-004 (separator-compliant docstring, no new baseline row)
- **Source issue**: `issues/20261214-174016_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-093511_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-090211
- **Related target files**: `scripts/mcp_servers/file/formatters.py`
