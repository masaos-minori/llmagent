## Goal
- Add the `-hash8` segment to the two artifact-name mentions so they match the writer (`REQ-007`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the Ingestion bullet (`{yyyymmddhhmmss}-{slug}.json`) and the `crawler.py` table row (`rag-src/yyyymmddhhmmss-{slug}.json`). The language wording stays as is.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (pins written and run green against the current code), then 01 (prose), then 02 (guard deletion, then the shape-helper merge, then `host_is_public` deletion), with 04 and 05 in the same commit as the `host_is_public` deletion, then 06 and 07 (docs). The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed): `crawler.py` already derives `choices` from the hint-language constant, `test_crawler_redirects.py` has 25 tests (not 23), so the deletion delta is 25 to 18. Locate sites by content, not by line number.
- The prose follows crawlrev007's decision that `make_crawl_filepath` keeps `yyyymmddhhmmss-{slug}-{hash8}.json`; if 007 changes the name, re-run this document.

## Design decisions
- Use the same spelling as the writer's docstring: `yyyymmddhhmmss-{slug}-{hash8}.json`.

## Alternatives considered
- N/A: documentation-only edit.

## Implementation
### Target file
`docs/21_rag/rag_01_system_overview.md`

### Procedure
1. Edit the two spots. 2. Run the docs gates.

### Method
- Locate the two spots by content (`{yyyymmddhhmmss}-{slug}.json` and `rag-src/yyyymmddhhmmss-{slug}.json`) and add `-{hash8}` before `.json` in each.
- Docs are written in English; keep the surrounding sentence unchanged.

### Details
- Read back `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `rag_05_01-configuration-reference.md` and `rag_05_04-error-handling-reference.md` and confirm no edit is needed (no `host_is_public` row, no quoted entry-message text).

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both mentions carry `-hash8` and the docs gates are green (`REQ-007`).

## Out of Scope
- The writer; other docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `-hash8` segment to the two artifact-name mentions | Completed | 2026-12-18 | 2026-12-18 | Commit 0a23469cf. Both mentions carry the hash8 segment, spelled the same as the writer's docstring. Language wording left as is. |
| 2 | Run the docs gates (`tools/run_validation_gates.py`) and read back the three reference docs | Completed | 2026-12-18 | 2026-12-18 | check_docs_consistency --domain rag, check_docs_structure, check_docs_content_policy and the gates tool green. Read-back: the crawler doc already lists the auto language and names no artifact pattern; the configuration reference keeps the entry shape without quoted error text; the error-handling reference has no row for the deleted classifier. The content-policy warning is in an unrelated query-stage file and predates this change. |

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
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-163810_crawlrev012_crawler-docstring-cli-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155222
- **Related target files**: `docs/21_rag/rag_01_system_overview.md`
