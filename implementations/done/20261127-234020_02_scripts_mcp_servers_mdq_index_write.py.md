# Implementation Procedure — scripts/mcp_servers/mdq/index_write.py

## Goal

Make the writer record what it actually read: the source hash computed from file bytes, the
path/mtime fingerprint stored under its own name, and per chunk the pre-truncation section hash,
the truncation flag, and the original and stored character counts (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001 (source hash from bytes), REQ-002 (section hash and truncation metadata).
Acceptance criteria: AC-1, AC-2, AC-4.

## Assumptions
- Full form: this row changes what the production write path persists.
- The new column names are defined by seq 01 in `scripts/mcp_servers/mdq/db_schema.py`; this
  document uses them and does not redefine them.
- The size gate is applied before hashing, so the source hash is computed only for files that
  pass it (the Plan's default for UNK-01).
- `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py` is this row's companion and is
  created by this pass.

## Design decisions
- `doc_id` stays `sha256(str(path))` (line 65): identity is not part of this change, only the
  hash columns.
- The section hash is computed from the full section text before truncation and the stored hash
  from the stored text, so the two values differ exactly when truncation happened.

## Alternatives considered
- Compute the source hash from the stored (possibly truncated) document text: rejected, because
  REQ-001 requires the hash of the source bytes.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_write.py`

### Procedure
- At line 69, keep the path-plus-mtime value but store it as `path_mtime_fingerprint` (new), and
  add `source_content_hash` (new) computed from the bytes that were read.
- In the chunk loop, compute `section_content_hash` (new) before the truncation at lines 87-89,
  keep the stored `content_hash` as the hash of the stored text, and set `is_truncated` (new),
  `original_char_count` (new), and `char_count` from the same read.

### Method
- The insert column lists gain the new columns; the values come from the same read, so no second
  query is added. Correction made during execution: the parsed sections do not retain the source
  bytes, so the writer performs its own single `path.read_bytes()` for `source_content_hash`; the
  original wording ("no second file read") could not hold while REQ-001 requires the hash of the
  source bytes, and `scripts/mcp_servers/mdq/parser.py` is not a row of this Plan.

### Details
- `is_truncated` is 1 when the stored text is shorter than the original section text;
  `original_char_count` equals `char_count` when nothing was truncated.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py` (new)
  - Procedure: real-file tests for the writer — same mtime with different content, mtime
    rollback, deletion, a change after the stored truncation boundary, and the
    section-hash-versus-stored-hash distinction.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py` — the
    stored source hash changes with content at the same mtime, and the two chunk hashes are
    distinct values when truncation occurred.

## Compatibility considerations
- The persisted shape changes, so every fixture that inserts into `documents` or `chunks` moves
  with it; those files are rows of this Plan (seq 11, 13, 14, 15, 16, 21), plus
  `tests/mcp_servers/mdq/test_mdq_service.py`, added by the Plan's 2026-11-28 amendment because its
  `test_stats_counts_exclude_paths_outside_the_authorized_roots` fixture names `content_hash`
  directly and was missing from the Plan's consumer scan.

## Security considerations
- N/A: hashing and character counts only; no path, permission, or redaction behavior changes.

## Rollback considerations
- N/A: revert the commit; the database written by the new writer must be recreated because the
  fingerprint gate refuses the old shape.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- A same-mtime content change and a timestamp rollback produce a different stored source hash
  (AC-1).
- The original section hash and the stored chunk hash are distinct stored values, and the
  truncation flag and both counts are recorded (AC-2).

## Out of Scope
- The refresh skip decision (`scripts/mcp_servers/mdq/indexer.py`, seq 06); transaction
  atomicity (mdqmcp005); FTS5 identity (mdqmcp006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-191304 | 20261128-191304 | files: scripts/mcp_servers/mdq/index_write.py. documents insert writes path_mtime_fingerprint (path plus mtime value kept) and source_content_hash from path.read_bytes(); chunk insert writes section_content_hash (pre-truncation), content_hash (stored text), is_truncated, original_char_count, char_count. Method line corrected during execution: the parsed sections do not retain the source bytes, so the writer does one byte read; no second query added. |
| 2 | Add or update tests per Validation plan | Completed | 20261128-191304 | 20261128-191304 | Companion `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py` (new) companion tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py created: 8 tests - stored source hash equals the hash of the file bytes, same-mtime content change, mtime rollback, deleted file raises FileNotFoundError from the writer read, truncation flag counts and two hashes, untruncated equality, change beyond the stored truncation boundary changes only the section hash. 8 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | fast gates Pass on changed files; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; lint-imports 6 kept; bandit clean on the changed writer; check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings Pass. Targeted run tests/mcp_servers/mdq: 7 failed / 522 passed. The 7 are fixture-driven and attributable to seq 11 (test_mdq_schema_migration.py, 2) and seq 15 (test_index_delete.py, 5), whose fixtures still name content_hash; the error is table documents has no column named content_hash. Baseline at HEAD was 521 passed. Expected intermediate state per Batch mode; the end-of-batch full-suite run remains. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261128-191304 | 20261128-191304 | `docs/22_mcp/mcp_04_04_mdq.md` (seq 18) N/A: docs are seq 18 (docs/22_mcp/mcp_04_04_mdq.md) scope; no doc edited in this cycle. |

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
- **Requirement ID**: REQ-001 (source hash from bytes), REQ-002 (section hash and truncation metadata)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `scripts/mcp_servers/mdq/index_write.py`, `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py`