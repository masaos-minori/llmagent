# Implementation Procedure — scripts/mcp_servers/mdq/indexer.py

## Goal

Refresh decides skip or re-index from current mtime, size, and source hash, not from the stored
mtime alone (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirement: REQ-003 (three-factor refresh decision). Acceptance criterion: AC-1.

## Assumptions
- Full form: this row changes the refresh decision, which is observable through the tool result.
- The per-file DTO, the status vocabulary, and the post-commit rule are defined by the archived
  mdqmcp003 plan; this row changes only the skip decision and does not redefine them.
- The source hash is produced by the writer path described in seq 02.
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` is this row's companion.

## Design decisions
- The `index_state` key stays `mtime:{path}` (line 507 at HEAD, not 316 as first written); the
  decision at line 516 at HEAD (not 318 as first written) adds the size and the stored source hash to
  the comparison, so a same-mtime content change re-indexes.
- The comparison reads the stored `documents` row for the path, so no new table or key is added.
- The source hash is computed through one shared definition, `compute_source_content_hash()` in
  `scripts/mcp_servers/mdq/index_write.py` (seq 02's file, added during execution), so the writer and
  the refresh reader cannot drift apart. The import indexer → index_write already existed.

## Alternatives considered
- Store a combined fingerprint in `index_state` instead of comparing the stored row: rejected,
  because the stored row already holds the three values and a second copy would drift.

## Implementation
### Target file
`scripts/mcp_servers/mdq/indexer.py`

### Procedure
- At line 318, extend the skip test from the stored mtime alone to current mtime, size, and the
  stored `source_content_hash` (new).
- Keep the post-commit update of `index_state` and `current_state` unchanged.

### Method
- The stored row is fetched once per file before the decision; when the row is absent the file is
  re-indexed, which also closes the missing-state gap for a file that was deleted and recreated.

### Details
- A timestamp rollback is detected because the current mtime no longer equals the stored value; a
  same-mtime content change is detected through the source hash.
- Recorded during execution: the new helper put `indexer.py` at 25380 B, above the 24576 B
  module-size gate (HEAD was 24135 B). With the owner's approval the three recorded-state reads
  (`load_index_state()`, `is_stale_index_key()`, `stored_document_snapshot()`) were moved verbatim
  to the new module `scripts/mcp_servers/mdq/index_state.py`, which leaves `indexer.py` at 24082 B
  and the new module at 100% coverage. The three functions call nothing in `indexer`, so the move
  does not create an import cycle; the names became public because they cross a module boundary and
  no test referenced them. The Plan's frozen table is not amended: the Plan is archived under
  `plans/done/` and `amend_plan.py` refuses an archived Plan, so the new file is recorded here.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
  - Procedure: move the mtime-only skip characterization onto the three-factor decision and add the
    same-mtime content change and rollback cases; `test_failed_reindex_does_not_record_the_new_mtime`
    (line 400 at HEAD, not 357 as first written) stays as the post-commit characterization.
  - Recorded during execution: the three new cases are the same-mtime content change, the timestamp
    rollback, and the missing-`documents`-row case, plus the plain unchanged skip, in
    `TestRefreshIncrementalBranches`. The comment inside the post-commit test said the refresh
    "compares mtimes only"; that wording is now wrong and was corrected, and the forced newer
    timestamp is kept so the decision reaches the failing re-index regardless of filesystem
    granularity. 43 passed.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` — a
    same-mtime content change is re-indexed.

## Compatibility considerations
- `index_scan.py` is a reference file only: discovery stays free of hashing and database access, so
  the scan path is unaffected.

## Security considerations
- N/A: the path is already allowlist-checked before the refresh decision.

## Rollback considerations
- N/A: revert the commit; the decision depends on the seq 01 columns.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- A same-mtime content change and a timestamp rollback both cause a re-index (AC-1), and the skip
  decision is no longer mtime-only.

## Out of Scope
- The writer hash computation (seq 02); transaction atomicity (mdqmcp005); the per-file DTO
  statuses defined by the archived mdqmcp003 plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-214625 | 20261128-214625 | files: scripts/mcp_servers/mdq/indexer.py. _refresh_changed_file() skips only when the recorded mtime, the current size, and the stored source_content_hash all match, and re-indexes when the documents row is absent. Added _stored_document_snapshot(). Citations corrected: 316->507, 318->516. Also added compute_source_content_hash() in scripts/mcp_servers/mdq/index_write.py (seq 02's target file, in the Plan table) as the single definition used by the writer and the refresh comparison. Path C split with owner approval: the added helper put indexer.py above the 24576 B gate (25380 B), so load_index_state(), is_stale_index_key(), and stored_document_snapshot() moved verbatim to the new module scripts/mcp_servers/mdq/index_state.py; indexer.py is 24082 B. Call sites in indexer.py now import the three names from the new module. The new file is outside the Plan's frozen table and the Plan is archived, so it is recorded in Implementation > Details instead of a table row. |
| 2 | Add or update tests per Validation plan | Completed | 20261128-200507 | 20261128-200507 | Companion `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` companion tests/mcp_servers/mdq/test_mdq_incremental_refresh.py: added the same-mtime content change, timestamp rollback, missing-documents-row, and unchanged-skip cases in TestRefreshIncrementalBranches; the post-commit characterization keeps its expectation and its stale 'compares mtimes only' comment was corrected. Citation corrected: 357->400. 43 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | gates Pass on changed files; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; lint-imports 6 kept; bandit clean on both modules; check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_metadata_field_policy Pass; run_validation_gates.py fast mode all Pass. Targeted run tests/mcp_servers/mdq: 7 failed / 543 passed; the 7 failures are the seq 11 (2) and seq 15 (5) fixture-drift state, unchanged from before this cycle. Baseline at HEAD was 521 passed. stale_detector on this procedure: not stale. Gate finding and resolution: check_module_size reported indexer.py as a new violation (25380 B > 24576 B), which is what triggered the approved split; after the split the gate is clean and tests/tools/test_check_module_size.py passes (22 passed). Re-run after the split: ruff format/check clean, mypy Success on 639 source files, compileall clean, check_docstrings Pass on the new module header, lint-imports 6 kept, bandit clean, check_test_taxonomy/check_mock_patch_targets/generate_reference_table --check Pass, run_validation_gates.py all Pass. Targeted mdq suite 551 passed. End-of-batch full suite 16463 passed / 4 skipped / 0 failed, diff coverage 100% (78 changed lines, index_state.py included). End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261128-200507 | 20261128-200507 | `docs/22_mcp/mcp_04_04_mdq.md` (seq 18) N/A: docs are seq 18, 19, 20 scope; no doc edited in this cycle. docs/22_mcp/mcp_04_04_mdq.md describes the stale reporting guard, not the refresh skip decision, so nothing in it is affected by this change. |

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
- **Requirement ID**: REQ-003 (refresh decides from mtime, size, and source hash)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `scripts/mcp_servers/mdq/indexer.py`, `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`