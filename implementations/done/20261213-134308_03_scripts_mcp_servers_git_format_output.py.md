## Goal

Split the single import block of `scripts/mcp_servers/git/format_output.py` so the formatter reaches the
reconciliation component through its new module: keep `RepositoryState` from `repository_state.py` and read
`reconcile_write`, `_resolve_remote_url`, and `_redact_remote_url` from
`scripts/mcp_servers/git/write_reconciliation.py`, with call arguments and verdict handling unchanged
(REQ-005: callers follow the move; AC-3).

## Scope
**Release unit**: extraction-and-follow

- In scope: one import-block edit in `format_output.py` plus its companion test file
  `tests/mcp_servers/git/test_format_output.py`.
- Out of scope: the moved bodies (documents `_01`, `_02`), the pipeline caller (`_04`), and the other test
  rows (`_06`, `_08`, `_10`, `_11`).

## Assumptions

- The current block at `scripts/mcp_servers/git/format_output.py:42-47` imports `RepositoryState`,
  `_redact_remote_url`, `_resolve_remote_url`, and `reconcile_write` (verified at HEAD `5500478af`),
  so the names resolve after the move without touching the call sites.
  `format_pull` and `format_push` call `reconcile_write`, and `format_push` passes `cfg.query_window(timeout)`.
  The pull call site is `scripts/mcp_servers/git/format_output.py:415`.
  The push call site is `scripts/mcp_servers/git/format_output.py:449-456`.
  The URL helpers are used at `scripts/mcp_servers/git/format_output.py:286-287`.
- This document lands in the same batch as documents `_01`/`_02` (Release unit `extraction-and-follow`):
  between `_02` and this change the package does not import, so validation runs after both.

## Design decisions

- Two import blocks are allowed here because the names genuinely live in two modules now (REQ-005's "one
  import block each" means one block per source module, the pipeline row shows the same shape); keeping a
  compatibility re-export in `repository_state.py` instead was rejected there (document `_02`).

## Alternatives considered

- Importing `RepositoryState` from the new module as well: rejected — `RepositoryState` stays in
  `repository_state.py` (REQ-002) and `write_reconciliation.py` only reads it under `TYPE_CHECKING`; a
  formatter reading it from the leaf would misstate ownership.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`

### Procedure
1. Replace the block at `:42-47`: `from mcp_servers.git.repository_state import (RepositoryState,)` stays;
   add `from mcp_servers.git.write_reconciliation import (_redact_remote_url, _resolve_remote_url,
   reconcile_write,)` after it, inside the `mcp_servers.git` group in alphabetical order.
2. Change nothing else: the `reconcile_write` calls at `:415` and `:449-456` (including the
   `query_timeout=cfg.query_window(timeout)` argument and the `interrupted` omission) and the
   `_resolve_remote_url`/`_redact_remote_url` use at `:286-287` stay byte-identical.

### Method
- Mechanical import rewire; then `uv run ruff check` for unused/unsorted imports and the existing formatter
  cases (`tests/mcp_servers/git/test_format_output.py`, companion below) prove the calls are unchanged.

### Details
- `format_push()` reconciliation-before-response order and its verdict handling (reading
  `PostconditionResult.ok`/`condition`/`outcome` off the returned value) stay; the formatter never names
  `PostconditionResult` itself, so no new import of it is needed here (AC-3's "unchanged verdict handling").
- The allow-list comparison at `:286-287` is the canonical remote-identity check the moved component's
  inline comment defers to ("the canonical identity comparison lives in `format_output.py`") — direction and
  behavior unchanged by this rewiring.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: repoint the two `patch()` string targets `mcp_servers.git.repository_state.query_remote_ref_shas`
    at `:109` and `:845` to `mcp_servers.git.write_reconciliation.query_remote_ref_shas`; no case renamed,
    deleted, or re-parametrized.
  - Validation: `uv run pytest tests/mcp_servers/git/test_format_output.py -q` keeps its pass count and
    `uv run python tools/check_mock_patch_targets.py` reports no finding for this file (AC-7); the module's
    note that `_resolve_remote_url` is reached through the mock repository (`:68`) stays true.

## Compatibility considerations

- ADR-012 Implementation References name `format_push()` (Affected areas row): the symbol and behavior stay,
  only the defining module of the called helper changes; `tools/check_adr_reference.py` and
  `.github/run_cited_adr_tests.py` run in Plan Phase 5.
- `tests/mcp_servers/git/test_git_write_postconditions.py` patches the pipeline's own attribute, not this
  module's — unaffected here (document `_08`).

## Security considerations

- No change to the remote-allow-list gate or URL redaction behavior: the same functions run with the same
  arguments from a different home module (REQ-005 unchanged contract).

## Rollback considerations

- `N/A: revert the commit` (unit `extraction-and-follow`: revert together with `_01`, `_02`, `_04`).

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_format_output.py tests/mcp_servers/git/test_git_write_postconditions.py -q`:
  unchanged pass counts, no new failure (Plan Validation plan).
- `uv run python tools/check_mock_patch_targets.py`: no finding (AC-7).
- Full census `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` at `581 passed, 0 failed` (AC-2) and
  `ruff`/`mypy` clean on the changed file (AC-4).

## Completion criteria

- The four names resolve from their two homes with exactly two import blocks, no call site changed, and the
  file's formatter cases pass with the repointed companion targets.

## Out of Scope

- Any change to call arguments, verdict handling, or the `query_window` computation
  (`scripts/mcp_servers/git/git_models.py`, reference file only).
- The pipeline rewiring (`_04`) and the other test modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the import block per Procedure/Details | Completed | 20261213-190030 | 20261213-190030 | REQ-005 REQ-005 import split, call sites byte-identical |
| 2 | Repoint the 2 patch targets in the companion `tests/mcp_servers/git/test_format_output.py` | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 companion targets at 109 and 845 repointed, 64 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the mock-patch gate | Completed | 20261213-190030 | 20261213-190030 | AC-2, AC-7 AC-2 AC-7 pass, mock-patch gate reports no finding |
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
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `tests/mcp_servers/git/test_format_output.py`
