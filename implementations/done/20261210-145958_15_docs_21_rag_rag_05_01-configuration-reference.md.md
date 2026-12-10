# Limit the dimension statement in the RAG configuration reference to the RAG side

## Goal

State in the RAG configuration reference that the dimension it describes is the RAG-side code constant, while the
Memory side carries a configuration key, which is what `REQ-007` requires of this document.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add a side qualifier to the bullet at `docs/21_rag/rag_05_01-configuration-reference.md:55`.

Out of scope: the Memory-side documents (Procedures 11-12). See Out of Scope.

## Assumptions

- The bullet documents `config/ingester.toml`, which carries no dimension key today
  (`docs/21_rag/rag_05_01-configuration-reference.md:50-55`) (Explicit in document).
- `get_embedding_dims()` stays the RAG-side dimension source, which the Plan states as a constraint
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:212-218`).

## Design decisions

- Keep the sentence's second half unchanged and qualify only its subject ("The RAG-side embedding dimension"), so the
  model-provisioning guidance and its link stay intact.

## Alternatives considered

N/A: the claim is false only because it is unqualified; adding a cross-reference instead would duplicate the key
record, which `skills/DESIGN.md` Docs content policy discourages.

## Implementation

### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure

1. Replace the bullet's opening clause at `docs/21_rag/rag_05_01-configuration-reference.md:55`.
2. Run the documentation checkers (`rules/tool-gates.md`).

### Method

One clause change in one bullet. No link or table changes.

### Details

before (`docs/21_rag/rag_05_01-configuration-reference.md:55`, opening clause):

```
- The embedding dimension is not a config key: it is the code-level constant from `get_embedding_dims()` (`scripts/db/store_protocols.py`) and must match the actual deployed embedding model.
```

after:

```
- The RAG-side embedding dimension is not a config key: it is the code-level constant from `get_embedding_dims()` (`scripts/db/store_protocols.py`) and must match the actual deployed embedding model. The Memory-side dimension is a configuration key (`memory_embed_dim`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`), and the startup check compares the two.
```

## Compatibility considerations

- Requires Procedures 1-7: the comparison the sentence names must exist.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md:34` carries the same unqualified claim ("The
  embedding dimension is a fixed code-level constant (`get_embedding_dims()`), not a config key"). That document is
  not a Plan target row; it stays out of scope here and is reported to the owner as the same class of wording.

## Security considerations

N/A: the bullet states configuration ownership.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Commands: `uv run python tools/check_docs_consistency.py --domain rag`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/detect_stale_references.py implementations/20261210-145958_15_docs_21_rag_rag_05_01-configuration-reference.md.md`.
- Cross-document agreement: `uv run python tools/check_docs_consistency.py` reports no finding for the Memory-side
  cross-reference after Procedure 12 lands.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The document qualifies its claim as the RAG side and names the Memory-side key, with the constant as the value the
  startup comparison reads (AC-007).

## Out of Scope

- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`: no Plan row; reported to the owner instead.
- `scripts/db/store_protocols.py`: a Reference File (Plan Reference Files). The constant stays unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Qualify the dimension bullet and add the Memory-side clause | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 11-12 |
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
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
