# Implementation procedure: scripts/rag/ingestion/file_routing.py

## Goal
- Annotate `build_error_metadata`'s return as `dict[str, object]` and align the module's datetime import to the package's direct-name form (`from datetime import UTC, datetime`) with its four usage sites updated, with no behavior change (REQ-002, REQ-003, AC-1).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 1)

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` reported 10 citations `unchanged`, 1 changed file `rules/coding.md` whose diff at the batch revision is only the added Store-connections table row (verified with `git diff bca66ea45e6a HEAD -- rules/coding.md`); the typing-conventions claim this Plan cites is untouched. Anchors re-read directly: `scripts/rag/ingestion/file_routing.py:15` (`import datetime`), `:71` (`_RUN_START = datetime.datetime.now(datetime.UTC)`), `:83` (`_journal_entry` timestamp), `:356` and `:365` (the two `datetime.datetime.now(datetime.UTC).isoformat()` calls inside `build_error_metadata`), `:331` (`def build_error_metadata(...) -> dict:`), `:214` (`self.build_error_metadata(path, reason)` call site).
- Cross-plan overlap judgment (`check_plan_target_overlaps.py`, Plan Assumptions): `file_routing.py` is shared with the already-procedured ingestrev002 Plan, which adds the `detail` key to the sidecar metadata and the journal entry. Compatible and order-dependent only for edit convenience: land 002's document first, then this document's edits located by content (the four `datetime.datetime.now(datetime.UTC)` call sites and the `-> dict` line after 002's additions). This document must keep every `detail` key 002 added intact — it changes the return annotation and import style only, never the built dictionaries' contents; `dict[str, object]` already admits the `detail` values (str or None).
- The Plan's `pipeline_utils.py` direct-name-sibling sub-claim is disconfirmed (no datetime import in that module — re-verified: `rg datetime scripts/rag/ingestion/pipeline_utils.py` finds nothing); alignment is stated against `etag_manager.py:9` and `crawl_persister.py:11` only.
- Size gate: `file_routing.py` is 14,078 B against the 32,768 B gate; the edit replaces one import line and shortens four call expressions — gate stays green (Plan Predictable fallout check).

## Design decisions
- `dict[str, object]` is the annotation: the body mixes str values (envelope keys, `failure_reason`, `timestamp`, `error`) and int (`schema_version`, `chunk_index`), plus 002's optional `detail` (str or None); `dict[str, str]` would be wrong (Plan Assumption). The sibling `_journal_entry` already annotates `dict[str, object]` — the module becomes internally consistent.
- Import alignment: replace `import datetime` with `from datetime import UTC, datetime` and rewrite the four call expressions as `datetime.now(UTC)`, the exact form used by `etag_manager.py` and `crawl_persister.py`. No alias, no `import datetime as dt` variant.
- Behavior-neutral: `datetime.datetime.now(datetime.UTC)` and `datetime.now(UTC)` are the same call; the ISO strings are byte-identical, so journal timestamps are unchanged (AC-2).

## Alternatives considered
- Leaving `-> dict` bare (mypy accepts it): rejected — `rules/coding.md` typing conventions apply at public seams and the Issue names this position as one of the two unannotated seam positions.

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure
- Replace the import line (`:15`): `import datetime` → `from datetime import UTC, datetime`.
- Update the four usage sites to the direct names: `_RUN_START = datetime.now(UTC).isoformat()` composition at `:71` (keep the module-level constant semantics), the `_journal_entry` timestamp at `:83`, and the two `build_error_metadata` timestamps at `:356` and `:365` (locate by the `datetime.datetime.now(datetime.UTC)` expression after 002's edits; no other module-style `datetime.` reference remains — confirm with `rg "datetime\." scripts/rag/ingestion/file_routing.py` after the rewrite: only method calls on the imported name should remain).
- Annotate the return (`:331`): `def build_error_metadata(self, path: Path, failure_reason: str) -> dict[str, object]:` (after 002's edits this signature may carry 002's parameter additions — locate by function name).
- No other edit in the module.

### Method
- Import-form rewrite plus one return annotation; mypy is the gate.

### Details
- The plan's four-site enumeration is exhaustive (re-verified at the batch revision): the module has exactly four `datetime.datetime.now(datetime.UTC)` expressions and no other `datetime.`-qualified use.

### Companion test files
- None: the row's Related Tests entry is none (mypy gate). The Plan's regression insurance run uses Reference Files kept green unmodified (see Compatibility considerations).

## Compatibility considerations
- Land after the ingestrev002 document for this module (its sidecar/journal `detail` keys and any signature additions come first); keep all 002 content intact (Assumptions).
- Insurance pins stay green unmodified (AC-2): the `build_error_metadata` call pin in `tests/rag/ingestion/test_file_routing.py` (`:65`) and the callback-shape pin in `tests/rag/ingestion/test_rag_ingester_callback.py` (`:83`).

## Security considerations
- N/A: type annotations and import style only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (AC-1, Plan Validation plan).
- Regression insurance run (Plan Tests assumption): `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_rag_ingester_callback.py` (AC-2).
- `uv run python tools/run_validation_gates.py`; `uv run lint-imports` (Plan Phase 2). diff-cover: N/A (Plan Design: no new executable branch).

## Completion criteria
- AC-1: mypy stays clean with the annotation and direct-name import; AC-2: both pin modules pass unmodified, including the journal timestamp path exercised by the insurance run.

## Out of Scope
- The `ingester.py` annotation (row 1 document); the disconfirmed `pipeline_utils.py` sub-claim; any sidecar key-set change (002's scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Align the datetime import and the four usage sites | Completed | 20261223-082604 | 20261223-082604 | from datetime import UTC, datetime landed in the isort position; the four datetime.datetime.now(datetime.UTC) expressions rewritten as datetime.now(UTC); rg confirms no module-style datetime. references remain; 002 detail keys untouched. |
| 2 | Add the `dict[str, object]` return annotation | Completed | 20261223-082604 | 20261223-082604 | build_error_metadata return annotated dict[str, object]; dict contents unchanged. |
| 3 | Run the mypy gate, lint-imports, and the insurance pytest | Completed | 20261223-082604 | 20261223-082604 | mypy clean; insurance pytest 15 passed (test_file_routing.py and test_rag_ingester_callback.py green unmodified); lint-imports kept; gates Pass. |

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
- **Requirement ID**: `REQ-002` (return annotation), `REQ-003` (import alignment)
- **Source issue**: `issues/done/20261221-043854_ingestrev005_seam-annotation-drift.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-182925_ingestrev005_seam-annotation-drift.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-210328
- **Related target files**: `scripts/rag/ingestion/file_routing.py`
