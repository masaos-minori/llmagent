## Goal
- Map the client's capacity state into the closed capability vocabulary, so a critical store is not reported as healthy in the health body (REQ-004, REQ-005; AC-4, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/mcp_servers/health_response.py`: the body of `audit_availability_state` (line 71). `capability_state_for_level` (line 48), the response builder, the reason-code vocabulary and the dedup details are not changed.

## Assumptions
- `audit_availability_state` returns a state name only, so no reason code can be attached here; the closed vocabulary has one capacity reason code (`HEALTH_REASON_CAPACITY_CRITICAL`, `scripts/shared/mcp_health_contract.py` line 37) and it names the store-level critical condition of the path that `capability_state_for_level` reports, not the audit field. The health document (row 23) states this distinction.
- The state names come from `scripts/audit_store/capacity.py`; the mapping here compares against that module's constants rather than against literals.
- The client is reached through `dispatch.audit_client()`, the same function-local boundary import the function already uses, so the import order stays as it is.
- This mapping diverges from `capability_state_for_level`, which reports `degraded` for a `critical` level; the divergence is an open owner decision recorded in the Plan's Blocker Log, and this procedure follows the frozen Plan.

## Design decisions
- Three cases plus the unreachable case: `healthy` reports `ok`, `degraded` reports `degraded`, `critical` reports `unavailable`, and a client that is unbound or unreachable reports `unavailable` as before, so AC-5's fail-closed default for a body with no field is unchanged.
- `critical` maps to `unavailable` because the state means new side-effecting operations are refused, which is the state `scripts/agent/services/mcp_tool_discovery.py` `_audit_unavailable_servers()` (line 383) reads to drop tools; the store may still be serviceable for reads, but the audit path cannot accept a new record.
- The function must not read the state through `dispatch.audit_client_available()`, because after row 14 that function collapses `healthy` and `degraded` into one bool and cannot produce the three-way mapping.

## Alternatives considered
- Reuse `capability_state_for_level` for the audit field: rejected, it takes a `CapacityLevel` from the shared vocabulary, which is a different level set from this Plan's states, and it maps critical to `degraded`, which would report a store that refuses new operations as serviceable.
- Report `degraded` for the audit critical state to stay consistent with the shared mapping: rejected by the frozen Plan's row; recorded as the divergence the owner must decide.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`
### Procedure
- In `audit_availability_state` (line 71), read the bound client through `dispatch.audit_client()`; when it is `None` or its `is_available()` is false, return `CAPABILITY_STATE_UNAVAILABLE`.
- Otherwise map `client.capacity_state()` with the constants from `scripts/audit_store/capacity.py`: `STATE_HEALTHY` to `CAPABILITY_STATE_OK`, `STATE_DEGRADED` to `CAPABILITY_STATE_DEGRADED`, `STATE_CRITICAL` to `CAPABILITY_STATE_UNAVAILABLE`, and no state to `CAPABILITY_STATE_OK`, which is the state a Writer that reports nothing has always reported.
- Update the function docstring to state the three-way mapping and that the audit critical state means new operations are refused, so it reports `unavailable`.
- Import the three state constants at module level, matching the existing contract imports.
### Method
- Mapping change only; the builder arguments and the response shape are unchanged.
### Details
- The mapping decides nothing about thresholds; it only names the state the client reported.

### Companion test files
- `tests/mcp_servers/test_health_response.py`
  - Procedure: in `TestAuditAvailability` (line 304), add cases for the three mappings through a stand-in client and keep the existing `ok` and `unavailable` cases; assert that no reason code is attached to the audit field.
  - Validation: `uv run pytest tests/mcp_servers/test_health_response.py -q` passes.
  - Note: the stand-in must answer the two new client reads, so it follows the fixture change recorded in row 13's document.

## Compatibility considerations
- `scripts/agent/shared/health_models.py` reads the audit availability field, so the field shape is unchanged and only its value can differ.
- The `AUDIT_AVAILABILITY_DEFAULT` for a body that carries no field stays `unavailable`, so a consumer that reads an older report is unaffected. Verification 2026-12-07: that constant is defined in `scripts/shared/mcp_health_contract.py:70` and used as the dataclass default at 90; the citation here resolved to `health_response.py:70`, which is a docstring line, so the reference belongs to the contract module, not to this file.

## Security considerations
- No trust-boundary change; the health body reports a state, not a path or an identity.

## Rollback considerations
- Revert the commit; the mapping returns to the two-state reading.

## Validation plan
- `uv run pytest tests/mcp_servers/test_health_response.py -q` — AC-4 and AC-5 mapping cases.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.
- `uv run python tools/check_docs_consistency.py --domain mcp` once row 23 lands, since the health document states this mapping.

## Completion criteria
- The three states and the unreachable case produce `ok`, `degraded`, `unavailable` and `unavailable`, no reason code is attached to the audit field, and the default for a body without the field is unchanged.

## Out of Scope
- The gate condition, the client methods, and the shared capacity level mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three-way mapping and the state imports | Completed | 20261207-235519 | 20261207-235519 | audit_availability_state reads dispatch.audit_client(); unbound or unreachable reports unavailable, otherwise the three-way mapping with capacity.STATE_* constants (healthy->ok, degraded->degraded, critical->unavailable, no state->ok); docstring states the mapping and that critical means new operations are refused. Module-level import of audit_store.capacity added; AUDIT_AVAILABILITY_DEFAULT unchanged. |
| 2 | Add the cases to the companion test per Validation plan | Completed | 20261207-235519 | 20261207-235519 | tests/mcp_servers/test_health_response.py, TestAuditAvailability: 4 new cases for degraded, critical, no state, and no reason code attached to the audit field; existing ok, unavailable and unbound cases unchanged. 34 passed, 4 new. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-235519 | 20261207-235519 | ruff format and check pass; mypy clean on this file; 9393 B, under the 32768 B gate. lint-imports kept the audit-store contract with the new import. check_docs_consistency for domain mcp runs when row 23 lands. End of batch run: full suite 18079 passed, 6 skipped; coverage run with the section 7 filter 17962 passed, 4 skipped, diff coverage 97 percent over 248 changed lines, above the 90 gate. Two failures in that parallel run (tests/eventbus/test_eventbus_health.py, tests/audit_store/test_retention.py) did not reproduce in isolation or in a repeated parallel run and match no member's changed-file list, so they are recorded as load-dependent flaky, not as batch failures. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `capability_state_for_level` maps a `critical` level to `degraded`, while this mapping reports `unavailable` for the audit critical state; the divergence needs an owner decision before both readings can be stated as consistent | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the health body must not report a critical store as healthy) and `REQ-005` (the state is visible to the consumer)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py`
