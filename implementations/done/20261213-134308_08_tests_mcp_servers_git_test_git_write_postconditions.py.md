## Goal

Follow the move through `tests/mcp_servers/git/test_git_write_postconditions.py`: read `PostconditionResult`
from `scripts/mcp_servers/git/write_reconciliation.py` and repoint the one `query_remote_ref_shas` patch
target, while leaving the `patch.object(write_protection_pipeline, "reconcile_write")` spy untouched because
it patches the caller's own attribute (REQ-006: test-side follow-through; AC-2, AC-5).

## Scope
**Release unit**: extraction-and-follow

- In scope: the import line at `:43` and the patch string at `:610`.
- Out of scope: every case body — `TestPullPostcondition` and `TestPushPostcondition` (including
  `test_fails_when_the_remote_ref_differs_from_local_head`, the AC-5 mutation probe) keep their names and
  assertions; the spy block at `:658-687` stays byte-identical.

## Assumptions

- Anchors verified at HEAD `5500478af`: `:43` is
  `from mcp_servers.git.repository_state import PostconditionResult, RepositoryState`; the patch string
  `mcp_servers.git.repository_state.query_remote_ref_shas` sits at `:610`; the spy at `:681` is
  `patch.object(write_protection_pipeline, "reconcile_write", spy_reconcile)` inside the reconcile-before-
  release order assertion at `:658-687`.
- The pipeline's rewiring (document `_04`) turns this module's `reconcile_write` global into the imported
  name from `write_reconciliation`, which is why the module-object spy keeps intercepting with no edit
  (Plan row-8 evidence).

## Design decisions

- `RepositoryState` stays imported from `mcp_servers.git.repository_state` (it stays there, REQ-002); only
  `PostconditionResult` moves to `mcp_servers.git.write_reconciliation` in the same import-block shape.

## Alternatives considered

- Switching the spy to `patch.object(write_reconciliation, "reconcile_write", ...)`: rejected — it would test
  a different interception point (the definition instead of the call the pipeline makes) and weaken the
  order assertion the case exists for (row-8's explicit "leave untouched").

## Implementation
### Target file
`tests/mcp_servers/git/test_git_write_postconditions.py`

### Procedure
1. Split `:43`: `from mcp_servers.git.repository_state import RepositoryState` plus
   `from mcp_servers.git.write_reconciliation import PostconditionResult` (alphabetical within the
   `mcp_servers.git` group).
2. Repoint the string at `:610` to `mcp_servers.git.write_reconciliation.query_remote_ref_shas`, keeping its
   `return_value` answer unchanged.
3. Leave `:658-687` and every other line untouched.

### Method
- Mechanical two-site edit; the existing cases validate the rewiring, and the AC-5 mutation check (Plan
  Phase 5) re-proves the moved decision is still covered through this file.

### Details
- The spy asserts that reconciliation completes before the per-repository lock releases; its recorded call
  list (`spy_reconcile`) is compared against pipeline behavior, which document `_04` guarantees unchanged.

## Compatibility considerations

- `N/A: ADR-012 Stage 7 rows cite this file's cases; names and verdicts unchanged (Affected areas row).`

## Security considerations

- `N/A: no postcondition assertion is weakened; the mismatch and gap verdict pins stay byte-identical.`

## Rollback considerations

- `N/A: revert the commit` (unit `extraction-and-follow`: revert with the Phase 2 members together).

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q`: unchanged pass count (AC-2).
- `uv run python tools/check_mock_patch_targets.py`: no finding for `query_remote_ref_shas`, and the
  `patch.object` spy needs no dismissal because it names the caller module (AC-7).
- Mutation check (Plan Phase 5): relaxing `_reconcile_push` makes
  `TestPushPostcondition::test_fails_when_the_remote_ref_differs_from_local_head` fail, then reverts (AC-5).

## Completion criteria

- The file imports `PostconditionResult` from the new module, the `:610` target names the new module, the spy
  block is byte-identical, and all cases pass with unchanged names.

## Out of Scope

- Editing the spy, the pipeline order assertion, or any case body (REQ-006 invariant).
- The other test modules (`_06`, `_10`, `_11`) and the companions of `_03`/`_04`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the import at `:43` and repoint the patch string at `:610` | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 import split and target at 610 repointed, spy block untouched |
| 2 | No new tests: the moved-component cases stay in this file | N/A | — | — | AC-2, AC-5 AC-2 AC-5 no new tests, moved cases stay in this file |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the mock-patch gate | Completed | 20261213-190030 | 20261213-190030 | AC-7 AC-7 pass, 23 passed, AC-5 mutation check caught |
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
- **Related target files**: `tests/mcp_servers/git/test_git_write_postconditions.py`
