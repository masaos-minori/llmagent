## Goal
- Keep the address-policy coverage intact when the fetcher's fallbacks go: the fixture supplies the two policy values explicitly and every construction uses the named-argument form (REQ-006, test values unchanged).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Companion row of row 3 in the plan's classification; it has its own procedure content here because the fixture gains keys and every call site changes shape, so this document was generated per row, matching the earlier cycles of this batch.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev001 re-pins one hop assertion and crawlrev006 passes a connection at two sites; this row changes only the construction shape and the fixture contents. Recorded line numbers shift once those plans land, so sites are re-located by content.

## Design decisions
- The fixture returns keyword arguments rather than a dict, so the thirteen sites keep one shared source of values; the values are the ones the fallbacks produced.
- Verification finding: a pytest fixture cannot return keyword arguments, so the shared source stays a dict and each site unpacks it as keyword arguments, `HttpFetcher(**fetch_config)`, which keeps the named-argument call form `REQ-004` requires. The three override sites keep their dict copy and unpack it the same way.
- Verification finding: the fixture must also carry `skip_external`, because row 3 records it as an eighth required argument, so the fixture supplies `True`, the value the fallback produced. Recorded line numbers shifted with the crawlrev001 additions; the sites were re-located by content.
- `test_documented_defaults_stay_fail_closed` keeps its outcome; its docstring and the comment at `tests/rag/ingestion/test_crawler_network_policy.py:350` must state that the values now come from the fixture, not from a component default, because the case no longer exercises a fallback.

## Alternatives considered
- Rewriting all thirteen sites individually while keeping the fixture as a dict; rejected: the same values would be written thirteen times, and the plan's requirement is that test values stay identical with one source.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_network_policy.py`

### Procedure
- Extend `fetch_config` at `tests/rag/ingestion/test_crawler_network_policy.py:42-51` with allowed_private_hosts as an empty tuple and max_body_bytes as 2097152.
- Change the thirteen constructions so each passes the fixture values as keyword arguments, including the three sites that copy the fixture and override the bound at `:306-308`, `:329-331`, and the site at `:432`.

### Method
- Keep the assertion set unchanged; only the construction shape and the fixture contents move.

### Details
- Sites: `tests/rag/ingestion/test_crawler_network_policy.py:158`, `:174`, `:193`, `:227`, `:265`, `:287`, `:308`, `:331`, `:351`, `:369`, `:385`, `:408`, `:432`.

## Compatibility considerations
- The file's assertions about the empty allowlist and the bound still describe the same effective values, so the network-policy and redirects suites stay comparable across the change.

## Security considerations
- N/A: test file only; the fail-closed assertions it pins are unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` after row 3 lands: green with the same values.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`; `uv run python tools/check_mock_patch_targets.py` if any patch target moves.

## Completion criteria
- Every construction uses the named-argument form, the two policy values are supplied by the fixture with the values the fallbacks produced, the documented-defaults case still passes, and its wording no longer claims a component-side default.

## Out of Scope
- The constructor change (row 3); the hop decision (crawlrev001); the connection argument (crawlrev006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the fixture with the two policy values | Completed | 20261217-122100 | 20261217-122100 | Files: tests/rag/ingestion/test_crawler_network_policy.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Line drift: procedure cites the fixture at :42-51, current file is :41-53, sites re-located by content. Extended the fixture with the empty tuple allowlist and 2097152, the values the fallbacks produced, and with skip_external True, the eighth value recorded as a verification finding. The fixture stays a dict, the repository's pytest form, and sites unpack it as keyword arguments |
| 2 | Move the thirteen call sites to the keyword form | Completed | 20261217-122100 | 20261217-122100 | All thirteen sites use the keyword form, HttpFetcher with unpacked keyword arguments. The three override sites keep the dict copy of the fixture plus the bound override and unpack it, so one shared source of values is preserved. No assertion changed |
| 3 | Reword the documented-defaults case wording | Completed | 20261217-122100 | 20261217-122100 | The docstring now says the documented default values keep a private host refused, and the comment above the construction states the values come from the fixture rather than a component default, because the case no longer exercises a fallback. The case's outcome is unchanged |
| 4 | Run the module tests and the test gates (`rules/tool-gates.md`) | Completed | 20261217-122100 | 20261217-122100 | 24 passed, matching the recorded baseline count for this module. check_test_taxonomy.py and check_mock_patch_targets.py pass for this file, no patch target moved; run_validation_gates.py fast mode all Pass, ruff format check and check clean. bandit at the CI gate level reports no finding, and the default-level scan count is identical to the pre-change baseline |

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
- **Requirement ID**: `REQ-006` (test call sites and fixtures move to the new form with identical values)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `tests/rag/ingestion/test_crawler_network_policy.py`
