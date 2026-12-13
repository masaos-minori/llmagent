## Goal

Re-pin the two web-search audit expectations that the new boundary rejection moves, so the audit
module records what the boundary now produces instead of what the service used to produce (REQ-003,
REQ-006, AC-4).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 6-9 land as one commit (the Plan's commit grouping, not a declared release unit).

- Two assertions in two existing tests; no assertion is deleted and no new test is added by this
  document (row 9 owns new coverage).

## Assumptions

- Rows 6 and 7 land in the same commit; measured at HEAD with both rows applied in the working tree
  (`uv run pytest tests/mcp_servers/web_search -q -p no:randomly`), exactly 2 of 397 tests fail, both
  in this module, and both are re-pinned here (then reverted).
- `CallToolRequest.validate_args()` writes the validated dump back to `req.args`
  (`scripts/mcp_servers/models.py:57-59`), so the audit detail builder
  (`scripts/mcp_servers/web_search/web_search_server.py:244-305`) reads the normalized query.
- `SearchRequest.normalize_query` trims the query (`scripts/mcp_servers/web_search/web_search_models.py:296-305`),
  so `"Python "` reaches the detail builder as `"Python"`.
- Row 7's rejection branch sets `outcome = "rejected"` for a call refused before dispatch, which is
  the value `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` records for a call refused before
  execution.

## Design decisions

- Change the pinned value, not the assertion: each test keeps asserting a concrete value, so the
  module still proves the audit shape rather than accepting whatever the handler emits (Plan Risks
  mitigation).
- Keep the empty-query test name and its single-record assertion: the case is still an audit-fires
  case, only with a different `outcome`.

## Alternatives considered

- Leaving `outcome == "error"` by making row 7 record `error`: rejected, that would record a call the
  boundary refused before any work as a failure after dispatch, contradicting the derivation rule the
  audit document states.
- Deleting the `query_len` assertion: rejected, the length pin is how the test proves no query text is
  stored; a weaker assertion would lose that.

## Implementation
### Target file
`tests/mcp_servers/web_search/test_web_search_audit.py`

### Procedure

- `TestAuditAlwaysFires::test_audit_success_target_is_a_hash_and_detail_has_no_query_text` (`:149`,
  assertion at `:176`): change the pinned `query_len` from `"7"` to `"6"` for the
  `{"query": "Python ", "max_results": 3}` call, and keep the `max_results == "3"` pin (`:175`) and the
  `target_id`/no-query-text assertions unchanged.
- `TestAuditAlwaysFires::test_audit_emitted_on_validation_error` (`:204`, assertions at `:211-213`):
  change the pinned `outcome` from `"error"` to `"rejected"` for the `{"query": ""}` call, and keep the
  `status_code == 200`, single-record, and `error_code == "validation_error"` pins.

### Method

- Two literal value swaps inside two existing assertions; do not touch the `audit_stub` fixture
  (`:74`), the request bodies, or the record-count assertions.

### Details

- Measured failures before the re-pin: `:176` reports `'6' == '7'` and `:213` reports `'rejected' ==
  'error'`.
- The direct `_build_audit_target_and_details` cases stay green: `test_search_web_detail_contains_max_results_latency_and_length`
  (`:435`, `query_len == "7"` at `:441`) passes args directly to the detail builder, so no write-back
  normalization happens there and its pin stays.
- `test_audit_emitted_on_validation_error` in the `browser_fetch` class (`:346`) stays green:
  `ftp://example.com/` is accepted by `BrowserFetchRequest` (`url` declares only `min_length=1`,
  `scripts/mcp_servers/web_search/web_search_models.py:328-331`) and is still refused by the service,
  so its `outcome` stays `"error"`.

## Compatibility considerations

- These are the only two web-search expectations the boundary changes (measured 2 failures in 397);
  every other module in `tests/mcp_servers/web_search/` is untouched by this document.
- The `details_json` allow-list keys the event contract permits are unchanged: only the value of
  `query_len` and the recorded `outcome` move.

## Security considerations

- N/A: test-only. Both re-pins keep the assertions that prove the audit record carries no raw query
  text.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/web_search/test_web_search_audit.py -q` ordered and shuffled after
  rows 6 and 7 land (Plan Validation plan).
- `uv run pytest tests/mcp_servers/web_search -n logical` — the whole web-search suite green with rows
  6-9 landed (AC-4).

## Completion criteria

- The `search_web` success case records `query_len == "6"` for a `"Python "` query, and the empty-query
  case records exactly one audit record with `outcome == "rejected"` and
  `error_code == "validation_error"`.

## Out of Scope

- The registration (row 6), the boundary call (row 7), the new rejection-shape module (row 9, carried
  by the row 7 document as its companion), and the documentation rows (10-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-pin the `query_len` and `outcome` assertions | Completed | 20261213-233447 | 20261213-233447 | Files: `tests/mcp_servers/web_search/test_web_search_audit.py`. Re-pinned `query_len` from 7 to 6 for the normalized query write-back and the empty-query case outcome from error to rejected. The no-query-text redaction assertion was kept unchanged. |
| 2 | Add or update tests per Validation plan | N/A | — | — | this row is the test change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | Module ran green with rows 6 and 7 applied (29 passed, in the default random order and with `-p no:randomly`). Gates green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | docs are rows 10-13 |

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
- **Requirement ID**: `REQ-003`, `REQ-006` (currently green tests stay green, re-pinned deliberately), `AC-4`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `tests/mcp_servers/web_search/test_web_search_audit.py`
