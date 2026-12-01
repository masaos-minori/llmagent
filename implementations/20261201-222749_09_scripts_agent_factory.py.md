# Pass the Configured Per-Session Event Limit to the Extraction Policy

## Goal

Build the extraction policy from the configured per-session event limit in the factory and pass it to the
pipeline that enforces it (`REQ-004`, canonical configuration keys; `REQ-006`, the limit is enforced during
extraction).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/agent/factory.py` changes: the policy is constructed from configuration and handed to the
  ingestion service.
- The key, the dataclass field, the builder read, the validator, and the registry entry are separate rows of
  the same unit; the policy field itself is the `scripts/agent/memory/extract.py` row.

## Assumptions

- `factory` builds `DedupPolicy` and `InjectionPolicy` from the Memory configuration today, but no extraction
  policy is constructed there: `ExtractionPolicy()` is created from module-level defaults inside
  `extract_memories` (`scripts/agent/memory/extract.py:313`). The Plan row records this as the corrected
  evidence, so this row adds the construction and the hand-off.
- The key name follows the name the Agent spec records (`UNK-04`); no default is invented here.
- The policy field that carries the limit is declared by the extraction row, so this document names it only as
  the argument target.

## Design decisions

- Configuration values reach the extraction behavior through a policy object, not through a module-level
  constant, so the existing override mechanism in `extract_memories` stays the single entry point.
- The policy is built once at service construction, matching the startup-only registry flag the same unit
  declares.

## Alternatives considered

- Read the limit from configuration inside `extract_memories`: rejected, the memory modules do not read the
  configuration file, and the import-layer contract keeps configuration in the agent layer.
- Reuse `ExtractionPolicy.max_entries` as the per-session limit: rejected, `max_entries` is a per-call cap,
  and a per-session limit is a different quantity.

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure

- Add `from agent.memory.extract import ExtractionPolicy` (new) and build the policy from the configured
  per-session event limit.
- Pass the constructed policy to the ingestion service, whose constructor parameter is added by the
  `scripts/agent/memory/ingestion.py` row.
- Leave the `DedupPolicy` and `InjectionPolicy` construction unchanged, including the values the fence
  inventory enumerates.

### Method

- Follow the existing build-helper style (`_build_ingestion_service`) so the policy is created in the helper
  that already owns the policy construction for that service.

### Details

- The limit is a per-session quantity, so the policy carries it as its own field rather than reusing the
  per-call `max_entries` default.
- `factory.py` is a legacy-token owner in the fence inventory, so the JSONL store wiring stays, and no token
  is added or removed by this row.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: add the per-session limit to the Memory configuration fixture set and assert the policy the
    factory builds carries it.
  - Validation: `uv run pytest tests/agent/test_agent_factory.py`, which asserts the configured value reaches
    the extraction policy.

## Compatibility considerations

- `MemoryServices` construction order is unchanged, so callers of the memory facade are unaffected.
- The pipeline test that asserts no JSONL persistence is a separate row; this row does not change it.

## Security considerations

- N/A: no trust-boundary change; the value only bounds how many events one session may produce.

## Rollback considerations

- N/A: revert the commit; the policy falls back to module-level defaults when no policy is passed.

## Validation plan

- `uv run pytest tests/agent/test_agent_factory.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The extraction policy the factory builds carries the configured per-session event limit, and the factory
  test asserts it.

## Out of Scope

- Enforcing the limit inside extraction (`scripts/agent/memory/extract.py`) and the policy field definition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Build the extraction policy from configuration and pass it to the ingestion service | Pending | — | — | Policy field is defined by the extraction row |
| 2 | Add the per-session limit assertion to the companion factory test | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-004` (canonical configuration keys for the per-session event limit), `REQ-006` (the limit is enforced during extraction)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`
