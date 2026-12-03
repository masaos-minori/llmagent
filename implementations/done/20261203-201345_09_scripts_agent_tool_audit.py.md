## Goal

Accept and record the outcome when writing the `tool_exec` audit event, per `REQ-007` (record in the Agent audit).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The event field is defined by document 08; the bridge in document 10 supplies the value.

## Design decisions

- The writer gains an optional outcome parameter with the empty default; existing call sites stay valid.

## Alternatives considered

- Reusing the payload-only pattern of `dedup_state` (`scripts/agent/tool_audit.py:302-303`): rejected — the outcome is an event field (document 08), not a payload-only addition.

## Compatibility considerations

- Existing writer calls without the parameter keep current behavior (AC-4).

## Security considerations

- N/A: writer plumbing only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/agent/tool_audit.py`

### Procedure
Extend `audit_tool_exec` (line 213, signature lines 213-225) with an optional `write_outcome` parameter and carry it onto the event created for the `tool_exec` record.

### Method
Match the writer's existing parameter style; set the event field from document 08. No change to the `dedup_state` payload branch.

### Details

- Verified: `audit_tool_exec` has no outcome parameter today (Step 3a correction: the writer symbol is `audit_tool_exec`).
- Verification correction (2026-12-03 recheck): line 213 and the signature lines 213-225 match the current source. The generated API reference mirrors this signature (`docs/23_agent/agent_13_reference-api-generated.md:182`, produced from `registry/manifests/agent_api.yaml`); after the parameter is added, refresh it with `uv run python tools/generate_reference_table.py --manifests` instead of hand-editing.

## Validation plan

- Record includes the outcome for an applied call: `uv run pytest tests/agent/test_tool_audit.py` (standalone test row, document 19).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- A `tool_exec` audit record written through this writer carries the outcome for an applied call; audit shows the side effect was applied (AC-2).

## Out of Scope

- The bridge call site (`scripts/agent/tool_result_audit.py`, document 10); the audit-store emitter (auditsql004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: optional write_outcome parameter added to audit_tool_exec and carried onto the event; agent_13 reference table regenerated after the signature change |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Pins live in document 19 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-007` (record in the Agent audit)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/agent/tool_audit.py`
