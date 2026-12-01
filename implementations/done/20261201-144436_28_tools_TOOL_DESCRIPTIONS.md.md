## Goal
Update `tools/TOOL_DESCRIPTIONS.md` so the shared module, the library, and the helpers module describe where `DocFile` and the discovery function live now (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the index and shared-base rows of `_docs_markdown.py`, `_docs_consistency_lib.py`, and `_docs_content_policy_helpers.py`, and the sentence that says the domain checkers share `DocFile`, `Issue`, and `discover_md_files` from the library.
- Written after the unit, so the text describes code as it is.

## Assumptions
- The text appears at: the index rows of the library (`DocFile/Issue data types, file discovery, generic checks`), of the helpers (`Guard-comment predicates, `DocFile`, and recursive docs-tree discovery`), and of `_docs_markdown.py`; the shared-base table rows of the library and the helpers; and one sentence that begins `All of these share DocFile/Issue/...` (re-verified in Step 3a after the adrr012 change to this file). Locate each by tool name or sentence start, not by line number.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Describe behavior and contracts only (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Alternatives considered
N/A: documentation rows required by the sync checker.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the `_docs_markdown.py` index row add `DocFile` and `discover_md_files(docs_dir, prefix)` (the light record and the strict, sorted, recursive discovery the docs checkers use).
2. In the library's two rows replace `DocFile/Issue data types` by the `Issue` data type and say that `DocFile` and file discovery moved to `_docs_markdown.py`.
3. In the helpers' two rows remove `DocFile` and the recursive discovery; keep the guard predicates.
4. In the sentence that begins `All of these share ...` name `Issue` and the library helpers as shared from `_docs_consistency_lib.py` and `DocFile`/`discover_md_files` as shared from `_docs_markdown.py`.

### Method
- Keep the table column structure of every row unchanged.

### Details
- Run `uv run python tools/check_tool_descriptions_sync.py` afterwards.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.
- `uv run python tools/find_tool.py DocFile` lists the `_docs_markdown.py` row.
- `uv run python tools/run_validation_gates.py` over the diff.

## Completion criteria
- The rows and the sentence name the moved names correctly, and the sync check passes.

## Out of Scope
- Rows of any other tool and `rules/tool-gates.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-150534 | rows updated; sync check passes |
| 2 | Run the checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | — | 20261201-165226 | tests and 18-tool characterization equal to HEAD |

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
- **Requirement ID**: `REQ-006` (tool documentation matches `tools/`)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
