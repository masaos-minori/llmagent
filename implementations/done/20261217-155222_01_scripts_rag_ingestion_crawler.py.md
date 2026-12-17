## Goal
- Correct the three stale claims in the `crawler.py` module docstring (accepted `--lang` values, artifact name, payload field list) and the artifact name in the argparse description (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the module docstring and the `description=` string of `argparse.ArgumentParser` in `main()`. No code path changes. The empty `(see)` citation in a method docstring belongs to crawlrev006 and is not edited.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (pins written and run green against the current code), then 01 (prose), then 02 (guard deletion, then the shape-helper merge, then `host_is_public` deletion), with 04 and 05 in the same commit as the `host_is_public` deletion, then 06 and 07 (docs). The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed): `crawler.py` already derives `choices` from the hint-language constant, `test_crawler_redirects.py` has 25 tests (not 23), so the deletion delta is 25 to 18. Locate sites by content, not by line number.
- The docstring must keep an em-dash separator (the checker treats it as the separator and `crawler.py` has no baseline row, so a docstring without it would need a new baseline row).

## Design decisions
- Replace the eight-field list by a reference to the payload authority `pipeline_utils.CrawlJsonPayload` instead of a longer list: a docstring that copies a `TypedDict` is a second copy of a contract.

## Alternatives considered
- Option: extend the field list to twelve fields. Rejected: it would go stale again.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
1. Rewrite the docstring lines. 2. Rewrite the description string. 3. Run the docstring checker and the CLI tests.

### Method
- Docstring entry-point line: `[--lang {en,ja,auto}]` (the parser's accepted set, sorted order `auto`, `en`, `ja` is not promised in prose).
- Output line: `rag-src/yyyymmddhhmmss-{slug}-{hash8}.json` with `hash8` described as the first eight hex characters of the SHA-256 of the canonical URL, the form `CrawlPersister.make_crawl_filepath` writes; keep ` — ` between the path and the description so the separator form stays.
- Fields line: replace the list by `Payload shape: pipeline_utils.CrawlJsonPayload (the authority).`
- argparse `description`: `BFS crawler: saves documents to rag-src/yyyymmddhhmmss-{slug}-{hash8}.json`.
- Do not touch `--url`, `--targets-file`, `--lang` (`choices`, `default="en"`), `nargs="+"`, or the mutual-exclusion error.

### Details
- After the edit `rg -n "\{en,ja\}" scripts/rag/ingestion/crawler.py` returns nothing and `rg -c "schema_version|artifact_type|created_by|generation_id" scripts/rag/ingestion/crawler.py` reports zero.
- If crawlrev011 or crawlrev005 landed first, the import region differs; this document edits only the docstring and the description string.

## Compatibility considerations
- Prose only; `--help` output changes in the description string by the `-hash8` segment, which is the intended correction.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion -q` (the suite must not move on a prose commit); `uv run python tools/check_docstrings.py`; `uv run python tools/fix_docstring_paths.py --dry-run`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The docstring and the argparse description agree with the parser and the writer; the docstring check is green with no new baseline row (`REQ-001`, `REQ-002`).

## Out of Scope
- Behavior changes; the `(see)` citation (crawlrev006); the filename itself (crawlrev007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the three stale docstring claims and the argparse description | Completed | 2026-12-18 | 2026-12-18 | Docstring entry-point line now lists the parser set en, ja, auto; the output line names the form the writer produces and defines hash8 as the first eight hex characters of the SHA-256 of the canonical URL; the field list is replaced by the reference to pipeline_utils.CrawlJsonPayload. The argparse description now carries the hash8 segment. Em-dash separator kept. |
| 2 | Run the suite and the docstring checks (`rules/toolchain.md`) | Completed | 2026-12-18 | 2026-12-18 | tests/rag/ingestion 565 passed, unchanged by the prose commit. check_docstrings green with no new baseline row; fix_docstring_paths dry-run reports 0 changes; ruff format and check and mypy green. Completion criteria confirmed: the two-language brace form and the four field names no longer appear in the file. Full-suite run and diff-cover gate deferred to the end of the plan batch per Batch mode. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-163810_crawlrev012_crawler-docstring-cli-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155222
- **Related target files**: `scripts/rag/ingestion/crawler.py`
