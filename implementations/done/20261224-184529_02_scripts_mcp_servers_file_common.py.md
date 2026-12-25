## Goal

- Satisfy REQ-003 (collapse `emit_file_audit_event` at `scripts/mcp_servers/file/common.py:187`
  into a delegate of the shared implementation, parameterized with `target_type="file"` and the
  server roots, preserving the keyword signature) by rewiring its body to
  `emit_audit_record` (new) from seq 01. The function's two direct callers
  (`scripts/mcp_servers/file/delete_server.py:186`, `scripts/mcp_servers/file/write_server.py:180`)
  keep working through the unchanged signature, and the direct test callers stay on the
  compatibility surface.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The delegate ignores `emit_audit_record`'s bool return: today's signature returns `None`
  (`scripts/mcp_servers/file/common.py:199`), and no caller reads a landed flag here (the
  git wrapper is the only bool-returning delegate, seq 06 document).
- `details or {}` normalization in `build_event` (`scripts/mcp_servers/audit.py:217-219`)
  makes `details=None` and `details={}` equivalent in the emitted record, so the delegate's
  `details` parameter passes through unchanged.

## Design decisions

- Body rewiring: replace the guard-build tail (`:210-228`) with one
  `emit_audit_record(audit_client(), ...)` call passing `target_type="file"`,
  `target=path_identifier(target, roots) if target else ""` (the today shape at `:221`),
  the identity keywords, `error_code`, `details`, and the caller's `emission` (build-or-take
  moves into `emit_audit_record`, exactly matching today's `if emission is None:` block at
  `:210-218`).
- Signature unchanged: keyword-only `roots, session_id, request_id, action, target, outcome,
  error_code="", idempotency_key="", details=None, emission: AuditEmission | None = None`
  (`:187-199`), still `-> None`. `AuditEmission` stays imported for the `emission`
  annotation; `count_and_report` and `AuditUnavailableError` leave (their only uses are the
  deleted tail at `:226-228` and `:21`).
- `path_identifier` stays imported: `call_tool_details` (`:183`) still uses it, and the
  rewired body uses it at `:221`.

## Alternatives considered

- Deleting `emit_file_audit_event` and moving callers to `emit_audit_record` directly:
  rejected — the Plan keeps the public delegate parameterized with `target_type="file"`
  (Plan Design decision 4), and the direct test callers are its compatibility surface.
- Rewiring the two server wrappers to call `emit_audit_record` directly (one hop): rejected
  — the wrapper bodies stay unchanged (seq 03/04 documents), and the two-hop chain keeps
  `emit_file_audit_event`'s roots/defaults parameterization in one place.

## Implementation
### Target file
`scripts/mcp_servers/file/common.py`

### Procedure

1. Imports: delete `from audit_store.client import AuditUnavailableError` (`:21`); at `:34`
   replace `count_and_report` with `emit_audit_record` in the `mcp_servers.audit` import
   (keep `AuditEmission` — the `emission` annotation at `:198` — and `path_identifier` —
   `:183` and the rewired body). Run ruff F401 to confirm.
2. Replace the body of `emit_file_audit_event` (`:210-228`) with a single
   `emit_audit_record(audit_client(), session_id=session_id, request_id=request_id,
   action=action, target=path_identifier(target, roots) if target else "",
   outcome=outcome, error_code=error_code, details=details, target_type="file",
   idempotency_key=idempotency_key, emission=emission)` statement; the call's bool return is
   discarded, keeping the `-> None` contract.
3. Keep the docstring (`:200-209`) — it describes behavior the delegate preserves (guard
   built here when none is given, refusal reported through the shared counter, now owned by
   `emit_audit_record`).

### Method

- `emit_audit_record`'s build-or-take (`emission or AuditEmission(client, ...)`) reproduces
  the today `if emission is None:` block (`:210-218`) field-for-field, including
  `target_type="file"` and `idempotency_key`; the refusal tail (typed
  `AuditUnavailableError` → `count_and_report(str(exc), action)`) moves into the helper
  unchanged (seq 01 Method).
- The `target` expression keeps the `path_identifier(target, roots) if target else ""` shape
  (`:221`), so an empty target still enters as `""` and a path still enters only through
  `path_identifier()`.

### Details

- The two wrapper callers pass `roots=_cfg.allowed_dirs` and an optional `emission`; both
  shapes keep working because the signature and the build-or-take behavior are preserved.
- `write_outcome` is not passed: today's `emission.emit(...)` call (`:220-225`) omits it, so
  the record's `write_outcome` stays `""` (the helper's default matches).

## Compatibility considerations

- Public signature and return type unchanged; the import-layer contract is untouched
  (`mcp_servers.file.common` stays under `scripts/mcp_servers/`, Plan Design decision 8).
- Direct test callers (`tests/mcp_servers/test_no_legacy_audit_files.py`,
  `tests/mcp_servers/file/test_call_tool_validation.py`) pass unmodified through the
  preserved keyword surface.

## Security considerations

- No new data path into records: the target still enters only through `path_identifier()`,
  details pass through the existing allow-list pipeline, and the refusal typing is unchanged.

## Rollback considerations

- Single revert restores the guard-build tail; the seq 01 helper stays (seq 03/04/06
  documents depend on it). No persistence or protocol migration is involved.

## Validation plan

- `uv run pytest tests/mcp_servers/file/ tests/mcp_servers/test_no_legacy_audit_files.py -q` — pass (delegate and its callers).
- `uv run mypy scripts/mcp_servers/file/common.py` and `uv run ruff check scripts/mcp_servers/file/common.py` — pass (ruff F401 confirms the removed imports).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file), `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `emit_file_audit_event`'s body is one `emit_audit_record` call with `target_type="file"`;
  the signature, the two wrapper callers, and the direct test callers are unchanged.
- The named tests, mypy, and ruff pass.

## Out of Scope

- The two server wrappers and their `call_tool` migrations (seq 03/04 documents).
- The git wrapper delegate (seq 06 document).
- `call_tool_details` and `requested_target` helpers (`:158-184`) — unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adjust imports per Procedure step 1 | Completed | 20261225-211339 | 20261225-211846 | Files: scripts/mcp_servers/file/common.py Removed AuditUnavailableError import (:21); count_and_report -> emit_audit_record in mcp_servers.audit import; AuditEmission + path_identifier kept; ruff F401 clean |
| 2 | Rewire the `emit_file_audit_event` body to `emit_audit_record` | Completed | 20261225-211846 | 20261225-211846 | emit_file_audit_event body -> single emit_audit_record(audit_client(), ..., target_type='file', emission=emission); signature + -> None unchanged; smoke import check OK |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-010016 | 20261226-010016 | Files: scripts/mcp_servers/file/common.py; Step 3e gates pass (ruff/mypy/bandit/lint-imports/9 gates); targeted tests 524 passed 4 skipped; Step 5 N/A: no docs/00_index.md task-scope mapping for scripts/mcp_servers/file/common.py; Step 6 N/A: no documentation changes to validate; full suite + diff-cover deferred to end-of-batch per Batch mode (plan batch); end-of-batch full suite (run_validation_gates.py --full --only pytest,diff-cover): diff-cover PASS - 100% of 167 changed scripts/ lines covered (gate >=90%); pytest 20607 passed / 8 failed - all 8 failures are pre-existing tests/deploy/test_init_db_* DB-init tests, unrelated to this batch (changes limited to scripts/mcp_servers/); root cause: the Python 3.13 prod venv (/opt/llm) used by the deploy driver eagerly evaluates scripts/db/helper.py's `-> SQLiteHelper` return annotation (file lacks `from __future__ import annotations`), while the repo targets 3.14 (PEP 649); out of scope, flagged for a separate task |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-184529
- **Related target files**: `scripts/mcp_servers/file/common.py`