# Implementation Procedure — scripts/shared/schema_fingerprint.py

## Goal

Compare an FTS5 virtual table by its normalized stored DDL text instead of by name, so a plain
table named `chunks_fts` or a drifted tokenizer or column list is refused (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001 (definition comparison, not names). Acceptance criterion: AC-2.

## Assumptions
- Full form: this is a shared-module contract change that can alter the accept/refuse outcome for
  every store that uses the fingerprint.
- The module must not load an extension, so the FTS5 comparison is text equality on the stored
  `sqlite_master` statement, not a `PRAGMA` read.
- Verified 20261129 on a scratch in-memory apply: SQLite records the `sqlite_master` text without
  `IF NOT EXISTS` for tables, virtual tables, and triggers. The plain-table and trigger sides compare
  two stored texts (the canonical DDL applied in memory), so they already match; an FTS5 entry built
  from the canonical declaration text would not, so the normalization must drop `if not exists`.
- Only FTS5 moves to text comparison; `vec0` stays name-only (Plan default, UNK-01).
- Verified 20261129 on the scratch rag pre-flight: the statement separator and the spacing next to
  punctuation are formatting, not shape. The canonical statement ends with `;` while the stored
  `sqlite_master` text does not, and `fts5(content` and `fts5( content` are the same definition, as are
  `content,` and `content ,`, so the normalization drops the trailing `;`, the `if not exists` clause, and
  punctuation-adjacent spacing. Without that, a store built from the same definition written with
  different spacing is refused, which AC-2 says must compare equal.
- Correction to the Procedure below: `_is_name_only` cannot stay as it is. An FTS5 entry carries
  its definition text in the second slot, so the emptiness test has to exclude that slot
  (`range(2, 6)`), otherwise an FTS5 entry is no longer a marker and `_name_only_names` stops
  returning the names `_drop_shadow_tables` needs, so the shadow tables would refuse.
- The rag store is the only other store with an FTS5 virtual table, so its fixtures can change
  outcome; the deploy pre-flight is run against a scratch database before any production store is
  touched.

## Design decisions
- A virtual statement is recognized by its module (`USING fts5(`); FTS5 entries carry the normalized
  statement text as their shape, while extension-backed virtual tables keep the name-only marker.
- Normalization reuses `_normalize_ddl` (line 85), so formatting differences do not change the
  comparison result.

## Alternatives considered
- Compare every virtual table through `PRAGMA`: rejected, because it requires loading the extension
  module in a leaf module (Plan Design decision).

## Implementation
### Target file
`scripts/shared/schema_fingerprint.py`

### Procedure
- Extend `_strip_virtual_statements` (line 129) to return, for FTS5 statements, the normalized
  statement text alongside the base name; extension-backed statements keep only the name.
- In `expected_fingerprint` (line 321), build the FTS5 entry from that normalized text instead of
  the empty marker from `_name_only`.
- In `_raise_first_difference` (line 339), limit the name-only skip (line 370) to
  extension-backed entries, so an FTS5 entry compares its text against the live statement.
- Use `definition` as the refusal part label for an FTS5 entry, so the message reads
  `mdq.sqlite.chunks_fts: definition differ from the canonical schema` rather than reporting a
  statement text as a column difference.
- Expose the normalization as the public `normalize_ddl` so `scripts/shared/mdq_schema.py` (row 19)
  hashes the same text the comparison uses.
- `_is_name_only` (line 232) is changed as recorded in Assumptions; `_name_only_names` (line 243)
  and `_drop_shadow_tables` (line 248) are unchanged, so the shadow-table omission is unchanged.

### Method
- The live side already records the stored statement text for a virtual table, so the comparison is
  normalized-text equality between the canonical statement and the stored statement.
- The module docstring (normalization at lines 12-15, the virtual-table split at lines 17-27) is
  updated to state the split: FTS5 by normalized text, extension-backed virtual tables by name.

### Details
- A plain table named `chunks_fts` produces a real entry with columns, so it no longer matches an
  FTS5 entry that carries statement text (AC-1).
- Trigger bodies are unaffected: the existing `_triggers` comparison already compares normalized SQL
  for non-virtual tables.

### Companion test files
- `tests/shared/test_schema_fingerprint.py`
  - Procedure: split `test_rag_virtual_bases_are_name_only` (now
    `test_rag_fts5_base_carries_text_and_vec0_stays_name_only`,
    `tests/shared/test_schema_fingerprint.py:179`) so `chunks_fts` is asserted through the text
    comparison and `chunks_vec` stays name-only; add the plain-table case
    (`tests/shared/test_schema_fingerprint.py:199`) and the tokenizer, column, option, and
    punctuation-spacing drift cases (`TestFts5DefinitionDriftRefusals`,
    `tests/shared/test_schema_fingerprint.py:380`).
    `tests/shared/test_schema_fingerprint.py:110` (`test_virtual_tables_satisfied_by_name_without_extension`,
    renamed `test_virtual_bases_are_satisfied_without_extension`) is a characterization test of the old
    name-only decision; under REQ-001 the plain stand-in table becomes a refusal, so it is updated to
    create the FTS5 base from the canonical definition text and keep a stand-in table for the
    extension-backed base.
  - Validation: `uv run pytest tests/shared/test_schema_fingerprint.py` — a plain table named
    `chunks_fts` is refused and `vec0` stays name-only.

## Compatibility considerations
- Consumers are `scripts/mcp_servers/mdq/db_schema.py`, the `scripts/db/` schema entry points,
  `scripts/eventbus/schema.py`, and `deploy/init_db.sh`; only the rag store has an FTS5 virtual table,
  so its previously accepted shape can now be refused (Plan Risk).
- `tests/rag/test_fts_sync.py` builds its own FTS5 schema and does not call the fingerprint, so it is
  unaffected.

## Security considerations
- N/A: comparison logic only; refusal messages continue to quote schema structure and never row
  content.

## Rollback considerations
- Reverting restores the name-only treatment; a database that was refused under the new comparison is
  accepted again, so no data change is involved. A store that was recreated in the meantime is not
  restored by the revert.

## Validation plan
- `uv run pytest tests/shared/test_schema_fingerprint.py`
- Scratch rag pre-flight: apply the canonical rag DDL to a scratch database and run the gate; never
  against a database under `/opt/llm/`.
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- A plain table named `chunks_fts` and a drifted FTS5 definition are refused with the
  archive-and-recreate message; `vec0` and the shadow-table omission behave as before (AC-2).

## Out of Scope
- The mdq readiness probe and the health vocabulary (row 4); the canonical DDL text itself (row 19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-120328 | 20261129-120328 | Phase 2 Implemented as recorded in Assumptions: FTS5 entries carry the normalized statement text as their shape, extension-backed modules keep the name-only marker. Normalization additionally drops the `if not exists` clause, the trailing statement separator, and punctuation-adjacent spacing, and `_is_name_only` excludes the definition slot (range(2, 6)) so an FTS5 entry is still a marker for `_name_only_names` and the shadow-table omission. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-120328 | 20261129-120328 | Companion `tests/shared/test_schema_fingerprint.py` Companion `tests/shared/test_schema_fingerprint.py`. Test classification (templates/execution-status.md has no section for it, so it is recorded here): new behavior - FTS5 text comparison (line 179), plain-table refusal (199), tokenizer/column/option/punctuation-spacing drift refusals (TestFts5DefinitionDriftRefusals, 380). Characterization test updated, not preserved: the stdlib-only stand-in case at line 110 asserted the old name-only decision, and under REQ-001 a plain table named `chunks_fts` is a refusal, so it now creates the FTS5 base from the canonical definition text and keeps a stand-in table only for `vec0`. check_test_taxonomy reports no finding. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-120328 | 20261129-120328 | Scratch rag pre-flight included Fast gates pass (module size, docstrings, taxonomy, bandit, ast-grep, ruff); mypy clean, lint-imports kept. Scratch rag pre-flight (/tmp/opencode/preflight_rag.py, never a database under /opt/llm/): baseline accept, punctuation-only spacing accept, plain stand-in `chunks_fts` refuse, tokenizer drift refuse. Targeted tests tests/shared tests/db tests/rag tests/deploy tests/eventbus: 3780 passed. The `tests/db/test_schema_validation_per_database.py::TestCleanBaseline::test_baseline_passes[mdq]` failure seen before the normalization fix is resolved by it. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261129-120328 | 20261129-120328 | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` (row 17) N/A: docs task-scope mapping handled by the plan's doc procedure (row 17). |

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
- **Requirement ID**: REQ-001 (readiness and the fingerprint compare the stored FTS5 definition)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `scripts/shared/schema_fingerprint.py`, `tests/shared/test_schema_fingerprint.py`