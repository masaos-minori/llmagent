## Goal
- Add resolve_auto_lang next to `detect_lang` as the single owner of the `auto` fallback (`REQ-004`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the new function only. `detect_lang` and its length guard are unchanged; the module is coverage-omitted by `pyproject.toml`, so document 08 covers the behavior.

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- crawlrev010's procedure also edits this module (shared hop vocabulary): compatible, a different region; either order works.
- Equivalence (Plan Design): `detect_lang` returns `None` for text shorter than `MIN_TEXT_LENGTH_FOR_DETECTION`, so `detect_lang(text) or "en"` reproduces the resolver's short-text branch and `crawl_persister.py`'s `auto` branch for every input.
- Findings: the equivalence was re-checked at HEAD against both call sites. For short text the resolver's guard and the persister's expression both yield `en` for the auto hint; for a given non-auto hint with short text the resolver falls through to the hint because `detect_lang` returns `None`, which the single-owner shape reproduces. crawlrev010's procedures for this module are already implemented in the same change set, in the hop-vocabulary region, so this addition does not touch them.

## Design decisions
- resolve_auto_lang (new) lives beside `detect_lang` and the length constant so the fallback has one owner; its docstring states the dependence on `detect_lang`'s length guard (Plan risk).

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
1. Add the function after `detect_lang`. 2. Run the single-owner test.

### Method
- Add `resolve_auto_lang` (new) taking a `text` string and returning `str`: return `detect_lang(text) or "en"`; the docstring says it is the single owner of the `auto` hint rule, that short text yields `en` because `detect_lang` guards on `MIN_TEXT_LENGTH_FOR_DETECTION`, and that a change to that guard moves this answer.

### Details
- Do not touch `detect_lang`, `_SUPPORTED_LANGS`, or `_VALID_HINT_LANGS`.

## Compatibility considerations
- Additive; no caller changes behavior.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_page_content.py tests/rag/ingestion/test_crawl_persister_lang.py -q`; `ruff`; `mypy`.

## Completion criteria
- resolve_auto_lang exists and both call sites read it (`REQ-004`).

## Out of Scope
- The language-set constants (crawlrev002); the hop vocabulary (crawlrev010).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add resolve_auto_lang after `detect_lang` | Completed | 20261217-234344 | 20261217-234344 | resolve_auto_lang added after detect_lang with the single-owner docstring naming the guard dependency |
| 2 | Run the single-owner tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-234344 | 20261217-234344 | the single-owner test is green; the module is on the coverage omit list so its changed lines measure nothing for diff-cover |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
