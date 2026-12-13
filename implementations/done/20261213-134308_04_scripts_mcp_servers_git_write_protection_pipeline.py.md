## Goal

Rewire `scripts/mcp_servers/git/write_protection_pipeline.py` so the Stage 6 timeout branch and the Stage 7
reach the reconciliation component through its new module: keep `RepositoryState` from `repository_state.py`
and read `reconcile_write` from `scripts/mcp_servers/git/write_reconciliation.py`, with the Stage 6 timeout
call keeping `interrupted=True` and every other argument unchanged (REQ-005: caller rewiring; AC-3).

## Scope
**Release unit**: extraction-and-follow

- In scope: one import-block edit in `write_protection_pipeline.py` plus its companion test file
  `tests/mcp_servers/git/test_git_service_dispatch.py`.
- Out of scope: the moved bodies (`_01`, `_02`), the formatter (`_03`), `errors.py` (`_05`), and the other
  test rows (`_06`, `_08`, `_10`, `_11`).

## Assumptions

- The current line `scripts/mcp_servers/git/write_protection_pipeline.py:29` is
  `from mcp_servers.git.repository_state import RepositoryState, reconcile_write` (verified at HEAD
  `5500478af`). The Stage 6 timeout branch calls `reconcile_write(..., interrupted=True)` inside the
  per-repository lock. `reconcile_write` is the call site at
  `scripts/mcp_servers/git/write_protection_pipeline.py:261`, and no other call of it exists in this file.
- The file's other imports, from `mcp_servers.git.errors`, are untouched by this Plan (REQ-007 keeps the
  errors vocabulary in place). `GitServiceError`, `Rejection`, and `TerminationResult` are inside
  `scripts/mcp_servers/git/write_protection_pipeline.py:23-28`.

## Design decisions

- Keep the split minimal: only the `reconcile_write` name changes homes; the pipeline keeps importing
  `RepositoryState` from `repository_state.py` because the snapshot type it passes stays there (REQ-002).

## Alternatives considered

- Keeping a compatibility alias `from mcp_servers.git.repository_state import reconcile_write`: rejected —
  `repository_state.py` no longer defines or re-exports the name (document `_02`), and an alias would keep
  `tools/check_mock_patch_targets.py` blind to the real definition home.

## Implementation
### Target file
`scripts/mcp_servers/git/write_protection_pipeline.py`

### Procedure
1. Replace `:29` with `from mcp_servers.git.repository_state import RepositoryState` and add
   `from mcp_servers.git.write_reconciliation import reconcile_write` after it, inside the
   `mcp_servers.git` group in alphabetical order.
2. Change nothing else: the Stage 6 timeout call keeps `interrupted=True` and every other argument, and the
   verdict handling (reading the returned `PostconditionResult` fields off the pipeline result) stays.

### Method
- Mechanical import rewire; `ruff check` for import hygiene, and the existing dispatch/postcondition cases
  (companion below plus `tests/mcp_servers/git/test_git_write_postconditions.py`, document `_08`) prove the
  call is unchanged.

### Details
- The pipeline never names `PostconditionResult` itself (it consumes the verdict object), so no import of it
  is added here; the reconcile-before-lock-release order the pipeline guarantees is untouched (REQ-005).
- The spy case `tests/mcp_servers/git/test_git_write_postconditions.py:658-687` patches this module's own
  attribute `write_protection_pipeline.reconcile_write` — after the rewiring that attribute is the imported
  name from the new module, so the spy keeps intercepting without any edit (document `_08` records this).

### Companion test files
- `tests/mcp_servers/git/test_git_service_dispatch.py`
  - Procedure: split the import at `:41` so `PostconditionResult` is read from
    `mcp_servers.git.write_reconciliation` while `RepositoryState` stays from `mcp_servers.git.repository_state`;
    repoint the `patch()` string target `mcp_servers.git.repository_state.query_remote_ref_shas` at `:1585`
    to `mcp_servers.git.write_reconciliation.query_remote_ref_shas`.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py -q` keeps its pass count
    and `uv run python tools/check_mock_patch_targets.py` reports no finding for this file (AC-7).

## Compatibility considerations

- ADR-012 Implementation References name `WriteProtectionPipeline.run()` (Affected areas row): the method and
  its behavior stay; `tools/check_adr_reference.py` runs in Plan Phase 5.
- `scripts/mcp_servers/git/git_service.py` supplies `query_timeout` to the pipeline (`:145`, `:192`, `:367`,
  `:401`) and imports `RepositoryState` only — untouched (Plan Reference Files).

## Security considerations

- The per-repository lock scope and the bounded-timeout path are untouched: the same bounded query runs, now
  defined in the leaf module, with the same timeout argument the config window computes (REQ-005).

## Rollback considerations

- `N/A: revert the commit` (unit `extraction-and-follow`: revert together with `_01`, `_02`, `_03`).

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py tests/mcp_servers/git/test_git_service_dispatch.py -q`:
  unchanged pass counts, no new failure (Plan Validation plan).
- `uv run python tools/check_mock_patch_targets.py`: no finding (AC-7).
- Full census `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` at `581 passed, 0 failed` (AC-2) and
  `ruff`/`mypy` clean on the changed file (AC-4).

## Completion criteria

- The file imports `RepositoryState` from `repository_state.py` and `reconcile_write` from
  `write_reconciliation.py` with no other diff, the Stage 6 timeout call still passes `interrupted=True`,
  and the companion's dispatch cases pass with the repointed target.

## Out of Scope

- Any change to the 9-stage pipeline order, the lock handling, or the timeout termination sequence.
- The `patch.object(write_protection_pipeline, "reconcile_write")` spy in `test_git_write_postconditions.py`
  — it stays untouched (document `_08`), and no `# mock-patch-ok:` dismissal is added anywhere (AC-7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the import line at `:29` per Procedure/Details | Completed | 20261213-190030 | 20261213-190030 | REQ-005 REQ-005 import split, Stage 6 timeout call keeps interrupted=True |
| 2 | Repoint the import and the 1 patch target in the companion `tests/mcp_servers/git/test_git_service_dispatch.py` | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 companion import split and target at 1584 repointed, 105 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the mock-patch gate | Completed | 20261213-190030 | 20261213-190030 | AC-2, AC-7 AC-2 AC-7 pass |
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
- **Requirement ID**: REQ-005 (caller import rewiring with unchanged calls), REQ-006 (test-side follow-through via the companion)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`
