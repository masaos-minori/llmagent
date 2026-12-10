## Goal

Extend `tests/shared/test_config_validator.py` with assertions for the new removed-key message shape, keeping every existing rejection case intact (REQ-012; AC-08).

## Scope
**Release unit**: value-free message shape and its assertions

Test-only change in `tests/shared/test_config_validator.py`. Covers `implementations/20261211-001217_08_scripts_shared_config_validator.py.md`.

## Assumptions

- The existing cases assert rejection and key naming only: `tests/shared/test_config_validator.py:99` and `:118-121` for the semantic-cache keys, and `:207` and `:225` for the RAG delegation keys. No case pins the phrase `are no longer supported`, so nothing weakens when the history clauses leave the module.
- No existing case asserts the migration wording or an archived file name, so nothing weakens when those leave the module: the change is additive.
- `tests/agent/test_removed_config_keys_rejected.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py` and `tests/rag/test_config_resolution.py` pin rejection only and are expected to pass unchanged.

## Design decisions

- Add message-shape assertions to the two existing removed-key classes rather than a new class, so each rule has its rejection case and its shape case together.
- Assert the absence of the history clauses (`was removed`, `issues/done/`) as an explicit negative assertion, because that is the half of `REQ-011` the existing cases do not cover.

## Alternatives considered

- N/A: test-row document.

## Implementation
### Target file
`tests/shared/test_config_validator.py`

### Procedure

- In `TestRagConfigValidator` (`:7`), where the semantic-cache removed-key cases live (`:96-121`), add `test_removed_key_message_has_no_archived_reference` (new): assert the single error contains the key name and `are no longer supported`, and contains neither `issues/done/` nor `was removed`.
- In `TestRemovedRagDelegationKeys` (`:188`), add `test_removed_delegation_message_names_mcp_routing_without_history` (new): assert the error keeps the `rag-pipeline-mcp` routing clause and contains no archived file name.
- Add `test_removed_keys_produce_one_error_each` (new): a config carrying one key from each removed set yields exactly two errors, one per rule, pinning the unchanged error count.

### Method

- Build each case with the class's `setup_method` validator and an inline config dict, as the existing cases do (`:204`, `:210-217`).
- Use plain `in` / `not in` assertions on `result.errors[0]`, matching the file's existing style at `:207` and `:225`.

### Details

- Keep `test_config_without_removed_keys_stays_valid` (`:227-230`) as the valid-baseline case: the new cases do not add keys to any baseline config.
- Keep the capacity-rule cases (`TestCapacityBlockRule`, `:233`) and the numeric-range cases (`TestNumericRanges`, `:320`) untouched: they are the same safety net the Plan preserves.

## Compatibility considerations

- Test-only change; the three consumer test groups that pin rejection are not edited, and their continued pass is the compatibility evidence for keeping the key sets.

## Security considerations

- The cases pin that a stale `rag_auth_token` or semantic-cache key still fails startup with an intelligible action (`AC-08`), which is the safety outcome `REQ-011` preserves.

## Rollback considerations

- Revert together with row `08`: the negative assertions fail against the old message text.

## Validation plan

- `uv run pytest tests/shared/test_config_validator.py -v` after row `08` lands.
- `uv run pytest tests/agent/test_removed_config_keys_rejected.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py tests/rag/test_config_resolution.py`.
- `uv run ruff format && uv run ruff check` on the test module.

## Completion criteria

- Each removed key still produces exactly one error, and no error text contains an archived issue name or a `was removed` history clause (`AC-08`).
- Every pre-existing case passes unchanged.

## Out of Scope

- Asserting anything about the RAG-declared key set handoff (`UNK-03`).
- Changes to `scripts/shared/config_validator.py` itself (row `08`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new cases described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030521 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-012` (updated tests), `REQ-011` (the message shape the cases pin)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_config_validator.py`
