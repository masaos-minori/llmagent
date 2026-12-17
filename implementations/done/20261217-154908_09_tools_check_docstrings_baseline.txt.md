## Goal
- Remove the two baseline rows for the deleted paths and add none, in the same commit as the new module (`REQ-007`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the rows `rag/ingestion/content_extractor.py` and `rag/ingestion/language_resolver.py` (both `missing separator`). Other rows are untouched.

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- The baseline edit lands in the same commit as documents 01 to 03 so the gate never sees a row for a missing file or a new file without a separator docstring.
- Findings: both rows are present and are the only rows naming the two modules; they were located by the module-path token, not by position. No row is added for the new module because its docstring uses the separator form, which is what the completion criterion reads. The Plan's Documentation Impact claim was re-checked at HEAD: no file under `docs/` names either class, and the two read-back rows (the crawler Language Detection bullet and the overview Language Detection row) describe the behavior through `detect_lang` and stay accurate after REQ-004, so no docs edit belongs to this plan.

## Design decisions
- Delete the two rows; the new module's docstring satisfies the separator rule instead of inheriting a row.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
1. Delete the two rows. 2. Run the docstring checker.

### Method
- Locate the rows by content: `rag/ingestion/content_extractor.py\tmissing separator` and `rag/ingestion/language_resolver.py\tmissing separator`; remove exactly those two lines.

### Details
- `uv run python tools/fix_docstring_paths.py --dry-run` must report nothing.

## Compatibility considerations
- N/A: tooling data only.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`; `uv run python tools/fix_docstring_paths.py --dry-run`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The baseline lists neither deleted path and the checker is green with no row for `page_content.py` (`REQ-007`).

## Out of Scope
- Rows of other modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two baseline rows | Completed | 20261217-234344 | 20261217-234344 | the two rows deleted by the module-path token; no row added for the new module because its docstring uses the separator form |
| 2 | Run the docstring checker and `fix_docstring_paths.py --dry-run` | Completed | 20261217-234344 | 20261217-234344 | check_docstrings reports no new violation (242 grandfathered) and fix_docstring_paths.py --dry-run reports 0 files to change |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `tools/check_docstrings_baseline.txt`
