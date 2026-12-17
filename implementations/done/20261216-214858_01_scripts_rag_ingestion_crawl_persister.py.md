## Goal
- Remove the component-side fallback for the crawl source directory so the single parse point is the only place that value is decided (REQ-001, one read per required key; REQ-004, named constructor argument).

## Scope
**Release unit**: N/A: the plan's unit lists phases 2, 3, 4; this row's step is phase 1 and is a member only through phase 4's call site

## Assumptions
- Per the plan's recorded answer to the issue's third open question (UNK-03, recommendation taken, not owner-confirmed): the "rag-src" fallback is leftover, not support for a caller that builds the persister without config.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev002 reads the imported language constant at the write sites, crawlrev005 moves imports, crawlrev007 folds the payload builder, crawlrev011 repoints one call; all of them read the field this row supplies, so this row lands first in the recorded order. Line numbers shift once those plans land, so regions are re-located by content.

## Design decisions
- The value arrives as a required keyword-only argument, so a missing value fails at construction with the argument name; no default remains at the component boundary (`REQ-004`).
- No validation code is added inside the component: the required-key check stays in `scripts/rag/ingestion/crawler.py` (plan Design, no second validator).

## Alternatives considered
- Keep `config: dict` and validate inside the component; rejected, it duplicates the contract `tests/rag/ingestion/test_crawler_config_validation.py` already owns.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`

### Procedure
- Replace the `config: dict` parameter at `scripts/rag/ingestion/crawl_persister.py:50` with a required keyword-only argument named rag_src_dir.
- Assign the field from the argument at `scripts/rag/ingestion/crawl_persister.py:51`, deleting the "rag-src" fallback; the `Path` conversion stays on that line so the field type is unchanged.

### Method
- The `__init__` body keeps its shape: one assignment, same annotation, so the write sites that read the field need no change.

### Details
- The field is read at `scripts/rag/ingestion/crawl_persister.py:108`, `:127`, `:154`; those lines are untouched.

## Compatibility considerations
- The only production construction site is `scripts/rag/ingestion/crawler.py:112`, which breaks until row 8 supplies the value, so this row is validated together with phase 4 as part of the release unit; the test call sites are row 2's document.
- Deleting the fallback changes behavior only for a caller that supplies no value: it now fails at construction instead of writing to a process-relative directory, which is the fail-closed posture `scripts/rag/ingestion/crawler.py:39-48` states.

## Security considerations
- N/A: no path handling changes; the change removes a path that could be chosen by default.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after the call sites in row 2 move: green with the same supplied values.
- `rg -c 'config\.get\("' scripts/rag/ingestion/crawl_persister.py` reports zero (AC-1).
- The full sequence per `rules/tool-gates.md`: `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (730 source files at HEAD), `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept.

## Completion criteria
- The constructor names the setting it consumes and holds no default for it; the recorded baseline for the test file (15 passed) stays green with identical values; AC-1 reports zero for this file.

## Out of Scope
- The write sites and the language constant (rows of crawlrev002 and crawlrev007); the test call shapes (row 2); the parse point that supplies the value (row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the config parameter with the named argument and delete the fallback | Completed | 20261217-121100 | 20261217-121100 | Files: scripts/rag/ingestion/crawl_persister.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified because the file changed since revision d7e99d625b02). Line drift: procedure cites :50 and :51, current source is :51 and :52; field-read cites :108/:127/:154 are :109/:128/:155. Applied: config: dict replaced by required keyword-only rag_src_dir, assignment reads the argument with no default and keeps the Path conversion so the field type is unchanged |
| 2 | Add or update tests per Validation plan (row 2 call shapes only) | Completed | 20261217-121630 | 20261217-124600 | not run yet: the five call sites are row 2's document and still pass a dict, so this file's targeted test cannot pass until row 2 lands; recorded red state, not a blocker Row 2's five call shapes have landed, so the five direct constructions are green. The file's run is 9 passed 8 failed at 20261217-121600; all 8 failures come from the WebCrawler construction at scripts/rag/ingestion/crawler.py:113, attributed to row 8 in the same release unit, so this step cannot close until row 8 supplies the value. Completion criterion's 15 passed baseline count is now 17 collected Recorded red state cleared at the end-of-unit run. The file's module is 17 passed at 20261217-124600, the 9 passed that were green plus the 8 that depended on row 8 supplying rag_src_dir at the parse point. Completion criterion met, the call shapes read as keyword arguments and the fallback is gone. File remains covered at 100 percent in the diff-cover run |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-121230 | 20261217-124700 | ruff format --check and check pass; run_validation_gates.py fast mode all Pass for this file (contract drift, module size, mock patch targets, docstrings, ADR three checks); radon no C or higher, vulture and bandit no finding in file; AC-1 reports zero config.get for this file. mypy reports 2 findings at scripts/rag/ingestion/crawler.py:113 (the construction call), the expected red state row 8 resolves inside the release unit per this procedure's Compatibility considerations. File count is 728 source files at HEAD, not the recorded 730; change adds no file Closed at the end-of-unit run, full suite 19849 passed 1 skipped, tests/rag/ingestion 523 passed and tests/rag 1105 passed. mypy reports no issues across scripts/ tests/eventbus tools, so the 2 call-arg findings recorded for this file at crawler.py are gone. run_validation_gates.py fast mode all Pass, ruff format check and check clean, bandit at the CI gate level reports no finding in this file, vulture clean, radon no C or higher, lint-imports stays at 10 contracts kept. File measured at 100 percent in the diff-cover run, the target closest to the 90 percent threshold in the plan's validation quality baseline. File count is 728 source files at HEAD, not the recorded 730 |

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
- **Requirement ID**: `REQ-001` (each required key read once at the parse point), `REQ-004` (component constructors take named arguments, no fallback)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
