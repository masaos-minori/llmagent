## Goal

Follow the move through `tests/mcp_servers/git/test_repository_state.py`: import the moved names from
`scripts/mcp_servers/git/write_reconciliation.py`, repoint the 3 `query_remote_ref_shas` patch targets and the
3 `subprocess.run` patch targets, and repoint the 5 function-level imports of the URL helpers — with no case
renamed, deleted, or re-parametrized (REQ-006: every test-side reference follows the moved name; AC-2).

## Scope
**Release unit**: extraction-and-follow

- In scope: imports and `patch()` target strings only, at the verified anchors listed in Details.
- Out of scope: the moved component's cases themselves (they stay in this file: `TestRemoteQueryShape`
  `:1521`, `TestPostconditionEvidenceGaps` `:1260`, `TestPerOperationPostconditions`), and every other test
  row (`_08`, `_10`, `_11`) or companion (`_03`/`_04` documents carry `test_format_output.py` and
  `test_git_service_dispatch.py`).

## Assumptions

- Anchors verified at HEAD `5500478af` (file 69,015 B).
  The module-level import block at `tests/mcp_servers/git/test_repository_state.py:23-28` imports
  `RepositoryState`, `_is_protected_branch`, `_validate_ref`, `query_remote_ref_shas`, `reconcile_write`; the
  module does not name `PostconditionResult` anywhere, so no import of it is added here.
- This document lands with the Phase 2 documents in the same unit; before they land the module does not
  import, so run the validation only after documents `_01`-`_05` are in.

## Design decisions

- Keep the cases in place rather than extract a new test module: the Plan's UNK-03 resolution (measurement
  showed no size motive, and a new module would add a `tools/check_test_taxonomy.py` subject the landed
  gitreview007 rows do not know about).
- Repoint patch strings to the defining module (`mcp_servers.git.write_reconciliation....`) rather than add
  `# mock-patch-ok:` dismissals: `tools/check_mock_patch_targets.py` (row 41 of `rules/tool-gates.md`) fails
  a stale target, and the repointed string intercepts because the moved code reads its own module global
  (Plan Assumptions).

## Alternatives considered

- Patching `mcp_servers.git.repository_state.reconcile_write` instead (the delegation stays there): rejected —
  the `TestRemoteQueryShape`/evidence-gap cases exercise the query and its subprocess directly, so they must
  target the module where `query_remote_ref_shas` and its `subprocess` import now live (AC-7).

## Implementation
### Target file
`tests/mcp_servers/git/test_repository_state.py`

### Procedure
1. Split the import block at `tests/mcp_servers/git/test_repository_state.py:23-28`: keep `RepositoryState`,
   `_is_protected_branch`, `_validate_ref` from
   `mcp_servers.git.repository_state`; import `query_remote_ref_shas` and `reconcile_write` from
   `mcp_servers.git.write_reconciliation`.
2. Repoint the three string targets `mcp_servers.git.repository_state.query_remote_ref_shas` at `:1366`,
   `:1381`, `:1397` to `mcp_servers.git.write_reconciliation.query_remote_ref_shas`.
3. Repoint the three string targets `mcp_servers.git.repository_state.subprocess.run` at `:1527`, `:1540`,
   `:1555` to `mcp_servers.git.write_reconciliation.subprocess.run`.
4. Repoint the five function-level imports at `:518`, `:525` (`from mcp_servers.git.repository_state import
   _resolve_remote_url`) and `:533`, `:541`, `:549` (`... import _redact_remote_url`) to
   `mcp_servers.git.write_reconciliation`.

### Method
- `skills/python-refactoring` mechanical follow-through: change only import and patch strings, then run the
  module and the gate; `ruff check` confirms no unused import is left.

### Details
- The patched behavior of each case is unchanged: the `return_value=None`/`{}`/`{ref: expected}` answers and the
  `TimeoutExpired`/`CompletedProcess` side effects keep their exact values; only the dotted prefix changes.
  The answers are at `tests/mcp_servers/git/test_repository_state.py:1366-1397`.
  The side effects are at `tests/mcp_servers/git/test_repository_state.py:1527-1555`.
- `TestRemoteQueryShape` cases call `query_remote_ref_shas(...)` directly through the module-level import
  (step 1), so their assertions keep pinning the moved implementation's argv/timeout/parse behavior (REQ-001).

## Compatibility considerations

- `N/A: the module's fixtures and helper factories are untouched; ADR-012 Invariant Matrix cites four classes
  of this file and they all keep their names (Affected areas row).`

## Security considerations

- `N/A: no assertion is weakened; every pinned rejection and gap case keeps its expected verdict.`

## Rollback considerations

- `N/A: revert the commit` (unit `extraction-and-follow`: revert with the Phase 2/3 members together).

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_repository_state.py -q`: unchanged pass count, no case renamed or
  deleted.
- `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` at `581 passed, 0 failed` and
  `uv run python tools/compare_test_baseline.py` at `new failures: 0` (AC-2).
- `uv run python tools/check_mock_patch_targets.py`: no finding for any moved symbol; no `# mock-patch-ok:`
  dismissal added (AC-7). `uv run python tools/check_test_taxonomy.py` clean.

## Completion criteria

- All 11 edit sites carry the `write_reconciliation` name, the file imports nothing moved from
  `repository_state.py` anymore, and the census equals the HEAD baseline exactly.

## Out of Scope

- Renaming or moving any test class or case (REQ-006 invariant), including the evidence-gap and query-shape
  classes.
- The spy site in `tests/mcp_servers/git/test_git_write_postconditions.py` (document `_08`) and the module-object
  patch sites in `tests/mcp_servers/git/test_git_security_compliance.py` (document `_10`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the 11 import/patch sites per Procedure/Details | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 all 11 sites repointed |
| 2 | No new tests: the moved cases stay in this file | N/A | — | — | AC-2 AC-2 no new tests, moved cases stay in this file |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus census, baseline compare, and mock-patch gate | Completed | 20261213-190030 | 20261213-190030 | AC-2, AC-7 AC-2 AC-7 pass, 145 passed, census 581 passed 0 failed, taxonomy clean |
| 4 | No documentation edit in this document: the spec citation removal is document `_12` | N/A | — | — | N/A: docs row has its own document |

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
- **Requirement ID**: REQ-006 (test-side references follow the moved names), REQ-009 (census unchanged, no case renamed or deleted)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `tests/mcp_servers/git/test_repository_state.py`
