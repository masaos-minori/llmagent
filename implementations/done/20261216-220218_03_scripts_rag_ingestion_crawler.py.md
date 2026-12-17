## Goal
- Run the shared validator at the parse point so the stated minimum is executed, and supply the depth value only to the owner (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- The crawl path runs no validator today; the name the issue cites, load_crawler_config, never existed, so the plan's Background records that citation as invalid (file 323 lines, git log -S finds nothing) and the citation check reports it as a finding.
- The new call keeps the existing `ValueError` shape with the missing-key list first and the validator errors after, so `test_several_missing_keys_named_in_declared_order` stays green (plan Assumptions).
- Only two crawler keys overlap the shared minimum set today, the depth key and `sqlite_busy_timeout_ms`, because `ConfigLoader.restrict_to` confines the crawl path to `config/crawler.toml`; no test supplies an out-of-range or non-integer value for any key in the set, so no existing assertion changes (plan Risks).
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 owns the parse-point read shape, crawlrev006 fixes the module docstring's empty citation, crawlrev008 passes the cache, crawlrev011 repoints imports, crawlrev012 corrects docstring claims, crawlrev013 deletes the class-level identity and header dict. Recorded line numbers shift once those plans land, so regions are re-located by content.

## Design decisions
- The rule is stated in `scripts/shared/config_validator.py` (row 4) and executed here, not written as a second sign check in this file (plan Design, Validation ownership).
- `shared.config_validator` is a legal import for `rag.ingestion` per `.importlinter` (`:17`), with `scripts/rag/config_resolution.py:10` as the precedent; the import is added once.

## Alternatives considered
- A sign check written in this file; rejected, it recreates the duplicate range-check pattern this batch exists to remove and leaves the shared constant inert for the crawl path (UNK-01).

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- Call `RagConfigValidator().validate(cfg)` after the missing-key check at `scripts/rag/ingestion/crawler.py:75-79` and before the values are parsed, keeping the single `ValueError` that names every problem with the missing keys first.
- Stop supplying the depth value to `CrawlOrchestrator` and supply it only to `LinkDiscovery` at the construction site `scripts/rag/ingestion/crawler.py:105-110` (row 1 makes the argument required).

### Method
- The presence-only check stays unchanged; the validator call extends it to values, which changes when a bad config fails, not the error class.

### Details
- The parse at `scripts/rag/ingestion/crawler.py:82` stays as the single authoritative read recorded by crawlrev003's row; the orchestrator construction at `:113-120` loses only the depth argument.

## Compatibility considerations
- `tests/rag/ingestion/test_crawler_config_validation.py` is the contract test for this shape and gains the negative case in row 6; the recorded baseline for that file (11 passed at HEAD) stays green as a subset.
- `pyproject.toml:175-176` omits this file from coverage, so `diff-cover` measures nothing here; the plan states that rather than calling the gate passed for this row.
- Eight test modules import this module; the added import adds no cross-layer edge, so the 10 import contracts stay kept.

## Security considerations
- N/A: a negative value now fails at construction instead of producing a crawl that fetches nothing; no policy decision changes.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q`: the existing cases pass unmodified and the negative case from row 6 asserts `ValueError` naming the key (AC-4).
- `uv run pytest tests/rag/ingestion -q` at or above 514 passed, `uv run pytest tests/rag -q` at or above 1050 passed.
- `uv run bandit -r scripts/ -c pyproject.toml` reports no finding in this file at HEAD; `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept.

## Completion criteria
- The stated minimum is executed at the parse point, the required-key `ValueError` shape is unchanged, and the depth value reaches only the owner.

## Out of Scope
- The `_INT_MINIMUMS` entry (row 4); the negative-value test case (row 6); the docstring claims crawlrev012 corrects; the parse shape crawlrev003 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the validator call at the parse point and stop supplying the depth argument to the orchestrator | Completed | — | — | Verification findings: cites match by content, :75-79 is now :76-80, the parse at :82 is :83, the LinkDiscovery construction at :105-110 is :125-130, the orchestrator construction at :113-120 is :133-147, and this file stays in [tool.coverage.run] omit at pyproject.toml:175 so diff-cover measures nothing here. Applied: the validator call sits between the missing-key check and the parse, one ValueError names the missing-key part first then the validator errors. Extra beyond the procedure: the parse point kept a field copy at :113 that AC-1 forbids, so the attribute is gone and the construction reads the parsed local, which also matches the file's own rule that only values it reads stay as attributes |
| 2 | Add or update tests per Validation plan (row 6 case only) | Completed | — | — | Row 6's negative case landed in seq order and the module is 17 passed. Mutation check for the rule: with the validator call replaced by an empty error list the case fails with DID NOT RAISE, reverted after the run. Error text measured at HEAD: single ValueError, missing-key list first, then Configuration key 'max_depth' must be >= 0, got -1 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | bandit reports no finding on this file, lint-imports stays at 10 contracts kept with shared.config_validator as a legal import for rag.ingestion; the required-key ValueError shape is unchanged for the existing cases, which pass unmodified |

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
- **Requirement ID**: `REQ-004` (depth supplied to the owner only), `REQ-005` (the stated minimum is executed at the parse point)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `scripts/rag/ingestion/crawler.py`
