## Goal

Make the url validity check in `scripts/rag/ingestion/chunk_grouping.py` ask the shared rule instead of restating the scheme literal (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 at HEAD `6bf1c3e2d`: the file changed since the evidence revision `632771286` (batch `20261218-101924` commits `2d6b55bc6` and `c16f60dca`), shifting the anchors by `+1`; re-verified live: `from rag.utils import validate_url` at `:24`, the comment `# Accept file:// URLs from local file ingestion in addition to http/https` at `:103`, the condition `if not validate_url(url) and not url.startswith("file://"):` at `:104`, the rejection path (append `(path, IngestionFailureReason.VALIDATION_FAILED)` to `rejected`, then `continue`) and the warning text `invalid url %r in %s, skipping` at `:105-108`.
- Landing order: after seq 01 of this batch adds `is_local_file_url` (new) to `scripts/rag/utils.py` (plan Phases 1 then 2).
- The only behavior change anywhere in this plan happens on this line: an artifact whose url is exactly `file://` (empty path) now falls into the existing rejection path instead of being accepted. The producer never writes such a url (`crawl_persister.py:103` writes `f"file://{path.resolve()}"`), so it can only come from a hand-edited or foreign artifact (`UNK-02`, rejection taken).

## Design decisions
- Single-operand replacement: the boolean structure, the `validate_url` operand, the comment, the warning text and the `VALIDATION_FAILED` reason all stay byte-identical (plan Risk 2 wording for this file: only the operand changes).
- `radon`: the branch count of the enclosing method does not change.

## Alternatives considered
- Keeping the literal and only testing it centrally: rejected in the Issue (the duplication itself is the defect); the plan names the replacement.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_grouping.py`

### Procedure
- Extend the import at `:24` to `from rag.utils import is_local_file_url, validate_url` (alphabetical, ruff isort).
- Replace `url.startswith("file://")` at `:104` with `is_local_file_url(url)` (new); keep the `:103` comment.

### Method
- Plan Phase 2; the existing tests `test_invalid_url_reports_validation_failed` (`tests/rag/ingestion/test_chunk_grouping.py:216`) and `test_file_url_is_accepted` (`:224`, `file:///data/doc.md`) run unmodified; the new empty-path test is seq 07.

### Details
- After the change `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/chunk_grouping.py` reports nothing (AC-3/AC-4 readback for this file).

## Compatibility considerations
- Callers of the grouping strategy are untouched; the reject/continue control flow is unchanged.
- `file://host/path` and `file:///abs/path` artifacts keep being accepted (`is_local_file_url` (new) is true for any non-empty remainder).

## Security considerations
N/A: predicate substitution; no new input handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_grouping.py` | unit over artifact fixtures | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` | Green; `file://` artifact rejected (AC-2) with seq 07's test |
| Readback | rg | `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/chunk_grouping.py` | No hit (AC-3) |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run radon cc` | Green; complexity unchanged |

## Completion criteria
- The url check reads `not validate_url(url) and not is_local_file_url(url)` (negated form), the empty-path artifact is rejected with `VALIDATION_FAILED` and the existing warning, and `file:///data/doc.md` is still accepted (AC-2).

## Out of Scope
- The rule itself (seq 01); the empty-path grouping test (seq 07); the other ingestion sites (seq 03-05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: tests owned by seq 07 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |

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
- **Requirement ID**: `REQ-002` (grouping uses the rule); `REQ-005` (pinned by seq 07's test)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`
