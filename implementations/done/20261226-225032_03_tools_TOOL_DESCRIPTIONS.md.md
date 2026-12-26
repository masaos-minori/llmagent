## Goal
Update the `check_import_cycles.py` detail row so it documents the fixed relative-import resolution and drops the mis-resolution and issue-tracking prose (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the detail-table row for `check_import_cycles.py` (currently `:225`).

## Assumptions
- The owner decision is FIX (Plan Design): the `:12` docstring already claims both relative-import forms resolve against their package, so the `from . import name` behavior contradicts the documented contract.
- The live `scripts/` tree contains zero `from . import` / `from .. import` forms (`rg` count 0 re-verified at batch time), so the fix cannot change the live verdict (REQ-004).
- `check_import_cycles.py` has no automatic caller (hand-run validation aid; `rules/toolchain.md`), so the fix changes only hand-run verdicts.

## Design decisions
- Keep the summary row (currently `:105`) unchanged: it names the scan and the exit code, not the resolution semantics.

- Supply the importing package as a separate value computed from the file path (UNK-01): the package a relative import resolves against is the directory part of the path under `SCRIPTS` — for a module file `pkg/mod.py` it is `pkg`, for a package `__init__.py` `pkg/__init__.py` it is `pkg` itself; `module_name` keeps its existing strip-`__init__` semantics for the importer side.
- `from . import name` resolves to the first imported name only (`node.names[0]`); multi-name fan-out stays out of scope (UNK-02).
- The composition-edge exclusion (`is_composition_edge`) is untouched (REQ-003): a fixed `__init__.py` resolution lands on its own submodule and remains a composition edge.

## Alternatives considered
- Re-document the mis-resolution as intended instead of fixing it: rejected in the Plan Design (a cycle gate whose verdict depends on import spelling is not trustworthy, and the fix is provably safe against the current tree).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Replace the sentence "Relative imports resolve against their package for the `from .b import y` form only: the `from . import name` form carries `module=None` in its AST node, so `resolve_target` returns the containing package and a package-internal cycle built that way is hidden (pinned as characterization in `tests/tools/test_check_import_cycles.py`; fix tracked in `issues/20261225-124541_impcyc001_check-import-cycles-relative.md`)." with text stating both forms resolve to their referent: `from .b import y` to `<package>.b` and `from . import name` to `<package>.<name>` (first imported name).

### Method
- Single-row edit in place; the sync gate compares the tables against the tool inventory.

### Details
N/A: one row.

## Compatibility considerations
- The row must describe the checker as implemented, not the pre-fix behavior; the characterization/issue pointers are stale after the flip and must not remain.

## Security considerations
- Read-only scan: parses with `ast` only, writes nothing; the fix adds no new file or subprocess access.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` after the checker change lands: `No issues found.` (`REQ-006`).

## Completion criteria
- The detail row states the fixed resolution and names no open follow-up; the sync check passes.

## Out of Scope
- `is_composition_edge` and the `info:` reporting machinery: unchanged.
- Running the checker from a gate or hook: separate decision, no caller change.
- `check_procedure_mutations.py` exit-code deviations: tracked in `procmut001`.
- Multi-name `from . import (a, b)` fan-out (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `check_import_cycles.py` detail row | Completed | 20261226-225553 | 20261226-225553 | detail row :225 replaced: both relative forms resolve to their referent (from .b import y to <package>.b, from . import name to <package>.<name>), characterization and open-follow-up prose removed; phrased as package init module because a backticked __init__.py mention trips the sync gate mention scan |
| 2 | Run the documentation checker (`check_tool_descriptions_sync.py`) | Completed | 20261226-225553 | 20261226-225553 | check_tool_descriptions_sync.py reports No issues found, exit 0 |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261225-124541_impcyc001_check-import-cycles-relative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-100150_impcyc001_check-import-cycles-relative.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-225032
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
