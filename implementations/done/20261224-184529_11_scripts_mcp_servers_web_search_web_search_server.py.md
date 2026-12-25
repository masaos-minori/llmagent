## Goal

- Satisfy REQ-002 (the `call_tool` emission skeleton at
  `scripts/mcp_servers/web_search/web_search_server.py:335-413` — entry guard `:336-342`,
  `t0` at `:343`, the entry pair `:344-346`, the two rejection branches `:352-353` and
  `:362-363`, the four outcome/error_code branch assignments `:376-377`, `:381-382`,
  `:392-393`, `:397-398`, and the `finally` emission `:401-413` — all move onto the shared
  `AuditSpan` (new) from seq 01) and remove the 7 per-branch `time.perf_counter() - t0`
  computations (`:354`, `:364`, `:369`, `:378`, `:383`, `:394`, `:399` — the Issue's
  concrete drift example, Plan target row 10): the span measures latency once at exit and
  passes the measured value to the details builder
  `_build_audit_target_and_details` (`:234-269`) through its `details_builder` parameter.
  The entry `outcome = "ok"` becomes the span default (seq 01 Design decisions).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The envelope handler `_on_request_validation_error` (`:293-319`) keeps its own
  `AuditEmission`/`count_and_report`/`AuditUnavailableError` emission (Plan Assumptions:
  second emission site, out of scope — no branch structure to collapse, and its
  `outcome="rejected"` is a kwarg, AC-1-clean); therefore `import time` (`:12`) is the
  only import this document deletes for the handler migration, while the three audit
  imports stay for the handler.
- Today's `latency_ms` is computed at each branch's exit point (immediately before its
  `return`/`raise`) and read by the `finally` (`:402-404`); the span's single exit-time
  measurement is the same point (the `with` block ends where today's `finally` ran), so
  the recorded `latency_ms` detail changes only by the sub-millisecond measurement
  position — a measurement field AC-3 exempts (Plan Assumptions: the existing audit tests
  pass on both measurements).
- `req.args` is read at exit today (`:402-404`, inside the `finally`) and by the builder:
  the `details_builder` lambda reads `req.args` at exit too — the same read point, so a
  `validate_args()` replacement during dispatch is reflected identically.
- The builder's return type `tuple[str, dict[str, str]]` (`:236`) satisfies the span's
  `Callable[[float], tuple[str, Mapping[str, object]]]` parameter (covariance), and
  `emit_audit_record`'s `details` normalization (seq 01) accepts it.

## Design decisions

- Span creation replaces `:336-346`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name,
  idempotency_key=idempotency_key, default_outcome="ok"`, and
  `details_builder=lambda ms: _build_audit_target_and_details(req.name, req.args, ms)` —
  the today `finally`'s two lines (`:402-404`) become the builder, with the span's
  measured latency in place of the `latency_ms` local; `t0`, `outcome`, `error_code`, and
  `latency_ms` locals are deleted.
- The two rejection branches become `span.reject(...)` calls: `:352-353` →
  `span.reject("tool_disabled")`, `:362-363` → `span.reject("validation_error")`; the
  `latency_ms` lines disappear. The AC-1 literal `outcome = "rejected"` disappears.
- The dispatch path (`:367-372`) becomes one computed recording:
  `span.set_outcome(r.outcome, _classify_dispatch_error(r.error_type) if
  r.outcome == "error" else "")` — the today `if outcome == "error": error_code = ...`
  shape as a conditional expression; AC-1-safe (computed, no literal pair).
- The four exception-handler branches become computed recordings: `:376-377` →
  `span.set_outcome("error", "validation_error")`; `:381-382` →
  `span.set_outcome("error", _classify_upstream_error(e))`; `:392-393` →
  `span.set_outcome("error", "authorization_error")`; `:397-398` →
  `span.set_outcome("error", "unexpected_error")`. Every `raise`/`return` and the
  `BrowserAuthorizationError` comment block (`:386-391`) stay.
- The `finally` (`:401-413`) is deleted: the span's `__exit__` emits once, on both return
  and raise paths; the `AuditUnavailableError` → `count_and_report` tail moves into
  `emit_audit_record` (new) (seq 01).
- The docstring (`:324-334`) is updated: the first sentence's `outcome`/`error_type`/
  `latency_ms` locals no longer exist, so it becomes the health/metrics-ownership sentence
  only; "audited exactly once through one `AuditEmission` emitted from `finally`" becomes
  "audited exactly once through one span emitted at its exit".

## Alternatives considered

- Keeping per-branch `latency_ms` locals and assigning `span.details` in each branch:
  rejected — the Plan's target row 10 removes the 7 computations; the span's single
  exit-time measurement is the designed replacement (Plan Design decision 2).
- A module-level builder wrapper: rejected — the handler-local lambda is the minimal
  diff and keeps `_build_audit_target_and_details` (`:234-269`) as the single builder
  (its docstring and redaction logic are unchanged).

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_server.py`

### Procedure

1. Imports: delete `import time` (`:12` — its only uses are `t0` and the 7 latency
   computations, all deleted); at `:26-32` add `AuditSpan` to the `mcp_servers.audit`
   import, keeping `INVALID_URL`, `AuditEmission`, `count_and_report`, `hash_query_value`,
   and `redact_url` (envelope handler `:305`/`:318`, builder `:254`/`:257`/`:262-263`);
   `AuditUnavailableError` (`:16`) stays (envelope handler `:314`). Run ruff F401 to
   confirm.
2. In `call_tool` (`:323-413`): replace the `emission = AuditEmission(...)` construction
   (`:336-342`), `t0` (`:343`), and the pair locals (`:344-346`) with the `AuditSpan`
   construction from Design decisions, opened as `with AuditSpan(...) as span:` around the
   current `try`/`except` body.
3. Convert the branches per Design decisions: the two rejection branches to
   `span.reject(...)`; the dispatch path to the single computed `span.set_outcome(...)`;
   the four exception-handler branches to `span.set_outcome(...)`; delete the 7 `latency_ms`
   lines. Every `return`/`raise` statement is unchanged.
4. Delete the `finally` block (`:401-413`). Update the docstring (`:324-334`) per Design
   decisions.

### Method

- The `with` block ends exactly where today's `finally` ran (after the except handlers, on
  both return and raise), so the emission point and refusal handling are unchanged;
  `emit_audit_record` (new) owns the deleted refusal tail.
- The builder receives the span's measured latency (ms, float) and returns the today
  `(target, details)` pair: `search_web` the query hash + length/max-results/latency,
  `browser_fetch` the redacted-URL hash + host/latency, any other tool `-` + latency
  (`:247-269`) — record content unchanged, one measurement instead of 7.

### Details

- The tool-disabled and validation branches' comments (`:350-351`, `:359-361`) stay: the
  refusal classifications are unchanged.
- `_build_audit_target_and_details` (`:234-269`) is unchanged: its signature already takes
  the latency as a parameter, so the span's measurement flows through the existing
  contract.

## Compatibility considerations

- The emitted audit record is equivalent except the `latency_ms` measurement position
  (AC-3 exempts measurement fields): same target, same details keys, same outcome/
  error_code taxonomy; the response text and HTTP behavior are untouched.
- `tests/mcp_servers/web_search/test_web_search_audit.py` (record content including the
  latency field) and `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`
  pass unmodified (Plan Tests, Latency consolidation).

## Security considerations

- No new data path into records: the builder's redaction (query hash, redacted-URL hash,
  `-` sentinel, REQ-009) is unchanged, and the refusal typing is unchanged.

## Rollback considerations

- Single revert of the file's changes restores the local skeleton and the 7 computations;
  seq 01 stays (this document depends on it). No persistence or protocol migration is
  involved.

## Validation plan

- `uv run pytest tests/mcp_servers/web_search/ -q` — pass (audit record content and validation locks).
- `uv run mypy scripts/mcp_servers/web_search/web_search_server.py` and `uv run ruff check scripts/mcp_servers/web_search/web_search_server.py` — pass (ruff F401 confirms the removed `time` import).
- `grep -c "time.perf_counter() - t0" scripts/mcp_servers/web_search/web_search_server.py` — 0 (the 7 computations are gone).
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/web_search/web_search_server.py` — no match (AC-1; the envelope handler's kwarg form at `:313` does not match the assignment patterns).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `call_tool` builds one span with the `"ok"` entry default and the details builder,
  records through `reject`/`span.set_outcome`, emits once through the span's exit, and the
  file contains 0 `time.perf_counter() - t0` computations; the AC-1 grep on this file
  returns no match.
- The named tests, mypy, and ruff pass.

## Out of Scope

- The envelope handler `_on_request_validation_error` (`:293-319`) and its emission
  imports (Plan Assumptions bullet).
- The span helper itself (seq 01 document) and `_build_audit_target_and_details`
  (`:234-269`, unchanged).
- The `UNK-01` per-server rejection-branch coverage audit (Phase 5 of the Plan; any new
  contract test requires a Plan amendment per `rules/workflow-lifecycle.md` first).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261226-001243 | 20261226-001738 | Step 3b applied: corrected all body refs for post-generation refactors (fb87250b3, 513014bfe): handler/call_tool refs -10, except-branch refs -11 (comment shrink), builder :234-269; corrected _classify_dispatch_error to its current single-arg form (r.error_type); fixed branch-count claims (five->four outcome/error_code assignments; three re-raising -> four exception-handler branches). Baseline: web_search 400 passed. |
| 2 | Build the span in `call_tool`; convert the branches; delete the 7 latency computations and the `finally` | Completed | 20261226-001738 | 20261226-001738 |  |
| 3 | Update the `call_tool` docstring | Completed | 20261226-001738 | 20261226-001738 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Implementation applied and validated: imports (time removed, AuditSpan added), call_tool rewritten onto with AuditSpan (8 branch assignments via span.reject/set_outcome), finally emission deleted (span exit emits), docstring updated; ruff format/py_compile/ruff check/mypy clean; web_search 400 passed (baseline identical); AC-1: AuditEmission only in envelope handler (out of scope). Row 4 completes at end-of-batch validation per Batch mode.; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`