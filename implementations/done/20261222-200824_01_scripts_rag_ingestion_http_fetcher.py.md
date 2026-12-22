## Goal
- Delete the unreferenced _DEFAULT_MAX_BODY_BYTES constant and its two-line "rollback path" comment from `scripts/rag/ingestion/http_fetcher.py`, so no code or comment claims a fallback default for the required `max_body_bytes` key (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: a single validated deletion (Plan Release units).

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 1 lists only the archived source issue and the crawlrev004 Plan (this session's Step 4 update); all code evidence rows are `unchanged` at revision ce4c9bee2aba. The `unchecked` citations were manually verified: `scripts/rag/ingestion/http_fetcher.py:42-44` (constant with its comment; the sole `rg` hit in the repo is the definition), `scripts/rag/ingestion/crawler.py:42-51` (`_REQUIRED_KEYS` includes `max_body_bytes`), `tests/rag/ingestion/test_crawler_config_validation.py:32` (the test fixture's own `max_body_bytes` value, not the constant), and the `near` citation `config/crawler.toml:67` (the `max_body_bytes` block sits 4 lines below the cited `allowed_private_hosts` line; wording checked and accurate).
- Cross-plan overlap judgment (`scripts/rag/ingestion/http_fetcher.py` shared with the crawlrev001, crawlrev002 and crawlrev004 Frozen Plans, whose procedures were generated earlier in this batch): compatible; those edit inside the `HttpFetcher` class (hop loop, request helpers), this document deletes a module-level constant above the class. Independent hunks; no ordering need (Plan Scope note).

## Design decisions
- Pure deletion (Plan Design route): no replacement comment — the rollback story is false (the required-key pins make the key mandatory) and the parse-time refusal is already documented in `docs/21_rag/rag_05_01-configuration-reference.md` and `docs/21_rag/rag_05_04-error-handling-reference.md`; a surviving comment would restate docs without a consumer (Plan Design, rejected alternative).

## Alternatives considered
- Restate the comment to the true required-key contract: rejected in the Plan (no consumer, doc duplication). Recorded for traceability.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- Delete lines `:42-44`: the two-line comment ("Documented default body bound; the required-key pins make the key mandatory, / the default keeps the rollback path (an old config file) running.") and `_DEFAULT_MAX_BODY_BYTES = 2097152`, leaving the preceding `_ACCEPTED_CONTENT_TYPES` block intact.

### Method
- Single deletion hunk; no import, signature, or behavior change (the name has zero references — verified by `rg`).

### Details
- Nothing else in the module references the constant; the body-bound enforcement today reads `max_body_bytes` from validated config via the constructor.

## Compatibility considerations
- `max_body_bytes` stays a required key: `crawler.py`'s `_REQUIRED_KEYS` (`:42-51`) and the `test_crawler_config_validation.py` pins are untouched (REQ-002).
- Deploy check: no `deploy.sh` change needed (the changed `scripts/` file is rsynced; Plan Phase 2).

## Security considerations
- Removing the false "rollback path" comment eliminates a misleading claim that an old config file could run without the required key (REQ-001).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` (Plan Phase 2): pins green unchanged.
- `rg "_DEFAULT_MAX_BODY_BYTES"` returns nothing (AC-1).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90` (pure deletion adds no uncovered changed lines).

## Completion criteria
- The constant and comment are gone, `rg` reports zero hits (AC-1), and the config-validation pins pass unmodified (REQ-002).

## Out of Scope
- How the bound is enforced (crawlrev004 Plan); the required-key contract itself; docs wording (verified accurate at Plan Step 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the constant and its comment | Completed | 2026-12-23 | 2026-12-23 | `scripts/rag/ingestion/http_fetcher.py`: lines 42-44 deleted (the constant and the 2-line comment); rg for the constant name in `scripts/` and `tests/` reports zero hits (AC-1); ruff check/format pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-23 | 2026-12-23 | `test_crawler_config_validation.py`: 17 passed unmodified (REQ-002); full suite and diff-cover run at the batch level (crawlrev006 Plan Validation) |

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
- **Requirement ID**: `REQ-001` (constant and false comment deleted), `REQ-002` (required-key behavior unchanged)
- **Source issue**: `issues/20261221-045600_crawlrev006_dead-default-body-bound.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-191443_crawlrev006_dead-default-body-bound.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200824
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
