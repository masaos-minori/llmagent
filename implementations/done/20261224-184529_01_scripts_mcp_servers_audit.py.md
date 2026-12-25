## Goal

- Satisfy REQ-001 (one shared emission span helper that owns guard construction at entry,
  a single latency measurement, outcome/error_code recording, the single emission at exit,
  and best-effort `count_and_report` on `AuditUnavailableError`) by adding the helper to
  `scripts/mcp_servers/audit.py`, the module all 8 skeleton modules already import (Plan
  Design decision 1). The two helper names are `AuditSpan` (new) and `emit_audit_record` (new)
  (new); neither reuses `_emit_audit_event`/`emit_file_audit_event`, so AC-2's grep shows
  delegates only (Plan Design decision 4). `AuditEmission`'s public API is unchanged
  (REQ-004: composition over API change).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The span API recorded here is the Plan Design decision 3 deferral ("Exact names are
  chosen in the implementation procedure under this constraint"): the seq 02-11 documents
  build on this exact surface. If an implementation detail forces a rename, the Plan is
  amended per `rules/workflow-lifecycle.md` before the migration documents land.
- Rejection recording goes through `reject` (new) only: attribute assignment of the
  rejected pair would match AC-1's literal pattern at the call site. The method body's own
  assignment lives in this file, which AC-1's glob `scripts/mcp_servers/*/*.py` does not
  include (top-level `scripts/mcp_servers/audit.py` is one directory level shallower than
  the glob's `*/*.py`).
- The envelope handler `_on_request_validation_error`
  (`scripts/mcp_servers/web_search/web_search_server.py:294-319`) keeps its own
  `AuditEmission`/`count_and_report` emission (Plan Assumptions bullet); this document's
  helper serves the `call_tool` skeletons and the 4 wrapper delegates only.
- `scripts/mcp_servers/shell/shell_server.py:388-424` is the reference shape the helper
  matches, not a migration target (Plan Reference Files).

## Design decisions

- Helper home: extend `scripts/mcp_servers/audit.py` (Plan Design decision 1) — zero new
  import lines for the 8 consumers; the module stays under the 32768 B size gate (12545 B
  at evidence revision `3ed3f89d0`, ~120 added lines keep it near 17 KB).
- Two surfaces, one rule: `emit_audit_record` (new) is the module-level single-emission
  function — build-or-take the guard, emit once, catch `AuditUnavailableError` and report
  through `count_and_report`, return whether the append landed; `AuditSpan` (new) is the
  context-manager span the 8 handlers use — guard at entry, recording API, one latency
  measurement, emission at `__exit__` via `emit_audit_record` (new). The 4 wrapper delegates
  (seq 02, 03, 04, 06 documents) call `emit_audit_record` (new) directly; the handlers use the
  span.
- `AuditSpan` (new) constructor:
  `AuditSpan(client, *, session_id, request_id, action, target_type="", idempotency_key="", default_outcome="", default_error_code="", details_builder=None)`
  — the defaults cover every entry state today: cicd and github pass
  `default_outcome="rejected"` (`scripts/mcp_servers/cicd/cicd_server.py:409`,
  `scripts/mcp_servers/github/github_server.py:291`); mdq, rag_pipeline, and web_search
  pass `default_outcome="ok"`; delete and write pass `default_outcome="error"` with
  `default_error_code="unexpected_error"`; git passes none.
- Recording API (new): `reject(error_code)` sets the rejected pair — the only AC-1-safe
  rejection path; `set_outcome(outcome, error_code="", *, write_outcome="")` assigns a
  non-literal pair; `outcome`, `error_code`, `write_outcome`, `target`, and `details` are
  public settable attributes for in-progress recording; `details_builder` (new) is a
  `Callable[[float], tuple[str, Mapping[str, object]]]` called at exit with the measured
  latency, returning the final target and details (web_search, the file pair, and cicd
  need the exit-time read; the file pair because `validate_args()` may replace `req.args`,
  cicd to keep `duration_ms` beside the target it reads from `req.args`).
- `__exit__` never suppresses — it takes `*args: object` and returns `None`, the repo
  convention at `scripts/shared/otel_tracer.py:49` — and never lets `AuditUnavailableError`
  escape (the refusal is caught inside `emit_audit_record` (new), the never-propagate owner
  decision recorded at `scripts/mcp_servers/cicd/cicd_server.py:354-356`); a `ValueError`
  from the contract vocabulary still propagates, exactly as today's `finally` emission does.
- `landed` (new) is a public bool set at `__exit__` from the `emit_audit_record` (new) return,
  preserving the git post-span `LANDED_WRITE_OUTCOMES` check
  (`scripts/mcp_servers/git/git_server.py:542-550`).

## Alternatives considered

- Sibling module for the helper: rejected — one new import line per consumer (8 modules)
  plus a new public surface (Plan Design decision 1).
- Decorator-shaped helper: rejected — it would need the same mutable state to carry
  per-branch outcomes and would wrap all 10 handler signatures (Plan Design decision 2).
- Keeping the 4 wrappers as full emission bodies: rejected — AC-2 requires the shared
  implementation to be differently named, and the bodies' guard-build/try-except tail is
  exactly what `emit_audit_record` (new) unifies (Plan Design decision 4).

## Implementation
### Target file
`scripts/mcp_servers/audit.py`

### Procedure

1. Add `Callable` to the `collections.abc` import at `scripts/mcp_servers/audit.py:38`
   (today `from collections.abc import Mapping, Sequence`); `time` (:36) and
   `AuditUnavailableError` (:42) are already imported, and `AuditClient` stays
   TYPE_CHECKING-only (:44-46), which the new signatures reference under
   `from __future__ import annotations` (:29).
2. Add `emit_audit_record` (new) after the `AuditEmission` class
   (`scripts/mcp_servers/audit.py:223-310`): leading positional
   `client: AuditClient | None`, then keyword-only
   `session_id, request_id, action, target, outcome, write_outcome="", error_code="", details=None, target_type="", idempotency_key="", emission=None`;
   it builds `AuditEmission(client, ...)` when `emission` is None, returns
   `guard.emit(...)`'s bool, and on `AuditUnavailableError` calls
   `count_and_report(str(exc), action)` and returns False — the exact shape of the git
   wrapper's tail (`scripts/mcp_servers/git/git_server.py:247-294`).
3. Add `AuditSpan` (new) after `emit_audit_record` (new): attributes per Design decisions;
   `__init__` builds `self._emission = AuditEmission(client, ...)` at entry, records
   `self._t0 = time.perf_counter()`, and seeds `outcome`/`error_code` from
   `default_outcome` (new)/`default_error_code` (new); `__exit__` measures
   `(time.perf_counter() - self._t0) * 1000`, runs `details_builder` (new) when present
   (assigning `target` and `details`), and sets `landed` from
   `emit_audit_record(self._client, ..., emission=self._emission)`.
4. Keep `AuditEmission`, `build_event`, `count_and_report`, `audit_failure_count`, and
   every other public name byte-identical (REQ-004; the API-compatibility lock is
   `tests/mcp_servers/git/test_mcp_git.py:1203`'s direct guard construction).
5. Verify the module-size gate: `scripts/mcp_servers/audit.py` stays under 32768 B
   (Plan Design decision 1 size check; the gate runs in the validation sequence).

### Method

- The span composes the existing guard rather than replacing it (Plan Design decision 2,
  "composition preferred"): `AuditEmission`'s exactly-once rule, the refusal typing (the
  typed raise at `scripts/mcp_servers/audit.py:292`), and the redaction pipeline are
  untouched, so the 3 direct-guard test constructors
  (`tests/mcp_servers/test_audit_redaction.py:36`,
  `tests/mcp_servers/git/test_mcp_git.py:1203`,
  `tests/integration/test_audit_emission_migration.py:138`) keep working unchanged.
- `emit_audit_record` (new)'s body is lifted from the git wrapper
  (`scripts/mcp_servers/git/git_server.py:247-294`) — the same build-or-take, emit-once,
  report-refusal, return-bool shape — so the wrapper delegates (seq 06 document) become a
  one-call body with identical behavior.
- The file delegate (seq 02 document) and the git wrapper (seq 06 document) pass
  `target_type` per server (`"file"`/`"repository"`); the span passes the handler's own
  `target_type` (`"document"` for rag_pipeline, `""` for the no-guard-type handlers).

### Details

- Entry defaults map (constructor parameters): cicd `default_outcome="rejected"`
  (`scripts/mcp_servers/cicd/cicd_server.py:409`); github `default_outcome="rejected"`
  (`scripts/mcp_servers/github/github_server.py:291`); mdq `default_outcome="ok"`
  (`scripts/mcp_servers/mdq/mdq_server.py:484`); rag_pipeline `default_outcome="ok"`
  (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:307`); web_search
  `default_outcome="ok"` (`scripts/mcp_servers/web_search/web_search_server.py:344`);
  delete `default_outcome="error"` + `default_error_code="unexpected_error"`
  (`scripts/mcp_servers/file/delete_server.py:219`); write same pair
  (`scripts/mcp_servers/file/write_server.py:213`); git no default (entry
  `outcome: str = ""`, `scripts/mcp_servers/git/git_server.py:397`).
- AC-1 safety of the literals: the `reject` body's assignment lives in this file (outside
  AC-1's glob); call sites never write the rejected pair as a literal — they call
  `reject(code)` or `set_outcome(...)` with a computed value (a computed expression such
  as a conditional over `result.is_error` contains neither AC-1 pattern).
- `details` typing: the attribute is `dict[str, object]`; handler assignments of
  `dict[str, str]` literals check against it contextually (mypy literal inference against
  the declared attribute type), and `details_builder` (new) results are normalized with
  `dict(...)`.

## Compatibility considerations

- Additive module change: no existing public name, signature, or behavior changes; the
  import-layer contract is untouched (`mcp_servers.audit` stays under
  `scripts/mcp_servers/`, Plan Design decision 8; `uv run lint-imports` all KEPT at plan
  time).
- The helper is dead code until the seq 02-11 documents land; the file delegate (seq 02)
  is the first consumer, and its two callers keep working through the unchanged wrapper
  signatures.

## Security considerations

- The helper changes no redaction or vocabulary path: `build_event`'s allow-list and size
  limit (`scripts/mcp_servers/audit.py:171`) and the `AuditUnavailableError` refusal
  typing are reused as-is. No secret or raw value gains a new path into a record.

## Rollback considerations

- Single revert of the implementation commit removes the helper; no persistence, config,
  or protocol migration is involved. The seq 02-11 documents depend on this one, so any
  later revert runs in reverse sequence.

## Validation plan

- `uv run pytest tests/mcp_servers/test_audit_redaction.py tests/mcp_servers/git/test_mcp_git.py -q` — pass (helper's related tests; no handler behavior changes yet).
- `uv run mypy scripts/mcp_servers/audit.py` and `uv run ruff check scripts/mcp_servers/audit.py` — pass.
- `uv run python tools/run_validation_gates.py` — module-size gate keeps `scripts/mcp_servers/audit.py` under 32768 B.
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `AuditSpan` (new) and `emit_audit_record` (new) exist in `scripts/mcp_servers/audit.py` with the
  Design-decisions signatures; `AuditEmission` and every other public name are
  byte-identical.
- The module-size, mypy, ruff, and doc-checker gates pass; the two named test files pass
  unmodified.

## Out of Scope

- Any `call_tool` handler migration (seq 03-11 documents).
- The 4 wrapper delegates (seq 02, 03, 04, 06 documents).
- The web_search envelope handler (Plan Assumptions bullet; no second-site work).
- The AST shape test update (seq 05 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `Callable` to the `:38` import; implement `emit_audit_record` (new) and `AuditSpan` (new) per Procedure/Method/Details | Completed | 20261225-204242 | 20261225-210612 | Files: scripts/mcp_servers/audit.py Implementation done; AuditSpan + emit_audit_record added; smoke test 7 checks pass |
| 2 | Verify `AuditEmission` and all other public names byte-identical; module-size gate | Completed | 20261225-210612 | 20261225-210612 | git diff: 2 hunks only (import :38 Callable, append after :308); AuditEmission + all public names byte-identical; module size 17489 B < 32768 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Files: scripts/mcp_servers/audit.py; Step 3e gates pass (ruff/mypy/bandit/lint-imports/9 gates); targeted tests 90 passed; doc checkers no findings; full suite + diff-cover deferred to end-of-batch per Batch mode (plan batch); end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-184529
- **Related target files**: `scripts/mcp_servers/audit.py`