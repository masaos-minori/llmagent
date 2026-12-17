## Goal
- Make the definition the authority: express the hint domain as the accepted set plus `auto`, and state in one comment that the guards are a backstop for callers that bypass config validation (REQ-002, one hint definition; REQ-004, the role comment).

## Scope
**Release unit**: single-source language constant

## Assumptions
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev010 adds the shared hop vocabulary in the same constant neighborhood, crawlrev011 adds its single `auto` fallback function next to `detect_lang`, crawlrev012 replaces two entry-shape checks with one helper, crawlrev013 adds the request-identity constants after crawlrev010's constants. None of them reads or redefines the two lang constants at `scripts/rag/ingestion/crawler_utils.py:29` and `:31`; recorded line numbers shift once the siblings land, so the definitions are re-located by content.
- Taken recommendation (UNK-02, non-blocking, needs owner confirmation before the implementation commit): the three guard sites are a backstop, not the enforcement point, because the hint validators at `scripts/rag/ingestion/crawler_utils.py:80` and `:318` already reject a hint outside the domain.
- Taken recommendation (UNK-01): the crawler set stays separate from `scripts/rag/ingestion/document_persistence.py:17`; no shared owner is assumed.
- Taken recommendation (UNK-03): derive `_VALID_HINT_LANGS` rather than keep a second literal.

## Design decisions
- No new module or helper: the definition already lives in the module both guards import from, so making it the authority adds no abstraction (`Deletion-First`).
- One comment at the definition instead of three per-site comments, because after the change the guard reads the named constant, which makes the role visible at each site.
- Moving the set to `scripts/shared/` is rejected: it creates a cross-layer import the issue's constraints exclude.
- The derivation keeps every observable value identical: `sorted()` of `_SUPPORTED_LANGS | {"auto"}` produces the same ordering as today's literal, so the two error messages at `scripts/rag/ingestion/crawler_utils.py:82` and `:320` are byte-identical.

## Alternatives considered
- A comment at each of the three guard sites; rejected: three comments to keep in sync is the same duplication this Plan removes (recorded in the Plan's Implementation Intent).

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
- Express `_VALID_HINT_LANGS` at `scripts/rag/ingestion/crawler_utils.py:31` as `_SUPPORTED_LANGS | {"auto"}` (REQ-002 / AC-4).
- Write one comment above the definitions at `scripts/rag/ingestion/crawler_utils.py:29-31` naming the guards as a backstop and `parse_target_urls` (`:318`) and `parse_targets_file` (`:80`) as the enforcement point (REQ-004 / AC-5).

### Method
- Constant definition and one comment; no function body changes, so `radon cc` C (11) at `resolve_and_classify` does not move.

### Details
- `scripts/rag/ingestion/language_resolver.py:26`'s docstring is the only place the constant name appears in code today; after this row the promise is enforced by the guards, so no wording change is needed there (read-only reference).

## Compatibility considerations
- Blast radius Medium: the definition is read by 8 importing modules plus 3 test modules; the change is behavior-preserving so existing assertions stay valid.
- Module size: 12178 B against the 32768 B gate.
- `tools/check_docstrings_baseline.txt` already baselines this file as `missing separator`; this row changes no docstring, so the baseline entry stays.
- Import-layer contract: no new cross-layer import.

## Security considerations
- N/A: behavior-preserving; the fail-closed hint validation path is unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_config_validation.py -q`: green, and the rejected-value message text matches the derived ordering.
- Mutation check AC-8 on this row: add `"de"` to `_SUPPORTED_LANGS`, confirm `test_unsupported_lang_returns_zero_and_writes_nothing` fails, then revert before the commit.
- `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `uv run vulture scripts/ --min-confidence 80`, `uv run bandit -r scripts/ -c pyproject.toml` (all Requirement IDs).
- Coverage: this file is in `[tool.coverage.run] omit` (`pyproject.toml:175-176`), so changed lines cannot be measured by `diff-cover`; recorded rather than worked around.

## Completion criteria
- The definition carries the role comment naming both validators (AC-5), `rg -n '"en", "ja", "auto"' scripts/rag/ingestion` reports only the definition line (AC-4), the mutation check fails on the test, and the static gates report no new finding.

## Out of Scope
- The guard operands (rows 2, 3); the CLI `choices` (row 4); merging with `scripts/rag/ingestion/document_persistence.py:17`; renaming `_SUPPORTED_LANGS`; any `docs/` change (AC-6 read-back only); the `auto` resolution duplication (crawlrev011); the hop vocabulary (crawlrev010); the request identity constants (crawlrev013).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Derive `_VALID_HINT_LANGS` and write the role comment | Completed | 20261217-110432 | 20261217-111100 | Files: scripts/rag/ingestion/crawler_utils.py; Step 2 checks clean (freshness unchanged, anchors :28-31 re-verified, validators :81/:319 read _VALID_HINT_LANGS with sorted() in their messages, so deriving the set keeps both messages byte-identical) derived `_VALID_HINT_LANGS` as `_SUPPORTED_LANGS` union `{auto}` at :34 and added the one backstop comment above the definitions at :28-30 (enforcement point named: parse_targets_file :83, parse_target_urls :321). Mutation check AC-8: adding "fr" made tests/rag/ingestion/test_crawl_persister_lang.py::TestSaveAutoResolution::test_unsupported_lang_returns_zero_and_writes_nothing fail (1 failed 16 passed), then reverted; file back to 17 passed. Finding: AC-8 names adding "de", but "de" is asserted unsupported by the parametrized case test_skip_branches_return_none_and_write_nothing[unsupported-lang] and by row 1's guard case, so "de" fails those instead; the named test needs "fr". Either mutation proves the guards read the definition. |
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
- **Requirement ID**: `REQ-002` (one hint definition), `REQ-004` (role comment at the definition)
- **Source issue**: issues/done/20261214-221002_crawlrev002_language-whitelist-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-233936_crawlrev002_language-whitelist-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-211255
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
