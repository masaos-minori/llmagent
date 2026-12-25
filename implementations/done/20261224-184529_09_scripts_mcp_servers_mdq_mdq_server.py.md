## Goal

- Satisfy REQ-002 (the `call_tool` emission skeleton at
  `scripts/mcp_servers/mdq/mdq_server.py:474-531` — entry guard `:475-481`, the entry pair
  `outcome = "ok"` at `:484` plus `error_code`/`details` locals `:485-486`, the rejection
  branch `:492-494`, the dispatch pair `:498-499`, the service-error branch `:515-517`, and
  the `finally` emission `:521-531` — all move onto the shared `AuditSpan` (new) from seq
  01, with the entry `outcome = "ok"` becoming the span default (Plan target row 8)). The
  query target read (`extract_audit_target` at `:482`), the per-tool details builder
  (`_build_call_tool_audit_details` at `:380-386`), and the exception classification
  (`code_for_exception`, `_TOOL_LEVEL_ERRORS`) stay; the handler keeps its own `t0` for the
  `duration_ms` entries it writes today.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The handler's own `t0 = time.perf_counter()` (`:483`) and the `_elapsed_ms` helper
  (`:450-452`) stay: the three `duration_ms` details entries (`:494`, `:501-503` via the
  builder argument `ms` at `:500`, `:517`) are today's record content, and AC-3 preserves
  them; the span's internal latency measurement serves only handlers with a
  `details_builder` (seq 01 Design decisions — mdq has none).
- The target is an entry read today (`:482`, before dispatch): the span's `target`
  attribute is assigned at the same entry position, so a `req.args` replacement during
  dispatch cannot change the recorded target — preserving today's read point exactly.
- The unexpected-exception path (an exception that is not `MdqServiceError`) propagates
  with the entry pair `"ok"`/`""` and `details` `{}` today (`:484-486`, no branch touches
  them); the span's `default_outcome="ok"` and empty `details` default reproduce it.

## Design decisions

- Span creation replaces `:475-486`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name,
  idempotency_key=idempotency_key, default_outcome="ok"`; `span.target =
  extract_audit_target(req.name, req.args, _service.allowed_dirs)` replaces the `:482`
  local; the handler's `t0 = time.perf_counter()` moves inside the `with` body (same
  entry position as `:483`); `outcome`/`error_code`/`details` locals are deleted.
- The `ExecutionContextError` branch (`:490-495`) becomes `span.reject("validation_error")`
  plus `span.details = {"duration_ms": f"{_elapsed_ms(t0):.0f}"}`; the response's
  `result=error_code` (`:495`) becomes the literal `result="validation_error"` — the same
  string the today local held. The AC-1 literal `outcome = "rejected"` at `:492`
  disappears.
- The dispatch path (`:498-503`) becomes `span.set_outcome(r.outcome, r.error_type)`,
  `ms = _elapsed_ms(t0)` stays (the log line `:504` reads it), and
  `span.details.update(_build_call_tool_audit_details(req.name, r, ms, req.args,
  _service.allowed_dirs))` replaces the `:501-503` local: `dict` is invariant, so the
  builder's `dict[str, str]` result cannot assign the span's `dict[str, object]`
  attribute directly; `update` takes the `Mapping[str, str]` and preserves the read
  point.
- The `MdqServiceError` branch (`:514-520`) becomes
  `span.set_outcome("error", code_for_exception(exc))` plus
  `span.details = {"duration_ms": f"{_elapsed_ms(t0):.0f}"}`; the `isinstance`/`raise`
  tail (`:518-520`) keeps its shape, except the `:519` response literal becomes
  `result=span.error_code`: the deleted local `error_code` would be a NameError, and
  the span attribute holds the same string the `set_outcome` two lines above stored.
- The `finally` (`:521-531`) is deleted: the span's `__exit__` emits once, on both return
  and raise paths; the `AuditUnavailableError` → `count_and_report` tail moves into
  `emit_audit_record` (new) (seq 01).
- The docstring (`:467-473`) is updated: "written from the single `finally`" becomes
  "written at the span's exit"; the refusal-path coverage and the stable-code sentences
  stay.

## Alternatives considered

- A `details_builder` for the `duration_ms` entries: rejected — the success-path details
  need the dispatch result `r`, which a builder at exit cannot see without a capture
  local; keeping the branch-time `span.details` assignments is the minimal diff and
  preserves the read points exactly.
- Hashing or re-reading the target at exit: rejected — today's target is an entry read
  (`:482`), and moving the read would change record content when dispatch replaces
  `req.args`.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure

1. Imports: delete `from audit_store.client import AuditUnavailableError` (`:22` — its only
   code use is the `finally` tail `:526`); at `:31` replace `AuditEmission` and
   `count_and_report` with `AuditSpan`, keeping `hash_query_value` (`:377`):
   `from mcp_servers.audit import AuditSpan, hash_query_value`. `import time` (`:17`)
   stays (`_elapsed_ms` `:452`). Run ruff F401 to confirm.
2. In `call_tool` (`:466-531`): replace the `emission = AuditEmission(...)` construction
   (`:475-481`), the target local (`:482`), `t0` (`:483`), and the pair locals
   (`:484-486`) with the `AuditSpan` construction from Design decisions, opened as
   `with AuditSpan(...) as span:` around the current `try`/`except` body; `t0` is re-created
   as the first statement of the `with` body.
3. Convert the branches: `:492-494` becomes `span.reject("validation_error")` plus the
   `span.details` assignment, with the `:495` response literal; `:498-499` becomes
   `span.set_outcome(r.outcome, r.error_type)`; `:501-503` becomes the `span.details`
   update; `:515-517` becomes `span.set_outcome("error", code_for_exception(exc))`
   plus the `span.details` assignment. Every `return`/`raise` statement is unchanged
   except two response literals: `:495` becomes `result="validation_error"` and `:519`
   becomes `result=span.error_code` (the deleted local would be a NameError).
4. Delete the `finally` block (`:521-531`). Update the docstring (`:467-473`) per Design
   decisions.

### Method

- The `with` block ends exactly where today's `finally` ran (after the except handlers, on
  both return and raise), so the emission point, record content, and refusal handling are
  unchanged; `emit_audit_record` (new) owns the deleted refusal tail.
- The three `duration_ms` entries keep their today read points (`_elapsed_ms(t0)` at each
  branch), so the recorded latency values are computed at the same moments as today.

### Details

- `span.details` assignments of `dict[str, str]` literals check against the span's
  `dict[str, object]` attribute contextually (seq 01 Details); the builder's
  `dict[str, str]` result (`:386`) goes through `span.details.update(...)` instead —
  a direct assignment fails mypy (`dict` is invariant), while `update` takes the
  `Mapping[str, str]` (covariant values).
- The `ExecutionContextError` branch's comment (`:491`) stays: the refusal classification
  is unchanged.

## Compatibility considerations

- The emitted audit record is equivalent: same fields, same values, `target_type=""` (the
  module builds no typed guard today), same details payload; the response text and HTTP
  behavior are untouched.
- `tests/mcp_servers/mdq/test_mdq_exception_audit.py` and
  `tests/mcp_servers/mdq/test_audit_target.py` pass unmodified (record-content and target
  locks); `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` pins a search log
  string, not the emission shape (Plan Design decision 5).

## Security considerations

- No new data path into records: the query target still enters only through
  `extract_audit_target`'s hashing, and the details keys are the existing allow-listed
  entries.

## Rollback considerations

- Single revert of the file's changes restores the local skeleton; seq 01 stays (this
  document depends on it). No persistence or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/ -q` — pass (exception-audit and target locks).
- `uv run mypy scripts/mcp_servers/mdq/mdq_server.py` and `uv run ruff check scripts/mcp_servers/mdq/mdq_server.py` — pass (ruff F401 confirms the removed imports).
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/mdq/mdq_server.py` — no match (AC-1).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `call_tool` builds one span with the `"ok"` entry default, records through
  `reject`/`span.set_outcome`/`span.details` assignments, and emits once through the
  span's exit; the AC-1 grep on this file returns no match.
- The named tests, mypy, and ruff pass.

## Out of Scope

- The span helper itself (seq 01 document).
- The `_build_call_tool_audit_details` and `extract_audit_target` helpers (`:380-386`,
  `scripts/mcp_servers/mdq/audit_target.py`) — unchanged.
- The `UNK-01` per-server rejection-branch coverage audit (Phase 5 of the Plan; any new
  contract test requires a Plan amendment per `rules/workflow-lifecycle.md` first).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-232638 | 20261225-233609 | Files: scripts/mcp_servers/mdq/mdq_server.py; Step 3b applied: builder result now goes through span.details.update (dict invariant makes direct assignment a mypy error, verified); :519 response literal becomes result=span.error_code (deleted local would NameError). Baseline: mdq 744 passed (332s). |
| 2 | Build the span in `call_tool`; convert the branches; delete the `finally` | Completed | 20261225-232638 | 20261225-233609 |  |
| 3 | Update the `call_tool` docstring | Completed | 20261225-232638 | 20261225-233609 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Targeted validation done: mdq 744 passed (baseline identical); mypy+ruff clean (ruff format expanded the builder update call); AC-1 grep no match; 3 doc checkers pass. Final-step row stays In Progress until end-of-batch full-suite run.; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-184529
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`