## Goal

Report audit availability in the health body from the client state.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 25): Modify: `/health` reports audit availability from the client state.

## Assumptions

- `UNK-05`: the field name is the health-contract owner's open decision recorded in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (Plan row 61); this row reports through the contract field added by Plan row 4.

## Design decisions

- The health coupling is one source; availability is decided in the contract, not here.
- The builder reports the field for every body it builds, including a legacy body: AC-10 only has
  effect when the Agent gate can read the observed state, and a producer that can observe the
  client must not leave the value to the parser default. A body the producer cannot state stays
  `unavailable` through the contract default (decision 2026-12-05; the wording is recorded by Plan
  row 61, which must match this rule).
- Availability describes the append path, not a tool class, so a read-only server reports the same
  state as a side-effecting one (option C, 2026-12-04).
- The boundary is read through the bootstrap-seam accessor `dispatch.audit_client_available()`, the
  same function-local dispatcher import shape as `dedup_health_details()`, so module import order
  is unchanged.

### Verification finding (2026-12-05)

- The Validation plan's `tools/generate_reference_table.py --type health` is not a supported type:
  the generator accepts `rag`, `mcp`, `deployment`, `agent`, `agent_subpackages`, `eventbus`,
  `memory`, `mandatoriness`, `agent_config_migration`, and no health table exists in `docs/`, so
  no health manifest can drift. Replaced by `uv run python tools/check_docs_quality.py` and the
  docs gate. This applies to Plan row 61's Validation plan too.

## Alternatives considered

Deciding availability inside the health builder: rejected, because the contract is the single source
of the field and of its fail-closed default, and a producer that decided the state on its own can
disagree with the Agent reader that reads the same body (ADR-018).

Reading the client through a module-level import of `dispatch.audit_client`: rejected, because that
import would capture the state before the bootstrap binds the client, while the function-local
accessor reads it when health is served, the same shape as `dedup_health_details()`.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`

### Procedure
Read the client availability state and report it through the contract field.

### Method
Use the contract field of Plan row 4; no local availability derivation.

### Details
Line 29 imports the health contract (re-measured 2026-12-04); 47 importers within max-bacon 2.



## Compatibility considerations

Health body shape is read by the Agent health reader (Plan row 5).

## Security considerations

Fail-closed reporting: an unavailable Writer must be visible in the health body.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_health_response.py -q` (30 passed, 2026-12-05).
- `uv run pytest tests/mcp_servers/test_server_logging_sinks.py -q`: deferred until Plan rows 30,
  32, 34, 39 remove the retired `_audit_log()` imports from the ten entry files; the module list in
  this test file cannot be imported before then.
- `uv run python tools/check_docs_quality.py` (the `--type health` manifest check is not available,
  see the verification finding above).
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/test_server_logging_sinks.py` — Assert /health reports the availability state. Run `uv run pytest tests/mcp_servers/test_server_logging_sinks.py -q`.

## Completion criteria

`/health` reports the client state through one source and the manifest shows no drift.

## Out of Scope

The READ-tool health wording recorded by Plan row 61.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | `audit_availability_state()` reads the bound boundary client and maps it to the contract state names; `make_health_response()` writes `HEALTH_FIELD_AUDIT_AVAILABILITY` for every body, through the contract parser when the capability block is present. No local availability decision, no per-server field |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | `TestAuditAvailability` (6 tests) plus the autouse boundary fixture in `tests/mcp_servers/test_health_response.py`; 30 passed. The strict key-set assertions now expect the contract field (4 sites). `tests/mcp_servers/test_server_logging_sinks.py` rewritten to the client path and the health field for the ten entry modules; its run is deferred to the entry-file rows. Gap reported: `tests/mcp_servers/file/test_file_health_posture.py` has no procedure doc in the frozen table; only its two key-set assertions were updated |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the health manifest check | Completed | 20261206-091113 | 20261206-091113 | ruff format + check and mypy clean. The health manifest check cannot run (`generate_reference_table.py` has no `health` type); `check_docs_quality.py` is run at the batch close with Plan row 61; the missing `## Alternatives considered` section was added; `test_server_logging_sinks.py` is importable now that the retired imports are gone: 20 passed; `check_docs_quality.py` Pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | `tests/mcp_servers/test_server_logging_sinks.py` cannot be collected: the ten entry modules still import the retired `_audit_log()`, which Plan rows 30, 32, 34, 39 remove. | No | — |
| 3 | `tools/generate_reference_table.py --type health` is not a supported generator type and no health reference table exists, so the documented manifest check cannot be executed. | Yes | 2026-12-05 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-010 (audit-availability coupling)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/health_response.py`
