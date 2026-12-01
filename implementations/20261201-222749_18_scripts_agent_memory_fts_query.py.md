# FTS Query Building for the Canonical Event Table

## Goal

Build FTS5 queries against the canonical event table with tokenizer behavior that works for Japanese and English
evidence (`REQ-006`, `REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/fts_query.py` changes: the query builder target table and the token handling.
- The tokenizer declaration is the `scripts/db/schema_sql.py` row; the retrieval that calls this builder is the
  `scripts/agent/memory/retriever.py` row.

## Assumptions

- The canonical FTS table name follows `UNK-05` through the DDL row; this document does not fix a name.
- `fts_query.py` is not a legacy-token owner in the fence inventory, so the builder must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The tokenizer rule recorded by the Agent spec (`UNK-01`) is the one this builder matches; no language-specific
  branch is invented here.

## Design decisions

- The builder keeps its single-function shape and is pointed at the canonical event columns, so the FTS retrieval
  path does not grow a second builder.
- Token handling stays quoting-based: the builder escapes user text and does not interpret it as query syntax,
  which is what keeps injected text from changing the query.

## Alternatives considered

- Add a Japanese-specific tokenizer branch in the builder: rejected, the tokenizer is declared in the DDL, and a
  builder-side branch would diverge from the persisted shape.

## Implementation
### Target file
`scripts/agent/memory/fts_query.py`

### Procedure

- Point `build_fts_query` at the canonical event columns for content and summary.
- Keep the existing quoting and escaping behavior for tokens, and keep the empty-text result unchanged.

### Method

- Column selection only; the function signature and the return type stay, so the retrieval row does not change its
  call.

### Details

- Redaction of the query text stays in `scripts/agent/memory/snippet_filter.py`; this builder receives text that is
  already filtered.
- FTS-only mode is what this path must survive on its own, since Vector is optional.

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
## Compatibility considerations

- `tests/agent/memory/test_memory_retriever.py` asserts the builder output today, so the assertion must be updated
  in the row that owns the retrieval test.

## Security considerations

- User-supplied text is treated as data, not as FTS5 syntax, so a query string cannot alter the query structure.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py`
- Expected: Japanese and English evidence resolves against the canonical event table; FTS-only retrieval works
  without an embedding.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The builder produces queries against the canonical event table for Japanese and English evidence, and the
  retrieval test asserts them.

## Out of Scope

- The tokenizer declaration (`scripts/db/schema_sql.py`), the retrieval filters (`retriever.py`), and the FTS table
  name (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Point `build_fts_query` at the canonical event columns | Pending | — | — | Table name follows `UNK-05` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (Japanese and English evidence at extraction), `REQ-009` (Episodic-only retrieval over the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/fts_query.py`
