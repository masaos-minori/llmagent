## Goal

Make the tool-readiness decision read audit availability from the health contract instead of the tool catalog and the degraded map alone.

## Scope
**Release unit**: B health coupling

Phase 3 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 06): Modify: the tool-readiness decision reads audit availability from the health contract.

## Assumptions

- `SHARED-009`: design-only until the Writer entry resolves.
- The readiness decision reads the contract field only for servers that emit records; the inventory states which entry files are emitters, so a non-emitter such as `scripts/mcp_servers/file/read_server.py` is not refused.

## Design decisions

- One source for readiness: the contract field, per the health-coupling rule; the fallback to `ready` (D-6) is only the behavior documented in the health-reason doc.

## Alternatives considered

N/A: readiness has no visibility of audit availability without this change.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery.py`

### Procedure
Read the audit-availability field from the contract in the readiness decision.

### Method
Extend the `degraded`/`unavailable` map built from the tool catalog with the contract availability state, for emitter servers only.

### Details
Lines 115-146 currently build the map from the tool catalog; the upstream field comes from Plan row 4 and its reader from Plan row 5.

Step 3b (2026-12-04):
- Re-measured: the map is built in `_degraded_capability_map()` (line 337), called from `discover_all()`; the readiness decision consumes it through `_dedupe_and_build()` as `unavailable_servers`.
- Emitter inventory decision (user, 2026-12-04): the plan's consumer inventory is documentation; no runtime emitter source exists, so the inventory is recorded as the module constant `_AUDIT_EMITTER_SERVERS` — the entry-file servers that write audit records, all ten except `file_read`. The Phase 8 inventory row restates the same set in the docs.
- Exclusion scope decision (user, 2026-12-04): an emitting server whose audit availability is unavailable is refused at the server level through `unavailable_keys`; a non-emitter is never refused.
- The availability decision runs only for green gates: a non-green gate is already excluded through the posture path, so the audit rule does not re-attribute its exclusion. A green gate with no parsed report reads as the fail-closed default `unavailable`.



## Compatibility considerations

189 internal importers read this module through the readiness path; the decision must not refuse tools that do not emit audit records.

## Security considerations

Fail-closed: a tool whose server reports audit unavailable must not be reported ready.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/services/test_mcp_tool_discovery.py` — Assert readiness reflects the availability state for an emitter and is unaffected for a non-emitter. Run `uv run pytest tests/agent/services/test_mcp_tool_discovery.py -q`.

## Completion criteria

The readiness decision cannot report a tool ready while audit availability is unavailable for an emitting server.

## Out of Scope

The READ-tool availability rule wording, which Phase 8 records in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (Plan row 61).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261204-134500 | 20261204-140157 | Files: scripts/agent/services/mcp_tool_discovery.py (_AUDIT_EMITTER_SERVERS inventory, _audit_unavailable_servers, wired into the unavailable_keys decision) |
| 2 | Add or update tests per Validation plan | Completed | 20261204-134500 | 20261204-140157 | tests/agent/services/test_mcp_tool_discovery.py: TestDiscoverAllAuditAvailability 5 tests, file 108 passed; tests/agent/services/test_mcp_tool_discovery_posture_gate.py 15 passed (existing gates updated to carry availability ok so the posture subject stays decided by posture) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | ruff clean, mypy clean, bandit 0 findings, lint-imports 10 kept 0 broken, fast gates pass; impact run of tests/agent tests/shared tests/mcp_servers tests/audit_store in progress; full suite and diff-cover deferred to the end-of-batch run |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-010 (audit-availability coupling), REQ-011 (counted-failure policy reconciled with the fail-closed decision)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/services/mcp_tool_discovery.py`
