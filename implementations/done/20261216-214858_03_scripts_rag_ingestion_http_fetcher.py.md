## Goal
- Replace the seven `config.get` fallbacks with named constructor arguments so no fetch setting is pulled out of a passed-around dict, and keep the documented body bound applied at the parse point (REQ-001, one read per required key; REQ-004, named arguments; REQ-005, effective values unchanged).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Per the plan's Assumptions, the rollback comment at `scripts/rag/ingestion/http_fetcher.py:82-84` records a deliberate intent for an old config file; after the move the default is applied at the parse point, so the comment must say that instead of describing a component-side default.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev001 reads the hop flag from the config dict, which this row removes, so this plan lands first and that flag must then be a named argument; crawlrev006 makes the connection argument required and deletes the per-call branch; crawlrev010 deletes a private constant and the inline resolver; crawlrev013 deletes an unused class-level identity. Line numbers shift once those plans land, so regions are re-located by content.
- `_logged_empty_path` at `scripts/rag/ingestion/http_fetcher.py:91-92` stays as it is (plan Out-of-Scope).
- Verification finding: `crawlrev001` landed before this row, so the file had an eighth `config.get` read, `skip_external` (added at `scripts/rag/ingestion/http_fetcher.py`, the line the recorded revision did not contain), and the procedure's seven-argument list cannot satisfy AC-1 without it. Per the plan's recorded dependency (Step 8b: this plan removes that config-dict read, so the flag becomes a named argument from the parse point), `skip_external` is taken as an eighth required keyword-only argument, and its comment is reworded with the same intent as step 2's.
- Verification finding: the allowlist argument is typed `Iterable[str]` with a `collections.abc` import, the repository's convention for a converted collection, so a test fixture that passes a list stays type-correct under the recorded mypy command; the `tuple` conversion on the assignment keeps the field type as the procedure states.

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
| 1 | Replace the config parameter with the seven named arguments | Completed | 20261217-121813 | 20261217-121813 | Files: scripts/rag/ingestion/http_fetcher.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Line drift from the recorded revision: the file gained the crawlrev001 skip_external read, so the procedure cites :74 and the seven reads at :75-89, current pre-change source was :75 and reads at :76-95. Applied: eight required keyword-only arguments, the eight named plus skip_external per the added Assumption, each field assigned from its argument with the int, float, str, and tuple conversions kept. Import added for Iterable, the repository convention, so no file count change |
| 2 | Reword the rollback comment so it stays truthful | Completed | 20261217-121813 | 20261217-121813 | Reworded the network-policy comment: it now states the documented default for the bound is applied at the parse point in scripts/rag/ingestion/crawler.py and that omission fails at construction, which keeps the fail-closed statement true. The crawlrev001 comment above the flag is reworded for the same reason, it no longer describes reading a config dict. The consumer lines the procedure lists stay untouched, so the address-policy checks, retry loop, and conditional-header lookup are unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-121830 | 20261217-124600 | AC-1 reports zero config.get for this file. ruff format --check and check pass; run_validation_gates.py fast mode all Pass for this file (contract drift, module size, mock patch targets, docstrings, metadata field policy, ADR three checks); bandit at the CI gate level reports no finding in this file and the change adds no branch; vulture clean; radon reports C at fetch_html and _hop_policy, both pre-existing at HEAD and unchanged by this change, so no new complexity. Targeted tests cannot pass yet: the constructions in rows 4 and 5 still pass a dict, a recorded red state inside the release unit, and mypy reports 11 call-arg findings at scripts/rag/ingestion/crawler.py:103 and :113, which row 8 resolves at the parse point. File count is 728 source files at HEAD, not the recorded 730 Cleared at the end-of-unit run, mypy reports no issues across scripts/ tests/eventbus tools, so the 11 call-arg findings at crawler.py are gone. Target modules green, test_crawler_network_policy 24 passed and test_crawler_redirects 25 passed at 20261217-124600. Full suite 19849 passed 1 skipped, this file 100 percent in diff-cover. The radon C grades at fetch_html and _hop_policy stay the pre-existing ones recorded at HEAD |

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
