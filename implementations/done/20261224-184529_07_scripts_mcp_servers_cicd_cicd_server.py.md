## Goal

- Satisfy REQ-002 (the call_tool guard construction at
  `scripts/mcp_servers/cicd/cicd_server.py:401-407`, the `outcome`/`error_code`/`details`
  variables at `:409-411`, the `finally` emission block at `:459-468`, and the
  `cicd_server.py::_emit_audit` helper at `:344-366` all disappear into the shared `AuditSpan` (new) from
  seq 01) with identical emitted records: the record keeps its `duration_ms` detail via
  the span's `details_builder`, the rejection-pair recording moves to `span.error_code` /
  `span.set_outcome(...)` calls (the entry outcome is already `"rejected"`, so no branch
  needs a rejection-pair literal), and the `audit_failure_count` health detail is
  unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The `latency_ms` log line at `:428-429` keeps its own timing (`t0` at `:408` stays):
  REQ-002's latency removal names web_search only (Plan Design decision 5). The span's
  exit-time latency is a second measurement used only inside the emitted record.
- cicd has exactly one emission site: the `_on_request_validation_error` envelope handler
  is a web_search construct (Plan Assumptions bullet), so no second-site work exists here.
- `cicd_server.py::_emit_audit` has no callers outside `call_tool` (the only call site is `:461`);
  deletion is vulture-advisory-clean per Plan Design decision 4.
- The span's exit-time latency measurement starts at span construction (`:401-407`
  replacement), a few microseconds earlier than today's `t0` (`:408`); the `:.0f`
  formatting at `:460` makes the recorded `duration_ms` value equivalent in practice.

## Design decisions

- Span creation replaces `:401-407`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name,
  idempotency_key=idempotency_key, default_outcome="rejected"` — the rejected pair is the
  entry state (`outcome = "rejected"` at `:409`), so the span seeds it — plus
  `details_builder=lambda ms: (_audit_target(req.args), {"duration_ms": f"{ms:.0f}"})`,
  reproducing the `finally` record shape at `:460-467` (target read from `req.args` at
  exit time, as today; `duration_ms` from the span's own latency).
- The pre-work refusal branches set only `error_code` today because the entry outcome is
  already `"rejected"`: `:416` (`tool_disabled`), `:421` (`validation_error`), and `:443`
  (`EXCEPTION_ERROR_CODES[CicdAuthorizationError]`) become `span.error_code = ...`
  attribute assignments (AC-1-safe: no outcome literal at the call site).
- The dispatch path (`:433-437`) keeps its exact pair rule: `span.error_code =
  r.error_type or ""`, then `span.set_outcome("ok")` on success or
  `span.set_outcome("error" if span.error_code in _FAILURE_CATEGORIES else "rejected",
  span.error_code)` on error (a computed conditional, AC-1-safe). The success branch's
  `set_outcome("ok")` resets `error_code` to `""`, which equals today's recorded value
  because the dispatch taxonomy sets `error_type` only when `is_error=True`
  (`scripts/mcp_servers/dedup_gate.py` DispatchResult docstring) — the success record's
  `error_code` is `""` either way, pinned by `test_success_emits_one_record`.
- The exception handlers at `:452-453` and `:456-457` become
  `span.set_outcome("error", EXCEPTION_ERROR_CODES[type(exc)])` and
  `span.set_outcome("error", "unexpected_error")` before the bare `raise`.
- The `finally` block (`:459-468`) and `cicd_server.py::_emit_audit` (`:344-366`) are deleted: the span's
  `__exit__` performs the single emission through `emit_audit_record` (new), including the
  `AuditUnavailableError` → `count_and_report` tail (the never-propagate owner decision
  recorded in the `cicd_server.py::_emit_audit` docstring at `:353-360`). The `with span:` scope ends
  exactly where today's `finally` ran, so the emission point and record content are
  unchanged.

## Alternatives considered

- Keeping `cicd_server.py::_emit_audit` as a span-taking delegate: rejected — AC-2's grep targets the
  file's emission names, and the helper's body is exactly the span's `__exit__` plus the
  refusal tail (Plan Design decision 4).
- Assigning `span.details["duration_ms"]` in a `finally` instead of using
  `details_builder`: rejected — the span's own latency measurement is the same quantity
  the `finally` computes today, and the builder keeps the recording inside the span's
  exit (seq 01 Design decisions).

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`

### Procedure

1. Imports: at `:49` replace `AuditEmission, count_and_report` in the
   `mcp_servers.audit` import with `AuditSpan` (keep `audit_failure_count`, still used in
   `health()` at `:498`); delete the `audit_store.client` import at `:34`
   (`AuditUnavailableError` has no use outside the deleted `cicd_server.py::_emit_audit`). Keep `import
   time` — `t0` (`:408`) and the log line (`:428`) still use it. Run ruff F401 to confirm.
2. Delete `cicd_server.py::_emit_audit` (`:344-366`) and update the counter comment at `:314-317` to
   state that the best-effort report now happens inside the shared span helper (the
   counter and `audit_failure_count()` reporting behavior are unchanged). Keep
   `_FAILURE_CATEGORIES` (`:323-325`) and `_audit_target` (`:328`) — both are still used.
3. In `call_tool` (`:389-468`): replace the `emission = AuditEmission(...)` construction
   (`:401-407`) with the `AuditSpan` construction from Design decisions, opened as
   `with AuditSpan(...) as span:` around the current `try`/`except` body; delete the
   `outcome`/`error_code`/`details` variables (`:409-411`); keep `t0` (`:408`) and the
   `latency_ms` log line (`:428-429`) as they are.
4. Convert the branches: `:416`, `:421`, `:443` become `span.error_code = ...`
   assignments; `:433-437` become the dispatch shape from Design decisions; `:452-453`
   and `:456-457` become `span.set_outcome("error", ...)` calls; every `raise` stays.
5. Delete the `finally` block (`:459-468`). Update the `call_tool` docstring at `:393`
   ("written from `finally`") to say the record is written exactly once at the call
   boundary by the shared audit span. `health()` and its `audit_failure_count` detail
   (`:498`) are unchanged.

### Method

- The `with span:` scope ends exactly where today's `finally` ran (after the except
  handlers, on both the return and exception paths), so the emitted record's content is
  unchanged: `target=_audit_target(req.args)` read at exit as today, `outcome`/`error_code`
  per the branch rules, `details={"duration_ms": ...}` from the builder.
- `span.error_code = ...` and `span.set_outcome(...)` write the same fields the today
  pair variables did; the span seeds `outcome="rejected"` at construction, matching
  `:409`.

### Details

- The pre-work branches today are `return CallToolResponse(..., is_error=True)` statements
  with a preceding `error_code` assignment; after migration the assignment is
  `span.error_code = ...` and the return is unchanged.
- The `duration_ms` value recorded at `:460` comes from the span's own latency measurement
  (`(perf_counter - construction) * 1000`), formatted identically (`f"{ms:.0f}"`); the
  `t0`-based `ms` logged at `:428-429` is a separate value and stays.

## Compatibility considerations

- The emitted audit record is equivalent: same fields, same values, same `target_type=""`,
  same refusal handling (the `AuditUnavailableError` → `count_and_report` tail moves into
  `emit_audit_record`).
- The MCP surface is unchanged: `call_tool`'s signature, response shapes, and error
  categories are untouched; only the emission mechanics move. `health()` is untouched.
- `tests/mcp_servers/cicd/test_cicd_audit.py`'s module docstring ("emits exactly one
  record through `AuditEmission` from the handler's `finally` block") keeps its factual
  core — the span emits through the `AuditEmission` it builds internally, exactly once —
  while the `finally` wording describes the pre-migration site. The file's assertions pin
  the record shape and never-propagate policy, not the emission site, so the tests pass
  unmodified; the docstring wording is descriptive only and outside this document's
  target-file scope.

## Security considerations

- No new data path into records: the record content is identical to today's (normalized
  target, stable error code, duration only; no raw values); the redaction pipeline in
  `scripts/mcp_servers/audit.py` is untouched.

## Rollback considerations

- Single revert of the file's changes restores the local `cicd_server.py::_emit_audit` and the pair
  variables; no persistence or protocol migration is involved. The seq 01 helper stays
  (other documents depend on it).

## Validation plan

- `uv run pytest tests/mcp_servers/cicd -q` — pass (cicd MCP server tests).
- `uv run mypy scripts/mcp_servers/cicd/cicd_server.py` and `uv run ruff check scripts/mcp_servers/cicd/cicd_server.py` — pass (ruff F401 confirms the removed imports).
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/cicd/cicd_server.py` — no match (AC-1).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `cicd_server.py::_emit_audit` is deleted; `call_tool` builds one span, records through
  `span.error_code`/`span.set_outcome(...)`, and emits once through the span's exit with
  the `duration_ms` detail; the response path and the `health()` detail are unchanged.
- The named tests, mypy, ruff, and AC-1 grep pass.

## Out of Scope

- The span helper itself (seq 01 document).
- The `latency_ms` log line's timing source (REQ-002 names web_search only).
- The `health()` endpoint's `audit_failure_count` detail (`:498`) — unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-224433 | 20261225-225715 | Files: scripts/mcp_servers/cicd/cicd_server.py; Step 3b applied: all line refs corrected (+1 drift from 513014bfe HTTPStatus import), dispatch-path success-branch equivalence rationale added (error_type only when is_error=True), Compatibility bullet for test_cicd_audit.py docstring wording (descriptive only, no test change) |
| 2 | Delete `cicd_server.py::_emit_audit`; update the counter comment | Completed | 20261225-225715 | 20261225-225715 |  |
| 3 | Build the span in `call_tool`; convert the branches | Completed | 20261225-225715 | 20261225-225715 |  |
| 4 | Delete the `finally` block; update the docstring; run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Targeted validation done: tests/mcp_servers/cicd 378 passed (baseline identical); mypy+ruff clean (ruff format wrapped the details_builder lambda); AC-1 grep no match; 3 doc checkers pass; deleted-name refs rewritten in ::-qualified form (cicd_server.py::_emit_audit) per doc 05 convention. Final-step row stays In Progress until end-of-batch full-suite run.; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`
