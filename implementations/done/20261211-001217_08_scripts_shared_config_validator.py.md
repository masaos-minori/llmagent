## Goal

Keep every removed configuration key rejected by `scripts/shared/config_validator.py` while removing the archived issue-file citations and the migration-only wording from its messages (REQ-011).

## Scope
**Release unit**: value-free message shape and its assertions

- In scope: the two removed-key message builders `_check_removed_semantic_cache_keys` (`scripts/shared/config_validator.py:108-126`) and `_check_removed_rag_delegation_keys` (`:129-147`), including their docstrings at `:109` and `:130`.
- Out of scope: the removed-key sets themselves, the numeric-range and capacity rules, and extending a general unknown-key rule to the RAG section (`UNK-03`).

## Assumptions

- No test pins the message text beyond the key names: `tests/shared/test_config_validator.py:188-231` asserts `key in result.errors[0]`, and `tests/agent/test_removed_config_keys_rejected.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py` and `tests/rag/test_config_resolution.py` pin rejection only.
- Replacing the removed-key lists with a general unknown-key rule is not possible here, because `scripts/rag/config_resolution.py:222-228` drops unknown keys before the RAG validator runs (`UNK-03`); the lists stay and the RAG-declared key set is handed to the RAG owner.
- A `config/agent.toml` that still carries a removed key must keep failing startup.

## Design decisions

- The messages state the current safety rule and the action: the key names, `are no longer supported`, and `remove {keys} from your configuration.` History clauses (`were removed`, the archived `issues/done/` file names at `:122-123`) are dropped.
- The RAG message keeps the current routing statement, that RAG is reached only through `rag-pipeline-mcp`, because it is the current rule an operator acts on, not history.
- Docstrings say "rejection error message" instead of "migration error message", so the rule is not described as a temporary migration aid.

## Alternatives considered

- Delete the messages' rationale entirely: rejected because an operator needs the action to take, and `AC-08` requires the refusal to stay intelligible.
- Move the historical reference to `docs/`: rejected because the owned documentation page states the rule as the current rule (row `16`), and history has no operational value here.

## Implementation
### Target file
`scripts/shared/config_validator.py`

### Procedure

- Rewrite the message at `scripts/shared/config_validator.py:120-125` so it names the found keys, states they are no longer supported, and instructs removal, with no archived file name.
- Rewrite the message at `:142-146` the same way, keeping the `rag-pipeline-mcp` routing clause.
- Change the two docstrings at `:109` and `:130` from "migration error message" to "rejection error message".
- Keep the `REMOVED_KEYS` frozenset (`:110-116`) and the removed delegation set (`:131-138`) byte-for-byte identical.

### Method

- Preserve the return shape: each builder still returns one combined `str` for all found keys, or `None`, and the caller keeps collecting one error per rule.
- Preserve `keys_str = ", ".join(sorted(found))` so key ordering in the message stays deterministic.

### Details

- `found` is computed from the raw mapping before default filtering, which is what makes the rejection effective despite `scripts/rag/config_resolution.py` filtering; do not reorder that logic.
- `scripts/shared/config_field_types.py` `reject_removed_keys()` remains the value-free reference shape; this module's messages name key names only, which already satisfies it.

## Compatibility considerations

- 8 importers and 5 test files: the key sets and error count are unchanged, so the consumer groups keep passing without edits.
- Only operators who read the message text see a change; no configuration key is added, removed or renamed.

## Security considerations

- Keeping the rejection closes the risk that a stale `rag_auth_token` or semantic-cache key is silently accepted and used; removing history adds no disclosure.

## Rollback considerations

- Revert the commit. No persisted configuration or state is affected.

## Validation plan

- `uv run pytest tests/shared/test_config_validator.py tests/agent/test_removed_config_keys_rejected.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py tests/rag/test_config_resolution.py`.
- `uv run pytest tests/shared/test_config_validator.py` after row `15` adds the message-shape assertions.
- `uv run ruff format && uv run ruff check && uv run mypy`.

## Completion criteria

- Every previously rejected removed key is still rejected with one error, and no message contains an archived issue name or a `was removed` history clause (`AC-08`).
- The three consumer test groups pass unchanged.

## Out of Scope

- Replacing the removed-key lists with a declared RAG key set (handoff recorded in the Plan, `UNK-03`).
- The production agent-section unknown-key rule in `scripts/agent/production_config_validator.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030521 | 20261211-030532 |  |
| 2 | Run the paired test procedure `implementations/20261211-001217_15_tests_shared_test_config_validator.py.md` | Completed | 20261211-030521 | 20261211-030532 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030521 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-011` (removed keys stay rejected, without archived names or migration wording)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/config_validator.py`
