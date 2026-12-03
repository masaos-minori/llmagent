## Goal
- Create the frozen event contract for the audit store: one DTO shape, closed vocabularies, normalized field names, a `details_json` (new) allow-list, and event-size limits, so no consumer decides the record shape locally (REQ-001 single-meaning fields, REQ-002 closed vocabularies, REQ-003 normalized names, REQ-009 size/allow-list limits; AC-1, AC-2, AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence per the Plan's recorded revision `2846ba7e21e0`; `check_evidence_freshness.py` reports the cited files unchanged.
- The layer contract puts `audit_store` at the `shared` level: it may import `scripts/shared/write_outcome.py` and nothing from `agent`, `mcp_servers`, `rag`, or `db`.
- `outcome` and `write_outcome` are carried as the opaque enum from `scripts/shared/write_outcome.py`; the `confirmed-not-applied` spelling decision stays there (UNK-05, decided by plan 004), so this module imports the type and does not restate literals.
- The closed value sets are frozen from values enumerated from the reference files; UNK-03 notes the enumeration is not confirmed complete for emitters outside `scripts/` — stop if a live value is missing before freezing.
- Enumerated 2026-12-03 (Step 3a): all audit-value emitters are inside `scripts/`; live `event` values also come from `scripts/eventbus/audit.py` (`auth_failure`, `privileged_action`), `scripts/agent/commands/cmd_memory.py` (`memory_op`), `scripts/agent/session_message_repo.py` (`corrupt_record`), and `scripts/agent/tool_audit.py` (`workflow_start`, `stage_completed`, `tool_exec`, `round_exec`) — 12 values total. Live `error_code` values extend beyond the three reference files into `scripts/shared/` (`routing`, `tool`, `transport`), `scripts/mcp_servers/dispatch.py` and `dedup_gate.py` (5 codes), and the mdq (`mdq_error_codes.py`, closed), web_search, and cicd vocabularies; the earlier `mdq` exception-name vocabulary is superseded by the closed `MDQ_DOMAIN_ERROR_CODES`. Live `outcome` values: `ok`, `error`, `rejected`, `allowed` (`eventbus/audit.py:206`). The frozen sets below are the full union.
- Size limit: no numeric limit exists in the issue, the Plan, or the docs; the owner fixed `MAX_EVENT_BYTES = 8192` on 2026-12-03 for this row.

## Design decisions
- Frozen dataclass `AuditEvent` (new) per `rules/coding.md`, with the 27 contract fields recorded in the issue's canonical list (`event_id` through `record_hash` (new)); closed vocabularies as `Literal`/`StrEnum`, following the `scripts/shared/write_outcome.py` pattern.
- Normalization is applied at the contract boundary only: `event`→`event_type` (live names `turn_start`, `turn_end` from `scripts/agent/audit_event_emitter.py`), `ts`→`occurred_at` (new), `error_type`→`error_code`, `mcp_request_id`→`request_id`, and `task_linkage`→`task_id` while `turn_id` stays the turn identifier — the rename is one atomic DTO change because `task_id` currently holds a turn ID (`scripts/agent/audit_event_emitter.py` line 77), and `ToolApprovalEvent` carries both `task_linkage` and `turn_id` (`scripts/agent/tool_audit.py` lines 223, 232-234).
- The normalization map is recorded as code comments pointing to the table in `docs/41_db/db_10_audit_store.md` (procedure 12), not as a runtime rename layer, because emitters migrate in plan 003 and no legacy shape survives here.

## Alternatives considered
- Pydantic model instead of frozen dataclass: rejected; `rules/coding.md` names the repository convention, and the contract must not depend on validation behavior beyond the closed sets.
- Keeping `event`/`ts` as field aliases: rejected, AC-2 requires the DTO to carry only normalized names.

## Implementation
### Target file
`scripts/audit_store/events.py` (new)

### Procedure
- Define `AuditEvent` (new) with the contract fields; define `EVENT_TYPES` (new), `ERROR_CODES` (new), and the per-`event_type` `DETAILS_ALLOW_LIST` (new) as closed constants frozen from the values enumerated in `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_audit.py`, `scripts/mcp_servers/audit.py` (reference only, not modified here), plus the contract's own values.
- Add `validate_event` (new) rejecting a value outside a closed set, a `details_json` (new) key outside the allow-list, an event over the size limit, and a string value matching an absolute-path or URL pattern (AC-7).

### Method
- Enumerate live values with `rg` over the reference files before freezing each set; the frozen set is the union of live values and the contract's own values, never a subset (issue 002's adversarial note).
- Line length at most 88; module stays under the 24576 B module-size gate.

### Details
- The hash chain and canonical serialization are computed in `store.py` (procedure 5), not here; this module owns only shape, vocabularies, and validation.
- No emitter in `scripts/agent/` or `scripts/mcp_servers/` is changed by this document — plan 003 migrates emission.

## Compatibility considerations
- `scripts/shared/write_outcome.py` stays the single outcome definition; this module imports `WriteOutcome` unchanged.

## Security considerations
- `actor_id_hash` (new) is carried hashed, never raw; the path/URL pattern rejection prevents secrets and file paths from entering `details_json` (new).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_events.py (new) -q`: DTO validation, closed vocabularies tested per value, normalization names, `details_json` (new) allow-list, size limits (Plan Validation plan; test file created by `code-implementation` as this row's companion work).

## Completion criteria
- One field has one meaning for Agent and MCP callers, only closed-set values pass, only normalized names exist in the DTO, and violations are rejected (AC-1, AC-2, AC-7).

## Out of Scope
- Emission migration (issue 003), the DDL (procedure 3), the spelling decision for the not-applied outcome (issue 004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/audit_store/events.py` per Procedure/Method/Details | Completed | 20261203-125308 | 20261203-135951 | Files: scripts/audit_store/events.py. Step 3b corrections recorded: full live-value enumeration (12 event types, 4 outcomes, 33 error codes, per-type detail keys; emitters all inside scripts/), MAX_EVENT_BYTES=8192 fixed by owner 2026-12-03. Fallout amendment reported after the fact: tests/audit_store/__init__.py added to keep the full suite collecting. tests/ carries no package __init__.py except tests/__init__.py and tests/integration/, so the duplicate test-file basename test_events (tests/shared/test_events.py) caused an import file mismatch at coverage collection. Class: Fallout (added only to keep existing test collection working); the target filename tests/audit_store/test_events.py required by this procedure and the mirror rule (scripts/audit_store/events.py) is kept. The Source plan is archived under plans/done/ so tools/amend_plan.py refuses it; the file is reported here instead of added to the frozen table. |
| 2 | Add `tests/audit_store/test_events.py` per Validation plan | Completed | 20261203-125308 | 20261203-125308 | tests/audit_store/test_events.py created (companion). Targeted run: 1787 collected, size-boundary 2 failed (off-by-one overhead calc), fixed (attempt 2), re-run 2/2 pass; earlier selection passed 1785. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass: ruff, mypy, bandit (-ll: 0 Medium/High; Low asserts in tests are informational, tests/ is not in the bandit CI scope), lint-imports 9 KEPT, gates pass (stale-detector Fail is the new_target_exists artifact for targets created by this batch). | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |
| 4 | No documentation change; the normalization table lives in procedure 12 | N/A | 20261203-125308 | — | N/A: no documentation change; the normalization table lives in procedure 12. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-009 (event contract shape and closed vocabularies)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `scripts/audit_store/events.py`
