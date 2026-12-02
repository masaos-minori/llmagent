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
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-01`: the decided values are the canonical column set (event_id, event_type, resolution_state, repository, branch, session_id, turn_id, tool_call_id, content, summary, entities, recurrence, importance, event_time, created_at, updated_at), index names `idx_episodic_events_<column>`, enum spellings unresolved/resolved/verified and duplicate_of/resolution_of/evidence_of, and the FTS5 default `unicode61` tokenizer.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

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
  - Step 3b deviation (2026-12-02): the procedure names only `build_fts_query`, so the added name is
    `_CANONICAL_FTS_COLUMNS` (new), the module-level pair the clauses iterate over.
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
  - Step 3b note (2026-12-02): the single-word equality assertion in `TestBuildFtsQuery` fails in this cycle, which
    is the expected red state until `seq` 47 updates that file; the other four assertions in the class still pass,
    because they check membership and the empty-text fallback rather than the exact string.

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
| 1 | Point `build_fts_query` at the canonical event columns | Completed | — | 20261202-110120 | Files: scripts/agent/memory/fts_query.py; clauses are scoped to the canonical content and summary columns; quoting/escaping and the empty-text fallback unchanged. Ad-hoc check against the canonical FTS shape resolves an English token, a Japanese run, and returns no rows for the empty fallback |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy/lint-imports/bandit/module-size/db-separation/docstrings pass. Targeted run 59 passed, 1 failed (TestBuildFtsQuery single-word equality, the red state this row assigns to seq 47); impact-selected run 89 passed with that failure only. Full-suite and diff-cover runs are deferred to the end of the batch. End-of-unit run (release unit B, non-unit procedure): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (fts_query.py 100%). |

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
