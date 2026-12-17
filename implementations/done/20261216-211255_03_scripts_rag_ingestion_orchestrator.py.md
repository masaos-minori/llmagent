## Goal
- Make the persistence guard read the single definition through an import while keeping its `DEBUG` message and `return` shape (REQ-001, single definition; REQ-003, guard decides through it).

## Scope
**Release unit**: single-source language constant

## Assumptions
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 turns the eight `config.get` fallbacks into named arguments, crawlrev004 deletes the dead dequeue clause and fixes the `crawl_site` docstring, crawlrev005 moves the import blocks, crawlrev006 changes the conditional-header call site, crawlrev008 adds the `robots_cache` argument, crawlrev009 adds the session dataclass and reduces helper signatures, crawlrev010 repoints the origin derivations at its shared hop vocabulary, crawlrev011 repoints the import blocks, crawlrev013 changes the client construction; none of them touches the lang guard at `scripts/rag/ingestion/orchestrator.py:309`. This Plan lands first in the recommended order; recorded line numbers shift once the siblings land, so the guard is re-located by content.
- `scripts/rag/ingestion/orchestrator.py` already imports from `rag.ingestion.crawler_utils` at `:30-32`, so no new module or cross-layer import is introduced.
- The guard's message level stays `DEBUG` at `scripts/rag/ingestion/orchestrator.py:310`, which differs from the persister's `WARNING`; REQ-003 preserves that divergence.

## Design decisions
- In-place operand replacement only; the guard's shape, log level, and `return` stay, because the plan's scope excludes unifying the three log shapes.

## Alternatives considered
- Move the guard decision into a shared helper; rejected: `Deletion-First` — no new abstraction is needed for one membership test, and a helper would give the guard a new public surface with one consumer.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Add `_SUPPORTED_LANGS` to the existing import block (`scripts/rag/ingestion/orchestrator.py:30-32`).
- Replace the inline literal at `scripts/rag/ingestion/orchestrator.py:309` with the imported constant (REQ-001, REQ-003).

### Method
- Decision code only: the membership test changes its operand; the log call, the level, and the `return` are untouched.

### Details
- The guard is reached through `crawl_site`; the test that reaches it is added by row 1, which asserts nothing persisted and one `DEBUG` record.

## Compatibility considerations
- Blast radius Low: no signature, return type, or public API change.
- Module size: 14309 B against the 32768 B gate; no split row required.
- Import-layer contract: the added import stays inside `rag.ingestion`; `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept at HEAD.

## Security considerations
- N/A: behavior-preserving; the fail-closed language policy is unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_crawler_integration.py -q`: the new orchestrator-guard case from row 1 passes and the existing skip-shape assertions stay green.
- `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` (REQ-001, REQ-003).
- Coverage: `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`; this file is measured (per-file baseline 99.29%).

## Completion criteria
- The guard reads the imported constant, its `DEBUG` message and `return` shape are unchanged (AC-3), the row 1 guard case passes, and the static gates report no new finding.

## Out of Scope
- The persister guards (row 2); the definition derivation and comment (row 5); the CLI `choices` (row 4); regions owned by crawlrev003, 004, 005, 006, 008, 009, 010, 011, 013.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and replace the literal at `:309` | Completed | 20261217-110100 | 20261217-110300 | Files: scripts/rag/ingestion/orchestrator.py; Step 2 checks clean (freshness unchanged, anchors :30-32/:309 re-verified, guard reads frozenset literal, message DEBUG at :310) import added at :30-33 (isort order by ruff), guard operand replaced at :310 in place; DEBUG message and return unchanged (AC-3); row 1 guard case passes (17 passed) |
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
- **Requirement ID**: `REQ-001` (single definition), `REQ-003` (guard decides through it, behavior preserved)
- **Source issue**: issues/done/20261214-221002_crawlrev002_language-whitelist-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-233936_crawlrev002_language-whitelist-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-211255
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
