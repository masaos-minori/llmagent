# Implementation Procedure — scripts/mcp_servers/mdq/index_delete.py

## Goal

Delete `index_state` by the exact canonical key and stop committing inside the helper, so a file
operation commits once under its caller (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-003. Acceptance criterion: AC-2.

## Assumptions
- Full form: this row changes key semantics for existing `index_state` rows and the helper's
  transaction behavior.
- The canonical key string is `mtime:{path}` as produced by `scripts/mcp_servers/mdq/indexer.py` (line 499)
  in `_refresh_changed_file()`; the helper uses the same string the writer stores, so no key-format
  change is introduced (the Plan's Assumptions). Corrected 20261129: the plan cites `scripts/mcp_servers/mdq/indexer.py`
  (line 316), which is a warning in `_validated_indexable_path()` and not the key construction; the key is
  built at `scripts/mcp_servers/mdq/indexer.py` (line 499) in the incremental path and at 161 in the forced
  path. The key construction was at 496 before row 3's postcondition docstring shifted the function down.
- The FTS5 effect stays inside the caller's transaction: the `chunks_ad` trigger fires on the
  `chunks` statements (line 27 comment), so no separate FTS handling is added.
- `tests/mcp_servers/mdq/test_index_delete.py` is this row's companion.

## Design decisions
- `key = ?` replaces the prefix `LIKE`: a prefix match is not the intended identity, and escaping
  `%` and `_` in the pattern would keep the over-match risk for shared filenames.
- The helper executes statements only; the caller owns the transaction and the commit.

## Alternatives considered
- Escape `%` and `_` in the `LIKE` pattern: rejected by the Plan, because the over-match on a
  shared prefix remains.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_delete.py`

### Procedure
- Replace the `LIKE` delete at line 31 with `DELETE FROM index_state WHERE key = ?` and bind the
  canonical `mtime:{path}` string.
- Remove `conn.commit()` (line 34).

### Method
- The key is built from the same path string the writer stores, so existing rows keep the same form
  and no row rewrite is needed.

### Details
- The `chunks` and `documents` deletes stay in the same statement sequence, so the trigger effect
  remains inside the caller's transaction.

### Companion test files
- `tests/mcp_servers/mdq/test_index_delete.py`
  - Procedure: flip the shared-prefix characterization case to the exact key — deleting `a.md`
    leaves `a.md.bak` state — and move the helper-commit pin from the helper's own commit to
    caller-owned behavior; add the `%` and `_` filename cases against the exact key.
    (Corrected 20261129: the plan cites 181-206 and 209; the classes were at 183 and 211 before the
    change. Applied 20261129, and the file is now 290 lines: the exact-key class
    `TestIndexStateUsesTheExactCanonicalKey` (185-280) holds the flipped case at 190-209 and the
    `%` and `_` cases at 210-225 and 227-245, and the caller-owned transaction case is
    `TestCallerOwnsTheTransaction` (247-278). The two pre-change class names no longer exist in the
    source, so this bullet records the post-change names; see Execution Status.)
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_index_delete.py` — the shared-prefix row
    survives the delete of the shorter path (AC-2).

## Compatibility considerations
- Key semantics change for existing `index_state` rows written by the prefix path; the Plan's Risk
  records that the same writer line produces the key, so existing rows keep the form, with the
  derived-store recreation path as the fallback.

## Security considerations
- N/A: key matching only; the path is already allowlist-checked by the caller.

## Rollback considerations
- N/A: revert the commit; the helper only works with a caller that commits, so rollback is together
  with this Plan's row 3.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_index_state_consistency.py tests/mcp_servers/mdq/test_index_delete.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- Deleting `a.md` cannot delete `a.md.bak` state (AC-2), and the helper contains no commit.

## Out of Scope
- Directory-deletion transaction shape (the Plan's UNK-01, kept as structured partial success);
  the caller's transaction ownership (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-074316 | 20261129-074316 | Completed 20261129: LIKE prefix delete replaced by key = ? with the canonical mtime key; conn.commit() removed. Citation corrected: the key is built at `scripts/mcp_servers/mdq/indexer.py` (499); the plan's citation (316) is a warning in `_validated_indexable_path()`. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-100316 | 20261129-100316 | Characterization flip: the shared-prefix, % and _ cases now pin the exact key, and the helper-commit pin moved to caller-owned behavior (TestCallerOwnsTheTransaction, 247-278). Test classification recorded here because templates/execution-status.md has no section for it. Targeted run: 12 passed 20261129. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100813 | 20261129-100813 | Fast gates pass 20261129. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py: pass for this document after the citation was corrected to `scripts/mcp_servers/mdq/indexer.py` (499) and the flipped symbols are named by their post-change names. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs task-scope mapping handled by the plan's doc procedure (row 13, `docs/22_mcp/mcp_04_04_mdq.md`). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
|  | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001 (no commit inside the helper), REQ-003 (exact canonical key)
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `scripts/mcp_servers/mdq/index_delete.py`, `tests/mcp_servers/mdq/test_index_delete.py`