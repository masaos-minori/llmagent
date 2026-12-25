## Goal

- Satisfy REQ-002 (the `call_tool` emission skeleton at
  `scripts/mcp_servers/github/github_server.py:283-325` — entry guard `:284-290`, the
  entry-default pair `outcome = "rejected"` at `:291` plus `error_code`/`details`/`target`
  locals `:292-294`, the two error-code-only branches `:300` and `:306`, the dispatch pair
  `:316`, and the `finally` emission `:318-325` — all move onto the shared `AuditSpan`
  (new) from seq 01, with the entry-default rejected outcome becoming a span constructor
  parameter (Plan Design decision 3, Plan Assumptions). The module's only `except`
  clause (`:305`, `ExecutionContextError`) is a handled return path that assigns
  `error_code` only, so every other exception propagates with the entry-default outcome
  still recorded, and the static entry target `_audit_target(req.args)` (`:294`) keeps
  its entry read.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The module's only `except` clause (`:305`, `ExecutionContextError`) is a handled return
  path that assigns `error_code` only (the outcome stays the entry `"rejected"`), so it is
  not a propagation path; every other exception propagates, recording the entry-default
  pair (`"rejected"`/`""`) exactly as today's `finally` does — the span's `default_outcome`
  parameter reproduces it (Plan Assumptions: the entry-default rejected handlers map to a
  constructor parameter, not an entry assignment).
- `_audit_target(req.args)` (`:264-271`, read once at `:294`) stays an entry read: the
  record's target is the same static string today, and no details builder is needed
  (the record's `details` stays the empty dict from `:293`).
- `audit_failure_count` stays imported for the health endpoint (`:182`); it is not part of
  the emission path.

## Design decisions

- Span creation replaces `:284-294`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name,
  idempotency_key=idempotency_key, default_outcome="rejected"` — the today entry pair
  (`:291-292`) becomes the constructor default; `span.target = _audit_target(req.args)`
  replaces the `:294` local; `outcome`/`error_code`/`details` locals are deleted (the
  span's `details` starts as the empty dict, matching `:293`).
- The two error-code-only branches become `span.reject(...)` calls: `:300` →
  `span.reject("tool_disabled")`, `:306` → `span.reject("validation_error")`. Today these
  branches assign `error_code` only (the outcome stays the entry `"rejected"`); `reject`
  sets the same pair. The AC-1 literal `outcome = "rejected"` at `:291` disappears.
- The dispatch pair (`:316`) becomes
  `span.set_outcome(r.outcome, r.error_type or "")` — a computed assignment, AC-1-safe;
  the `or ""` keeps today's typing.
- The outer `try:` (`:295`) is finally-only — its sole handler is the `finally`
  (`:318-325`), which is deleted: the span's `__exit__` emits once, on both return and
  raise paths, exactly where today's `finally` ran. With the `finally` gone the outer
  `try:` keyword is removed too (a bare `try:` is a SyntaxError) and its body (`:296-317`)
  moves under the `with span:` block at its current indentation; the inner
  `try`/`except ExecutionContextError` (`:303-307`) stays unchanged. The
  `AuditUnavailableError` → `count_and_report` tail moves into `emit_audit_record` (new)
  (seq 01).
- The docstring (`:276-281`) is updated: "appended from the single `finally`" becomes
  "appended at the span's exit"; the disabled-tool/malformed-context coverage and the
  refusal-reporting sentences stay.

## Alternatives considered

- Keeping the entry pair as span attribute assignments after construction: rejected — the
  Plan's Assumptions map the entry-default rejected handlers to the constructor parameter,
  and an assignment at `:291` would match AC-1's literal pattern.
- A `details_builder` for the target: rejected — github's target is a static entry read
  (`:294`), not an exit-time read; moving it to exit would change when `req.args` is read
  for no gain.

## Implementation
### Target file
`scripts/mcp_servers/github/github_server.py`

### Procedure

1. Imports: delete `from audit_store.client import AuditUnavailableError` (`:6` — its only
   code use is the `finally` tail `:323`); at `:21` replace `AuditEmission` and
   `count_and_report` with `AuditSpan`, keeping `audit_failure_count` (health `:182`):
   `from mcp_servers.audit import AuditSpan, audit_failure_count`. Run ruff F401 to
   confirm.
2. In `call_tool` (`:275-325`): replace the `emission = AuditEmission(...)` construction
   (`:284-290`) and the four locals (`:291-294`) with the `AuditSpan` construction from
   Design decisions, opening `with AuditSpan(...) as span:`; remove the outer `try:`
   keyword (`:295`) — its body (`:296-317`) moves under the `with` at its current
   indentation, and the inner `try`/`except ExecutionContextError` (`:303-307`) stays.
   Add `span.target = _audit_target(req.args)` as the first statement of the `with` body
   (the entry position, replacing the `:294` local).
3. Convert the branches: `:300` and `:306` become `span.reject(...)` calls; `:316` becomes
   `span.set_outcome(r.outcome, r.error_type or "")`. Every `return` statement is
   unchanged.
4. Delete the `finally` block (`:318-325`). Update the docstring (`:276-281`) per Design
   decisions.

### Method

- The `with` block ends exactly where today's `finally` ran (after the dispatch return, on
  both return and raise), so the emission point, record content, and refusal handling are
  unchanged; `emit_audit_record` (new)'s build-or-take/emit-once/report-refusal body
  (seq 01) owns the deleted tail.
- The propagation paths need no code of their own: the span seeds `outcome` from
  `default_outcome="rejected"` at construction, so an exception that skips every branch
  records the same pair the today entry locals hold.

### Details

- The record's `details` stays `{}`: today `:293` initializes the empty dict and no branch
  reassigns it; the span's `details` attribute starts equivalent.
- The disabled-tool gate's comment (`:296-297`) stays: the recorded category is unchanged.

## Compatibility considerations

- The emitted audit record is equivalent: same fields, same values, same `target_type=""`
  (the module builds no typed guard today); the response text and HTTP behavior are
  untouched.
- `tests/mcp_servers/github/test_github_server_endpoints.py` and
  `tests/mcp_servers/test_no_legacy_audit_files.py` pass unmodified (the module has no
  wrapper delegate; the legacy-audit test drives this module through its HTTP surface).

## Security considerations

- No new data path into records: the target still enters through `_audit_target`'s
  normalized `repo=` shape, and the refusal typing is unchanged.

## Rollback considerations

- Single revert of the file's changes restores the local skeleton; seq 01 stays (this
  document depends on it). No persistence or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/github/ tests/mcp_servers/test_no_legacy_audit_files.py -q` — pass (endpoint behavior lock).
- `uv run mypy scripts/mcp_servers/github/github_server.py` and `uv run ruff check scripts/mcp_servers/github/github_server.py` — pass (ruff F401 confirms the removed imports).
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/github/github_server.py` — no match (AC-1).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `call_tool` builds one span with the rejected entry default, records through
  `reject`/`span.set_outcome`, and emits once through the span's exit; the AC-1 grep on
  this file returns no match.
- The named tests, mypy, and ruff pass.

## Out of Scope

- The span helper itself (seq 01 document).
- The envelope-handler second emission site: this module has none (Plan Assumptions — the
  exception handlers in `github` do not emit audit records).
- The `UNK-01` per-server rejection-branch coverage audit (Phase 5 of the Plan; any new
  contract test requires a Plan amendment per `rules/workflow-lifecycle.md` first).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-230641 | 20261225-230913 | Files: scripts/mcp_servers/github/github_server.py; Step 3b applied: corrected the false 'no except branches' claim (inner except ExecutionContextError at :305 is a handled return path), made the outer finally-only try removal explicit (bare try would be a SyntaxError; body :296-317 moves under with span:, inner try/except :303-307 stays), fixed _audit_target ref :270-271 -> :264-271 and gate comment :296-298 -> :296-297. Baseline: github+no_legacy 652 passed. |
| 2 | Build the span in `call_tool`; convert the branches; delete the `finally` | Completed | 20261225-230641 | 20261225-230913 |  |
| 3 | Update the `call_tool` docstring | Completed | 20261225-230641 | 20261225-230913 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Targeted validation done: github+no_legacy 652 passed (baseline identical); mypy+ruff clean (ruff format already clean, no reformat needed); AC-1 grep no match; 3 doc checkers pass. Final-step row stays In Progress until end-of-batch full-suite run.; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Related target files**: `scripts/mcp_servers/github/github_server.py`