## Goal
- Replace the seven `config.get` fallbacks with named constructor arguments so no fetch setting is pulled out of a passed-around dict, and keep the documented body bound applied at the parse point (REQ-001, one read per required key; REQ-004, named arguments; REQ-005, effective values unchanged).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Per the plan's Assumptions, the rollback comment at `scripts/rag/ingestion/http_fetcher.py:82-84` records a deliberate intent for an old config file; after the move the default is applied at the parse point, so the comment must say that instead of describing a component-side default.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev001 reads the hop flag from the config dict, which this row removes, so this plan lands first and that flag must then be a named argument; crawlrev006 makes the connection argument required and deletes the per-call branch; crawlrev010 deletes a private constant and the inline resolver; crawlrev013 deletes an unused class-level identity. Line numbers shift once those plans land, so regions are re-located by content.
- `_logged_empty_path` at `scripts/rag/ingestion/http_fetcher.py:91-92` stays as it is (plan Out-of-Scope).

## Design decisions
- Required settings arrive as keyword-only arguments with no default, so a missing value fails at construction with the argument name; the negative test in row 10 asserts that failure as `TypeError` rather than a new branch inside the component (plan Assumption, UNK-06 recommendation taken).
- `_DEFAULT_MAX_BODY_BYTES` at `scripts/rag/ingestion/http_fetcher.py:45` stays as the single definition of the documented default, applied at the parse point by row 8 rather than here.

## Alternatives considered
- Keeping the component-side default for the address-policy inputs to preserve the rollback path for an old config file; rejected, because `REQ-001` and `REQ-004` exist to remove exactly that disagreement, and the plan keeps the default available at the parse point instead.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- Replace the `config: dict` parameter at `scripts/rag/ingestion/http_fetcher.py:74` with required keyword-only arguments: fetch_retry, fetch_timeout, sqlite_timeout, sqlite_busy_timeout_ms, rag_db_path, allowed_private_hosts, max_body_bytes.
- Assign each field from its argument at the seven read lines `:75`, `:76`, `:77`, `:79`, `:81`, `:86`, `:89`; keep the tuple and int conversions.
- Reword the comment at `scripts/rag/ingestion/http_fetcher.py:82-84` so it states the documented default is applied at the parse point, keeping the fail-closed statement true.

### Method
- The field types and names stay identical, so the address-policy checks, the retry loop, and the conditional-header lookup need no change; only the origin of each value moves.

### Details
- Consumer lines stay untouched: `scripts/rag/ingestion/http_fetcher.py:134`, `:170` for the allowlist and the bound, `:205`, `:220`, `:224`, `:226` for the retry count, `:291`, `:295` for the bound, `:329`, `:344-346` for the connection values.

## Compatibility considerations
- The call site `scripts/rag/ingestion/crawler.py:102` breaks until row 8 supplies the values, so this row is validated inside the release unit with phase 4.
- Values for the shipped `config/crawler.toml` are unchanged, which is AC-5; `tests/rag/ingestion/test_crawler_network_policy.py`'s documented-defaults case still passes because its fixture now supplies the same values (row 4).

## Security considerations
- The address-policy inputs are security-relevant: with no component-side default, a caller that omits the allowlist fails at construction instead of silently getting an empty allowlist, which is the fail-closed direction `REQ-004` asks for.

## Rollback considerations
- N/A: revert the commit; the documented default itself is not removed, only where it is applied.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py tests/rag/ingestion/test_crawler_redirects.py -q` after rows 4 and 5 land: green with identical values.
- `rg -c 'config\.get\("' scripts/rag/ingestion/http_fetcher.py` reports zero (AC-1).
- `uv run bandit -r scripts/ -c pyproject.toml` reports no finding in this file at HEAD, and the change adds no branch.

## Completion criteria
- Zero `config.get` reads in this file, seven named arguments with no default, `_DEFAULT_MAX_BODY_BYTES` still defined and applied at the parse point, the comment still accurate, and the recorded test baseline green.

## Out of Scope
- The per-call connection open branch and the empty-path warning branch (crawlrev006); the hop decision (crawlrev001); the shared origin vocabulary (crawlrev010); the class-level identity (crawlrev013); the parse point that supplies the values (row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the config parameter with the seven named arguments | Pending | — | — | |
| 2 | Reword the rollback comment so it stays truthful | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (one read per required key), `REQ-004` (named arguments, no fallback), `REQ-005` (effective values unchanged)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
