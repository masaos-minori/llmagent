## Goal
Register `termination_result` (new) as an allowed `mcp_tool_exec` detail key, so the audit record has a key that can carry the termination result without weakening a comparability claim (REQ-004, AC-4).

## Scope
**Release unit**: reconciliation component and its pins

## Assumptions
- The Plan lists Phase 6 in the declared unit: the details-key pin in the companion module fails until this registration lands.
- The registration is the Plan's recommended option for UNK-03, following the 2026-12-05 owner convention that the live key=value pairs the entry files emit are registered in the shared allow list; no other detail key is added.
- If the owner declines the registration, the termination result stays inside `error_kind` and this row collapses to the existing key; the recommended registration is executed here pending that confirmation.
- `rules/persisted-schema-change.md` does not apply: this is a details-key entry, not an event-contract field change.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit-exactly-once plan owns the emission semantics and runs after this Plan; this row changes only the allow list.
- `tests/shared/test_tool_constants.py` pins no value in this module.

## Design decisions
- One key, one event type: the key is added to the `mcp_tool_exec` set only, because the termination result is produced at the tool-call boundary and no other event type can emit it.
- The value stays a string, the same shape the other registered keys carry, so a record reads the same way across servers.

## Alternatives considered
- Mapping the termination result onto an existing key such as `error_kind`: rejected, that key already carries the failure kind, and reusing it for a termination result would make two different facts share one comparable field.

## Implementation
### Target file
`scripts/audit_store/events.py`
### Procedure
Add `termination_result` (new) to the `mcp_tool_exec` set in `DETAILS_ALLOW_LIST` at `scripts/audit_store/events.py:81-123` (the `mcp_tool_exec` entry at `:91-140`), in the block the 2026-12-05 convention established, with a comment naming the plan that registered it. The key landed at `:139` with the plan comment at `:137-138`. (Completed)
### Method
No other change in this module: `validate_event()` already refuses a detail key outside the allow list for its `event_type` at append time, so registration is the whole change and no writer needs a new guard.
### Details
Current shape at HEAD `31b542d65`: the `mcp_tool_exec` set is `_PREVIEW_KEYS` plus `duration_ms`, `result_count`, `latency_ms`, `query_len`, `host`, the condition and target fields, and the keys the ten entry files emit (`error_kind`, `max_results`, `shown_count`, `truncated`, `match_count`, `paths_count`, `root_identity`, `indexed_count`, `skipped_count`, `failed_count`, `deleted_count`). No key could carry a termination result. Module size post-implementation is 12,348 B against the 32768 B gate.

### Companion test files
- `tests/audit_store/test_events.py`
  - Procedure: assert `termination_result` (new) is allowed for `mcp_tool_exec` and still refused for the other event types; this module pins the details allow list at `:144`, `:148`, `:157`, `:169`. Landed as `test_termination_result_passes_only_for_mcp_tool_exec` at `:171` in `TestDetailsAllowList` (`:141`), which iterates the other event types with `pytest.raises(ValueError, match="termination_result")`. (Completed)
  - Validation: `uv run pytest tests/audit_store/test_events.py`.

## Compatibility considerations
Seven importers plus every audit writer read this allow list; adding a key is additive, and the git row of this Plan is the only writer that emits it.

## Security considerations
No relaxation: a path-shaped or URL-shaped value still enters as sha256 hex, and the termination result carries no user data.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_events.py` | `termination_result` (new) is an allowed `mcp_tool_exec` detail key |
| `scripts/audit_store/events.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The allow list contains the key for `mcp_tool_exec` only, and the pin test names it.

## Out of Scope
The audit emission semantics (the audit-exactly-once plan) and the call-boundary writer in `scripts/mcp_servers/git/git_server.py` (another row of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-010232 | 20261212-010232 |  |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261212-010232 | 20261212-010232 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-010232 | 20261212-010232 | Targeted run and gates pass; full suite and diff-cover run once at the release-unit end. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212-010232 | 20261212-010232 | Documentation row is another Plan row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `termination_result` (new) key registration is `Needs confirmation` (UNK-03); proceeding with the recommended registration | yes | 20261212 — Executed the recommended registration per the 2026-12-05 owner convention, as the plan-level instruction was to proceed with the recommended option |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the termination result is recorded), AC-4
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`
