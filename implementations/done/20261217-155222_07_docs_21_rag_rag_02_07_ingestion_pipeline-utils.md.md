## Goal
- Correct the stale claim that `parse_target_urls` parses `ingester.toml`: it parses the `target_urls` list of `crawler.toml` (`REQ-003`, `REQ-007`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the Implementation Notes bullet in the entry-parser paragraph. The accepted-scheme asymmetry stays as recorded, because the merge keeps the scheme sets per path.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (pins written and run green against the current code), then 01 (prose), then 02 (guard deletion, then the shape-helper merge, then `host_is_public` deletion), with 04 and 05 in the same commit as the `host_is_public` deletion, then 06 and 07 (docs). The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed): `crawler.py` already derives `choices` from the hint-language constant, `test_crawler_redirects.py` has 25 tests (not 23), so the deletion delta is 25 to 18. Locate sites by content, not by line number.
- Read the paragraph back against the merged shape helper: it describes the responsibility, not the message text (docs content policy).

## Design decisions
- Replace `ingester.toml` by `crawler.toml` only; do not add a description of the private helper.

## Alternatives considered
- N/A: documentation-only edit.

## Implementation
### Target file
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Procedure
1. Edit the sentence. 2. Run the docs gates.

### Method
- Locate the sentence by its text `the one that parses `target_urls` within `ingester.toml``  and change the file name to `crawler.toml`.

### Details
- The shared helper is private and not named in docs.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The paragraph names `crawler.toml` and the docs gates are green (`REQ-003`, `REQ-007`).

## Out of Scope
- Other sections of the document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace `ingester.toml` by `crawler.toml` in the entry-parser bullet | Completed | 2026-12-18 | 2026-12-18 | Commit 0a23469cf. The paragraph now names crawler.toml, where the target_urls key is defined. Private helper not named in docs, per the docs content policy. |
| 2 | Run the docs gates (`tools/run_validation_gates.py`) | Completed | 2026-12-18 | 2026-12-18 | check_docs_structure, check_docs_content_policy and the gates tool green. Paragraph describes the responsibility, not message text, so the shape-helper merge does not require a docs change here. |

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
- **Requirement ID**: `REQ-003`, `REQ-007`
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-163810_crawlrev012_crawler-docstring-cli-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155222
- **Related target files**: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`
