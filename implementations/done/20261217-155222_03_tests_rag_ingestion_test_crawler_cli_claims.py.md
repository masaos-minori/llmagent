## Goal
- Add the pins that make the prose and merge changes safe: the CLI and the hint whitelist agree, the entry-shape rejection fires before the scheme and lang rejections, and each entry message names its origin (`REQ-006`).

## Scope
**Release unit**: N/A: no release unit

- In scope: one new module `tests/rag/ingestion/test_crawler_cli_claims.py` (new). The module docstring cites this Plan; it carries no taxonomy marker (`tests/rag` is not a classified area).

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (pins written and run green against the current code), then 01 (prose), then 02 (guard deletion, then the shape-helper merge, then `host_is_public` deletion), with 04 and 05 in the same commit as the `host_is_public` deletion, then 06 and 07 (docs). The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed): `crawler.py` already derives `choices` from the hint-language constant, `test_crawler_redirects.py` has 25 tests (not 23), so the deletion delta is 25 to 18. Locate sites by content, not by line number.
- Written and run green against the current code before anything changes; the mutation checks are recorded as evidence, not kept.

## Design decisions
- Assert through sets and message fragments (origin label, order) rather than literal text, because no test pins message wording today and the merge changes wording.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_cli_claims.py` (new)

### Procedure
1. Write the three groups of tests. 2. Run green against the current code. 3. Run the four mutation checks and record each result.

### Method
- CLI agreement: patch `sys.argv` to `["crawler.py", "--help"]`, call `main()` inside `pytest.raises(SystemExit)`, read the captured stdout and assert that every member of `_VALID_HINT_LANGS` appears in the `--lang` choices text and that no other language token does.
- Order: for `parse_target_urls` and `parse_targets_file` (from a `tmp_path` TOML file) pass an entry of length 3, a bare string entry, and an entry whose url has a bad scheme and whose lang is outside the whitelist; assert each raises `ValueError` and that the shape rejection comes first (the message for the bad-scheme-and-bad-lang entry names the scheme, not the lang). Parametrize over the two sources.
- Origin: assert the config path message contains `target_urls` and the file path message contains `targets-file entry [0]`.
- `file://`: accepted by `parse_targets_file`, rejected by `parse_target_urls` (the documented asymmetry).

### Details
- Mutation checks to record: move the shape check after the lang check (order test fails); remove the origin label from the merged message (origin test fails); change the parser's accepted set to `en`, `ja` (agreement test fails); restore a post-coercion `isinstance` guard and pass `[123, "en"]` (no test fails: the proof the guard was dead).

## Compatibility considerations
- N/A: test-only addition.

## Security considerations
- N/A: `tmp_path` files only; no network.

## Rollback considerations
- N/A: delete the new file.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_cli_claims.py -q`; `uv run pytest tests/rag/ingestion -q`; `ruff`; `uv run python tools/check_test_taxonomy.py`; diff coverage gate (`rules/toolchain.md` §7), measured on this file only.

## Completion criteria
- The pins pass before and after each change and each fails under its recorded mutation (`REQ-006`).

## Out of Scope
- Production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the CLI agreement, order and origin pins and the `file://` asymmetry pin | Completed | 2026-12-18 | 2026-12-18 | 8 pins (6 named tests, 2 parametrized over the two sources) written green against the current code at HEAD ed546f6bf. |
| 2 | Run them green against the current code and record the four mutation checks | Completed | 2026-12-18 | 2026-12-18 | Mutation checks recorded by tools-run at /tmp/opencode/batch9/mutation_check_cli_claims.py. M1 shape check moved after the lang check: the order pin fails for the config path (2 failed, 6 passed). M2 origin labels removed from both shape messages: both origin pins fail. M3 parser accepted set changed to en, ja: the agreement pin fails. M4 post-coercion guard restored: no pin fails, 8 passed; probe through the restored guard with entry [123, en] answers with the URL rule, Invalid URL in target_urls '123', so the guard never fires and is dead code. |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the diff coverage gate | Completed | 20261218-075532 | 20261218-075532 | Per-member gates pass: ruff format and check, check_mock_patch_targets, check_adr checks, check_test_taxonomy. End-of-batch run for this plan batch: full suite with coverage 20051 passed, 10 skipped in 346.60s; diff-cover --fail-under=90 exit 0 with no lines to measure because both changed scripts/ files are on the coverage omit list, so the gate measured nothing for this batch, recorded rather than worked around. |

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
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-163810_crawlrev012_crawler-docstring-cli-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155222
- **Related target files**: `tests/rag/ingestion/test_crawler_cli_claims.py`
