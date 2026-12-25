## Goal

- Satisfy REQ-002 (the `call_tool` emission skeleton at
  `scripts/mcp_servers/file/write_server.py:205-251` — entry guard `:205-212`, entry pair
  `:213`, the four `outcome, error_code = "rejected", ...` branches `:218`, `:225`, `:230`,
  `:236`, and the `finally` block `:238-251` — all move onto the shared `AuditSpan` (new)
  from seq 01) and REQ-003 (the `_emit_audit_event` wrapper at `:158-191` stays a delegate
  with its keyword signature preserved; its collapse into the shared implementation lands
  through seq 02's `emit_file_audit_event` rewiring, so the wrapper body itself is
  unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The wrapper's `emission: AuditEmission | None` parameter (`:168`) stays: the direct test
  caller (`tests/mcp_servers/file/test_call_tool_validation.py:568` calls this wrapper by
  keyword, per Plan Background) keeps working, and `AuditEmission` stays imported for that
  annotation (`:25`).
- `req.args` may be replaced by `req.validate_args()` during dispatch, so the target and
  details are read at span exit (today's `finally` position, `:239-240`) — the
  `details_builder` runs at `__exit__`, the same point.
- The walrus expression in the `details_builder` lambda binds `target` for the sibling
  `call_tool_details(target, ...)` call in the same tuple; tuple elements evaluate left to
  right, and inside the first element the conditional evaluates the walrus condition first,
  so the binding is in place before both sibling reads run.

## Design decisions

- Span creation replaces `:205-213`: `AuditSpan` (new) with
  `session_id=session_id, request_id=request_id, action=req.name, target_type="file",
  idempotency_key=idempotency_key, default_outcome="error",
  default_error_code="unexpected_error"` — the today entry pair (`:213`) becomes the
  constructor defaults, so a handler exception needs no branch of its own (the docstring's
  `:200-202` property is preserved).
- The four rejection branches become `span.reject(...)` calls: `:218` →
  `span.reject("tool_disabled")`, `:225` and `:230` → `span.reject("validation_error")`,
  `:236` → `span.reject("authorization_error")`. The literal `outcome, error_code =
  "rejected", ...` disappears (AC-1).
- The dispatch pair (`:233`) becomes
  `span.set_outcome("rejected" if result.is_error else "ok")` — a computed conditional,
  AC-1-safe; `error_code` stays `""` as today.
- `details_builder=lambda _ms: (path_identifier(target, _cfg.allowed_dirs)
  if (target := requested_target(req.args, ("path", "source", "destination"))[:80]) else "",
  call_tool_details(target, _cfg.allowed_dirs))` reproduces the `finally`'s two lines
  (`:240`, `:249`) at exit time plus the identifier step `emit_file_audit_event` applied
  internally (`path_identifier(target, roots) if target else ""`): the span emits `target`
  directly as `target_id`, so the builder must supply the identifier itself — a raw path in
  `target_id` fails the contract's path/URL check. Includes the `[:80]` truncation, the
  write server's three-key read order, and the roots argument.
- The `try`/`except FileAuthorizationError`/`finally` structure becomes `try`/`except`
  inside the `with` block; the `finally` (`:238-251`) is deleted — the span's `__exit__`
  emits once, on both return and raise paths, exactly where today's `finally` ran.
- The wrapper `_emit_audit_event` (`:158-191`) keeps its signature and body; only the
  docstring phrase "the guard the call already owns" (`:172-173`) is refreshed, because
  `call_tool` now owns a span and the wrapper's `emission` parameter serves direct callers.

## Alternatives considered

- Computing `requested_target` twice in the builder (no walrus): rejected — the double
  read is wasteful and diverges from today's single-read shape at `:240`.
- Sharing one builder between the two file servers: rejected — the key tuples differ
  (`("path",)` vs `("path", "source", "destination")`), and a shared builder would move
  server-specific behavior into `common.py` beyond the Plan's delegate responsibility.

## Implementation
### Target file
`scripts/mcp_servers/file/write_server.py`

### Procedure

1. Imports: at `:25` extend the `mcp_servers.audit` import to
   `from mcp_servers.audit import AuditEmission, AuditSpan, path_identifier` (keep
   `AuditEmission` — the wrapper annotation at `:168`; `path_identifier` feeds the span's
   `details_builder`, see Design decisions). Run ruff F401 to confirm.
2. In `call_tool` (`:194-251`): replace the `emission = AuditEmission(...)` construction
   (`:205-212`) and the entry pair (`:213`) with the `AuditSpan` construction from Design
   decisions, opened as `with AuditSpan(...) as span:` around the current `try`/`except`
   body; delete the `outcome`/`error_code` variables.
3. Convert the branches: `:218`, `:225`, `:230` become `span.reject(...)` calls; `:233`
   becomes `span.set_outcome("rejected" if result.is_error else "ok")`; `:236` becomes
   `span.reject("authorization_error")` before the `raise`. Every `return` statement is
   unchanged.
4. Delete the `finally` block (`:238-251`). Update the `call_tool` docstring (`:196-202`):
   "the record is appended once in `finally`" becomes "once at the span's exit"; the
   exactly-one-record and refusal-reporting sentences stay.
5. Refresh the wrapper docstring phrase at `:172-173` ("the guard the call already owns"
   → the guard the caller supplies); signature and body unchanged.

### Method

- The `with` block ends exactly where today's `finally` ran (after the except handler, on
  both return and raise), so the emission point, record content, and refusal handling are
  unchanged; the `AuditUnavailableError` → `count_and_report` tail now lives in
  `emit_audit_record` (seq 01).
- The wrapper keeps delegating to `emit_file_audit_event(roots=_cfg.allowed_dirs, ...)`
  (`:180-191`), which seq 02 rewires to `emit_audit_record` — the wrapper is now a
  two-hop delegate with its keyword surface intact.

### Details

- The tool-disabled branch's comment (`:216-217`) stays: the recorded category is unchanged.
- `requested_target(req.args, ("path", "source", "destination"))[:80]`,
  `path_identifier(target, _cfg.allowed_dirs)` (with the empty-target short-circuit to
  `""`), and `call_tool_details(target, _cfg.allowed_dirs)` are the today expressions
  (`:240`, the identifier step inside `emit_file_audit_event`, `:249`); the builder moves
  all three to exit time, which is where they already ran.

## Compatibility considerations

- The emitted audit record is equivalent: same fields, same values, `target_type="file"`,
  same details payload; the response text and HTTP behavior are untouched.
- The wrapper's keyword signature is the direct-test-caller contract and is preserved;
  `tests/mcp_servers/file/test_call_tool_validation.py` and
  `tests/mcp_servers/test_no_legacy_audit_files.py` pass unmodified.

## Security considerations

- No new data path into records: the path identity still enters only through
  `path_identifier()` — now inside the span's `details_builder` (the span path emits
  `target` directly and bypasses `emit_file_audit_event`) and inside `call_tool_details` —
  and the `[:80]` truncation is unchanged.

## Rollback considerations

- Single revert of the file's changes restores the local skeleton; seq 01/02 documents stay
  (this document depends on them). No persistence or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/file/ tests/mcp_servers/test_no_legacy_audit_files.py -q` — pass, except `test_file_call_tool_audit_branches.py::TestGuardShape::test_one_emission_call_inside_the_finally_block[mcp_servers.file.write_server]`: that AST shape test asserts the pre-migration skeleton (one `_emit_audit_event` call inside a `finally`) and the seq 05 document rewrites it; every behavioral lock passes.
- `uv run mypy scripts/mcp_servers/file/write_server.py` and `uv run ruff check scripts/mcp_servers/file/write_server.py` — pass.
- `grep -n 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/file/write_server.py` — no match (AC-1).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `call_tool` builds one span, records through `reject` and `span.set_outcome`, and emits once
  through the span's exit; the wrapper keeps its signature and body; the AC-1 grep on this
  file returns no match.
- The named tests, mypy, and ruff pass, except the one deferred AST shape test recorded in the
  Validation plan (the seq 05 document rewrites it).

## Out of Scope

- The `emit_file_audit_event` rewiring (seq 02 document) and the delete_server twin (seq 03
  document).
- The AST guard-shape test update (seq 05 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-214439 | 20261225-214654 | Files: scripts/mcp_servers/file/write_server.py AuditEmission kept (wrapper annotation :168); AuditSpan + path_identifier added per Step 3b fix (span path bypasses emit_file_audit_event's identifier step); ruff F401 clean |
| 2 | Build the span in `call_tool`; convert the branches; delete the `finally` | Completed | 20261225-214654 | 20261225-214654 | call_tool: AuditSpan entry (defaults error/unexpected_error); 4 branches -> span.reject/set_outcome; finally deleted; details_builder = (path_identifier(raw) if raw else '', call_tool_details(raw)) with 3-key read order — identifier step restored per Step 3b (same defect as doc 03); behavioral locks all pass |
| 3 | Update the `call_tool` and wrapper docstrings | Completed | 20261225-214654 | 20261225-214654 | call_tool docstring: 'appended once in finally' -> 'once at the span's exit'; wrapper docstring: 'the guard the call already owns' -> 'the guard the caller supplies' |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Files: scripts/mcp_servers/file/write_server.py; gates pass (ruff/mypy/bandit/lint-imports/9); targeted tests 522 passed 4 skipped + 2 expected failures (test_one_emission_call_inside_the_finally_block both params: AST shape tests, rewritten by seq 05; delete_server param recorded in doc 03, write_server param is this doc's delta); doc checkers no findings; Step 5 N/A: no docs/00_index.md task-scope mapping for write_server.py (behavior-preserving); Step 6 N/A: no doc changes; full suite + diff-cover deferred to end-of-batch; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Related target files**: `scripts/mcp_servers/file/write_server.py`