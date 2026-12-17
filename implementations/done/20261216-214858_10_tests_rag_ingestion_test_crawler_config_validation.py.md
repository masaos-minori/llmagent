## Goal
- Add the negative construction case and the per-component effective-value assertions, which are the checks that prove the component-side fallbacks cannot come back (REQ-003, contract shape kept; REQ-004, required settings supplied; REQ-007, effective values asserted).

## Scope
**Release unit**: N/A: the plan's unit lists phases 2, 3, 4; this row's step is phase 5

## Assumptions
- Companion row of row 8 in the plan's classification; it has its own procedure content here because the added cases are design decisions of their own, so this document was generated per row, matching the earlier cycles of this batch.
- Per the plan's Assumptions and UNK-06 (recommendation taken, not owner-confirmed): the negative case asserts the construction failure, the `TypeError` from a required keyword-only argument, not a new `ValueError` branch inside the component.
- Cross-plan overlap on this file is compatible (plan Assumptions): crawlrev004 adds the crawl-path case that a negative bound raises; both plans add cases without changing the existing four test functions. Recorded line numbers shift once that plan lands, so regions are re-located by content.
- Baseline re-verified in this cycle: this file passes 11 collected cases at HEAD.

## Design decisions
- The effective-value assertions compare each component's field with the value the parse point parsed for every key in `_REQUIRED_KEYS`, in the style of `tests/rag/test_config_resolution.py`; they replace the dead-attribute assertion in `tests/rag/ingestion/test_crawler_integration.py`, which is row 9's work, not this file's.
- The negative case constructs the fetcher with the other values supplied and the allowlist omitted, so the failure names the missing argument rather than a key name.

## Alternatives considered
- Asserting the failure through the crawler's `ValueError`; rejected, that would test the parse point instead of the component boundary `REQ-004` defines.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_config_validation.py`

### Procedure
- Add one case that constructs `HttpFetcher` without the allowlist argument and asserts the failure names the missing argument (`REQ-004` / AC-4, AC-8).
- Add one case per component asserting each component's effective value equals the value `scripts/rag/ingestion/crawler.py` parsed for every key in `_REQUIRED_KEYS` (`REQ-007` / AC-7).
- Update the module docstring's scope line (`tests/rag/ingestion/test_crawler_config_validation.py:3-5`) to name the added cases.

### Method
- Reuse `_complete_config` as the fixture for the new cases, so the required-key set stays the single source; the existing four test functions (`:30-34`, `:36-45`, `:50-53`, `:56-62`) pass unmodified.

### Details
- `test_complete_config_constructs`'s assertion at `tests/rag/ingestion/test_crawler_config_validation.py:53` is a live attribute read and stays (plan verification finding).
- The import of `_REQUIRED_KEYS` at `tests/rag/ingestion/test_crawler_config_validation.py:12` is the only source of the key set in this file.

## Compatibility considerations
- The existing four functions are the characterization lock for `REQ-003`; the recorded baseline for this file (11 collected cases) must stay green as a subset of the new count.

## Security considerations
- N/A: test file only; the case it adds is the gate that keeps the fail-closed address-policy default from returning.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` after rows 3 and 8 land: the four existing cases pass unmodified, the negative case fails loudly on an omitted argument, the effective-value cases pass (AC-4, AC-7, AC-8).
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- Both new cases exist, the existing four functions are unmodified, the module docstring names the added scope, and the negative case fails if a component-side default is reintroduced.

## Out of Scope
- The constructor changes (rows 1, 3, 6, 8); the assertion replaced in `tests/rag/ingestion/test_crawler_integration.py` (row 9); the crawl-path case crawlrev004 adds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the negative construction case | Completed | 20261217-124200 | 20261217-124200 | Files: tests/rag/ingestion/test_crawler_config_validation.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Added test_fetcher_construction_without_allowlist_names_the_argument, which supplies the other seven values and omits the allowlist, and asserts the failure names the missing argument. Per UNK-06 the recommendation taken is the language-level TypeError from a required keyword-only argument, no new validation branch. Mutation check run for this case: making the argument optional with a default makes the case fail with DID NOT RAISE, so it is the gate that keeps a component-side default from returning. The deliberate omission needs one suppression, added as type ignore with the error code call-arg and an em-dash justification per rules/coding.md Suppression governance, and check_suppression_justification.py passes for it. The line form is type ignore with the code and a second comment for the justification, the convention used at scripts/agent/workflow/tool_call_state_ops.py, so mypy parses the code and the test file is clean |
| 2 | Add the per-component effective-value assertions | Completed | 20261217-124200 | 20261217-124200 | Added one case per component that reads the effective value at its owning component, persister for rag_src_dir, http_fetcher for fetch_retry allowed_private_hosts and max_body_bytes, orchestrator for crawl_delay and max_depth, content_extractor for min_chunk, so every key in _REQUIRED_KEYS is asserted at the component that consumes it; target_urls is asserted by the existing case at :53, which is a live attribute read and stays unmodified. Values compared against the same _complete_config fixture, the single source of the required-key set, in the style of tests/rag/test_config_resolution.py. Field names read are the components' own, http_fetcher._allowlist and _max_body_bytes, persister._rag_src_dir as Path, content_extractor._min_chunk. Mutation check for the effective-value half: changing the parse point max_pages default from 200 to 201 makes the row 9 assertion fail, so the assertion is bound to the parse point rather than to a component default. Field-type note, int and float conversions at the components make the comparisons equal for the fixture values 0, 1, and 2097152. The existing four functions are unmodified |
| 3 | Update the module docstring scope line | Completed | 20261217-124300 | 20261217-124300 | The module docstring keeps the ragrev019 scope line and gains a paragraph naming the added scope, the negative construction case at the component boundary and the per-component effective-value cases after crawlrev003. check_docstrings.py reports no new violation, this file is not in the baseline; the added paragraph is outside the baseline file so no baseline entry changed |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-124300 | 20261217-124300 | Module run is 16 passed at 20261217-124300, the recorded 11 collected baseline as a subset plus the 5 added cases. check_test_taxonomy.py reports no findings. ruff format check and check pass, mypy reports no issues for this file under the project settings and the single justified suppression. run_validation_gates.py fast mode all Pass for the 19 changed files. End-of-unit run for the release unit is 19849 passed 1 skipped, tests/rag/ingestion 523 passed and tests/rag 1105 passed, both above the recorded baselines 514 and 1050 at d7e99d625b02. diff-cover reports 100 percent on the three measured targets, crawl_persister.py, http_fetcher.py, orchestrator.py, and scripts/rag/ingestion/crawler.py is coverage-omitted at pyproject.toml:175-176 so its changed lines are not measured |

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
- **Requirement ID**: `REQ-003` (required-key contract shape kept), `REQ-004` (required settings supplied), `REQ-007` (effective values asserted per component)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `tests/rag/ingestion/test_crawler_config_validation.py`
