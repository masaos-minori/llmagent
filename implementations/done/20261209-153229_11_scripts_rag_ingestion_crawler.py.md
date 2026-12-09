## Goal

Add `allowed_private_hosts` (new) and `max_body_bytes` (new) to `_REQUIRED_KEYS` in `scripts/rag/ingestion/crawler.py` so the two new crawler keys are required keys (REQ-002, key-required clause; AC-4).

## Scope
**Release unit**: recorded robots default with its documentation

- Owns the required-key tuple only; the shipped values are the config row and reading the keys is the fetcher row.
- Its companion test row (`tests/rag/ingestion/test_crawler_config_validation.py`) is covered by the config row's document.

## Assumptions

- The amendment (2026-12-09, class scope, maintainer-approved) made this file a target row; the Plan's earlier Blocker Log entry for this row is resolved by it.
- `crawler.py` only validates presence of required keys; it does not interpret the values, so no behavior change beyond raising `ValueError` for a missing key.

## Design decisions

- Append the two keys at the end of the tuple in declared order, matching the config row's key order, so the pins name them in the order `ValueError` reports.

## Alternatives considered

- N/A: no alternative; the required-key mechanism is this tuple and the pins parametrize over it.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- Add `allowed_private_hosts` and `max_body_bytes` to `_REQUIRED_KEYS`, keeping the existing tuple style and the ragrev019 docstring wording.

### Method
- No other change: the full config dict is already passed to `HttpFetcher` (`scripts/rag/ingestion/crawler.py:100`), so the keys reach the fetch path without further edits.

### Details
- Keep the single `ValueError` naming every missing key in declared order unchanged.

## Compatibility considerations

- `tests/rag/ingestion/test_crawler_config_validation.py` parametrizes over `_REQUIRED_KEYS`, so the pins cover the new keys automatically once the tuple gains them; the shipped-file pin requires the config row to land in the same release unit.

## Security considerations

- A missing key is a startup configuration error, which keeps the body bound and the allowlist explicit rather than silently defaulted.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py tests/rag/test_config_resolution.py`
- Changed-path gates per `rules/tool-gates.md` (bandit via `rules/toolchain.md` section 5).
- Expected outcome: pass; the parametrized pins gain two cases.

## Completion criteria

- `_REQUIRED_KEYS` contains both new keys and the parametrized missing-key pins pass for them.

## Out of Scope

- The shipped values (config row), reading and acting on the keys (fetcher row), the pin fixture update (config row's companion).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-153229 | 20261209-184511 | `allowed_private_hosts` and `max_body_bytes` appended to `_REQUIRED_KEYS` in declared order |
| 2 | Add or update tests per Validation plan | Completed | 20261209-153229 | 20261209-184511 | companion pins are covered by the config row's document (procedure seq 04), which parametrizes over the tuple and now reports both keys |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-153229 | 20261209-184511 | ruff/mypy/import-linter Pass; bandit Fail is the pre-existing B608 finding at `scripts/db/episodic_retention.py:207`, not this row |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261209-153229 | 20261209-184511 | N/A: documentation is a separate Plan row; recorded here — the config allowlist is not wired into the `RobotsCache` call site at `scripts/rag/ingestion/crawler.py:102`, so the robots path stays fail-closed with its default empty allowlist |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Required-key tuple change needs maintainer approval because the Plan listed `scripts/rag/ingestion/crawler.py` as a Reference Files row only. | Resolved by the maintainer-approved scope amendment of 2026-12-09; the row was moved from Reference Files to Implementation Target Files by `tools/amend_plan.py` | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002 (explicit configuration allowlist, required keys), AC-4
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-153229
- **Related target files**: `scripts/rag/ingestion/crawler.py`
