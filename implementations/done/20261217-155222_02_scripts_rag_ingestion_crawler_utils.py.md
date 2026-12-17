## Goal
- Delete the two unreachable post-coercion `isinstance` guards in `parse_target_urls` (`REQ-004`), merge the entry-shape checks of the two entry parsers into one private helper with an origin label (`REQ-003`), and delete `host_is_public` (`REQ-005`).

## Scope
**Release unit**: N/A: no release unit

- In scope: `parse_target_urls`, `parse_targets_file` (shape part only), the new helper, and `host_is_public`. Out of scope: `_ip_is_public`, `resolve_and_classify`, `pinned_url`, the accepted-scheme sets, the accepted-language set, and the `file://` predicate.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (pins written and run green against the current code), then 01 (prose), then 02 (guard deletion, then the shape-helper merge, then `host_is_public` deletion), with 04 and 05 in the same commit as the `host_is_public` deletion, then 06 and 07 (docs). The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed): `crawler.py` already derives `choices` from the hint-language constant, `test_crawler_redirects.py` has 25 tests (not 23), so the deletion delta is 25 to 18. Locate sites by content, not by line number.
- Land as three commits in this order: guard deletion, shape merge, `host_is_public` deletion (the last with documents 04 and 05). Pins from document 03 must be green before and after each.
- crawlrev010 and crawlrev011 add different symbols in this module; compatible.
- `asyncio` and `socket` stay used by `resolve_and_classify`, so no import becomes unused; confirm with `ruff` after the deletion.

## Design decisions
- The helper takes the entry and an origin label and returns the pair `(url, lang)` as `str` values, raising `ValueError` with the same shape message family; scheme and lang rejections stay in each parser because the accepted schemes differ by path (`file://` only on the targets-file path).
- `str()` coercion stays the actual policy; no type check is added, because it would change which rejection fires first for a non-string entry.

## Alternatives considered
- Option A for `host_is_public` (keep it as an API): rejected by git history (commit `e90bf8968` replaced its only production call with `resolve_and_classify`).

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
1. Delete the two guards in `parse_target_urls` and re-run the config-validation tests. 2. Add the shape helper and call it from both parsers. 3. Delete `host_is_public`.

### Method
- Guards: remove the two blocks `if not isinstance(url_raw, str)` and `if not isinstance(lang_raw, str)` with their message, and bind `url, lang = str(entry[0]), str(entry[1])` directly.
- Helper `_entry_pair` (new) taking `entry` and `origin` (a string label): if `entry` is not a `list` or `tuple` or its length is not `_TARGET_URL_ENTRY_LENGTH`, raise `ValueError` naming the origin and the expected shape `[url, lang]`; otherwise return `str(entry[0]), str(entry[1])`.
- `parse_target_urls` calls `_entry_pair(entry, "target_urls")`; `parse_targets_file` calls `_entry_pair(entry, f"targets-file entry [{i}]")`; each keeps its own scheme check and `lang not in _VALID_HINT_LANGS` check with its own message.
- Delete the whole `host_is_public` function; leave `_ip_is_public` untouched.

### Details
- Messages still name the origin; the order stays shape, then scheme, then lang. Record in the deletion commit message the experiment: passing `[123, "en"]` through `parse_target_urls` raises `Invalid URL in target_urls: '123'`, proving the guards were unreachable.
- `rg -n "host_is_public" scripts tests` must be empty after documents 04 and 05 land.

## Compatibility considerations
- Messages for a malformed entry change wording (the Plan records that no test or doc pins literal text); the accepted inputs do not change.

## Security considerations
- N/A: removing `host_is_public` removes an unused pre-request classifier; the address judgment stays with `resolve_and_classify`.

## Rollback considerations
- N/A: revert the commit; the three steps are separate commits.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_cli_claims.py -q`; `uv run pytest tests/rag/ingestion -q`; `ruff`; `mypy`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- One entry-shape helper exists, both origin labels appear in its messages, the two guards and `host_is_public` are gone (`REQ-003`, `REQ-004`, `REQ-005`).

## Out of Scope
- Making type rejection real; `_ip_is_public`; the accepted-scheme and language sets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two unreachable post-coercion guards and run the config-validation tests | Completed | 2026-12-18 | 2026-12-18 | Commit 85e960711. Experiment recorded in the commit message: entry [123, en] answers with the URL rule, Invalid URL in target_urls '123', so the guards could never fire. ruff and mypy green; the three entry-parsing test modules 33 passed. |
| 2 | Add the shared entry-shape helper and call it from both parsers | Completed | 2026-12-18 | 2026-12-18 | Commit 6bb7a30c6. One private helper takes the entry and an origin label, returns the pair as str values, and raises the shape message naming the origin; both parsers call it and keep their own scheme and lang rejections. Order stays shape, scheme, lang. Pins green after the merge. Config-path wording now uses the origin-labelled family; no test or doc pinned the old literal text. |
| 3 | Delete `host_is_public` (with documents 04 and 05) | Completed | 2026-12-18 | 2026-12-18 | Commit 746bd4dab with documents 04 and 05. _ip_is_public untouched; asyncio and socket stay used by resolve_and_classify, confirmed by ruff. grep for the deleted name in scripts and tests is empty. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-075532 | 20261218-075532 | Per-member gates green: ruff format and check, mypy, check_mock_patch_targets, check_workitem_structure, check_docstrings, check_module_size, bandit for this module (0 findings), lint-imports (10 kept contracts). End-of-batch run for this plan batch: full suite with coverage 20051 passed, 10 skipped in 346.60s; diff-cover --fail-under=90 exit 0 with no lines to measure because both changed scripts/ files are on the coverage omit list, recorded rather than worked around. |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-163810_crawlrev012_crawler-docstring-cli-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155222
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
