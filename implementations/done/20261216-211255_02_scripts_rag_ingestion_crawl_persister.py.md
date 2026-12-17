## Goal
- Make the two rejection guards read the single definition through an import while keeping their message text, level, and return shape (REQ-001, single definition; REQ-003, guards decide through it).

## Scope
**Release unit**: single-source language constant

## Assumptions
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 replaces the `config.get("rag_src_dir", ...)` fallback with a named argument, crawlrev005 moves the import block and deletes its `# noqa: E402` comments, crawlrev007 deletes `self.CrawlJsonPayload` and moves the envelope constants, crawlrev011 redirects the `auto` branch; none of them touches the lang guard literals at `scripts/rag/ingestion/crawl_persister.py:77` and `:145`. This Plan lands first in the recommended order; recorded line numbers shift once the siblings land, so each guard is re-located by content.
- `scripts/rag/ingestion/crawl_persister.py` already imports from `rag.ingestion.crawler_utils` at `:23-26`, so no new module or cross-layer import is introduced.

## Design decisions
- Replace the literal with the imported constant in place; the guard keeps its own message text and level, which REQ-003 fixes — unifying the three log shapes is out of scope.
- `ruff` rule `I` (isort, selected at `pyproject.toml:110`) sorts the added name inside the existing multi-name import block, so the import block text changes even though behavior does not.

## Alternatives considered
- Keep the inline literal and add a comment pointing at the definition; rejected: it leaves the guard able to disagree with the definition, which is the defect REQ-001 removes.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`

### Procedure
- Add `_SUPPORTED_LANGS` to the existing import block (`scripts/rag/ingestion/crawl_persister.py:23-26`).
- Replace the inline literal at `scripts/rag/ingestion/crawl_persister.py:145` (HTTP path), then the one at `:77` (local path), one at a time, running the targeted test file after each replacement.

### Method
- Decision code only: the membership test changes its operand; nothing else in the guard, the log call, or the return value moves.
- Keep the return values (`0` for the local path, `None` for the HTTP path) and the skip contract exactly as they are.

### Details
- Log level and message text stay: `WARNING` at `scripts/rag/ingestion/crawl_persister.py:78-80` and `:146`.
- The `auto` resolution block at `scripts/rag/ingestion/crawl_persister.py:73-76` is not touched here; it is crawlrev011's scope.

## Compatibility considerations
- Blast radius Low: no signature, return type, or public API change; consumers are the composition root and the lang test module.
- Module size: 6778 B against the 32768 B gate, so no split row is required.
- Import-layer contract: the added import stays inside `rag.ingestion`; `.importlinter` needs no change.

## Security considerations
- N/A: behavior-preserving; the fail-closed language policy is unchanged, only its source of truth moves.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after each replacement: existing characterization tests pass unmodified, and the row 1 identity assertion passes after this row.
- `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run vulture scripts/ --min-confidence 80`, `uv run bandit -r scripts/ -c pyproject.toml` (REQ-001, REQ-003).
- Coverage: `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`; this file is measured (per-file baseline 92.42%, the closest Python target to the threshold) and the change adds no branch.

## Completion criteria
- `rg -n 'frozenset\(\{"en", "ja"\}\)' scripts/rag/ingestion` reports one hit at `scripts/rag/ingestion/crawler_utils.py` after all rows land; the guards read the imported constant; messages, levels, and return values are unchanged (AC-1, AC-3); the static gates report no new finding.

## Out of Scope
- The orchestrator guard (row 3); the definition derivation and comment (row 5); the CLI `choices` (row 4); the `auto` resolution duplication (crawlrev011); merging with `scripts/rag/ingestion/document_persistence.py:17`; unifying the log messages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and replace the literal at `:145`, then the one at `:77` | Completed | 20261217-105904 | 20261217-110100 | Files: scripts/rag/ingestion/crawl_persister.py; Step 2 checks clean (freshness unchanged, anchors :23-26/:77/:145 re-verified) import added (isort order verified by ruff); :145 then :77 replaced, targeted file run after each: 2 failed 15 passed throughout — the 2 failures are row 1's red-first cases; crawl_persister half of the identity assertion passes now, orchestrator half waits for row 3 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-111700 | 20261217-111700 | validation sequence green: ruff format/check pass, mypy clean, lint-imports 10 kept, radon no new grade, module size OK, vulture and bandit no finding in file, check_docstrings no new violation; coverage from the end-of-unit batch run (diff-cover 100% on changed lines, gate >=90) |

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
- **Requirement ID**: `REQ-001` (single definition), `REQ-003` (guards decide through it, behavior preserved)
- **Source issue**: issues/done/20261214-221002_crawlrev002_language-whitelist-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-233936_crawlrev002_language-whitelist-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-211255
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
