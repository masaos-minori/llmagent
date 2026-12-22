# Implementation procedure: tests/rag/ingestion/test_ingestion_summary.py

## Goal
- Move the routing-journal text pins to typed reason plus `detail` values and extend `_JOURNAL_KEYS` with `detail`, pinning REQ-002 on the journal side (REQ-002, REQ-004, AC-2, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — pins verified unchanged at revision bca66ea45e6a: `tests/rag/ingestion/test_ingestion_summary.py:37-44` (`_JOURNAL_KEYS`, contains `failure_reason`), `:141-160` (routing move-failure test: `assert "no space left on device" in str(result.failure_reason)` at `:148`, journal `failure_reason` text assertion at `:159`; the fixture raises an `OSError`-class write error), `:224` (2-tuple `route([], [(path, "validation_failed")])` call). `_JOURNAL_KEYS` is used only at `:153` — in this file the key-set assertion runs against the routing-catch journal entry, which carries `detail` (sibling row 5), so adding the key is sound.
- Depends on the sibling documents `implementations/20261222-202326_05_scripts_rag_ingestion_file_routing.py.md` (journal `detail`, catch mapping) landing first.
- Cross-plan overlap judgment: `test_ingestion_summary.py` is also targeted by the ingestrev004 Plan (processed later in this batch); compatibility is verified in ingestrev004's procedure against this document's edits.

## Design decisions
- The routing-catch pins become two-part: the reason value pin moves to the mapped enum value (`storage_failed` for the fixture's OSError — row 5 maps the catch), and the message text is pinned through `detail` (`"no space left on device" in result.detail`, same text in `entry["detail"]`): the test keeps its evidence (the message is still observed) while the taxonomy assertion becomes typed (AC-1/AC-2 posture).
- `detail` is added to `_JOURNAL_KEYS` because this file's key-set pin runs against a detail-carrying entry; message-less journal lines keep the old key set and are not asserted against `_JOURNAL_KEYS` here.

## Alternatives considered
- Keeping the text assertion on `failure_reason` for the mapped path: rejected — that is the exact position REQ-001/REQ-002 vacate; the same text pin survives on `detail` instead.

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_summary.py`

### Procedure
- `_JOURNAL_KEYS` (`:37-44`): append `"detail"`.
- Routing move-failure test (`:141-160`): `result.failure_reason` assertion becomes equality to `"storage_failed"`; add `assert "no space left on device" in result.detail`; the journal entry assertions become `entry["failure_reason"] == "storage_failed"` and `assert "no space left on device" in entry["detail"]` in place of the text-on-reason forms.
- `:224`: the 2-tuple `route` call gains the third element `(path, "validation_failed", None)`; its reason/journal/sidecar assertions stay unchanged.
- All other summary-field pins in the file stay unmodified (AC-4).

### Method
- Value-swap pins only: same fixtures, same raised errors, same message strings — only the field each assertion reads changes.

### Details
- The sidecar-vs-journal reason-equality test around `:219-232` keeps comparing `failure_reason` values; its 2-tuple call adapts mechanically.

## Compatibility considerations
- Runs green with the sibling row 5 changes; `tools/`-side journal consumers: none (Plan Design consumer scan).
- `_JOURNAL_KEYS` is this file's private constant; no cross-file import.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_file_routing.py -q` (Plan Phase 5 targeted set).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- Journal and result pins show typed `storage_failed` with the message text in `detail` (AC-2 journal half); `_JOURNAL_KEYS` includes `detail`; all remaining summary pins pass unmodified (AC-4).

## Out of Scope
- Sidecar key-set pins (row 9's companion coverage in the row 5 document); prepare-level pins (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap text pins to typed reason + detail | Completed | 20261223-074900 | 20261223-074900 | Move-failure test pins failure_reason == storage_failed and the message in detail, result and journal halves; text-on-reason forms removed |
| 2 | Extend _JOURNAL_KEYS and adapt 2-tuple calls | Completed | 20261223-074900 | 20261223-074900 | _JOURNAL_KEYS gained detail; the :224 route call gained None detail; other summary pins untouched |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074900 | 20261223-074900 | ruff/mypy clean; targeted pytest 195 passed; gates Pass |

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
- **Requirement ID**: `REQ-002` (journal `detail` pin), `REQ-004` (updated text pins)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `tests/rag/ingestion/test_ingestion_summary.py`
