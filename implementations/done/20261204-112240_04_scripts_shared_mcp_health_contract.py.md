## Goal

Add the audit-availability field to the health body contract so availability reaches the Agent through the contract, not through a per-server field.

## Scope
**Release unit**: B health coupling

Phase 3 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 04): Modify: add the audit-availability field to the health body contract.

## Assumptions

- `SHARED-009`: the availability state is design-only until the Writer entry resolves.
- `UNK-05` is open: whether the contract gains one availability field or a per-server field, and the field name, is decided by the health-contract owner and recorded in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (Plan row 61). This row implements the single contract field the Plan assumes.
- Step 3b (2026-12-04): the owner decision for this row is recorded as `audit_availability`, one contract field, and a body that omits it parses as `unavailable` (fail-closed). Plan row 61 and the governance ledger row for `UNK-05` must carry the recorded name; this row does not edit either file.

## Design decisions

- The health coupling is one source: the client state feeds `scripts/mcp_servers/health_response.py` through this contract, and `scripts/agent/services/mcp_tool_discovery.py` reads the contract rather than the tool catalog alone.

## Alternatives considered

N/A: the per-server-field option is the open decision recorded as `UNK-05`; this row follows the Plan's single-field assumption.

## Implementation
### Target file
`scripts/shared/mcp_health_contract.py`

### Procedure
Add the audit-availability field to the contract body shape.

### Method
Extend the contract record with one field that carries the client availability state; keep the contract a leaf (no import of `agent`, `mcp_servers`, `rag`, or `db`).

### Details
No availability field exists in the contract today; readers are `scripts/mcp_servers/health_response.py` (Plan row 25), `scripts/agent/shared/health_models.py` (Plan row 5), `scripts/mcp_servers/mdq/health_check.py`, `scripts/agent/http_lifecycle_health_checker.py`, and `scripts/agent/shared/mcp_health.py`, none of which this row modifies.



## Compatibility considerations

Five readers across `shared`, `mcp_servers`, and `agent` parse the contract; a new field changes each of them, and the rows that read it are separate Plan rows.

## Security considerations

Fail-closed availability reporting: the contract must represent an unavailable state explicitly rather than omitting the field.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/shared/test_mcp_health_contract.py tests/mcp_servers/test_server_logging_sinks.py tests/agent/shared/test_mcp_health_interpretation.py -q`: availability reported through one source.
- Health manifest consistency: `uv run python tools/generate_reference_table.py --check && uv run python tools/check_docs_quality.py`: no drift for the health-contracts manifest. Step 3b (2026-12-04): `--type health` is not a generator type; the `health_contracts` domain is checked through `--check`, and no health manifest entry names an audit field today.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/shared/test_mcp_health_contract.py` (tests mirror `scripts/`; Step 3b decision, 2026-12-04 — `tests/mcp_servers/test_server_logging_sinks.py` is the legacy audit-log-sink suite that later rows of this Plan retire, so the contract assertion is placed in the mirrored file). Assert the availability field is present in the contract body and parses through the contract. The reader-side assertion belongs to Plan rows 5 and 6. Run `uv run pytest tests/shared/test_mcp_health_contract.py -q`.

## Completion criteria

The contract carries the field, both readers read it, and the health manifest shows no drift.

## Out of Scope

The field-name decision owned by `UNK-05` and the health doc (Plan row 61); the per-server reporting in `scripts/mcp_servers/health_response.py` (Plan row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261204-133000 | 20261204-133549 | Files: scripts/shared/mcp_health_contract.py (audit_availability field, HEALTH_FIELD_AUDIT_AVAILABILITY, fail-closed default) |
| 2 | Add or update tests per Validation plan | Completed | 20261204-133000 | 20261204-133549 | tests/shared/test_mcp_health_contract.py: 5 assertions added, 18 passed; tests/mcp_servers/test_server_logging_sinks.py 20 passed; tests/agent/shared/test_mcp_health_interpretation.py 31 passed (no reader change in this row) |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the health manifest check | Completed | 20261206-091113 | 20261206-091113 | generate_reference_table.py --check and check_docs_quality.py: no drift; mypy clean, bandit 0 findings, lint-imports 10 kept 0 broken, fast gates pass; full suite and diff-cover deferred to the end-of-batch run |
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
- **Requirement ID**: REQ-010 (audit-availability coupling between `/health`, tool discovery, and the health contract)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/shared/mcp_health_contract.py`
