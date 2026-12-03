## Goal
- Carry an applied deletion whose completion audit could not be written (`applied_audit_failed`) as a structured, closed-vocabulary write outcome from the File delete service through the MCP control response, the shared transport DTO, and the HTTP transport parser, to Agent result handling, the Agent audit record, and the retry guard, so no-auto-retry is enforced from the structured field and display text stays secondary.

## Priority
Medium

## Scope
- **In-Scope**: optional `write_outcome` field on `CallToolResponse` and `ToolCallResult`; parsing in `scripts/shared/http_transport.py`; structured outcome through the File delete models, service, server, and formatter; Agent result handling and audit recording; connecting `NO_AUTO_RETRY_OUTCOMES` to the Agent retry decision point; the documentation that describes the control response, the transport DTO, and the write-outcome contract.
- **Out-of-Scope**: regenerating or modifying the combined `22_mcp_all` document; propagation of other write outcomes beyond what the shared vocabulary needs; changing the delete service's intent-audit fail-closed behavior; renaming or extending the `WriteOutcome` vocabulary (that decision belongs to the auditsql004 plan); adding an `audit_events` emitter for `write_outcome` (the audit-store column and validation already exist; its writer is the auditsql004 scope).
- **Dependencies**: complete before finalizing the `applied_audit_failed` wording in the filemcp002 issue (already archived as resolved) and in the pending filemcp005 issue; blocks the auditsql004 plan, which extends the vocabulary on top of the field added here and does not add the field again; this plan does not depend on the Audit Writer and can proceed now.
  - **Depends on**: N/A: none blocking; the ordering note above is a wording-serialization dependency on the filemcp005 plan, not a prerequisite.

## Background
Filed from the local note `memo-issue.md` (Issue 3). Verified against current source on 2026-12-03:
- `delete_service.py` produces `applied_audit_failed` as the `file_info`/`dir_info` display string when the completion audit fails after the deletion landed (`scripts/mcp_servers/file/delete_service.py:180,280`); the service is the only producer.
- `CallToolResponse` carries `result`, `is_error`, `dedup_state`, `execution_mode`, and `side_effect_applied`, and has no write-outcome field (`scripts/mcp_servers/models.py:61-83`). The File delete success path does not construct it directly: `scripts/mcp_servers/file/delete_server.py:265` returns `mcp_servers/dispatch.py`'s `_to_call_tool_response` (lines 231-239), which maps a `DispatchResult` (`scripts/mcp_servers/dedup_gate.py:33`, frozen dataclass, no outcome field) through a fixed field list, and the delete dispatch handlers return plain text only (`scripts/mcp_servers/file/delete_service.py:286-311`). Structured propagation to the control response therefore needs those two rows; see Blocker Log.
- `ToolCallResult` has no outcome field (`scripts/shared/transport_dto.py:49-65`); `scripts/shared/http_transport.py:129-140` parses the metadata fields but no outcome.
- The issue's `Needs confirmation` item is resolved: `delete_formatter.py` reduces the outcome to a plain success string on applied deletions (`scripts/mcp_servers/file/delete_formatter.py:22-26` — `file_info` is used only on the dry-run branch).
- `NO_AUTO_RETRY_OUTCOMES` (`scripts/shared/write_outcome.py:33-35`) is referenced only by its own definition and its test; no retry or reconciliation path consumes it. The retry decision points are `scripts/agent/tool_call_identity.py:38` (declared-policy classification) and `scripts/mcp_servers/dispatch.py:123` (server-side retryability), both driven by the declared `RetryPolicy` in `scripts/shared/tool_metadata.py`; `scripts/agent/tool_loop_guard.py:438` (`check_retry`) is driven by the failed-call set, not by the declared policy. None of the three is driven by the outcome set.

## Problem
The Agent cannot distinguish an ordinary success from an applied side effect whose completion evidence is missing, because the outcome exists only inside the delete service and in display text that the formatter discards on applied calls. A retry or reconciliation decision made from display text is unsafe, and the no-auto-retry rule cannot be enforced because the set is connected to nothing.

## Reason for Change
The vocabulary and the delete-side production exist but are not connected end to end, so the no-auto-retry rule cannot be enforced for this outcome. Priority Medium: correctness-adjacent reliability of an audit/retry contract, without an observed incident.

## Implementation Intent
Make the structured outcome authoritative and keep display text secondary. The outcome field is optional and closed-vocabulary so existing responses stay valid; an absent outcome means no classified write outcome, and normal success carries none. Preserve that an applied side effect is never turned into an automatically retryable failure, and give audit and operators enough information to reconcile. The transport field is typed with the shared `WriteOutcome`, not a File-specific copy, so a later vocabulary extension needs no transport change.

## Requirements
- `REQ-001`: Add an optional closed-vocabulary `write_outcome` field to `CallToolResponse`, typed with the shared `WriteOutcome`.
- `REQ-002`: Add the same optional field to the shared transport DTO `ToolCallResult`.
- `REQ-003`: Parse and validate the `write_outcome` value in the HTTP transport response, retaining it on the DTO.
- `REQ-004`: Carry `applied_audit_failed` as a structured field through the File delete response models, service, and server for both file and directory deletion, populated from completion-audit failures.
- `REQ-005`: Update the formatter so the audit-failure warning comes from the structured outcome; control flow must not parse display text.
- `REQ-006`: Retain the outcome in Agent result handling so a call whose side effect was applied is not classified as an ordinary retryable failure.
- `REQ-007`: Record the outcome in the Agent audit record for the call.
- `REQ-008`: Connect `NO_AUTO_RETRY_OUTCOMES` to the actual retry decision point: a result carrying one of its members is never eligible for automatic retry, regardless of the declared policy.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b, 2026-12-03: all 25 rows `Verified`; `finalize_plan.py` pre-freeze checks passed; every row exists, requires modification, carries evidence from Step 2/3, and links to a Plan requirement).
Amended 2026-12-03 (scope): added scripts/mcp_servers/dedup_gate.py — The delete dispatch handlers return plain text only, so on the success path the outcome can only reach the control response through DispatchResult
Amended 2026-12-03 (scope): added tests/mcp_servers/test_mcp_dispatch.py — Pins the dispatch mapping for the success path
Amended 2026-12-03 (scope): moved scripts/mcp_servers/dispatch.py from Reference Files to a target row — the File delete success path builds the control response only through its fixed field mapping (delete_server.py:265); without the mapping change the outcome is dropped

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/models.py` | Modify: add the optional `write_outcome` field to `CallToolResponse`, typed with `shared.write_outcome.WriteOutcome`, empty when no classified outcome | The control response is where the outcome first leaves the service; `mcp_servers → shared` is the contract-legal direction and `shared.write_outcome` has fan-out 0 | REQ-001; AC-1, AC-4 | Lines 61-83: `CallToolResponse` has `result`, `is_error`, `dedup_state`, `execution_mode`, `side_effect_applied`, no outcome field | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Verified |
| `scripts/shared/transport_dto.py` | Modify: add the optional `write_outcome` field to `ToolCallResult`, typed with `WriteOutcome` | The Agent reads results through this DTO, so the outcome must reach it intact | REQ-002; AC-1 | Lines 49-65: no outcome field | `tests/shared/test_transport_dto.py` | Verified |
| `scripts/shared/http_transport.py` | Modify: parse the `write_outcome` key from the response body, validate it against the closed vocabulary, and set it on `ToolCallResult` | The parser currently drops everything not in its fixed field list | REQ-003; AC-1, AC-4 | Lines 129-140: parses `side_effect_applied` and `dedup_state` but no outcome | `tests/shared/test_http_transport.py` | Verified |
| `scripts/mcp_servers/file/delete_models.py` | Modify: add the structured `write_outcome` field to `DeleteFileResponse` and `DeleteDirectoryResponse`, typed with `WriteOutcome`, empty when no classified outcome | The service currently carries the outcome only as the `file_info`/`dir_info` display string, which the formatter drops; the response models need a typed slot | REQ-004; AC-1, AC-4 | Lines 84-89: `DeleteFileResponse` has `path`, `deleted`, `file_info` only | `tests/mcp_servers/file/test_delete_service.py` | Verified |
| `scripts/mcp_servers/file/delete_service.py` | Modify: set the structured outcome on the response when the completion audit fails after the deletion landed, for file and directory paths | It is the only producer of `applied_audit_failed`; the value must land on the typed field, not only on display text | REQ-004; AC-1 | Lines 180, 280: outcome written into `file_info`/`dir_info` display strings | `tests/mcp_servers/file/test_delete_service.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: populate `CallToolResponse.write_outcome` from the structured service outcome | The server builds the control response; the field is dropped unless it is set here | REQ-001, REQ-004; AC-1 | Lines 223-240: `call_tool` constructs `CallToolResponse` without an outcome | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Verified |
| `scripts/mcp_servers/file/delete_formatter.py` | Modify: render the audit-failure warning from the structured outcome; keep display text secondary and never use text parsing for control flow | The formatter currently reduces an applied `applied_audit_failed` call to a plain success string | REQ-005; AC-1 | Lines 22-26, 29-33: `file_info`/`dir_info` used only on the dry-run branch | `tests/mcp_servers/file/test_delete_formatter.py` | Verified |
| `scripts/agent/shared/models.py` | Modify: add the `write_outcome` field to `ToolExecEvent` | The Agent audit record needs the outcome as data, not as part of the result text | REQ-007; AC-2 | Lines 41-64: `ToolExecEvent` has `error_type` but no outcome field; `dedup_state` is not an event field — the writer adds it to the payload only when non-empty (`scripts/agent/tool_audit.py:302-303`) | `tests/agent/test_tool_models.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify: accept and record the outcome when writing the `tool_exec` audit event | The writer must carry the field to the audit record | REQ-007; AC-2 | `audit_tool_exec` (line 213) has no outcome parameter (signature lines 213-225) | `tests/agent/test_tool_audit.py` | Verified |
| `scripts/agent/tool_result_audit.py` | Modify: pass the outcome from `ToolCallResult` to the audit writer | It is the single bridge between the result and the audit record | REQ-007; AC-2 | `record_tool_exec` builds the event from `ToolCallResult` fields only (line 24) | `tests/agent/test_tool_audit.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify: retain the outcome in result handling so an applied call with a failed completion audit is not classified as an ordinary retryable failure in state and failure stats | The `failed`/`completed` classification and failure stats drive retry decisions and must see the structured outcome | REQ-006; AC-2, AC-3 | Line 349: `_finalize_state` classifies `failed`/`completed` without the outcome | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/tool_loop_guard.py` | Modify: in `check_retry`, treat a result whose outcome is in `NO_AUTO_RETRY_OUTCOMES` as never eligible for automatic retry, regardless of the declared policy | This is the Agent retry decision point the set must connect to; today it reads only the failed-call set | REQ-008; AC-3 | Line 438: `check_retry` consults the `failed_calls` set only, no outcome lookup and no declared-policy lookup | `tests/agent/test_tool_loop_guard.py` | Verified |
| `tests/mcp_servers/file/test_delete_service.py` | Modify: assert the structured outcome is set on file and directory completion-audit failures | Pins the producer on the typed field | REQ-004; AC-1 | itself | itself | Verified |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Modify: assert the control response carries the outcome end to end for file and directory deletion | Pins the service-to-response propagation | REQ-001, REQ-004; AC-1 | itself | itself | Verified |
| `tests/mcp_servers/file/test_delete_formatter.py` | Modify: assert the warning text comes from the structured outcome and control flow does not parse text | Pins that display text is secondary | REQ-005; AC-1 | itself | itself | Verified |
| `tests/shared/test_transport_dto.py` | Modify: assert the DTO field exists, defaults to no classified outcome, and round-trips a value | Pins the shared contract | REQ-002; AC-1, AC-4 | itself | itself | Verified |
| `tests/shared/test_http_transport.py` | Modify: assert parsing, closed-vocabulary validation, and the absent-field default | Pins the parser | REQ-003; AC-1, AC-4 | itself | itself | Verified |
| `tests/agent/test_tool_models.py` | Modify: assert `ToolExecEvent` carries the outcome field | Pins the audit event shape | REQ-007; AC-2 | itself | itself | Verified |
| `tests/agent/test_tool_audit.py` | Modify: assert the `tool_exec` record includes the outcome for an applied call | Pins audit correlation | REQ-007; AC-2 | itself | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify: assert result handling retains the outcome and does not classify an applied call as a retryable failure | Pins result handling | REQ-006; AC-2, AC-3 | itself | itself | Verified |
| `tests/agent/test_tool_loop_guard.py` | Modify: assert a `NO_AUTO_RETRY_OUTCOMES` member never permits automatic retry, independent of the declared policy | Pins the retry connection; complements `tests/shared/test_write_outcome.py` which pins the set itself | REQ-008; AC-3 | itself | itself | Verified |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify: add the `write_outcome` field to the control response description | It documents the shared `CallToolResponse` shape | REQ-001, REQ-003; AC-5 | Line 85: response described as `result` and `is_error` plus metadata, no outcome | itself | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify: add the outcome field to the `ToolCallResult` description | It documents the transport DTO | REQ-002; AC-5 | Lines 24-40: DTO field list without the outcome | itself | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: replace the statement that the outcome is not a `ToolCallResult` field; record the field contract, the closed vocabulary, and the no-auto-retry meaning enforced at the guard | The Write outcomes section currently describes display-text delivery | REQ-003, REQ-007, REQ-008; AC-5 | Lines 106-115: "It is not a field of `ToolCallResult`" and the outcome table | itself | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify: state that the formatter warning derives from the structured outcome; keep the filemcp002 wording consistent | The File write/delete document describes the formatter behavior this plan changes; the pending filemcp005 wording finalizes after this plan | REQ-004, REQ-005; AC-5 | The `applied_audit_failed` section describes display-text delivery | itself | Verified |
| `scripts/mcp_servers/dedup_gate.py` | Modify: add the optional write_outcome field to the DispatchResult frozen dataclass so the outcome travels through the dispatch layer | The delete dispatch handlers return plain text only, so on the success path the outcome can only reach the control response through DispatchResult | REQ-004 / N/A: none cites REQ-004 | Line 33: DispatchResult is a frozen dataclass with no outcome field (docstring lists the error taxonomy and dedup_state only) | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify: assert _to_call_tool_response maps the outcome from DispatchResult to CallToolResponse | Pins the dispatch mapping for the success path | REQ-001 / AC-1, AC-4 | itself | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `scripts/mcp_servers/dispatch.py` | Modify: map the new outcome field in `_to_call_tool_response` so the success path carries it to `CallToolResponse` | The File delete success path builds the control response only through this fixed field mapping (`scripts/mcp_servers/file/delete_server.py:265`); without it the outcome is dropped | REQ-001; AC-1, AC-4 | Lines 231-239: `_to_call_tool_response` maps a fixed field list, no outcome | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/write_outcome.py` | Supplies `WriteOutcome`, the value constants, and `NO_AUTO_RETRY_OUTCOMES`; the field is typed with it and the spelling must not change here | REQ-001, REQ-002, REQ-008 |
| `tests/shared/test_write_outcome.py` | Pins the literal spelling and the exact set membership; the plan must keep it passing without editing it | Constraint in the Source Issue; REQ-008 |
| `scripts/shared/tool_metadata.py` | Declared `RetryPolicy` and `retry_policy_is_retryable`, which the guard must keep working for policy-retryable tools while the outcome set overrides them | REQ-008 |
| `scripts/agent/tool_call_identity.py` | Direct caller read before editing; its `retryable`/`non_retryable` classification is declared-policy only and interacts with the outcome override decision | REQ-006, REQ-008 |
| `scripts/agent/tool_preparation.py` | Direct caller read before editing; supplies the logical call identity used by the audit path | REQ-007 |
| `scripts/agent/workflow/tool_call_state_ops.py` | Stale-scan reconciliation already records `outcome_unknown` and never replays; read to confirm no change is needed | REQ-008 |
| `scripts/audit_store/events.py` | Shows the closed-vocabulary validation already present for `write_outcome` and the emitter gap; confirms the audit-store writer stays out of scope | REQ-007 boundary |

## Acceptance Criteria
- AC-1 (REQ-001..REQ-005): the outcome reaches the Agent for file and directory deletion as a structured field on the response, the DTO, and the parsed result; display text is secondary.
- AC-2 (REQ-006, REQ-007): the Agent audit record shows that the side effect was applied, and result handling does not classify such a call as an ordinary retryable failure.
- AC-3 (REQ-006, REQ-008): the outcome never triggers automatic retry or replay, independent of the declared retry policy.
- AC-4 (REQ-001..REQ-003): normal success carries no classified write outcome; an absent field means no classified outcome (backward compatible).
- AC-5: transport, formatter, audit, and retry tests cover the end-to-end path, and the documentation sections listed in `Implementation Target Files` describe the field contract.

## Tests
- File layer: `tests/mcp_servers/file/test_delete_service.py` (producer), `test_file_delete_mcp_service.py` (end-to-end response), `test_delete_formatter.py` (display secondary) — REQ-001, REQ-004, REQ-005; AC-1.
- Shared layer: `tests/shared/test_transport_dto.py` (field), `test_http_transport.py` (parser and closed vocabulary), `test_write_outcome.py` unchanged (spelling and set pins) — REQ-002, REQ-003, REQ-008; AC-1, AC-4.
- Agent layer: `tests/agent/test_tool_models.py`, `test_tool_audit.py` (audit records the outcome), `test_tool_runner.py` (result handling), `test_tool_loop_guard.py` (no-auto-retry enforcement) — REQ-006, REQ-007, REQ-008; AC-2, AC-3.
- Dispatch mapping: `tests/mcp_servers/test_mcp_dispatch.py` asserts the outcome is mapped from `DispatchResult` through `_to_call_tool_response` on the success path — REQ-001; AC-1.
- Run the focused tests under `tests/mcp_servers/file/`, `tests/shared/`, and `tests/agent/`, then ruff, mypy, and import-linter (`PYTHONPATH=scripts uv run lint-imports`), since the change crosses the shared, MCP, and Agent layers; diff-cover against the `rules/toolchain.md` threshold (90).

## Documentation Impact
Documentation updates are in scope for REQ-001..REQ-005 (AC-5), through the rows of
`Implementation Target Files`: the MCP control response document (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md`), the transport DTO document (`docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`), the write-outcome contract section (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`), and the File write/delete document (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`). The final `applied_audit_failed` wording in the pending filemcp005 issue depends on this plan landing first; the already-resolved filemcp002 wording stays consistent with it.

## Assumptions
- The response body key is `write_outcome`; existing clients that ignore unknown keys keep working, and an absent key means no classified outcome.
- Pydantic models under `StrictRequestModel`/response conventions accept an optional field with an empty-string default, matching the existing `dedup_state` pattern.
- The audit-store `write_outcome` column and its validation exist but its writer is another plan's scope; this plan records the outcome only in the Agent `tool_exec` audit record.
- Overlap check (Step 2, recorded per `rules/workflow-lifecycle.md`): `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` are also rows of the frozen filemcp001, filemcp004, and filemcp005 plans. Assessed as section-serialization dependencies, not conflicts: this Plan owns the write-outcome and formatter wording, filemcp004 writes only posture/operational sections, and filemcp005 writes only the policy record and follows this Plan's wording.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | pyan3 produces no call-graph edges and universal-ctags is absent in this environment, so symbol-level consumer coverage for the new field rests on grimp module-level analysis plus `scan_change_consumers.py` candidates | A working symbol-level call-graph tool | Re-verify consumers after implementation with targeted tests; candidates recorded per row | False |
| UNK-02 | Whether any deployment or operational consumer reads the control response body outside the Agent transport parser | No repository evidence beyond the parser; external clients are out of repository reach | The backward-compatible optional-field design makes an unknown consumer safe; stated in Assumptions | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/models.py` | Modify | High (27 scripts, 7 tests importers) | 3 | High (90% single author) | not applicable (rsynced) |
| `scripts/shared/transport_dto.py` | Modify | High (9 scripts, 24 tests importers) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/http_transport.py` | Modify | Medium (2 scripts, 8 tests importers) | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_models.py` | Modify | Medium (4 scripts, 8 tests importers) | 1 | High (88% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_service.py` | Modify | Low (1 script, 4 tests importers) | 2 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_formatter.py` | Modify | Low (1 script, 1 test importer) | 0 | Low (67% top author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low (0 scripts, 5 tests importers) | 5 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/shared/models.py` | Modify | High (agent-wide event model) | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | Medium (single writer, no test importer of the module beyond its tests) | 7 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/tool_result_audit.py` | Modify | Medium (1 script importer, bridge to audit) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | High (round-completion caller, stats) | 13 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/tool_loop_guard.py` | Modify | High (3 scripts, 12 tests importers) | 6 | High (97% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_delete_service.py` | Modify | N/A (test) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Modify | N/A (test) | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_delete_formatter.py` | Modify | N/A (test) | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_transport_dto.py` | Modify | N/A (test) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_http_transport.py` | Modify | N/A (test) | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_models.py` | Modify | N/A (test) | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_audit.py` | Modify | N/A (test) | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | N/A (test) | 16 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard.py` | Modify | N/A (test) | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify | Low (docs-only) | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Low (docs-only) | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low (docs-only; the shared write-outcome wording is serialized with the auditsql004 plan) | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low (docs-only; wording serialization with the pending filemcp005 plan) | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/dedup_gate.py` | Modify | Not assessed (amendment 2026-12-03) | N/A | N/A | Not assessed (amendment 2026-12-03) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Not assessed (amendment 2026-12-03) | N/A | N/A | Not assessed (amendment 2026-12-03) |
| `scripts/mcp_servers/dispatch.py` | Modify | Not assessed (amendment 2026-12-03) | N/A | N/A | Not assessed (amendment 2026-12-03) |

## Design
Architecture, grounded in Step 3-5 analysis (grimp via `tools/scan_import_graph.py`, `uv run lint-imports` all 10 contracts KEPT, `tools/scan_blast_radius.py`, `tools/scan_change_consumers.py`):

- New import edges, all contract-legal and cycle-free: `mcp_servers.models → shared.write_outcome` (models already imports shared modules; `shared.write_outcome` has fan-out 0), `shared.transport_dto → shared.write_outcome` (same package), `mcp_servers.file.delete_models → shared.write_outcome` (mcp_servers → shared is the legal direction), `agent.shared.models → shared.write_outcome` and `agent.tool_loop_guard → shared.write_outcome` (agent → shared is the legal direction). The reverse direction would violate the `shared must not import agent, mcp_servers` contract; no cycle touches any target module.
- Single vocabulary source: `scripts/shared/write_outcome.py` is a Reference file. The field is typed with `WriteOutcome` so the auditsql004 vocabulary extension lands without touching the transport. The spelling is not renamed here.
- Field contract: optional, closed vocabulary, empty string default (the `dedup_state` pattern), so an absent outcome means no classified write outcome and every existing response stays valid. HTTP transport validates the value against `WRITE_OUTCOME_VALUES` before accepting it, matching `scripts/audit_store/events.py:199` validation style.
- Authoritative-vs-display rule: control flow (retry classification, state finalization, audit) reads the structured field only; the formatter renders display text from it, never the other way. This resolves the issue's `Needs confirmation` finding (`scripts/mcp_servers/file/delete_formatter.py:22-26`).
- Retry connection decision: the set is connected at `ToolLoopGuard.check_retry` (`scripts/agent/tool_loop_guard.py:438`), the Agent's retry decision point. An outcome in `NO_AUTO_RETRY_OUTCOMES` overrides the declared `RetryPolicy`: the call is never counted as retryable even for policy-retryable tools. The declared-policy classification in `scripts/agent/tool_call_identity.py:38` stays as a planning-time label; the declared-policy decision at `scripts/mcp_servers/dispatch.py:123` is unchanged — the 2026-12-03 amendment adds only the mapping in `_to_call_tool_response` (lines 231-239) plus normalization of the handler return value (plain `str` or a text-plus-outcome pair, user-confirmed design decision 2026-12-03) so the delete handler outcome reaches `DispatchResult` — because the no-auto-retry enforcement is an Agent decision, not a server response field. Stale reconciliation (`scripts/agent/workflow/tool_call_state_ops.py`) already never replays `outcome_unknown` rows, so no change is needed there.
- Audit decision: the outcome is recorded in the Agent `tool_exec` audit record (`ToolExecEvent` field, writer parameter). The audit-store `audit_events` emitter gap (`scripts/audit_store/events.py:181`, no emitter) is left to the auditsql004 plan, which owns the intent/completion audit flow.
- Churn/bus factor and quality baselines: `tools/fill_affected_areas.py` values recorded in `Affected areas`; radon average complexity A (2.79) across the targets, no B+ blocks in the changed functions; vulture reports only false-positive 60% confidence entries for methods used through callers; bandit reports no issues at the `-lll` level on the targets; pip-audit shows pre-existing dev-dependency findings only (wcmatch, werkzeug), no new dependency is introduced; coverage baseline for the target modules is 95-100% (`.coverage`, diff-cover threshold 90 per `rules/toolchain.md`).

## Implementation steps

1. **Phase 1: Shared contracts**
   - [ ] Add the optional `write_outcome` field to `CallToolResponse` typed with `WriteOutcome` (REQ-001; `scripts/mcp_servers/models.py`)
   - [ ] Add the same optional field to `ToolCallResult` (REQ-002; `scripts/shared/transport_dto.py`)
2. **Phase 2: HTTP transport parsing**
   - [ ] Parse and validate the `write_outcome` key against the closed vocabulary and set it on the DTO (REQ-003; `scripts/shared/http_transport.py`)
3. **Phase 3: File delete producer path**
   - [ ] Add the structured outcome field to the delete response models (REQ-004; `scripts/mcp_servers/file/delete_models.py`)
   - [ ] Set it from the completion-audit failure for file and directory paths (REQ-004; `scripts/mcp_servers/file/delete_service.py`)
   - [ ] Populate the control response from the structured field (REQ-001, REQ-004; `scripts/mcp_servers/file/delete_server.py`)
   - [ ] Render the formatter warning from the structured outcome, no text-parsing control flow (REQ-005; `scripts/mcp_servers/file/delete_formatter.py`)
   - [ ] Modify: add the optional write_outcome field to the DispatchResult frozen dataclass so the outcome travels through the dispatch layer (REQ-004; `scripts/mcp_servers/dedup_gate.py`) — amendment 2026-12-03
   - [ ] Modify: map the new outcome field in `_to_call_tool_response` so the success path carries it to `CallToolResponse` (REQ-001; `scripts/mcp_servers/dispatch.py`) — amendment 2026-12-03
4. **Phase 4: Agent result handling and audit**
   - [ ] Add the outcome field to `ToolExecEvent` (REQ-007; `scripts/agent/shared/models.py`)
   - [ ] Pass it through the audit writer (REQ-007; `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`)
   - [ ] Retain the outcome in result handling so an applied call with a failed completion audit is not classified as a retryable failure (REQ-006; `scripts/agent/tool_runner.py`)
5. **Phase 5: Retry connection**
   - [ ] Enforce `NO_AUTO_RETRY_OUTCOMES` in `check_retry` as an override of the declared policy (REQ-008; `scripts/agent/tool_loop_guard.py`)
6. **Phase 6: Tests**
   - [ ] Producer, end-to-end response, and formatter tests (REQ-001, REQ-004, REQ-005; `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/mcp_servers/file/test_delete_formatter.py`)
   - [ ] DTO and parser tests (REQ-002, REQ-003; `tests/shared/test_transport_dto.py`, `tests/shared/test_http_transport.py`)
   - [ ] Audit, result-handling, and no-auto-retry tests (REQ-006, REQ-007, REQ-008; `tests/agent/test_tool_models.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_loop_guard.py`)
   - [ ] Modify: assert _to_call_tool_response maps the outcome from DispatchResult to CallToolResponse (REQ-001; `tests/mcp_servers/test_mcp_dispatch.py`) — amendment 2026-12-03
7. **Phase 7: Documentation and verification**
   - [ ] Update the control response, DTO, write-outcome contract, and File write/delete documentation rows (REQ-001..REQ-005; `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`)
   - [ ] Run focused tests, ruff, mypy, import-linter, and diff-cover; deploy impact is `scripts/` and `docs/` rsync only, no `config/*.toml` cp line change (AC-5; all rows)

### Release units
N/A: no release unit — every phase adds optional fields and validates alone; the formatter, audit, and guard changes do not break existing callers before another phase lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/models.py` | Unit: field presence, default, closed-vocabulary type | `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py` | Response carries the outcome for an applied audit failure; absent on normal success |
| `scripts/shared/transport_dto.py` | Unit: field default and round-trip | `uv run pytest tests/shared/test_transport_dto.py` | DTO retains the outcome |
| `scripts/shared/http_transport.py` | Unit: parse, validation failure, absent key | `uv run pytest tests/shared/test_http_transport.py` | Value validated against `WRITE_OUTCOME_VALUES`; unknown value rejected |
| `scripts/mcp_servers/file/delete_models.py` | Unit: model field populated by the service | `uv run pytest tests/mcp_servers/file/test_delete_service.py` | Structured outcome on file and directory paths |
| `scripts/mcp_servers/file/delete_service.py` | Unit: producer path unchanged in behavior, new field set | `uv run pytest tests/mcp_servers/file/test_delete_service.py` | Fail-closed intent audit unaffected (out-of-scope check) |
| `scripts/mcp_servers/file/delete_server.py` | Integration: end-to-end response for file and directory delete | `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py` | Outcome reaches the Agent transport (AC-1) |
| `scripts/mcp_servers/file/delete_formatter.py` | Unit: warning from structured outcome; dry-run text unchanged | `uv run pytest tests/mcp_servers/file/test_delete_formatter.py` | No control flow from text parsing |
| `scripts/agent/shared/models.py` | Unit: event field | `uv run pytest tests/agent/test_tool_models.py` | Event carries the outcome |
| `scripts/agent/tool_audit.py` | Unit: record includes outcome | `uv run pytest tests/agent/test_tool_audit.py` | Audit shows the side effect was applied (AC-2) |
| `scripts/agent/tool_result_audit.py` | Unit: bridge passes the outcome | `uv run pytest tests/agent/test_tool_audit.py` | Outcome recorded from the result |
| `scripts/agent/tool_runner.py` | Unit: classification retains outcome | `uv run pytest tests/agent/test_tool_runner.py` | Applied call not classified as retryable failure |
| `scripts/agent/tool_loop_guard.py` | Unit: outcome override of declared policy | `uv run pytest tests/agent/test_tool_loop_guard.py` | Never automatic retry for set members (AC-3) |
| `scripts/mcp_servers/dedup_gate.py` | Unit: `DispatchResult` carries the outcome field with an empty default | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | Field present on the frozen dataclass (AC-4) |
| `scripts/mcp_servers/dispatch.py` | Unit: `_to_call_tool_response` maps the outcome from `DispatchResult` | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | Outcome reaches the response on the success path (AC-1) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Unit: mapping assertions | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | Pins the dispatch mapping |
| All targets | Cross-layer | `uv run ruff check .`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports` | Clean; all 10 contracts KEPT |
| All targets | Coverage | `uv run pytest` then `uv run diff-cover .coverage --fail-under 90` | Diff coverage at or above the threshold |
| Documentation | Consistency gate | `uv run python tools/run_validation_gates.py` | No findings on the changed docs |

## Risks
- **Risk**: shared-document wording (`mcp_02_03`, `mcp_04_02`) may conflict with the pending filemcp005 plan that also restates the write-policy wording → **Mitigation**: this plan completes and lands before filemcp005 finalizes its wording; the post-freeze overlap check compares target rows against the auditsql004 plan, which owns the vocabulary spelling.
- **Risk**: the guard override changes retry behavior for tools declared policy-retryable whose calls carry a no-auto-retry outcome → **Mitigation**: the override applies only when the structured outcome is present; policy-retryable tools without a classified outcome keep current behavior, pinned by `tests/agent/test_tool_loop_guard.py`.
- **Risk**: unknown response consumers outside the repository cannot be enumerated → **Mitigation**: optional field with an empty default keeps every existing response valid (AC-4); recorded as UNK-02.
- **Risk**: `tests/shared/test_write_outcome.py` pins the exact set; a member addition elsewhere would change it → **Mitigation**: this plan adds no members; membership extension belongs to the auditsql004 plan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Shared contracts | Completed | — | 20261203-221104 |  |
| 2 | Phase 2: HTTP transport parsing | Completed | — | 20261203-221104 |  |
| 3 | Phase 3: File delete producer path | Completed | — | 20261203-221104 |  |
| 4 | Phase 4: Agent result handling and audit | Completed | — | 20261203-221104 |  |
| 5 | Phase 5: Retry connection | Completed | — | 20261203-221104 |  |
| 6 | Phase 6: Tests | Completed | — | 20261203-221104 |  |
| 7 | Phase 7: Documentation and verification | Completed | — | 20261203-221104 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Additional target file discovery while verifying row `scripts/mcp_servers/file/delete_server.py`: structured propagation to `CallToolResponse` requires `scripts/mcp_servers/dispatch.py` (`_to_call_tool_response`, lines 231-239, fixed field list) and `scripts/mcp_servers/dedup_gate.py` (`DispatchResult`, line 33, frozen dataclass, no outcome field) because the delete dispatch handlers return plain text only (`scripts/mcp_servers/file/delete_service.py:286-311`). Amendment class: scope change (new behavior path, not fallout) — approval required before `amend_plan.py`. Resolved: user approved on 2026-12-03; `amend_plan.py` added `scripts/mcp_servers/dedup_gate.py` and `tests/mcp_servers/test_mcp_dispatch.py`, and `scripts/mcp_servers/dispatch.py` was moved from Reference Files to a target row (mapping-only change) | Yes | 2026-12-03 |
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261203-201345_01_scripts_mcp_servers_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261203-201345_02_scripts_shared_transport_dto.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261203-201345_03_scripts_shared_http_transport.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-201345_04_scripts_mcp_servers_file_delete_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-201345_05_scripts_mcp_servers_file_delete_service.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-201345_06_scripts_mcp_servers_file_delete_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-201345_07_scripts_mcp_servers_file_delete_formatter.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-201345_08_scripts_agent_shared_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-201345_09_scripts_agent_tool_audit.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-201345_10_scripts_agent_tool_result_audit.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-201345_11_scripts_agent_tool_runner.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-201345_12_scripts_agent_tool_loop_guard.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-201345_13_tests_mcp_servers_file_test_delete_service.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-201345_14_tests_mcp_servers_file_test_file_delete_mcp_service.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-201345_19_tests_agent_test_tool_audit.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-201345_22_docs_22_mcp_mcp_02_01_endpoints-and-transport.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261203-201345_23_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261203-201345_24_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261203-201345_25_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261203-201345_26_scripts_mcp_servers_dedup_gate.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-201345_27_tests_mcp_servers_test_mcp_dispatch.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261203-201345_28_scripts_mcp_servers_dispatch.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-160520
- **Evidence revision**: 13e8e391c3b91c49bfd31644b6bae37e66bdc405
  - Recorded with `tools/check_evidence_freshness.py record` at 2026-12-03; re-verified in full during Step 3a on 2026-12-03 (line-number and symbol corrections recorded above).
- **Related target files**: `scripts/mcp_servers/models.py`, `scripts/shared/transport_dto.py`, `scripts/shared/http_transport.py`, `scripts/mcp_servers/file/delete_models.py`, `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/delete_formatter.py`, `scripts/agent/shared/models.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_loop_guard.py`, `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/mcp_servers/file/test_delete_formatter.py`, `tests/shared/test_transport_dto.py`, `tests/shared/test_http_transport.py`, `tests/agent/test_tool_models.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_loop_guard.py`, `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `scripts/mcp_servers/dedup_gate.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `scripts/mcp_servers/dispatch.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (closed-vocabulary outcome on the MCP response) | `scripts/mcp_servers/models.py` | 1 | AC-1, AC-4 | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (shared transport DTOs) | `scripts/shared/transport_dto.py` | 1 | AC-1, AC-4 | `tests/shared/test_transport_dto.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (parse and retain in HTTP transport) | `scripts/shared/http_transport.py` | 2 | AC-1, AC-4 | `tests/shared/test_http_transport.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (populate from completion-audit failures); evidence `delete_service.py:180,280` | `scripts/mcp_servers/file/delete_models.py` | 3 | AC-1, AC-4 | `tests/mcp_servers/file/test_delete_service.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (populate from completion-audit failures) | `scripts/mcp_servers/file/delete_service.py` | 3 | AC-1 | `tests/mcp_servers/file/test_delete_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (outcome reaches the Agent) | `scripts/mcp_servers/file/delete_server.py` | 3 | AC-1 | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (file and directory deletion) | `scripts/mcp_servers/file/delete_server.py` | 3 | AC-1 | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes (formatter output, no text-parsing control flow); Unresolved Questions resolved by `scripts/mcp_servers/file/delete_formatter.py:22-26` | `scripts/mcp_servers/file/delete_formatter.py` | 3 | AC-1 | `tests/mcp_servers/file/test_delete_formatter.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (record in the Agent audit) | `scripts/agent/shared/models.py` | 4 | AC-2 | `tests/agent/test_tool_models.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (record in the Agent audit) | `scripts/agent/tool_audit.py` | 4 | AC-2 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (record in the Agent audit) | `scripts/agent/tool_result_audit.py` | 4 | AC-2 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes (retain in Agent result handling) | `scripts/agent/tool_runner.py` | 4 | AC-2, AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes (connect `NO_AUTO_RETRY_OUTCOMES`); Unresolved Questions resolved at `scripts/agent/tool_loop_guard.py:438` | `scripts/agent/tool_loop_guard.py` | 5 | AC-3 | `tests/agent/test_tool_loop_guard.py` | Confirmed by repository evidence |
| REQ-004 | Testing Expectations (file propagation) | `tests/mcp_servers/file/test_delete_service.py` | 6 | AC-1 | itself | Explicit in issue |
| REQ-001 | Testing Expectations (end-to-end path) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 6 | AC-1 | itself | Explicit in issue |
| REQ-004 | Testing Expectations (directory propagation) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 6 | AC-1 | itself | Explicit in issue |
| REQ-005 | Testing Expectations (formatter, no text parsing) | `tests/mcp_servers/file/test_delete_formatter.py` | 6 | AC-1 | itself | Explicit in issue |
| REQ-002 | Testing Expectations (transport DTO tests) | `tests/shared/test_transport_dto.py` | 6 | AC-1, AC-4 | itself | Explicit in issue |
| REQ-003 | Testing Expectations (parser tests) | `tests/shared/test_http_transport.py` | 6 | AC-1, AC-4 | itself | Explicit in issue |
| REQ-007 | Testing Expectations (audit-correlation tests) | `tests/agent/test_tool_models.py` | 6 | AC-2 | itself | Explicit in issue |
| REQ-007 | Testing Expectations (audit-correlation tests) | `tests/agent/test_tool_audit.py` | 6 | AC-2 | itself | Explicit in issue |
| REQ-006 | Testing Expectations (end-to-end path) | `tests/agent/test_tool_runner.py` | 6 | AC-2, AC-3 | itself | Explicit in issue |
| REQ-008 | Testing Expectations (no-auto-retry tests) | `tests/agent/test_tool_loop_guard.py` | 6 | AC-3 | itself | Explicit in issue |
| REQ-001 | Documentation Impact (MCP control response) | `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Explicit in issue |
| REQ-003 | Documentation Impact (control response field) | `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact (transport DTO) | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain shared` | Explicit in issue |
| REQ-003 | Documentation Impact (write-outcome contract wording at lines 106-115) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact (audit record wording) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-008 | Documentation Impact (no-retry meaning) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact (`applied_audit_failed` wording depends on this change) | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Explicit in issue |
| REQ-005 | Documentation Impact (formatter output wording) | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 7 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-03: The delete dispatch handlers return plain text only, so on the success path the outcome can only reach the control response through DispatchResult | scripts/mcp_servers/dedup_gate.py | Phase 3 | N/A: none cites REQ-004 | tests/mcp_servers/test_mcp_dispatch.py | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-03: Pins the dispatch mapping for the success path | tests/mcp_servers/test_mcp_dispatch.py | Phase 6 | AC-1, AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-03: mapping change added in `_to_call_tool_response`; file moved from Reference Files to target | `scripts/mcp_servers/dispatch.py` | Phase 3 | AC-1, AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-201345 -->
