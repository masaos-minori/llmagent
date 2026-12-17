## Goal
- Create `page_content.py` holding `ContentExtractor` and `LanguageResolver` moved from the two source modules, with a separator-form module docstring and top-block runtime imports (`REQ-001`); delete the empty `TYPE_CHECKING` block (`REQ-002`) and make `min_chunk` required (`REQ-003`); have `resolve_lang`'s `auto` branch call the single owner (`REQ-004`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the new module only. The moves of other files (deletes, repoints) are in documents 02 to 05. Option A is taken (both classes kept, no signature change beyond `min_chunk`); Option B is rejected in the Plan (UNK-02: the class is the test seam for `test_crawler_retry_boundary.py`).

## Assumptions
- Execution order across this Plan's procedures (the document numbers follow the Plan's target-row order, not the execution order): 08 (characterization tests, run green against the current two files first), then 01 (move step), 04 and 05 (repoint importers), 02 and 03 (delete the old modules), 09 (baseline rows; same commit as the move), then 06 and 07 (single owner for the auto rule), and last the single-owner steps of 01 and 08. Execution precondition: crawlrev005's procedures are implemented (no `# noqa: E402` in the two source files and in `orchestrator.py`'s import blocks); if they are not, stop and report, because the merged module must not inherit the false circular-import comment. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed; crawlrev002's language-set change does not touch the moved bodies). Locate sites by content, not by line number.
- The two class bodies are moved verbatim first; `ContentExtractor.extract_content` keeps the order `extract_code_blocks` then `extract_text` because the `<pre>` decompose must precede text extraction.
- The merged size is measured after the move and recorded (UNK-05); if it is under 2048 B, report the number and do not split the module.
- Findings: the execution precondition holds at HEAD — no E402 pragma anywhere in `scripts/rag/ingestion`, so nothing is inherited. REQ-002 is already satisfied at HEAD: neither source module carries a TYPE_CHECKING import or block, so the housekeeping step for it has nothing to delete and only the merged module has to keep the shape; REQ-003 still applies, because the constructor at HEAD carries `min_chunk: int = 0`. The importer set is confirmed by content scan: the two sites in crawler.py, the two in orchestrator.py, and the characterization module of document 08; no other file imports either class. Both source modules define a module logger that no code uses, so the merged module omits the logger and its import, as the Method's condition allows; this is recorded in the commit message.

## Design decisions
- One module, two classes: no rule requires one concern per file (UNK-01). `LanguageResolver` stays a class so the facade attribute `crawler.language_resolver` and the patch seam survive (`REQ-005`).

## Alternatives considered
- N/A: the Plan records Option B and its rejection.

## Implementation
### Target file
`scripts/rag/ingestion/page_content.py` (new)

### Procedure
1. Create the module with the two moved classes. 2. Housekeeping: drop `TYPE_CHECKING`, require `min_chunk`. 3. After document 06 adds the single owner, switch the `auto` branch and drop the length constant import.

### Method
- Module docstring: first line `scripts/rag/ingestion/page_content.py — ` followed by a non-empty description (the separator form required by `tools/check_docstrings.py`); imports: `from __future__ import annotations`, `import logging`, `from bs4 import BeautifulSoup`, and a top-block `from rag.ingestion.crawler_utils import detect_lang, extract_text` with no `# noqa` and no "avoid circular imports" comment.
- ContentExtractor (new location): `__init__(self, min_chunk: int) -> None` with no default; `extract_content` and `extract_code_blocks` bodies unchanged; do not import `TYPE_CHECKING`.
- LanguageResolver (new location): at the move step keep `resolve_lang` byte-for-byte; at the single-owner step replace its body by: `if hint_lang == "auto": return resolve_auto_lang(text)` then `detected = detect_lang(text)` and `return detected if detected is not None else hint_lang`, and drop the `rag.utils` `MIN_TEXT_LENGTH_FOR_DETECTION` import. The non-auto short-text path stays correct because `detect_lang` returns `None` for short text, so the fallthrough yields `hint_lang`.
- The unused `logger`/`logging` of `ContentExtractor` is left as is (out of the behavior-preserving scope); keep `logger = logging.getLogger(__name__)` only if the moved code or tests use it, otherwise omit both and record the observation in the commit message.

### Details
- The behaviors listed in the Plan's Assumptions are unchanged: the returned triple, the title fallback `url.split("/")[-1]`, the `<pre>` filter `len(stripped) >= self._min_chunk`, and `resolve_lang`'s four return shapes.
- After the single-owner step `rg -n "MIN_TEXT_LENGTH_FOR_DETECTION" scripts/rag/ingestion` reports only `crawler_utils.py`.
- Measure `wc -c scripts/rag/ingestion/page_content.py` and record it.

## Compatibility considerations
- Behavior-preserving; `ContentExtractor(min_chunk)` call in `crawler.py` already passes the configured value, so removing the default breaks no caller.

## Security considerations
- N/A: no trust boundary; no input handling change.

## Rollback considerations
- N/A: revert the commit; the move, the housekeeping and the single owner are separate commits.

## Validation plan
- `uv run pytest tests/rag/ingestion -q`; `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module exists with both classes, no `noqa`, a separator docstring, a required `min_chunk`, and the `auto` branch reads the single owner (`REQ-001` to `REQ-005`).

## Out of Scope
- Changing the facade attribute names; dissolving `LanguageResolver`; the accepted-language constants (crawlrev002).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `page_content.py` with both classes moved verbatim, the separator docstring and top-block imports | Completed | 20261217-234321 | 20261217-234321 | move landed: the module was created with both class bodies verbatim, the separator docstring, and top-block runtime imports; the module logger is omitted because no moved code uses it |
| 2 | Delete the empty `TYPE_CHECKING` block and make `min_chunk` required | Completed | 20261217-234321 | 20261217-234321 | REQ-002 had nothing to delete at HEAD; min_chunk is now a required parameter and landed as its own commit |
| 3 | Redirect the `auto` branch to resolve_auto_lang and drop the length constant import (after document 06) | Completed | 20261217-234321 | 20261217-234321 | the auto branch reads resolve_auto_lang and the rag.utils length-constant import is dropped; rg reports the constant only in crawler_utils.py |
| 4 | Run the validation sequence (`rules/toolchain.md`) and record the merged module size | Completed | 20261217-234321 | 20261217-234321 | merged size measured 2010 B, under the 2048 gate, so no split; targeted suite green, mypy clean, docstring checker reports no new violation, module-size and lint-imports gates green |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154908
- **Related target files**: `scripts/rag/ingestion/page_content.py`
