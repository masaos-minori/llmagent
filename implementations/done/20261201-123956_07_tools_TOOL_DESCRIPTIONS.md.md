## Goal
Update `tools/TOOL_DESCRIPTIONS.md` so it describes the docs viewer and its two modules (`REQ-008`: tool documentation matches `tools/`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: an index row for `view_docs.py`, a description row for it in the "Docs Structure Validation and Formatting Helpers" table, and `Shared base` index rows for `_docs_markdown.py` and `_docs_index.py`.
- Written after seq 01, seq 03, and seq 05, so the text describes behavior that exists.

## Assumptions
- The index table has the columns `File | Category | Purpose`; the helper table has `File | Description`; the `Shared base` rows of the `_workitem_*.py` modules are the model (verified in Step 3a). Locate the places by tool name, not by line number.
- `check_tool_descriptions_sync.py` cross-checks `tools/*.py` against the backticked `*.py` names in this file, so all three new names must appear.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Describe behavior and contracts (subcommands, flags, exit codes, the candidate-list nature of `for-file`), not implementation detail, per `skills/DESIGN.md` Avoid implementation-reference duplication.

## Alternatives considered
N/A: documentation rows required by the sync checker.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Add the `view_docs.py` index row (category `Docs reading`): a read-only viewer of `docs/*.md` with the six subcommands and their usage lines, the filters of `list`, the `--root` and `--format` options, and the exit codes (0, 1, 2, 3, and the worst-code rule of `show`).
2. Add the `view_docs.py` row to the helper table: what it reads (`docs/**/*.md` Front Matter, headings, links, and the `docs/00_index.md` tables), that it writes nothing, that `for-file` and `for-task` return candidates only (about one index row in six names a module), and that `refs` reports `related`, links, and backticked mentions separately.
3. Add a `Shared base` index row for `_docs_markdown.py` (discovery, Front Matter status, fence-aware headings, section ranges, links) and one for `_docs_index.py` (index rows, file and task matching, references between documents).

### Method
- Keep the table column structure of every row unchanged and place each row next to its neighbours of the same kind.

### Details
- Run `uv run python tools/check_tool_descriptions_sync.py` afterwards.

## Compatibility considerations
N/A: documentation only; `tools/find_tool.py` reads these rows, so the new keywords become searchable.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.
- `uv run python tools/find_tool.py view_docs` and `uv run python tools/find_tool.py docs viewer` print the new rows.
- `uv run python tools/run_validation_gates.py` over the diff.

## Completion criteria
- The four rows describe the behavior implemented by seq 01, seq 03, and seq 05, and the sync check passes.

## Out of Scope
- Rows of any other tool and `rules/tool-gates.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-131516 | 20261201-133709 | Files: tools/TOOL_DESCRIPTIONS.md Index row, helper-table row, and two Shared base rows added |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261201-133709 | 20261201-133709 | check_tool_descriptions_sync pass; find_tool lists the new rows; docs-only checkers replace tests. End-of-batch full suite (all seven procedures): 17189 passed, 4 skipped, 1 failed (tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes; the module passes whole in isolation, 7 passed in 60 s; it imports no file this change edited); classified an unrelated load-dependent failure (the run took 702 s), recorded and continued; diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-008` (tool documentation matches `tools/`)
- **Source issue**: issues/20261201-121205_docstool001_docs-viewer-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-123253_docstool001_docs-viewer-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-123956
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
