## Goal
- Keep a rejected input from disabling embeddings, detect vectors made by another model, and fill missing vectors.

## Priority
Medium

## Scope
- **In-Scope**: Retry and breaker classification, a query length limit, a declared model identity stored with the database, and a vector backfill command.
- **Out-of-Scope**: Re-embedding on an undeclared model swap; a schema change; changing the embedding service.
- **Dependencies**: Depends on the poisoning Plan, which changes the same session command files and pinned command list.
  - **Depends on**: plans/20261226-160458_mempoison001_memory-poisoning-removal.md | phase all | both add session memory subcommands

## Background
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md` describes the circuit as tripping on continuous failures.

## Problem
- Confirmed (reproduced with a mock transport): `EmbeddingClient.fetch` in `scripts/agent/memory/embedding_client.py` retries and counts 4xx responses, so one rejected input sends three requests and opens the circuit (threshold 3).
- Confirmed by reading code: `MemoryInjectionService.on_user_prompt` in `scripts/agent/memory/injection.py` sends the masked user input without a length limit.
- Confirmed by reading code: `_insert_event` in `scripts/agent/memory/write_ops.py` inserts a vector only when one exists, the only rebuild (`rebuild_fts_index`) covers FTS, and no embedding model identity is stored, so a model change of the same dimension mixes vector spaces.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Treat client errors as final and uncounted, bound the query, stamp a checksum of the declared model id into the database header, and add a rebuild command that embeds missing or stale rows.

## Requirements
- `REQ-001`: A 4xx response other than 408 and 429 MUST NOT be retried and MUST NOT count toward the circuit breaker; 408, 429, 5xx, and transport errors keep today's behavior.
- `REQ-002`: The recall query MUST be cut to `memory_embed_query_max_chars` (default 2000, positive) after masking and before embedding.
- `REQ-003`: With `memory_embed_model_id` set, its checksum MUST be kept in `session.sqlite` `PRAGMA user_version`; an empty vector table is stamped, and a mismatch with stored vectors MUST disable vector read and write, fall back to full-text, and warn. An empty id disables the check.
- `REQ-004`: `/session memory-rebuild-vec` MUST embed events that lack a vector, or all events when the stamp mismatches, in batches, report failures, and stamp only after a run without failures.
- `REQ-005`: The documents MUST describe the classification, the new keys, the command, and that an undeclared model change is not detected.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/embedding_client.py` | Modify: add a client-error result kind and skip retry and failure count for it. | One rejected input opens the circuit. | REQ-001 | `_fetch_embedding`, `_record_failure`, `fetch` (checked in Step 2) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify: cut the query to the limit. | The query is unbounded. | REQ-002 | `fetch(mask_secrets(query))` (checked in Step 2) | `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify `MemoryConfig` with the two keys and validation. | New settings. | REQ-002, REQ-003 | `memory_embed_timeout_sec` field (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify the memory section readers. | New settings. | REQ-002, REQ-003 | `"memory_embed_timeout_sec": _get_float` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify: add the limit validator. | Invalid values are refused. | REQ-002 | `validate_memory_embed_timeout_sec` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/shared/memory_defaults.py` | Modify: add the defaults. | Shared defaults live here. | REQ-002, REQ-003 | `MEMORY_EMBED_TIMEOUT_SEC` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `config/agent.toml` | Modify the memory section with the two keys. | Operators set them. | REQ-002, REQ-003 | `memory_embed_timeout_sec = 5.0` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/memory/test_embedding_client.py` | Modify: status classification tests. | New behavior. | REQ-001 | Client tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: query limit test. | New behavior. | REQ-002 | Injection tests (checked in Step 3) | itself | Verified |
| `tests/agent/test_config_builders.py` | Modify: key tests. | New settings. | REQ-002, REQ-003 | Builder tests (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/vector_identity.py` | Create: model checksum read, compare, stamp, and backfill. | No identity or backfill exists. | REQ-003, REQ-004 | Only the full-text rebuild exists (checked in Step 2) | `tests/agent/memory/test_vector_identity.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify: consult the identity gate before vector search. | Mismatched vectors must not be ranked. | REQ-003 | Vector branch of the hybrid search (checked in Step 3) | `tests/agent/memory/test_vector_identity.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify: consult the identity gate before vector insert. | Mixed models must not be stored. | REQ-003 | Embed and insert path (checked in Step 3) | `tests/agent/memory/test_vector_identity.py` | Verified |
| `scripts/agent/factory.py` | Modify `_build_memory_services` to build the gate and pass the limit. | Composition point. | REQ-002, REQ-003 | `EmbeddingClientConfig(` construction (checked in Step 3) | `tests/agent/memory/test_vector_identity.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify: add the rebuild subcommand route. | Command routing. | REQ-004 | `memory-rebuild-fts` route (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify: register the subcommand. | Registry drives help. | REQ-004 | `SubcommandSpec("memory-rebuild-fts", ...)` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/memory/test_vector_identity.py` | Create: stamp, mismatch, and backfill tests. | New module. | REQ-003, REQ-004 | Directory `tests/agent/memory` exists (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: command tests. | New subcommand. | REQ-004 | memory-rebuild-fts tests (checked in Step 3) | itself | Verified |
| `tests/db/test_session_vector_mode.py` | Modify the pinned memory command list. | A second rebuild command appears. | REQ-004 | `test_episodic_memory_has_no_user_facing_slash_command` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the embedding and fallback text. | Behavior changes. | REQ-005 | Fallback rules (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify the key tables. | New keys. | REQ-005 | `memory_embed_timeout_sec` row (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify the command table. | New subcommand. | REQ-005 | `/session memory-rebuild-fts` row (checked in Step 2) | N/A: documentation only | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify the session database text with the header stamp. | The header field gets a meaning. | REQ-005 | Session database document (checked in Step 3) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/execution_snapshot.py` | The session `user_version` is part of the execution snapshot; a stamp change shows there. | REQ-003 |
| `scripts/db/schema_sql.py` | The schema and its fingerprint stay unchanged. | REQ-003 |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Current-only schema policy; the stamp is not a schema version. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): One 400 response makes one request and leaves the circuit closed.
- `AC-2` (REQ-002): A long input is embedded at no more than the limit.
- `AC-3` (REQ-003): Changing the declared id with stored vectors yields full-text retrieval and a warning.
- `AC-4` (REQ-004): Backfill adds vectors to rows that lack them and clears a mismatch.
- `AC-5` (REQ-005): The documents describe the behavior and the limit.

## Tests
- REQ-001: 400, 404, 408, 429, 500, and a transport error with a mock transport.
- REQ-002: cut after masking; invalid limit values.
- REQ-003: stamp of an empty table, match, mismatch, empty id, vector mode off.
- REQ-004: partial failure leaves the stamp unchanged; rerun completes.
- REQ-005: documentation gates.

## Documentation Impact
Retrieval, configuration, command, and session database documents (REQ-005).

## Assumptions
- The session `user_version` has no other writer.
- The stamp is crc32 of the id masked to 31 bits; it detects a changed declaration, not integrity.
- Compatible overlap with the open mypy-cleanup Plans (tmagent001): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): declare the model id in configuration and stamp it in the database header, which travels with backups and needs no Archive/Recreate. | N/A: decided | N/A: decided | False |
| UNK-02 | Whether using `user_version` for a non-schema stamp needs an ADR note. It also changes the execution snapshot once per model change, which is intended. | Maintainer judgment | Ask the maintainer before implementing Phase 2; no approval is claimed | False |
| UNK-03 | Whether the generated agent reference documents must be regenerated for the new module. | Not run | Run the validation gates; amend the Plan if a drift gate reports it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/embedding_client.py` | Modify | Medium | 7 | High (96% single author) | not applicable (not deployed) |
| `scripts/agent/memory/injection.py` | Modify | Low | 12 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/config_dataclasses.py` | Modify | Low | 25 | High (95% single author) | not applicable (not deployed) |
| `scripts/agent/config_section_builders.py` | Modify | Low | 16 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/services/config_validators.py` | Modify | Low | 16 | High (97% single author) | not applicable (not deployed) |
| `scripts/shared/memory_defaults.py` | Modify | Low | 3 | High (100% single author) | not applicable (not deployed) |
| `config/agent.toml` | Modify | Medium: deployed configuration | 18 | High (98% single author) | existing cp line at deploy/deploy.sh:143; no change needed |
| `tests/agent/memory/test_embedding_client.py` | Modify | Low | 5 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 9 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_config_builders.py` | Modify | Low | 19 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/vector_identity.py` | Create | Medium: new | N/A (new) | N/A (new) | not applicable (not deployed) |
| `scripts/agent/memory/retriever.py` | Modify | Medium | 19 | High (97% single author) | not applicable (not deployed) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium | 12 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/factory.py` | Modify | Low | 21 | High (95% single author) | not applicable (not deployed) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 21 | High (96% single author) | not applicable (not deployed) |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | 13 | High (98% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_vector_identity.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 22 | High (100% single author) | not applicable (not deployed) |
| `tests/db/test_session_vector_mode.py` | Modify | Low | 4 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low | 11 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 22 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | 15 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low | 17 | High (100% single author) | not applicable (not deployed) |

## Design
The gate is one object, built by the factory and read by retrieval and ingestion: `ok` or `mismatch`. It does not disable the embedding client, so the rebuild command can still embed.

With the vector schema mode off, the check and the command do nothing and say so.

The default of `memory_embed_model_id` is empty, so existing deployments behave as before until an operator declares a model. A database with vectors and no stamp counts as a mismatch once the id is declared, and the warning names the rebuild command.

Consumer scan: `EmbeddingErrorKind` is read by `ingestion.py`, `injection.py`, and tests; a new member must be handled or fall into the existing failure branch. Module size: `config_dataclasses.py` 20991 B, below 32768 B.

## Implementation steps
1. **Phase 1: Errors and query**
   - [ ] Classify client errors (REQ-001; `scripts/agent/memory/embedding_client.py`)
   - [ ] Cut the query (REQ-002; `scripts/agent/memory/injection.py`)
   - [ ] Add the keys (REQ-002, REQ-003; `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/shared/memory_defaults.py`, `config/agent.toml`)
   - [ ] Add client, query, and key tests (REQ-001, REQ-002; `tests/agent/memory/test_embedding_client.py`, `tests/agent/memory/test_injection.py`, `tests/agent/test_config_builders.py`)
2. **Phase 2: Identity and backfill**
   - [ ] Create the identity module (REQ-003, REQ-004; `scripts/agent/memory/vector_identity.py`)
   - [ ] Consult the gate (REQ-003; `scripts/agent/memory/retriever.py`, `scripts/agent/memory/ingestion.py`)
   - [ ] Build it in the factory (REQ-002, REQ-003; `scripts/agent/factory.py`)
   - [ ] Add the command (REQ-004; `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`)
   - [ ] Add identity and command tests (REQ-003, REQ-004; `tests/agent/memory/test_vector_identity.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/db/test_session_vector_mode.py`)
3. **Phase 3: Documentation**
   - [ ] Update the documents (REQ-005; `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Memory, config, commands | Unit/Integration | `uv run pytest tests/agent/memory tests/agent/test_config_builders.py tests/agent/commands/test_agent_cmd_session.py tests/db/test_session_vector_mode.py` | All pass | Memory, command, and vector-mode files passed within the 1524-test baseline run; the builder test was not run at plan time |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: A backfill of many rows loads the embedding server. → **Mitigation**: Batched, sequential, and cancelable.
- **Risk**: The model changes without the operator changing the declared id. → **Mitigation**: Stated in the documents as a limit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Errors and query | In Progress | — | — |  |
| 2 | Identity and backfill | Pending | — | — | |
| 3 | Documentation | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-191413_01_scripts_agent_memory_embedding_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-191413_02_scripts_agent_memory_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-191413_03_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261226-191413_04_scripts_agent_config_section_builders.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261226-191413_05_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-191413_06_scripts_shared_memory_defaults.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261226-191413_07_config_agent.toml.md | 1 | Procedure | Pending | — | — |
| implementations/20261226-191413_08_tests_agent_memory_test_embedding_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-191413_09_tests_agent_memory_test_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-191413_10_tests_agent_test_config_builders.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261226-191413_11_scripts_agent_memory_vector_identity.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_12_scripts_agent_memory_retriever.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_13_scripts_agent_memory_ingestion.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_14_scripts_agent_factory.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_15_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_16_scripts_agent_commands_command_defs_list.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_17_tests_agent_memory_test_vector_identity.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_18_tests_agent_commands_test_agent_cmd_session.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_19_tests_db_test_session_vector_mode.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-191413_20_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261226-191413_21_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261226-191413_22_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261226-191413_23_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152536_memembed001_memory-embedding-resilience.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160746
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/injection.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/shared/memory_defaults.py`, `config/agent.toml`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/memory/test_injection.py`, `tests/agent/test_config_builders.py`, `scripts/agent/memory/vector_identity.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/factory.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`, `tests/agent/memory/test_vector_identity.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/db/test_session_vector_mode.py`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem, first item; Verification Results | `scripts/agent/memory/embedding_client.py` | 1 | AC-1 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item | `scripts/agent/memory/injection.py` | 1 | AC-2 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item | `scripts/agent/config_dataclasses.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/agent/config_dataclasses.py` | 1 | AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-002 | Problem, first item | `scripts/agent/config_section_builders.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/agent/config_section_builders.py` | 1 | AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-002 | Problem, first item | `scripts/agent/services/config_validators.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item | `scripts/shared/memory_defaults.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/shared/memory_defaults.py` | 1 | AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-002 | Problem, first item | `config/agent.toml` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `config/agent.toml` | 1 | AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-001 | Problem, first item; Verification Results | `tests/agent/memory/test_embedding_client.py` | 1 | AC-1 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item | `tests/agent/memory/test_injection.py` | 1 | AC-2 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item | `tests/agent/test_config_builders.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `tests/agent/test_config_builders.py` | 1 | AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/agent/memory/vector_identity.py` | 2 | AC-3 | `tests/agent/memory/test_vector_identity.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes; Acceptance Criteria | `scripts/agent/memory/vector_identity.py` | 2 | AC-4 | `tests/agent/memory/test_vector_identity.py` | Explicit in issue |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/agent/memory/retriever.py` | 2 | AC-3 | `tests/agent/memory/test_vector_identity.py` | Derived from confirmed evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/agent/memory/ingestion.py` | 2 | AC-3 | `tests/agent/memory/test_vector_identity.py` | Derived from confirmed evidence |
| REQ-002 | Problem, first item | `scripts/agent/factory.py` | 2 | AC-2 | `tests/agent/memory/test_vector_identity.py` | Confirmed by repository evidence |
| REQ-003 | Problem, third item; Acceptance Criteria | `scripts/agent/factory.py` | 2 | AC-3 | `tests/agent/memory/test_vector_identity.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes; Acceptance Criteria | `scripts/agent/commands/cmd_session.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes; Acceptance Criteria | `scripts/agent/commands/command_defs_list.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-003 | Problem, third item; Acceptance Criteria | `tests/agent/memory/test_vector_identity.py` | 2 | AC-3 | `tests/agent/memory/test_vector_identity.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes; Acceptance Criteria | `tests/agent/memory/test_vector_identity.py` | 2 | AC-4 | `tests/agent/memory/test_vector_identity.py` | Explicit in issue |
| REQ-004 | Required Changes; Acceptance Criteria | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes; Acceptance Criteria | `tests/db/test_session_vector_mode.py` | 2 | AC-4 | `tests/db/test_session_vector_mode.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 3 | AC-5 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-191413 -->
