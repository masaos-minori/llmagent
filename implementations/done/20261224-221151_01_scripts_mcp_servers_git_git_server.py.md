## Goal

- Satisfy REQ-001 (the local `_reject` (new) helper in `scripts/mcp_servers/git/git_server.py`:
  the six entry-rejection branches — pre-001 `:406`, `:413`, `:421`, `:434`, `:447`, `:459` —
  each become a single helper call; the helper owns rejection recording through the mcpsrv001
  span API, the optional branch log, and the `CallToolResponse` assembly with a custom-text
  override for the `tool_disabled` branch) and REQ-002 (behavior preservation: response text,
  `is_error` flag, audit outcome/error_code values, log content, HTTP status, and the emission
  structure unchanged; the pending-write rejection at pre-001 `:524` stays separate; no test
  file is edited).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Built on the post-mcpsrv001 handler shape (Plan `Depends on` bullet): the six branches
  record through `span.reject(code)` (mcpsrv001 doc 01 frozen span surface; its doc 06 maps
  all six branches onto it), and the handler-local `t0` (pre-001 `:417`) plus the
  `logger.info(fmt_kvlog(...))` branch-log lines survive (doc 06 Assumptions). UNK-01: the
  landed shape is re-read first (Procedure step 1); if it differs, the Plan Assumptions
  fallback applies (the helper receives the elapsed measurement instead) and a branch that
  does not fit without a behavior change stops and reports.
- The Plan's proposed signature `_reject(span, code, detail, *, t0=None, result=None)`
  lacks a carrier for the branches 4-6 log field `tool=req.name`: `span.action` is not part
  of the frozen span surface (doc 01's recording API lists `outcome`, `error_code`,
  `write_outcome`, `target`, `details`, and `landed` only). Design decision 1 explicitly
  settles the exact signature in this document, so the settled signature adds `name: str`
  (Design decisions); the Plan's responsibilities are unchanged.
- Module-scope names available at the helper's insertion point: `logger` (pre-001 `:88`),
  `fmt_kvlog` (pre-001 `:32`), `time` (pre-001 `:24`), `CallToolResponse` (pre-001 `:76`);
  the span class is imported per mcpsrv001 doc 06 Procedure step 1 (the `mcp_servers.audit`
  import block, pre-001 `:39-44`).
- The five git test files are the behavior lock (Plan Tests); no AST pin on the branch
  shape exists in `tests/mcp_servers/git/` (Plan Background), so REQ-002's no-test-edit
  holds.

## Design decisions

- Settled helper signature: `_reject` (new) —
  `_reject(span, name, code, detail="", *, t0=None, result=None) -> CallToolResponse`.
  Responsibilities per Plan Design decision 1: record through `span.reject(code)`, log only
  when `t0` is given, and return
  `CallToolResponse(result=result if result is not None else _rejection_text(code, detail), is_error=True)`.
- Placement: immediately after the `_rejection_text` definition (pre-001 `:198-204`),
  before `_sanitize_for_audit` — the response-text builder and the branch helper stay
  adjacent.
- Log order (Plan Design decision 2): inside the helper, log first, then `span.reject(code)`,
  then assemble the response — matching today's log-before-assignment order for branches
  4-6; branches 1-3 pass no `t0` and log nothing, matching their verified no-log shape.
- `ms` value: the format `f"{time.perf_counter() - t0:.0f}"` stays byte-identical and is
  computed at the same call site, so the timing delta is unobservable and unpinned.
- Details stay handler-owned (Plan Design decision 3): branches 4/6 keep their
  `span.details = {"requested_target": requested}` line (the post-001 form of pre-001 `:435`/`:460`)
  before the helper call; the helper never touches details.
- Custom-text override (Plan Design decision 1): branch 1 passes
  `result=f"Tool disabled: {disabled_reason}"` — the 20 `Tool disabled` text pins across
  `tests/` are untouched.
- Pending-write response (Plan Design decision 4): the `GitPolicyError` assembly at pre-001
  `:524` stays — a different audit context (the handler at pre-001 `:495-497` assigns the
  rejected pair, post-dispatch, with `write_outcome` set), not an entry rejection.

## Alternatives considered

- Using `span.action` for the log field: rejected — not part of the frozen span surface
  (mcpsrv001 doc 01); relying on it would require amending the sibling Plan's API, while
  the explicit `name` parameter keeps both Plans' frozen surfaces intact.
- Passing the whole `req` (`CallToolRequest`) instead of `name`: rejected — couples the
  helper to the request type; `name: str` is the minimal carrier for the log field.
- Leaving the branch log in the branch and extracting only recording plus assembly:
  rejected — the Plan Goal assigns the branch log to the helper's responsibilities; the
  log/record/assemble triple is what gets deduplicated.
- Unifying branch 1's custom text into `_rejection_text`: rejected — changes the response
  text (20 pins), forbidden by the Issue's Constraints (Plan Out-of-Scope).

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`

### Procedure

1. Re-read the landed `call_tool` (post-mcpsrv001) per UNK-01: confirm the six branches
   record through `span.reject(...)` and that `t0` plus the
   `logger.info(fmt_kvlog("call_tool", tool=req.name, ms=...))` lines survive; stop and
   report if a branch does not fit the helper without a behavior change.
2. Add the `_reject` (new) helper immediately after `_rejection_text` per Design decisions:
   the settled signature, a short docstring (the shared shape of the six entry-rejection
   branches; details stay handler-owned), and the body — the `t0`-gated
   `logger.info(fmt_kvlog("call_tool", tool=name, ms=f"{time.perf_counter() - t0:.0f}"))`
   line, `span.reject(code)`, and the Plan Design decision 1 return expression.
3. Migrate the six branches per Details: each becomes a single `return _reject(...)` call;
   branches 4/6 keep their `span.details = {"requested_target": requested}` line before the
   call; the now-redundant `span.reject(...)` lines and the three
   `logger.info(fmt_kvlog(...))` blocks move into the helper and are removed from the
   branches.
4. Leave the pending-write response at pre-001 `:524` and all dispatch-path code untouched.
5. Run the validation sequence (`rules/toolchain.md`): the git tests, mypy, ruff, the gate
   suite, and the AC-2 AST measurement.

### Method

- The helper's body lifts the exact
  `logger.info(fmt_kvlog("call_tool", tool=name, ms=f"{time.perf_counter() - t0:.0f}"))`
  shape from branches 4-6 (only `req.name` becomes `name`), gated on `t0 is not None`.
- `span.reject(code)` writes the same rejected pair the branches recorded post-001; the
  emission stays at the span's exit (mcpsrv001) — unchanged.
- The return expression is Plan Design decision 1 verbatim:
  `result if result is not None else _rejection_text(code, detail)` inside
  `CallToolResponse(..., is_error=True)`.

### Details

- Per-branch migration (post-001 shape → post-002 shape):
  - Branch 1 (`tool_disabled`, pre-001 `:402-409`): `span.reject("tool_disabled")` plus the
    custom-text return become
    `return _reject(span, req.name, "tool_disabled", result=f"Tool disabled: {disabled_reason}")`
    (the formatter wraps the call to the 88-column limit).
  - Branch 2 (`validation_error`, pre-001 `:410-416`): becomes
    `return _reject(span, req.name, "validation_error", str(exc))`.
  - Branch 3 (`validation_error`, pre-001 `:418-424`): becomes
    `return _reject(span, req.name, "validation_error", str(exc))`.
  - Branch 4 (resolve, pre-001 `:425-438`): the log block, `span.reject(reason.code)`, the
    details line, and the return become `span.details = {"requested_target": requested}`
    followed by `return _reject(span, req.name, reason.code, reason.detail, t0=t0)`.
  - Branch 5 (containment, pre-001 `:440-450`): becomes
    `return _reject(span, req.name, deny.code, deny.detail, t0=t0)`.
  - Branch 6 (pre-snapshot, pre-001 `:452-463`): the log block, `span.reject(reason.code)`,
    the details line, and the return become `span.details = {"requested_target": requested}`
    followed by `return _reject(span, req.name, reason.code, reason.detail, t0=t0)`.
- The branches 4/6 details assignment moves before the log (today it sits between the log
  and the return): observationally identical — the log line reads only `t0` and the tool
  name, the record's details are read at the span's exit, and the response is unchanged.
- The comments above the branches stay (they describe the boundary, not the extracted
  shape); the `call_tool` docstring is unchanged (its emission description stays accurate,
  and the Plan records no doc change).

## Compatibility considerations

- Behavior-preserving single-file refactor: same response text and `is_error` flag, same
  audit values through the same span, same log content, same HTTP status; the five git lock
  files pass unmodified (baseline `588 passed, 1 warning`).
- The helper is module-private (underscore prefix); no public API changes. The mcpsrv001
  helper surfaces (doc 01) and the `_emit_audit_event` delegate (mcpsrv001 doc 06) are
  untouched.

## Security considerations

- No new data path into records or logs: the branch log keeps today's shape (tool name and
  elapsed ms only), and the `requested_target` details entry keeps the sanitized value
  (`requested` is `_sanitize_for_audit(repo_path)`, pre-001 `:426`).

## Rollback considerations

- Single revert of the helper plus the branch calls restores the post-001 shape; this
  document depends on the mcpsrv001 implementation, so any revert runs in reverse sequence.
  No persistence, config, or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/git/ -q` — `588 passed, 1 warning` without modification
  (baseline at plan time, HEAD `d33c7f0b6`).
- `uv run mypy scripts/mcp_servers/git/git_server.py` and `uv run ruff check scripts/mcp_servers/git/` — pass.
- AC-1: read the handler — each of the six branches is a single helper call; AC-2:
  AST-measure `call_tool` (pre-001 `:368-549`, 182 lines) below 182 lines; AC-3:
  `git diff --stat tests/` empty and `uv run python tools/run_validation_gates.py` passes.
- Diff-cover (Plan Validation plan): ≥90% of changed `scripts/` lines via
  `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`,
  then `uv run coverage xml -q`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`.
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file),
  `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- The `_reject` (new) helper exists after `_rejection_text` with the settled signature; all
  six entry-rejection branches are single helper calls; the branches 4/6 details lines and
  the pending-write response at pre-001 `:524` are unchanged; `call_tool` measures below
  182 lines (AST).
- The named tests, mypy, ruff, and the gate suite pass; `git diff --stat tests/` is empty.

## Out of Scope

- The span helper and the emission skeleton (mcpsrv001 docs 01/06) and the wrapper delegate.
- The pending-write rejection response and the dispatch-path recording.
- Error-code vocabulary or response-text changes; unifying the `tool_disabled` custom text
  into `_rejection_text`.
- Other servers' `call_tool` handlers, the dispatch layer, and the write-protection pipeline.
- Test edits (REQ-002; no AST pin on the branch shape exists) and `docs/` changes (Plan
  Documentation Impact).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the landed post-mcpsrv001 `call_tool`; confirm the `span.reject` API and `t0` survival (UNK-01) | Completed | 20261226-012529 | 20261226-012529 | UNK-01 resolved against the landed post-mcpsrv001 shape (plus end-of-batch ruff format): all six entry-rejection branches record through span.reject (tool_disabled, validation_error x2, resolve reason.code, containment deny.code, pre-snapshot reason.code); handler-local t0 survives; the three logger.info(fmt_kvlog("call_tool", ...)) blocks survive; _rejection_text and the branches 4/6 span.details lines present; pending-write response separate; every branch fits the helper without a behavior change, so the Plan Assumptions fallback (elapsed-measurement carrier) is not needed; baseline re-confirmed: tests/mcp_servers/git/ 588 passed, 1 warning; stale Traceability Source plan path (plans/ -> plans/done/) noted for the Final Report, left as-is per batch decision |
| 2 | Add the `_reject` helper after `_rejection_text` per Implementation > Procedure/Method/Details | Completed | 20261226-025901 | 20261226-025901 | Added `_reject(span, name, code, detail="", *, t0=None, result=None) -> CallToolResponse` after `_rejection_text` (git_server.py:210-234): logs first when t0 passed, calls `span.reject(code)`, returns `result` when not None else `_rejection_text(code, detail)` with `is_error=True`; ruff format unchanged + ruff check pass |
| 3 | Migrate the six entry-rejection branches onto single helper calls; keep the branches 4/6 details lines and the pending-write response | Completed | 20261226-025901 | 20261226-025901 | Migrated all six entry-rejection branches onto single `return _reject(...)` calls (:422-454); branches 4/6 keep `span.details = {"requested_target": requested}` before the call; pending-write response untouched; AC-1 verified: each of the six branches is a single helper call |
| 4 | Run the validation sequence (`rules/toolchain.md`); verify AC-1/AC-2/AC-3 | Completed | 20261226-025901 | 20261226-025901 | Validation sequence complete: tests/mcp_servers/git/ 588 passed 1 warning (exact baseline); mypy standard invocation (scripts/ tests/eventbus tools) Success + doc-specified single-file Success; ruff check pass; AC-2: call_tool measured 146 lines < 182; AC-3: this cycle edited no tests (git diff --stat tests/ shows only the two pre-existing batch test files); diff-cover: full suite 9 failed/20651 passed (8 pre-existing deploy failures + 1 xdist flake test_b04_concurrent_writes_no_corruption, passes on isolated rerun), diff-cover --compare-branch=master --fail-under=90 -> Total 164 lines, Missing 0, Coverage 100% (five changed files excluded by [tool.coverage.run].omit policy: github/web_search/rag_pipeline servers + file delete/write servers); run_validation_gates.py all Pass; doc checkers (stale-refs/traceability/structure) no findings |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261224-141510_mcpsrv002_git-server-rejection-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-152626_mcpsrv002_git-server-rejection-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-221151
- **Related target files**: `scripts/mcp_servers/git/git_server.py`