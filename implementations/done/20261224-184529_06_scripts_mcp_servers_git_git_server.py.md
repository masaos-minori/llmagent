## Goal

- Satisfy REQ-002 (the `call_tool` emission skeleton at
  `scripts/mcp_servers/git/git_server.py:389-552` — entry guard `:389-396`, the mutable
  pair locals `:397-401`, the six rejection branches `:409`, `:416`, `:424`, `:437`,
  `:450`, `:462`, the dispatch outcome assignments `:496-506`, the catch-all `:533`, and
  the `finally` emission `:534-543` — all move onto the shared `AuditSpan` (new)
  from seq 01) and REQ-003 (the `_emit_audit_event` wrapper at `:247-294` collapses into
  a delegate of `emit_audit_record` (new), preserving its `write_outcome` keyword and
  `bool` return). The rejection-block structure itself stays untouched (sibling
  `mcpsrv002` scope), and the post-span `LANDED_WRITE_OUTCOMES` check (`:550-551`) keeps
  its behavior through the span's landed flag.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `t0` (`:420`) and `import time` stay: the four log lines (`:432-436`, `:445-449`,
  `:457-461`, `:514-515`) read `time.perf_counter() - t0` today, and REQ-002's latency
  removal names web_search only. The span's exit-time latency is a separate measurement
  used only inside the emitted record's duration field (which git does not set — its
  details carry condition/target entries, not latency).
- `pending` (`:403`) and `response` (`:402`, `:523-528`) are control-flow locals, not
  audit state: they stay locals. Only the audit-record fields (`outcome`, `write_outcome`,
  `error_code`, `target`, `details`) move onto the span, plus the landed flag via
  `span.landed`.
- `audit_client()` (`scripts/mcp_servers/dispatch.py:158-160`) is a pure read of the bound
  client, so the delegate's unconditional `audit_client()` argument (today evaluated only
  when `emission` is None, `:276-282`) changes no behavior.
- The wrapper's `emission` parameter stays: the direct test caller
  (`tests/mcp_servers/test_no_legacy_audit_files.py:79`) calls it by keyword.

## Design decisions

- Span creation replaces `:389-396`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name,
  target_type="repository", idempotency_key=idempotency_key` and no outcome default (the
  today entry state `outcome: str = ""` at `:397`); the pair locals `:397-401` are deleted.
- The six rejection branches become `span.reject(code)` calls: `:409` →
  `span.reject("tool_disabled")`, `:416`/`:424` → `span.reject("validation_error")`,
  `:437` → `span.reject(reason.code)` (with `:438` → `span.details =
  {"requested_target": requested}`), `:450` → `span.reject(deny.code)`, `:462` →
  `span.reject(reason.code)` (with `:463` → `span.details =
  {"requested_target": requested}`). The AC-1 literal pattern disappears.
- The dispatch-path assignments become span recordings: `:470` →
  `span.target = path_identifier(resolved, _cfg.allowed_repo_paths)`; `:472-477` →
  `span.details = {...}` (the same four-key dict); `:482`/`:513`/`:519` →
  `span.details[...] = ...` mutations; `:496` →
  `span.set_outcome("error", exc.condition, write_outcome=exc.outcome)`; `:500` →
  `span.set_outcome("rejected")`; `:503` → `span.set_outcome("error")`; `:505-506` →
  `span.set_outcome("rejected" if result.is_error else "ok",
  write_outcome=result.write_outcome)` — computed values, AC-1-safe.
- The catch-all (`:533`) records the unclassified pair by attribute assignment —
  `span.outcome = "error"` and `span.error_code = UNEXPECTED_ERROR` — not
  `span.set_outcome`: today's catch-all touches only `outcome`/`error_code` and leaves
  `write_outcome` as the dispatch path set it, and `set_outcome` would reset
  `write_outcome` to `""` — on the WriteOutcomeError-then-post-snapshot-failure path the
  record would lose the attributed write outcome (the `:530-531` comment "An outcome the
  dispatch attributed stays" names exactly this, and the Plan's git mitigation requires
  the append-landing semantics to stay). `pending` stays a local (`:532`).
- The `finally` (`:534-543`) is deleted: `emitted = _emit_audit_event(...)` becomes the
  span's exit, and the post-span check reads `span.landed` — `:550` becomes
  `if not span.landed and span.write_outcome in LANDED_WRITE_OUTCOMES:`. The `raise
  pending` (`:545-546`) stays after the `with` block, exactly where today's code runs it
  (after the `finally`).
- The wrapper (`:247-294`) keeps its all-`""`-default keyword signature, its
  `write_outcome` keyword, and its `bool` return; its body becomes one `emit_audit_record`
  call passing `audit_client()`, the identifiers, `target`, `outcome`, `write_outcome`,
  `error_code`, `details`, `target_type="repository"`, and the caller's `emission`
  (build-or-take and the refusal tail move into the helper). Its docstring's guard/
  never-propagate description stays accurate through the delegate.

## Alternatives considered

- Keeping `emitted` as a local assigned from a span-returning call: rejected — the span
  emits at `__exit__`, which has no assignment target in the handler; the `landed` public
  attribute (seq 01 Design decisions) is the designed carrier, and Plan Design decision 2
  explicitly preserves the git dispatch response assignment through it.
- Migrating the rejection-block structure in the same pass: rejected — the Plan's
  Out-of-Scope statement assigns it to sibling `mcpsrv002`; this document changes only the
  recording calls, not the branch layout.
- Recording the catch-all through `span.set_outcome("error", UNEXPECTED_ERROR)`: rejected
  — `set_outcome` assigns `write_outcome` (default `""`), so the WriteOutcomeError branch's
  attributed outcome would be reset on the post-snapshot-failure path, changing the emitted
  record's `write_outcome` field; the attribute-assignment form mirrors today's tuple
  assignment field-for-field (Design decisions above).

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`

### Procedure

1. Imports: delete `from audit_store.client import AuditUnavailableError` (`:28` — its only
   code use is the wrapper tail `:291`); at `:39-44` replace `count_and_report` with
   `AuditSpan` and `emit_audit_record` in the `mcp_servers.audit` import (the collapsed
   wrapper body calls `emit_audit_record`, Step 2), keeping `AuditEmission` (wrapper
   annotation `:257`), `audit_failure_count` (health `:566`), and `path_identifier`
   (`:191`, `:470`). Run ruff F401 to confirm.
2. Collapse the wrapper (`:276-294`) into
   `return emit_audit_record(audit_client(), session_id=session_id,
   request_id=request_id, action=action, target=target, outcome=outcome,
   write_outcome=write_outcome, error_code=error_code, details=details,
   target_type="repository", emission=emission)` — signature (`:247-258`) and docstring
   (`:259-275`) unchanged.
3. In `call_tool` (`:371-552`): replace the `emission = AuditEmission(...)` construction
   (`:389-396`) and the pair locals (`:397-401`) with the `AuditSpan` construction from
   Design decisions, opened as `with AuditSpan(...) as span:` around the current
   `try`/`except`/`finally` body; keep `response` (`:402`) and `pending` (`:403`) as
   locals.
4. Convert the branches per Design decisions: the six rejection branches to
   `span.reject(...)` (+ the two `span.details` reassignments at `:438`, `:463`); `:470`
   and `:472-477` to `span.target`/`span.details`; the snapshot mutations (`:482`, `:513`,
   `:519`) to `span.details[...]`; the dispatch assignments (`:496`, `:500`, `:503`,
   `:505-506`) to `span.set_outcome(...)`; the catch-all (`:533`) to the attribute
   assignments (`span.outcome`, `span.error_code`).
5. Delete the `finally` block (`:534-543`); rewrite the post-span tail (`:545-552`) to
   `raise pending` / `assert response is not None` / `if not span.landed and
   span.write_outcome in LANDED_WRITE_OUTCOMES: return _audit_failure_response(response)` /
   `return response`. Update the `call_tool` docstring (`:372-387`): "from the single
   `finally` emission" becomes "at the span's exit"; the exactly-one-record, refusal, and
   append-decision sentences stay. Update the inline comment at `:467-468`: "the `finally`
   emits before the handler returns" becomes "the span emits at the `with` block's exit
   before the handler returns" — the comment names the emission site, which moves.

### Method

- The `with` block ends exactly where today's `finally` ran, so the emission point, the
  record content, and the refusal handling are unchanged; `emit_audit_record`'s
  build-or-take/emit-once/report-refusal body is lifted from the wrapper tail (`:276-294`),
  so the wrapper delegate is behavior-identical.
- `span.set_outcome(...)` with computed values writes the same fields the today tuple
  assignments did; `span.reject(code)` writes the rejected pair that AC-1's literal pattern
  used to require at the call site.
- The post-span `raise pending` runs after the span's exit (emission first, re-raise
  second), matching today's finally-then-raise order (`:534-546`).

### Details

- The four log lines (`:432-436`, `:445-449`, `:457-461`, `:514-515`) keep reading `t0`
  (`:420`) as today; they are logging, not record content.
- `details` starts as the today entry dict (`:401` is `dict[str, object] = {}`); the span's
  `details` attribute starts equivalent (`{}`), the `:472-477` reassignment becomes
  `span.details = {...}`, and the mutations at `:482`/`:513`/`:519` become
  `span.details[...] = ...` — the same dict identity flows into the record.
- `write_outcome` at `:500`/`:503` is explicitly `""` today (tuple assignment);
  `span.set_outcome("rejected")` / `span.set_outcome("error")` leave the span's
  `write_outcome` at its `""` default — equivalent, since no earlier branch in these paths
  set it. The catch-all keeps the attribute-assignment form for the same reason in reverse:
  a `write_outcome` the dispatch path already recorded must survive into the record.

## Compatibility considerations

- The emitted audit record is equivalent: same fields, same values, `target_type=
  "repository"`, same details payload; the response text, the HTTP behavior, and the
  no-auto-retry fallback (`:548-551`) are unchanged.
- The wrapper's keyword signature and `bool` return are the direct-test-caller contract
  (`tests/mcp_servers/test_no_legacy_audit_files.py:79`) and are preserved;
  `tests/mcp_servers/git/test_mcp_git.py` (which builds an `AuditEmission` guard directly
  at `:1203`) passes unmodified — `AuditEmission`'s public API is untouched.

## Security considerations

- No new data path into records: the repository identity still enters only through
  `path_identifier()` (`:470`), condition/target entries keep their existing keys, and the
  refusal typing is unchanged.

## Rollback considerations

- Single revert of the file's changes restores the local skeleton and wrapper body; seq 01
  stays (other documents depend on it). No persistence or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/git/ tests/mcp_servers/test_no_legacy_audit_files.py -q` — pass (git behavior lock plus the wrapper delegate lock).
- `uv run mypy scripts/mcp_servers/git/git_server.py` and `uv run ruff check scripts/mcp_servers/git/git_server.py` — pass (ruff F401 confirms the removed imports).
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/git/git_server.py` — no match (AC-1).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `call_tool` builds one span, records through `reject`/`set_outcome` (new)/attribute
  assignments, emits once through the span's exit, and the post-span check reads
  `span.landed`/`span.write_outcome`; the wrapper is a one-call delegate with its
  signature preserved; the AC-1 grep on this file returns no match.
- The named tests, mypy, and ruff pass.

## Out of Scope

- The rejection-block deduplication inside `call_tool` (sibling `mcpsrv002`; Plan
  Out-of-Scope).
- The span helper itself (seq 01 document) and the file-pair delegates (seq 02-04).
- The `t0` log-line timing (REQ-002 names web_search only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-221631 | 20261225-223059 | Files: scripts/mcp_servers/git/git_server.py; Step 3b applied: line refs corrected (+3 drift from 513014bfe), emit_audit_record added to Step 1 import list, catch-all changed to attribute assignment (write_outcome preservation), inline comment :467-468 update added to Step 5 Removed AuditUnavailableError import; mcp_servers.audit import now AuditSpan + emit_audit_record (count_and_report deleted) |
| 2 | Collapse the `_emit_audit_event` wrapper into an `emit_audit_record` delegate | Completed | 20261225-223059 | 20261225-223059 | Wrapper body is one emit_audit_record call passing audit_client(); signature/docstring unchanged; test_no_legacy_audit_files.py:79 direct caller passes |
| 3 | Build the span in `call_tool`; convert the branches and post-span tail | Completed | 20261225-223059 | 20261225-223059 | AuditSpan wraps try/except; 6 rejections to span.reject + 2 span.details reassignments; span.target/span.details; set_outcome x4; catch-all attribute assignment (write_outcome preserved); finally deleted; tail reads span.landed/span.write_outcome |
| 4 | Update the `call_tool` docstring; run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Docstring + inline comment updated; targeted validation: 593 passed (tests/mcp_servers/git/ + test_no_legacy_audit_files.py), mypy clean, ruff clean, AC-1 grep no match, doc checkers clean; full suite deferred to end of batch; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-184529
- **Related target files**: `scripts/mcp_servers/git/git_server.py`
