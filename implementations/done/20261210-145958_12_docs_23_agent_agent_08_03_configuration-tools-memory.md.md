# Split the embedding-dimension statement into the Memory key and the RAG constant

## Goal

Correct the bullet that states the embedding dimension is not a config key, so it states the Memory-side key and keeps
the constant claim for the RAG side, which is what `REQ-007` requires of this document.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Replace the bullet at `docs/23_agent/agent_08_03_configuration-tools-memory.md:72` with two bullets.

Out of scope: the Memory key table (Procedure 11) and the RAG-side document (Procedure 15). See Out of Scope.

## Assumptions

- The bullet sits under "Embedding, Retention and Limits"
  (`docs/23_agent/agent_08_03_configuration-tools-memory.md:65-73`), whose other bullets each name one key and its
  owning record (Explicit in document).
- The constant claim is still true for the RAG side: `scripts/db/store_protocols.py:24-29` defines and exposes the
  constant, and no RAG configuration file carries a dimension key (Plan Evidence).

## Design decisions

- Two bullets instead of one amended sentence: the reader sees which side is a key and which side is a constant without
  parsing a qualification clause (Plan row `REQ-007`).

## Alternatives considered

N/A: the statement is either split by side or left false, and leaving it false is the mismatch the Issue records.

## Implementation

### Target file
`docs/23_agent/agent_08_03_configuration-tools-memory.md`

### Procedure

1. Replace the bullet at `docs/23_agent/agent_08_03_configuration-tools-memory.md:72`.
2. Run the documentation checkers (`rules/tool-gates.md`).

### Method

One bullet becomes two. No other bullet changes.

### Details

Before (`docs/23_agent/agent_08_03_configuration-tools-memory.md:72`):

```
- The embedding dimension is not a config key: it is a fixed code-level constant (`scripts/db/store_protocols.py::get_embedding_dims()`) used identically by `MemoryStore` and the RAG pipeline.
```

after:

```
- `memory_embed_dim` is the Memory-side embedding dimension key: `MemoryConfig` carries it, the section builder reads it, and the startup check compares it with the store constant, so a deployment that configures a different value is stopped at startup.
- The RAG-side embedding dimension is not a config key: it is a fixed code-level constant (`scripts/db/store_protocols.py::get_embedding_dims()`) used identically by `MemoryStore` and the RAG pipeline, and it is the value the comparison above reads.
```

## Compatibility considerations

- Requires Procedures 1-7 and 28: the key must exist, be read, and be compared before the first bullet is truthful;
  the second bullet additionally needs Procedure 28's accepted-key exclusion, because the dimension is not a writable
  production key on the DB side.
- The docstring-adjacent claim in `scripts/db/config.py:8` is reworded by Procedure 6 so the two records are described
  the same way in code and documentation.

## Security considerations

N/A: the bullet states configuration ownership.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Commands: `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/detect_stale_references.py implementations/20261210-145958_12_docs_23_agent_agent_08_03_configuration-tools-memory.md.md`.
- Pairing: `uv run pytest tests/agent/test_config_effective_snapshot.py -q` after Procedure 17, which keeps the
  shipped-file and registry inventories exact.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The document states that `memory_embed_dim` is a Memory configuration key and that the RAG-side dimension is the code
  constant, with no unqualified "not a config key" claim left in the section (AC-007).

## Out of Scope

- `docs/21_rag/rag_05_01-configuration-reference.md`: Procedure 15 owns the RAG-side wording.
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`: Procedure 11 owns the key-table row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the bullet with the two side-split bullets | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 1-7, 28 |
| 2 | Run the documentation checkers named in Validation plan | Completed | 20261210-183000 | 20261210-183000 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability

- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `docs/23_agent/agent_08_03_configuration-tools-memory.md`
