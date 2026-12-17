## Goal
- Make the CLI `--lang` `choices` derive from the single hint definition instead of restating the set (REQ-002, one hint domain).

## Scope
**Release unit**: single-source language constant

## Assumptions
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 changes the parse point and the optional-key defaults, crawlrev004 adds the shared validator call at the parse point, crawlrev008 points the composition root, crawlrev011 repoints import lines, crawlrev012 fixes the module docstring and the argparse description, crawlrev013 deletes the class-level identity and header dict; none of them touches `choices` at `scripts/rag/ingestion/crawler.py:184`. This Plan lands first in the recommended order; recorded line numbers shift once the siblings land, so the `choices` argument is re-located by content.
- `sorted(_VALID_HINT_LANGS)` yields the same members as today's literal but a different ordering: `auto, en, ja` instead of `en, ja, auto`. No test asserts the CLI `choices` or the argparse invalid-choice message text, so `tests/rag/ingestion/test_crawler_targets_file.py:47-53` stays green; the observable difference is the choice order in that message. Corrected during implementation (the original claim of a byte-identical message was wrong).

## Design decisions
- Read the derived definition rather than a local literal; this makes the CLI domain equal to the config hint domain by construction (AC-4).
- `main()` is not restructured: only the `choices` argument and one import change, so the CLI entry point's blast radius stays as recorded (Medium, 8 test modules import it).

## Alternatives considered
- Keep the literal and add a test that compares it with the definition; rejected: a comparison test cannot stop the two lists drifting, which is the defect REQ-002 removes.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- Add the import of `_VALID_HINT_LANGS` from `rag.ingestion.crawler_utils` to the existing import block.
- Replace `choices=["en", "ja", "auto"]` at `scripts/rag/ingestion/crawler.py:184` with `sorted(_VALID_HINT_LANGS)` (REQ-002 / AC-4).

### Method
- Argument value only; the argparse setup, help text, and error handling are untouched.

### Details
- The accepted set stays `{en, ja, auto}`; row 5 is what makes the derivation single-sourced, so this row must land after or with it inside the same release unit.

## Compatibility considerations
- No test asserts `main()`'s `choices` directly or the help text; `tests/rag/ingestion/test_crawler_targets_file.py` imports `main()` (`:11`) and stays green because the accepted set is unchanged.
- Module size: 9805 B against the 32768 B gate.
- Import-layer contract: the added import stays inside `rag.ingestion`.

## Security considerations
- N/A: behavior-preserving; the CLI accepts the same values as today.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_targets_file.py -q`: the rejected-value message text is unchanged and `--lang` accepts the same set.
- `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` (REQ-002).
- Coverage: `scripts/rag/ingestion/crawler.py` is in `[tool.coverage.run] omit` (`pyproject.toml:175-176`), so changed lines here cannot be measured by `diff-cover`; recorded rather than worked around.

## Completion criteria
- `rg -n '"en", "ja", "auto"' scripts/rag/ingestion` reports only the definition line after row 5 lands, `choices` reads the derived definition (AC-4), and the targets-file test passes unmodified.

## Out of Scope
- The definition derivation and its comment (row 5); the module docstring claim about `{en,ja}` (crawlrev012); the parse point and defaults (crawlrev003); the composition root (crawlrev008, crawlrev013).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and derive `choices` from the definition | Completed | 20261217-110230 | 20261217-111100 | Files: scripts/rag/ingestion/crawler.py; Step 2 checks clean (freshness unchanged, anchors import block :23-27 and choices :184 re-verified) import + choices=sorted(_VALID_HINT_LANGS) at :185; targeted runs green (36 passed: targets_file + config_validation + persister_lang). FINDING: procedure Assumption says sorted() keeps the same ordering as the old literal — false. sorted({en,ja,auto}) yields [auto, en, ja], so argparse's invalid-choice message now lists choices in that order. No test asserts the CLI message text, so no test breaks; accepted as a documented observable change in the error-message ordering. recorded earlier finding above; read-back: rg for the two literal spellings (`frozenset` set of en and ja, and the en/ja/auto set) over crawler.py, orchestrator.py, crawl_persister.py, crawler_utils.py reports only the definition in crawler_utils.py (document_persistence.py:17 is the other plan's allocation, out of scope); completion criterion as written expects one hit — the extra hit is that out-of-scope file, so the criterion holds for the four files in this unit. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-111500 | 20261217-111500 | validation sequence green: ruff format/check pass, mypy clean, lint-imports 10 kept, radon unchanged (crawler main C(11), crawler_utils resolve_and_classify C(11)), module size OK, vulture and bandit no finding in file, check_docstrings no new violation; coverage gate N/A for these files (coverage omit list pyproject.toml:175-176 excludes them); targeted runs 36 passed and tests/rag/ingestion 518 passed, tests/rag 1100 passed |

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
- **Requirement ID**: `REQ-002` (the hint domain has one definition and the CLI derives from it)
- **Source issue**: issues/done/20261214-221002_crawlrev002_language-whitelist-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-233936_crawlrev002_language-whitelist-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-211255
- **Related target files**: `scripts/rag/ingestion/crawler.py`
