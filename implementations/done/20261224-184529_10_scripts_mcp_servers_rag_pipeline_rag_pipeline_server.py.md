## Goal

- Satisfy REQ-002 (the `call_tool` emission skeleton at
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:298-340` — entry guard
  `:299-306` (carrying `target_type="document"`), the entry pair `outcome = "ok"` at
  `:307` plus `error_code`/`target` locals `:308-311`, the two rejection branches `:316`
  and `:323`, the dispatch pair `:328`, and the `finally` emission `:330-340` — all move
  onto the shared `AuditSpan` (new) from seq 01, with the entry `outcome = "ok"` becoming
  the span default (Plan target row 9) and the two rejection branches becoming `reject`
  calls). The URL-shaped target read (`:309-311`) and its hashing keep their today
  values; the record's `details` stays the empty dict (`:336`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The target is an entry read today (`:309-311`, the `[:80]` URL slice for
  `rag_delete_document` only) and is hashed at emit time (`:333`, `hash_query_value(target)
  if target else ""`): the span's `target` attribute is assigned at entry with the same
  hashed expression, so the recorded value and the read point are unchanged.
- The module's only `except` clause in `call_tool` is `:322`
  (`ExecutionContextError`), a handled return path that is one of the two refusal
  branches; every other exception propagates with the entry pair `"ok"`/`""` today
  (`:307-308`); the span's `default_outcome="ok"` reproduces it.
- The record's `details` is `{}` today (`:336`) and no branch reassigns it; the span's
  `details` default is equivalent, and no `details_builder` is needed.

## Design decisions

- Span creation replaces `:299-311`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name,
  target_type="document", idempotency_key=idempotency_key, default_outcome="ok"`; the
  target expression keeps its today shape — the raw `[:80]` slice stays a local, and
  `span.target = hash_query_value(target) if target else ""` is assigned at entry (the
  `:333` expression, moved to the entry assignment; the hash is pure, so the record value
  is identical). `outcome`/`error_code` locals are deleted.
- The outer `try:` (`:312`) is finally-only — its sole handler is the `finally`
  (`:330-340`), which is deleted: the span's `__exit__` emits once, on both return and
  raise paths, exactly where today's `finally` ran. With the `finally` gone the outer
  `try:` keyword is removed too (a bare `try:` is a SyntaxError) and its body
  (`:313-329`) moves under the `with span:` block at its current indentation; the inner
  `try`/`except ExecutionContextError` (`:320-325`) stays unchanged. The
  `AuditUnavailableError` → `count_and_report` tail moves into `emit_audit_record` (new)
  (seq 01).
- The two rejection branches become `span.reject(...)` calls: `:316-317` →
  `span.reject("tool_disabled")`, `:323-324` → `span.reject("validation_error")`. The
  AC-1 literals `outcome = "rejected"` at `:316` and `:323` disappear.
- The dispatch pair (`:328`) becomes
  `span.set_outcome(r.outcome, r.error_type or "")` — a computed assignment, AC-1-safe;
  the `or ""` keeps today's typing.
- The docstring (`:287-297`) is updated: "appended from the single `finally`" becomes
  "appended at the span's exit"; the refusal-reporting, `server_key`, and URL-hash
  sentences stay (the last describes the entry assignment's `hash_query_value`).

## Alternatives considered

- Hashing the target inside a `details_builder`: rejected — the builder is for exit-time
  reads (web_search, the file pair, cicd; seq 01 Design decisions), and this module's
  target is an entry read with a pure hash; an entry assignment is the minimal diff.
- Passing the raw `[:80]` URL slice as the span target and hashing in the helper:
  rejected — `emit_audit_record` records the target it is given (the guard applies no
  hashing; today's hashing is this module's own expression), so the hash must stay at the
  assignment.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure

1. Imports: delete `from audit_store.client import AuditUnavailableError` (`:22` — its only
   code use is the `finally` tail `:338`); at `:33` replace `AuditEmission` and
   `count_and_report` with `AuditSpan`, keeping `hash_query_value` (the entry assignment):
   `from mcp_servers.audit import AuditSpan, hash_query_value`. Run ruff F401 to confirm.
2. In `call_tool` (`:285-340`): replace the `emission = AuditEmission(...)` construction
   (`:299-306`) and the pair locals (`:307-308`) with the `AuditSpan` construction from
   Design decisions, opened as `with AuditSpan(...) as span:`; remove the outer `try:`
   keyword (`:312`) — its body (`:313-329`) moves under the `with` at its current
   indentation, and the inner `try`/`except ExecutionContextError` (`:320-325`) stays.
   The target local (`:309-311`) stays, and `span.target = hash_query_value(target)
   if target else ""` is assigned right after the span opens.
3. Convert the branches: `:316-317` and `:323-324` become `span.reject(...)` calls; `:328`
   becomes `span.set_outcome(r.outcome, r.error_type or "")`. Every `return` statement is
   unchanged.
4. Delete the `finally` block (`:330-340`). Update the docstring (`:287-297`) per Design
   decisions.

### Method

- The `with` block ends exactly where today's `finally` ran (after the dispatch return, on
  both return and raise), so the emission point, record content, and refusal handling are
  unchanged; `emit_audit_record` (new) owns the deleted refusal tail.
- The `target_type="document"` moves from the guard constructor (`:304`) to the span
  constructor — the same value reaches `build_event` through `emit_audit_record` (seq 01).

### Details

- The tool-disabled branch's comment (`:315`) stays: the refusal classification is
  unchanged.
- The docstring's REQ-009 sentence (URL-shaped `target_id` enters as sha256 hex) stays
  accurate: the entry assignment keeps the `hash_query_value` expression.

## Compatibility considerations

- The emitted audit record is equivalent: same fields, same values, `target_type=
  "document"`, `details={}`; the response text and HTTP behavior are untouched.
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` passes
  unmodified (endpoint behavior lock; it drives the handler through HTTP).

## Security considerations

- No new data path into records: the URL still enters only as the `[:80]` slice hashed by
  `hash_query_value`, never raw (REQ-009 preserved at the entry assignment).

## Rollback considerations

- Single revert of the file's changes restores the local skeleton; seq 01 stays (this
  document depends on it). No persistence or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/rag_pipeline/ -q` — pass (endpoint behavior lock).
- `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` and `uv run ruff check scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` — pass (ruff F401 confirms the removed imports).
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` — no match (AC-1).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `call_tool` builds one span with the `"ok"` entry default and the `"document"` target
  type, records through `reject`/`span.set_outcome`, and emits once through the span's
  exit; the AC-1 grep on this file returns no match.
- The named tests, mypy, and ruff pass.

## Out of Scope

- The span helper itself (seq 01 document).
- The `hash_query_value`/`redact_url` helpers in `mcp_servers.audit` — unchanged.
- The `UNK-01` per-server rejection-branch coverage audit (Phase 5 of the Plan; any new
  contract test requires a Plan amendment per `rules/workflow-lifecycle.md` first).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-233651 | 20261225-233854 | Files: scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py; Step 3b applied: fixed +3 line drift in all body refs (526bf505d added 3 logger.warning lines to health probes), corrected the false 'no except branches' claim (:322 except ExecutionContextError is a handled return path = one of the two refusal branches), made the outer finally-only try removal explicit (bare try would be a SyntaxError; body :313-329 moves under with span:, inner try/except :320-325 stays). Baseline pending: rag_pipeline suite. |
| 2 | Build the span in `call_tool`; convert the branches; delete the `finally` | Completed | 20261225-233651 | 20261225-233854 |  |
| 3 | Update the `call_tool` docstring | Completed | 20261225-233651 | 20261225-233854 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Targeted validation done: rag_pipeline 350 passed (baseline via single-file stash, identical); mypy+ruff clean (ruff format re-wrapped the target line at new indent); AC-1 grep no match; docstring AuditUnavailableError mention kept per doc; 3 doc checkers pass. Final-step row stays In Progress until end-of-batch full-suite run.; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`