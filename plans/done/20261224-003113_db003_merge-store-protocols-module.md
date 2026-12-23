## Goal
- The embedding helpers live in `shared/vector_validation.py` and `db/store_protocols.py` is gone.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after db002. Apply after the frozen plans that share files: agentboot001 (startup_validation.py); agentboot002 (startup_validation.py); agentboot003 (factory.py); agentboot004 (config_dataclasses.py); mcpboot004 (check_docstrings_baseline.txt); memory001 (test_memory_retriever.py); memory002 (factory.py); memory006 (embedding_client.py, test_embedding_client.py).

## Background
- It has nine production importers; `shared/vector_validation.py` already owns the blob rules and all importers may use it. ADR-019 does not cover `scripts/db`.

## Problem
A small module beside its natural owner.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move the definitions unchanged and leave no shim, under the owner's merge instruction.

## Requirements
- `REQ-001`: The helpers are defined in `shared.vector_validation` and the old module is deleted with every import updated.
- `REQ-002`: Documents cite the new location.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/store_protocols.py` | Delete: the module after its contents move. | No shim is kept. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/vector_validation.py` | Modify: add `QWEN3_EMBEDDING_DIMS`, `get_embedding_dims`, `get_embedding_bytes`, and `validate_embedding_blob`, export them, and rewrite the dimension paragraph of the docstring. | It already owns the blob rules. | REQ-001; AC-1 | `blob_violation` (checked in Step 2) | `tests/shared/test_vector_validation.py`, `tests/db/test_embedding_dimension.py` | Verified |
| `scripts/db/__init__.py` | Modify: drop the `db.store_protocols` line from the module list. | The module is gone. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/db/config.py` | Modify: import `get_embedding_dims` from `shared.vector_validation`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/db/schema_sql.py` | Modify: import `get_embedding_dims` from `shared.vector_validation`. | Import moved; the DDL text is unchanged. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/db/rag_consistency.py` | Modify: import `get_embedding_dims` from `shared.vector_validation`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/db/session_consistency.py` | Modify: import the helpers from `shared.vector_validation` and fix the comment naming `store_protocols`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/rag/ingestion/embedding.py` | Modify: import `validate_embedding_blob` from `shared.vector_validation`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/rag/llm_client.py` | Modify: import `get_embedding_dims` from `shared.vector_validation`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/factory.py` | Modify: import `get_embedding_dims` from `shared.vector_validation`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/memory/mapper.py` | Modify: update the import and docstring reference. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/memory/embedding_client.py` | Modify: import `get_embedding_dims` from `shared.vector_validation`. | Import moved. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/config_dataclasses.py` | Modify: update the comment naming the old file. | Path citation. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/startup_validation.py` | Modify: update the module path in the dimension message. | Path citation. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/production_config_validator.py` | Modify: update the comment naming the old module. | Path citation. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: delete the `db/store_protocols.py` line. | The file no longer exists. | REQ-001; AC-1 | `rg store_protocols` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/conftest.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/conftest.py` | Verified |
| `tests/deploy/test_init_db_schema_gate.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `tests/deploy/test_init_db_eventbus_schema.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/deploy/test_init_db_eventbus_schema.py` | Verified |
| `tests/integration/test_standard_config_integration.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/integration/test_standard_config_integration.py` | Verified |
| `tests/integration/test_session_recovery.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/integration/test_session_recovery.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_chunk_read_once.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/rag/ingestion/test_chunk_read_once.py` | Verified |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Verified |
| `tests/rag/test_stage_observability.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/rag/test_stage_observability.py` | Verified |
| `tests/rag/test_llm_client_timeout.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/rag/test_llm_client_timeout.py` | Verified |
| `tests/rag/test_rag_stages.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/rag/test_rag_stages.py` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Verified |
| `tests/db/test_session_vector_mode.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/db/test_session_vector_mode.py` | Verified |
| `tests/db/test_embedding_dimension.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/db/test_embedding_dimension.py` | Verified |
| `tests/db/test_db_config.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/db/test_db_config.py` | Verified |
| `tests/db/test_db_recovery.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/db/test_db_recovery.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/agent/memory/test_memory_vec_session.py` | Verified |
| `tests/agent/memory/test_mapper.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/agent/memory/test_mapper.py` | Verified |
| `tests/agent/memory/test_embedding_client.py` | Modify: point the `db.store_protocols` references at `shared.vector_validation`. | The module is gone. | REQ-001; AC-1 | `rg store_protocols tests` (checked in Step 2) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_01_system_overview.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/01_overview/overview_01_01-arch-process.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_01_overview.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py` and remove the stale `db/store_impl.py` mention. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify: cite `shared/vector_validation.py` in place of `db/store_protocols.py`. | The cited path disappears. | REQ-002; AC-2 | `rg store_protocols docs` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Layer contracts | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg store_protocols scripts tests tools` returns nothing and `lint-imports` passes.
- `AC-2` (`REQ-002`): `rg store_protocols docs` returns nothing and `db_04` names no `store_impl.py`.

## Tests
- Existing embedding, config, and schema-gate tests.

## Documentation Impact
Fifteen documents change their citation.

## Assumptions
- ADR-019 does not cover `scripts/db`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/store_protocols.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/vector_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/__init__.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/schema_sql.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/rag_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/session_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/rag/ingestion/embedding.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/rag/llm_client.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/factory.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/memory/mapper.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/memory/embedding_client.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/config_dataclasses.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/startup_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/production_config_validator.py` | Modify | Low | N/A | N/A | rsynced |
| `tools/check_docstrings_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `tests/conftest.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/deploy/test_init_db_eventbus_schema.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_standard_config_integration.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_session_recovery.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/ingestion/test_chunk_read_once.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/test_stage_observability.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/test_llm_client_timeout.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/rag/test_rag_stages.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_session_vector_mode.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_embedding_dimension.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_db_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_db_recovery.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_mapper.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_embedding_client.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/01_overview/overview_01_01-arch-process.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_01_overview.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`db`, `rag`, and `agent` may all import `shared`, and the moved code needs only stdlib and the same module's `blob_violation`, so no contract or cycle is affected. No DDL changes, so no schema fingerprint moves (rules/persisted-schema-change.md does not apply).

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/db/store_protocols.py`, `scripts/shared/vector_validation.py`, `scripts/db/__init__.py`, `scripts/db/config.py`, `scripts/db/schema_sql.py`, `scripts/db/rag_consistency.py`, `scripts/db/session_consistency.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/llm_client.py`, `scripts/agent/factory.py`, `scripts/agent/memory/mapper.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/startup_validation.py`, `scripts/agent/production_config_validator.py`, `tools/check_docstrings_baseline.txt`, `tests/conftest.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/deploy/test_init_db_eventbus_schema.py`, `tests/integration/test_standard_config_integration.py`, `tests/integration/test_session_recovery.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_chunk_read_once.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_rag_stages.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`, `tests/db/test_session_vector_mode.py`, `tests/db/test_embedding_dimension.py`, `tests/db/test_db_config.py`, `tests/db/test_db_recovery.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_embedding_client.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_05_05-constraints-reference.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/01_overview/overview_01_01-arch-process.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/40_shared/shared_01_overview.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/agent/memory/test_embedding_client.py tests/agent/memory/test_mapper.py tests/agent/memory/test_memory_retriever.py tests/agent/memory/test_memory_vec_session.py tests/agent/test_config_dataclasses.py tests/conftest.py tests/db/test_db_config.py tests/db/test_db_recovery.py tests/db/test_embedding_dimension.py tests/db/test_session_vector_mode.py tests/deploy/test_init_db_eventbus_schema.py tests/deploy/test_init_db_schema_gate.py tests/integration/test_session_recovery.py tests/integration/test_standard_config_integration.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py tests/rag/ingestion/test_chunk_read_once.py tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingestion_pipeline.py tests/rag/test_llm_client_timeout.py tests/rag/test_rag_stages.py tests/rag/test_stage_observability.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A missed import fails only at runtime → **Mitigation**: Repository-wide `rg` plus the full suite.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024354 |  |
| 2 | Documentation | Completed | — | 20261224-024354 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004432_01_scripts_db_store_protocols.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_02_scripts_shared_vector_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_03_scripts_db___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_04_scripts_db_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_05_scripts_db_schema_sql.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_06_scripts_db_rag_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_07_scripts_db_session_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_08_scripts_rag_ingestion_embedding.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_09_scripts_rag_llm_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_10_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_11_scripts_agent_memory_mapper.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_12_scripts_agent_memory_embedding_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_13_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_14_scripts_agent_startup_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_15_scripts_agent_production_config_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_16_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_17_tests_conftest.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_18_tests_deploy_test_init_db_schema_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_19_tests_deploy_test_init_db_eventbus_schema.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_20_tests_integration_test_standard_config_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_21_tests_integration_test_session_recovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_22_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_23_tests_rag_ingestion_test_chunk_read_once.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_24_tests_rag_ingestion_test_rag_ingestion_pipeline.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_25_tests_rag_test_stage_observability.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_26_tests_rag_test_llm_client_timeout.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_27_tests_rag_test_rag_stages.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_28_tests_mcp_servers_rag_pipeline_test_rag_pipeline_health_probe.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_29_tests_db_test_session_vector_mode.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_31_tests_db_test_db_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_32_tests_db_test_db_recovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_33_tests_agent_test_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_34_tests_agent_memory_test_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_35_tests_agent_memory_test_memory_vec_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_36_tests_agent_memory_test_mapper.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_37_tests_agent_memory_test_embedding_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004432_38_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_39_docs_23_agent_agent_11_03_memory-module-reference.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_40_docs_23_agent_agent_10_05_operations-and-observability-monitoring.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_41_docs_21_rag_rag_01_system_overview.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_42_docs_21_rag_rag_05_05-constraints-reference.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_43_docs_21_rag_rag_05_01-configuration-reference.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_44_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_45_docs_01_overview_overview_01_01-arch-process.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_46_docs_90_deployment_deployment_01_deployment.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_47_docs_91_security_security_01_architecture-and-trust-boundaries.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_48_docs_40_shared_shared_01_overview.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_49_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_50_docs_41_db_db_02_architecture_and_schema-schema-reference.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_51_docs_41_db_db_04_api_and_operations-module-boundaries-and-helper.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004432_52_docs_41_db_db_05_api_and_operations-protocol-and-backend.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000125_db003_merge-store-protocols-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003113
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/db/store_protocols.py`, `scripts/shared/vector_validation.py`, `scripts/db/__init__.py`, `scripts/db/config.py`, `scripts/db/schema_sql.py`, `scripts/db/rag_consistency.py`, `scripts/db/session_consistency.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/llm_client.py`, `scripts/agent/factory.py`, `scripts/agent/memory/mapper.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/startup_validation.py`, `scripts/agent/production_config_validator.py`, `tools/check_docstrings_baseline.txt`, `tests/conftest.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/deploy/test_init_db_eventbus_schema.py`, `tests/integration/test_standard_config_integration.py`, `tests/integration/test_session_recovery.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_chunk_read_once.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_rag_stages.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`, `tests/db/test_session_vector_mode.py`, `tests/db/test_embedding_dimension.py`, `tests/db/test_db_config.py`, `tests/db/test_db_recovery.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_embedding_client.py`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_05_05-constraints-reference.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/01_overview/overview_01_01-arch-process.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/40_shared/shared_01_overview.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/store_protocols.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/vector_validation.py` | 1 | AC-1 | `tests/shared/test_vector_validation.py`, `tests/db/test_embedding_dimension.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/__init__.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/config.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/schema_sql.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/rag_consistency.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/session_consistency.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/ingestion/embedding.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/llm_client.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/factory.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/mapper.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/embedding_client.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/config_dataclasses.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/startup_validation.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/production_config_validator.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/conftest.py` | 1 | AC-1 | `tests/conftest.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/deploy/test_init_db_schema_gate.py` | 1 | AC-1 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/deploy/test_init_db_eventbus_schema.py` | 1 | AC-1 | `tests/deploy/test_init_db_eventbus_schema.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_standard_config_integration.py` | 1 | AC-1 | `tests/integration/test_standard_config_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_session_recovery.py` | 1 | AC-1 | `tests/integration/test_session_recovery.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/ingestion/test_chunk_read_once.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_read_once.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | 1 | AC-1 | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/test_stage_observability.py` | 1 | AC-1 | `tests/rag/test_stage_observability.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/test_llm_client_timeout.py` | 1 | AC-1 | `tests/rag/test_llm_client_timeout.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/test_rag_stages.py` | 1 | AC-1 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_session_vector_mode.py` | 1 | AC-1 | `tests/db/test_session_vector_mode.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_embedding_dimension.py` | 1 | AC-1 | `tests/db/test_embedding_dimension.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_db_config.py` | 1 | AC-1 | `tests/db/test_db_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_db_recovery.py` | 1 | AC-1 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_config_dataclasses.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_retriever.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_vec_session.py` | 1 | AC-1 | `tests/agent/memory/test_memory_vec_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_mapper.py` | 1 | AC-1 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_embedding_client.py` | 1 | AC-1 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_11_03_memory-module-reference.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_01_system_overview.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_05_05-constraints-reference.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_05_01-configuration-reference.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/01_overview/overview_01_01-arch-process.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/90_deployment/deployment_01_deployment.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_01_overview.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004432 -->
