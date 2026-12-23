## Goal
- Make the file-write and file-delete servers append their per-call `mcp_tool_exec` record from one `AuditEmission` guard built at the start of `call_tool` and emitted from a single `finally` block, move the duplicated target and event mapping into `scripts/mcp_servers/file/common.py`, keep every recorded field of every existing path, and state the exactly-once guarantee for both servers in the audit documents.

## Priority
Medium

## Scope
- **In-Scope**: `call_tool` of `scripts/mcp_servers/file/write_server.py` and `scripts/mcp_servers/file/delete_server.py` (six emission sites each become one); the shared target, details, and emission helpers in `scripts/mcp_servers/file/common.py`; a characterization test of every branch of both servers, written first; tests for an unexpected exception, a second emission, and a non-string target; the exactly-once sentence of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; the two `Audit` bullets of `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`; the stale module docstring of `tests/mcp_servers/file/test_file_server_audit_records.py`.
- **Out-of-Scope**: the service-level intent and completion records and their failure policies (`delete_service.py`, `write_service.py`); the audit event contract, `audit_store`, and the `AuditEmission` class; the read server (it emits no record); other servers; the `_annotate_tool` duplication, which the tool-annotation helper Plan handles in the same two files.
- **Dependencies**: N/A: none. The tool-annotation helper Plan edits the `_annotate_tool` functions of the same two server files, a different region of each; either can land first and the other rebases without a text conflict.

## Background
Verified at current source (Step 2).
- Each server's `call_tool` calls `_emit_call_tool_audit(` six times: disabled `allowed_dirs`, `validate_args` failure, `ExecutionContextError`, `FileAuthorizationError`, any other `Exception`, and the final result (`scripts/mcp_servers/file/delete_server.py:241-291`; the write server has the same shape). Outcomes: `rejected` with `tool_disabled`, `rejected` with `validation_error` (twice), `rejected` with `authorization_error` (then re-raise), `error` with `unexpected_error` (then re-raise), and `rejected` when `result.is_error` else `ok` (checked in Step 2).
- The two copies of `_emit_audit_event`, `_requested_target`, and `_emit_call_tool_audit` are identical except for the `_requested_target` rule, the dispatch function name, and docstrings: the write server reads `path`, then `source`, then `destination`; the delete server reads `path` only (a `diff` of the two modules from `_emit_audit_event` on, checked in Step 2).
- `AuditEmission` (`scripts/mcp_servers/audit.py:223-310`) appends once, ignores and warns on a second `emit()`, and raises the typed `AuditUnavailableError` on a refused or unbound client. The Git server wraps it in `_emit_audit_event(..., emission=...)` that accepts either a prebuilt guard or the call identifiers, reports a refusal through `count_and_report()`, and emits from one `finally` (`scripts/mcp_servers/git/git_server.py:243-290,520-545`); rag_pipeline, cicd, github, mdq, shell, and web_search use the guard too (checked in Step 2).
- Issue Unknown resolved, callers of the private names: three call sites use `_emit_audit_event` with its keyword signature: `tests/mcp_servers/test_no_legacy_audit_files.py:107,118` (the write and delete drivers) and `tests/mcp_servers/file/test_call_tool_validation.py:568` (the refused-append count). The Git driver at `test_no_legacy_audit_files.py:79` already calls Git's wrapper with the same keywords. Keeping a per-server `_emit_audit_event` with that signature leaves all three tests unchanged. `_emit_call_tool_audit` and `_requested_target` have no caller outside the two modules (`rg` over `scripts/` and `tests/`, checked in Step 2).
- The shared-part placement is decided: `scripts/mcp_servers/file/common.py`, not `scripts/mcp_servers/audit.py`. The mapping is file-specific (`path_identifier` over the allowed roots, the `requested_target` detail, the path keys), `audit.py` is the MCP-wide consumer surface used by ten servers, and `common.py` is already imported by all three file servers (`scripts/mcp_servers/file/write_server.py:39`) (checked in Step 2).
- The exactly-once statement of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:75` names web-search, cicd, mdq, shell, and git and says "Other servers record what their server documents state". `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:34,59` describes the per-call record, and two of its facts disagree with the code: both bullets say `requested_target` is not supplied, while the server code puts `details["requested_target"]` (a root-relative identity) in every record (`delete_server.py:204-216`), and `:59` says the logical-call id is recorded as `detail=call=<id>`, while the code stamps the contract field `idempotency_key_hash` (the docstring at `delete_server.py:177-179` says "not a `detail` pair") (checked in Step 2).
- Correction (procedure phase, adversarial verification): `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:34` carries two further statements the code contradicts. It says `outcome` is `"ok"` or `"error"` from the dispatch result, but `call_tool` records `"rejected"` when `result.is_error` (and `"error"` only for an exception that is re-raised). It says a postcondition failure is recorded as `outcome="error"`, but `FileValidationError` is a `ValueError`, which `dispatch_tool` converts to an error result (`scripts/mcp_servers/dispatch.py`, `dispatch_tool`), so the record is `"rejected"`. Also, `path_identifier("", roots)` is a hash, not an empty string, so `details["requested_target"]` is non-empty for an empty target while `target_id` is `""`; the helpers must keep that.
- The module docstring of `tests/mcp_servers/file/test_file_server_audit_records.py:1-12` describes capturing a replaced `logger` and `_audit_log` / `_build_audit_record`; the tests use `build_audit_fixture` and the recorded events instead, so the docstring is stale (checked in Step 2).
- A latent defect, read from the code: a rejection branch evaluates `_requested_target(req)[:80]`; when `path` is a non-string, for example an integer that fails `validate_args`, the slice raises `TypeError` inside the handler's `except` block, so the call ends in a server error and no record is written. Phase 1 confirms or refutes this with a test before any edit (checked in Step 2 by reading; confirmed in Phase 1).
- `extract_request_context()` only reads headers and request state and cannot raise (`scripts/mcp_servers/server.py:215-230`), so the guard can be built before the first branch.
- Path B: 7 target rows and `scripts/` Python changes in the audit boundary.

## Problem
Exactly-once emission holds today by construction, not structurally: a new branch that forgets to emit, or an exception raised before the dispatch `try` (for example a non-`ValueError` from `validate_args()`), leaves no record. The emission code is duplicated across the two servers, and the documents have to exclude them from the guarantee.

## Reason for Change
Every other auditing server already uses the shared guard; these are the two side-effecting servers with a per-branch form. No lost record is known, so this is consistency and maintainability, not time-sensitive.

## Implementation Intent
- Decision: extend the exactly-once guarantee to the two file servers, as the Issue assumes. The change keeps every recorded value and only moves the call site, and Git already ships the same shape.
- Shape, copied from Git: build `AuditEmission(audit_client(), session_id, request_id, action=req.name, target_type="file", idempotency_key)` at the start of `call_tool`; set `outcome, error_code = "error", "unexpected_error"` before the first branch as the value of "nothing else decided"; every branch overwrites them (`rejected`/`tool_disabled`, `rejected`/`validation_error`, `rejected`/`authorization_error`, `rejected` or `ok` from the result); one `finally` calls `_emit_audit_event(..., emission=emission)`.
- Shared helpers in `common.py`: `requested_target(args, keys)` returns the first non-empty string value among `keys` and `""` otherwise, so a non-string value cannot raise; `call_tool_details(target, roots)` returns the three existing details keys; `emit_file_audit_event(...)` builds the guard when none is passed, maps `target` through `path_identifier(target, roots)`, calls `emit()`, and reports `AuditUnavailableError` through `count_and_report()` without raising.
- Per server, a thin `_emit_audit_event(**kwargs)` supplies `roots=_cfg.allowed_dirs` and delegates, so the keyword signature the three tests call is unchanged. The write server passes the key tuple `("path", "source", "destination")`, the delete server `("path",)`.
- Characterization first: a new test records the exact event of each of the six branches for both servers (all contract fields, and the three details keys), runs green on the unchanged tree, and stays green afterwards.
- A structural test parses each server module with `ast` and asserts that `call_tool` contains exactly one call of `_emit_audit_event` and that it sits in a `finally` block (acceptance criterion 1).
- Service-level audit code and policies are not touched.

## Requirements
- `REQ-001`: Each server's `call_tool` builds one `AuditEmission` at entry and has exactly one emission site, in a `finally` block.
- `REQ-002`: For every existing branch of both servers the record is unchanged: `tool_name`, `target_type`, `target_id`, `outcome`, `error_code`, the details keys, and the identity fields, as pinned by the characterization test written before the edit.
- `REQ-003`: The duplicated `_requested_target`, event mapping, and details construction live once in `common.py`; each server keeps a thin `_emit_audit_event` with the current keyword signature, and `test_no_legacy_audit_files.py` and `test_call_tool_validation.py` pass unchanged.
- `REQ-004`: An unexpected exception anywhere after the guard is built yields exactly one record with `outcome="error"` and `error_code="unexpected_error"` and still propagates; a second emission attempt appends nothing; a refused append is counted and never raised over an in-flight exception; a non-string target does not raise.
- `REQ-005`: The service-level intent and completion records, the fail-closed delete policy, the best-effort write policy, the audit event contract, and the read server's absence of records are unchanged.
- `REQ-006`: `mcp_02_03` lists file-write-mcp and file-delete-mcp under the exactly-once guarantee and names the guard; the `Audit` bullets of `mcp_04_02` describe one record emitted once from the call boundary and no longer state facts the code contradicts, including the `outcome` vocabulary and the postcondition-failure outcome.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Create: characterization of all six branches for both servers, the structural single-site test, the unexpected-exception, second-emission, and non-string target tests | New file: only three branches per server are covered today | REQ-001; REQ-002; REQ-004; AC-1; AC-2; AC-3; AC-4 | New file; branches at `scripts/mcp_servers/file/delete_server.py:241-291`; existing coverage `tests/mcp_servers/file/test_file_server_audit_records.py:121-334` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/file/common.py` | Modify: add `requested_target`, `call_tool_details`, and `emit_file_audit_event` | One home for the two duplicated copies | REQ-003; REQ-004; AC-2; AC-4 | Duplicated code at `scripts/mcp_servers/file/delete_server.py:171-230` and the write server's copy; guard at `scripts/mcp_servers/audit.py:223-310` (checked in Step 2) | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: build the guard at entry, one `finally` emission, thin `_emit_audit_event`, remove `_requested_target` and `_emit_call_tool_audit` | Six emission sites become one | REQ-001; REQ-003; REQ-005; AC-1; AC-2; AC-5 | Same shape as `delete_server.py:241-291`; key tuple `("path", "source", "destination")` (checked in Step 2) | `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/test_write_dangerous_audit.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: the same change with the key tuple `("path",)` | Six emission sites become one | REQ-001; REQ-003; REQ-005; AC-1; AC-2; AC-5 | `scripts/mcp_servers/file/delete_server.py:171-291` (checked in Step 2) | `tests/mcp_servers/file/test_file_server_audit_records.py` | Verified |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | Modify: replace the stale module docstring only; no test changes | The docstring describes a `logger` capture that no longer exists | REQ-006; AC-6 | Docstring at `tests/mcp_servers/file/test_file_server_audit_records.py:1-12` against the fixture at `:40-52` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: add the two servers to the exactly-once sentence and name the guard | The sentence excludes them | REQ-006; AC-6 | Sentence at `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:75` (checked in Step 2) | N/A: documentation-only row | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify: correct the two `Audit` bullets | They describe the per-branch form and two facts the code contradicts | REQ-006; AC-6 | Bullets at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:34,59` against `scripts/mcp_servers/file/delete_server.py:171-230` (checked in Step 2) | N/A: documentation-only row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/audit.py` | `AuditEmission`, `build_event`, `path_identifier`, `count_and_report` | REQ-001; REQ-004 |
| `scripts/mcp_servers/git/git_server.py` | The shipped single-boundary shape to copy | REQ-001; REQ-003 |
| `tests/mcp_servers/test_no_legacy_audit_files.py` | Calls both `_emit_audit_event` wrappers; must stay green | REQ-003 |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Calls the write wrapper and checks the refused-append count | REQ-003; REQ-004 |
| `tests/mcp_servers/test_write_dangerous_audit.py` | Existing audit coverage of the write servers | REQ-002 |
| `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/write_service.py` | The service-level records that must not change; read only | REQ-005 |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | The guarantee statement and failure policy | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): a structural test shows each server's `call_tool` has one call of `_emit_audit_event`, inside a `finally` block, and a guard built before the first branch.
- AC-2 (REQ-002; REQ-003): the characterization test, green before the first production edit, is green after it, for all six branches of both servers.
- AC-3 (REQ-004): an unexpected exception raised before dispatch (a patched `validate_args`) and one raised by the dispatch yield exactly one record with `outcome="error"` and `error_code="unexpected_error"`, and the exception reaches the caller.
- AC-4 (REQ-004): a second emission through the same guard appends nothing; a refused append is counted and not raised; a non-string `path` does not raise and records an empty target.
- AC-5 (REQ-005): `git diff` shows no change in `write_service.py`, `delete_service.py`, `audit.py`, or `audit_store`, and `tests/mcp_servers/test_no_legacy_audit_files.py`, `tests/mcp_servers/file/test_call_tool_validation.py`, and `tests/mcp_servers/test_write_dangerous_audit.py` pass without edit.
- AC-6 (REQ-006): `mcp_02_03` lists both servers under the guarantee; the two `mcp_04_02` bullets agree with the characterization test; the stale docstring is replaced.

## Tests
- REQ-001, REQ-002, REQ-004: `tests/mcp_servers/file/test_file_call_tool_audit_branches.py`, characterization part green before the edit.
- REQ-002, REQ-003: `uv run pytest tests/mcp_servers/file tests/mcp_servers/test_no_legacy_audit_files.py tests/mcp_servers/test_write_dangerous_audit.py -q`; plus `tests/mcp_servers/test_audit_*` and the dedup boundary tests.
- REQ-005: `git diff --stat` for the untouched modules; ruff, mypy, bandit, `lint-imports`, and `tools/check_import_cycles.py` for the new `common.py` imports.
- REQ-006: documentation gates through `uv run python tools/run_validation_gates.py`.
- diff-cover: baseline recorded at implementation for `scripts/mcp_servers/file/`.

## Documentation Impact
Yes: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (the exactly-once sentence) and `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (the two `Audit` bullets), located through the MCP row of `docs/00_index.md` "Document References by Task". Record the guarantee and failure behavior, not the code layout (`skills/DESIGN.md` Docs content policy). The two stale facts are corrected from the characterization result, not from memory.

## Assumptions
- Overlap judgment (Step 8b): the tool-annotation helper Plan edits `_annotate_tool` in the same two server files and the `file/` tool-annotation code; this Plan edits `call_tool` and the audit helpers. The regions are separate, so the overlap is compatible and needs no ordering.
- Delete and write keep different key tuples because the delete tools take only `path`; the characterization test pins the target of each tool so a changed rule fails.
- Cancellation (`asyncio.CancelledError`) now produces an `error` record because the default state is `error`; today it produces none. See UNK-01.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a cancelled call, which today writes no record, should write an `error`/`unexpected_error` record | The owner has not stated the intent for cancellation of an audit-required call | Recommendation applied here: record it, because a missing record on a side-effecting call is the worse state and the guard already limits it to one; if the owner disagrees, catch `Exception` only and set the default after the branches | False |
| UNK-02 | Whether the owner accepts extending the exactly-once guarantee to the file servers in the documents | The Issue assumes it and says the decision is the owner's | Recommendation applied here: yes, matching the seven other auditing servers; the documents change only if the code lands | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Create | Low: new test | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/mcp_servers/file/common.py` | Modify | Medium: imported by all three file servers | 2 | High (92% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | High: every write call passes through `call_tool` | 11 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | High: every delete call passes through `call_tool` | 12 | High (97% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | Modify | Low: docstring only | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low: one sentence | 22 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low: two bullets | 15 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: seven rows, production code in the audit boundary of two side-effecting servers.
- Import edges: `common.py` gains imports of `mcp_servers.audit` (`AuditEmission`, `path_identifier`, `count_and_report`) and `mcp_servers.dispatch.audit_client`; the file servers already import both, and `audit.py` does not import `file/`, so no new direction. `lint-imports` and `tools/check_import_cycles.py` confirm at implementation.
- Consumer scan: the removed private names `_requested_target` and `_emit_call_tool_audit` have no caller outside the two modules; `_emit_audit_event` is kept (see Background).
- Behavior delta, stated once: an exception that today escapes with no record (a non-`ValueError` from `validate_args()`, a non-`ExecutionContextError` from the context extraction, a non-string target, a cancellation) now yields one `error` record. Every outcome and `error_code` of an existing path is unchanged; the Issue's stop condition applies if the characterization disagrees.
- Predictable fallout check: module size headroom is ample (`common.py` 9182 B with 23586 B free, the servers about 20000 B free), measured with `tools/fill_affected_areas.py`; the generated-reference tables carry no audit text; `tests/mcp_servers/test_no_legacy_audit_files.py` calls the wrappers by keyword and is unchanged.
- Churn note: the two server files changed 11 and 12 times in 30 days and the two audit documents 22 and 15 times, so the implementation cycle starts from a fresh read of each file and rebases before the final check.
- Deploy hand-off: the Plan changes `scripts/`, so after implementation `skills/deploy/SKILL.md` is the next step; this Plan does not run it.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported no overlap with another Frozen Plan at freeze time; the tool-annotation helper Plan is written after this one and records its own judgment.

## Implementation steps
1. **Phase 1: Characterize before editing**
   - [ ] Write the six-branch characterization for both servers, the non-string target case, and the structural test, and run them on the unchanged tree; the structural and the new-behavior tests are marked as expected to fail until Phase 3 (REQ-001; REQ-002; REQ-004; `tests/mcp_servers/file/test_file_call_tool_audit_branches.py`).
2. **Phase 2: Shared helpers**
   - [ ] Add `requested_target`, `call_tool_details`, and `emit_file_audit_event` (REQ-003; REQ-004; `scripts/mcp_servers/file/common.py`).
3. **Phase 3: Single boundary**
   - [ ] Migrate the write server (REQ-001; REQ-003; REQ-005; `scripts/mcp_servers/file/write_server.py`).
   - [ ] Migrate the delete server (REQ-001; REQ-003; REQ-005; `scripts/mcp_servers/file/delete_server.py`).
4. **Phase 4: Documentation**
   - [ ] Add both servers to the exactly-once sentence (REQ-006; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`).
   - [ ] Correct the two `Audit` bullets (REQ-006; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`).
   - [ ] Replace the stale docstring (REQ-006; `tests/mcp_servers/file/test_file_server_audit_records.py`).
5. **Phase 5: Verification and deploy hand-off**
   - [ ] Run the file, audit, and dedup tests, the static gates, and the diff-cover check (REQ-005; `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` (REQ-005; `scripts/mcp_servers/file/write_server.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Characterization, structural, and behavior tests | `uv run pytest tests/mcp_servers/file/test_file_call_tool_audit_branches.py -q` | Characterization green before and after; structural and behavior tests green after Phase 3 |
| `tests/mcp_servers/file/`, `tests/mcp_servers/test_no_legacy_audit_files.py`, `tests/mcp_servers/test_write_dangerous_audit.py` | Existing audit tests, unchanged | `uv run pytest tests/mcp_servers/file tests/mcp_servers/test_no_legacy_audit_files.py tests/mcp_servers/test_write_dangerous_audit.py -q` | All pass without edit |
| Static gates | Lint, types, security, imports | `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/mcp_servers/file`, `uv run lint-imports`, `uv run python tools/check_import_cycles.py` | No new finding |
| Full gate set | Repository gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the default `error` state records a call whose real outcome an unseen path would have set differently → **Mitigation**: the characterization test covers all six branches of both servers; the Issue's stop condition applies if any record differs.
- **Risk**: a record is written for a call that never ran the handler (cancellation before dispatch) → **Mitigation**: stated in the Design delta and UNK-01; the record says `error`, which is true of an interrupted call.
- **Risk**: `common.py` gains imports that form a cycle → **Mitigation**: `lint-imports` and `tools/check_import_cycles.py` run at implementation; `audit.py` has no `file/` import.
- **Risk**: the delete server's fail-closed intent record is disturbed → **Mitigation**: that record is written in the service and this Plan edits only `call_tool` and the helpers; the existing refused-append test of the delete path must pass unchanged.
- **Risk**: another Plan edits the same two server files → **Mitigation**: recorded in Assumptions; the regions are separate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize the per-branch records | Completed | — | 20261223-111241 |  |
| 2 | Add the shared helpers | Completed | — | 20261223-111241 |  |
| 3 | Migrate both servers to one boundary | Completed | — | 20261223-111241 |  |
| 4 | Update the audit documents | Completed | — | 20261223-111241 |  |
| 5 | Verify and hand off to deploy | Completed | — | 20261223-111241 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-092736_02_scripts_mcp_servers_file_common.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261223-092736_03_scripts_mcp_servers_file_write_server.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261223-092736_04_scripts_mcp_servers_file_delete_server.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261223-092736_05_tests_mcp_servers_file_test_file_server_audit_records.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-092736_06_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-092736_07_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100234_mcpconv007_file-audit-single-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-222521
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/common.py`, `tests/mcp_servers/file/test_file_server_audit_records.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (one `AuditEmission`, a single `finally`) and Acceptance Criteria (one emission site per server); six sites at `delete_server.py:241-291` | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (recorded fields, outcome and error_code values unchanged) and Testing Expectations (characterize every branch first) | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Explicit in issue |
| REQ-004 | Required Changes (an unexpected exception still yields exactly one record; a second emission is ignored) and Constraints (a refused append is counted, not raised) | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Explicit in issue |
| REQ-003 | Implementation Intent (move `_requested_target` and the event mapping to one place); callers of the private names located in Step 2 | `scripts/mcp_servers/file/common.py` | 2, 5 | AC-2, AC-4 | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (an unexpected exception still yields exactly one record; a second emission is ignored) and Constraints (a refused append is counted, not raised) | `scripts/mcp_servers/file/common.py` | 2, 5 | AC-2, AC-4 | `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` | Explicit in issue |
| REQ-001 | Implementation Intent (one `AuditEmission`, a single `finally`) and Acceptance Criteria (one emission site per server); six sites at `delete_server.py:241-291` | `scripts/mcp_servers/file/write_server.py` | 3, 5 | AC-1, AC-2, AC-5 | `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/test_write_dangerous_audit.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (move `_requested_target` and the event mapping to one place); callers of the private names located in Step 2 | `scripts/mcp_servers/file/write_server.py` | 3, 5 | AC-1, AC-2, AC-5 | `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/test_write_dangerous_audit.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (service-level records and policies, read server without records) and Out of Scope | `scripts/mcp_servers/file/write_server.py` | 3, 5 | AC-1, AC-2, AC-5 | `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/test_write_dangerous_audit.py` | Explicit in issue |
| REQ-001 | Implementation Intent (one `AuditEmission`, a single `finally`) and Acceptance Criteria (one emission site per server); six sites at `delete_server.py:241-291` | `scripts/mcp_servers/file/delete_server.py` | 3, 5 | AC-1, AC-2, AC-5 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (move `_requested_target` and the event mapping to one place); callers of the private names located in Step 2 | `scripts/mcp_servers/file/delete_server.py` | 3, 5 | AC-1, AC-2, AC-5 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (service-level records and policies, read server without records) and Out of Scope | `scripts/mcp_servers/file/delete_server.py` | 3, 5 | AC-1, AC-2, AC-5 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Explicit in issue |
| REQ-006 | Documentation Impact (`mcp_02_03` exactly-once statement, `mcp_04_02` per-branch description); two stale facts found against the code in Step 2 | `tests/mcp_servers/file/test_file_server_audit_records.py` | 4 | AC-6 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact (`mcp_02_03` exactly-once statement, `mcp_04_02` per-branch description); two stale facts found against the code in Step 2 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact (`mcp_02_03` exactly-once statement, `mcp_04_02` per-branch description); two stale facts found against the code in Step 2 | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-092736 -->
