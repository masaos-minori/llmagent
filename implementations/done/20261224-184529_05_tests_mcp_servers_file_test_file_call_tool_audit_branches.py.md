## Goal

- Satisfy REQ-004 (the AST guard-shape test updated to the new emission shape as the only
  test edit, AC-3) by rewriting
  `test_file_call_tool_audit_branches.py::TestGuardShape::test_one_emission_call_inside_the_finally_block`
  (`:500-524`) from the old
  pin — exactly one `_emit_audit_event` call in the single `try` finalbody — to the new
  shape: one `AuditSpan` (new) context per `call_tool`, emission owned by the shared
  helper, no `_emit_audit_event` call and no `finally` left in the two file servers'
  `call_tool`. The other 14 tests in the file stay untouched as the behavior lock.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rewrite lands together with the file-pair migration (seq 03/04 documents): the old
  test fails against the new shape and the new test fails against the old shape (Plan
  Tests, Shape update — the detector requirement).
- `AuditSpan` is constructed as a synchronous context manager (`with AuditSpan(...) as
  span:`), so the AST node to pin is `ast.With` (not `ast.AsyncWith`) — the helper's
  `__enter__` is synchronous even in `async def` handlers, matching today's synchronous
  `finally` emission (Plan Design decision 2).
- The test's imports (`ast`, `Path`, `pytest`, `Any`, the two server modules,
  `path_identifier`) all stay in use after the rewrite; no import change is needed in the
  test file.

## Design decisions

- Rename the test to `test_call_tool_emits_through_one_audit_span` (new): the old name pins
  "`finally` block", which is exactly what the migration removes; a name that survives the
  shape it pins is the point of the update. The parametrize list (`[write_server,
  delete_server]`, `:499`) is unchanged.
- New assertions, replacing the `_emit_audit_event`-call pin (`:507-514`) and the
  finalbody pin (`:515-524`):
  1. Exactly one `ast.With` node in `call_tool`, and its single `withitem`'s
     context expression is a `ast.Call` whose `func` is `ast.Name` with id `AuditSpan` — the
     one span per handler.
  2. Zero `ast.Call` nodes to `_emit_audit_event` inside `call_tool` — the wrapper survives
     at module level for direct callers (AC-2), but `call_tool` no longer calls it.
  3. Zero `ast.Try` nodes with a non-empty `finalbody` inside `call_tool` — the `finally`
     emission is gone (the inner `try`/`except ValueError`/`try`/`except
     ExecutionContextError`/`try`/`except FileAuthorizationError` blocks have empty
     finalbodies and do not match).
- "Emission owned by the shared helper" is pinned by assertion 1: the span is the only
  emission boundary in the handler, and the helper's exactly-once rule is owned by
  `AuditEmission` (locked behaviorally by `tests/mcp_servers/test_audit_redaction.py` and
  the 14 untouched tests here).
- The `TestGuardShape` class docstring (`:493-497`) is updated from "after procedures 03
  and 04 land ... emit once, from `finally`" to the span shape.

## Alternatives considered

- Keeping the old test name: rejected — it asserts a construct (the `finally` emission
  call) that no longer exists, and a misleading name is a maintenance trap.
- Pinning the helper's internals (e.g. that `emit_audit_record` exists in `audit.py`) from
  this test: rejected — the helper has its own validation home (seq 01 document), and the
  Plan's shape-update scope is the per-`call_tool` boundary, not the helper's body.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_call_tool_audit_branches.py`

### Procedure

1. Rewrite `test_file_call_tool_audit_branches.py::TestGuardShape::test_one_emission_call_inside_the_finally_block` (`:500-524`) as
   `test_call_tool_emits_through_one_audit_span` (new) with the three assertion groups from
   Design decisions: parse the module (`:501-506` shape stays), find the single `ast.With`
   whose context expression is the `AuditSpan(...)` call, assert no `_emit_audit_event` call
   and no non-empty finalbody remain in `call_tool`.
2. Update the `TestGuardShape` docstring (`:493-497`): the shape is now the shared span —
   one `AuditSpan` per `call_tool`, emission owned by the shared helper — and the tests
   pass once both file servers migrate (seq 03/04).
3. Leave the other 14 tests (7 characterization, 3 target-key, 4 guard-behavior) and every
   other test file untouched — they are the record-content behavior lock (Plan Design
   decision 5).

### Method

- The old test's `ast.walk(func)` call-collection (`:507-513`) is the template for the new
  `_emit_audit_event`-absence assertion; the finalbody scan (`:515-520`) becomes the
  `ast.With`-presence scan with the same `ast.walk` reach.
- The `AuditSpan` name check uses `isinstance(node.func, ast.Name) and node.func.id ==
  "AuditSpan"` — the same idiom as the old `_emit_audit_event` pin (`:511-512`), so the
  test reads consistently with the file's existing style.

### Details

- The inner `try`/`except` blocks in both servers' `call_tool` (validation, execution
  context, authorization) have empty `finalbody` lists, so assertion 3's `node.finalbody`
  truthiness filter matches only a real `finally` — the old shape's single finalbody
  (`:515-520`).
- The rename keeps the file's test count at 15 (one test updated, none added or removed),
  so `git diff --stat tests/` after implementation shows exactly this one modified file
  (AC-3).

## Compatibility considerations

- Test-only change; no production surface moves. The renamed test is not referenced by any
  other test or tool (a `grep` over `tests/` shows the name is unique to this file).

## Security considerations

- None: the test pins code shape, not secrets or record content; the record-content locks
  (the 14 untouched tests) are unchanged.

## Rollback considerations

- Single revert of this file restores the old pin; the revert must land together with a
  revert of the seq 03/04 migration (the pin and the shape are coupled). No persistence or
  protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_call_tool_audit_branches.py -q` — all 15 tests pass after seq 03/04 land (updated shape test plus 14 locks); the updated test fails against the pre-migration shape (detector requirement).
- `git diff --stat tests/` after implementation — exactly one modified file (AC-3).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- The shape test pins the span shape (one `AuditSpan` context, no `_emit_audit_event`
  call, no finalbody) and passes with the migrated file pair; the other 14 tests pass
  unmodified.
- `git diff --stat tests/` shows exactly this one modified test file.

## Out of Scope

- The file-pair migration itself (seq 03/04 documents).
- The 14 behavior-lock tests in this file — untouched by design.
- Any other test file: `tests/mcp_servers/test_no_legacy_audit_files.py` and
  `tests/mcp_servers/file/test_call_tool_validation.py` pass unmodified through the
  preserved delegate signatures (REQ-003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the shape test to the span shape; update the class docstring | Completed | 20261225-214817 | 20261225-215729 | Files: tests/mcp_servers/file/test_file_call_tool_audit_branches.py test_call_tool_emits_through_one_audit_span (new) replaces the old pin: one ast.With whose context is AuditSpan(...), zero _emit_audit_event calls, zero non-empty finalbody; TestGuardShape docstring updated to the shared-span shape; other 14 tests untouched |
| 2 | Run the file-pair tests and confirm the detector requirement (old shape fails, new shape passes) | Completed | 20261225-215729 | 20261225-215729 | test_file_call_tool_audit_branches.py alone: 27 passed (15 test functions after parametrize expansion); detector requirement verified both directions: old test failed against the migrated shape (doc 03/04 cycles) and the new test fails against the HEAD shape (all 3 assertions fail on both old servers: withs=0 calls=1 finalbodies=1) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Files: tests/mcp_servers/file/test_file_call_tool_audit_branches.py; ruff format/check pass; mypy: only pre-existing conftest.py:411 error (same on HEAD, unrelated); gates exit 0; git diff --stat tests/ = exactly this one file (AC-3); doc checkers no findings (old-name refs switched to ::-qualified form per checker convention); Step 5/6 N/A: test-only change; full suite + diff-cover deferred to end-of-batch; end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-184529
- **Related target files**: `tests/mcp_servers/file/test_file_call_tool_audit_branches.py`