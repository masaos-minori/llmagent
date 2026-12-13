## Goal

Create the new leaf module that receives the ten moved symbols of the write-reconciliation
component (`reconcile_write`, `_reconcile_pull`, `_reconcile_push`, `query_remote_ref_shas`,
`_resolve_remote_url`, `_redact_remote_url`, `PostconditionResult`, `_postcondition_passed`,
`_evidence_gap`, `_evidence_contradiction`) moved verbatim from `scripts/mcp_servers/git/repository_state.py`
(REQ-001: the component owns its module), so that `repository_state.py` falls under the size gate
(REQ-004) and every runtime import in `mcp_servers.git` points one way (REQ-003: no cycle).

## Scope
**Release unit**: extraction-and-follow

- In scope: creating `scripts/mcp_servers/git/write_reconciliation.py` with the moved blocks, its module
  docstring, its import block, and `__all__`.
- Out of scope: trimming the origin module (document `20261213-134308_02`), rewiring the two production
  callers (`_03`, `_04`), the `errors.py` docstring (`_05`), and every test-side or documentation row
  (`_06`, `_08`, `_10`, `_11`, `_12`).

## Assumptions

- The module name `write_reconciliation.py` is adopted per the Plan's UNK-02 resolution; re-check before
  the implementation cycle that no newer gitreview row claims it (Plan Risk row).
- `wip/gitreview003-local-landing:scripts/mcp_servers/git/write_reconciliation.py` and
  `implementations/done/20261211-095110_20_scripts_mcp_servers_git_write_reconciliation.py.md` are shape
  references only, never a merge source: that shape moved the bounded-termination primitives and a differently
  named push reconciler, and this module receives the ten symbols of Plan REQ-001.
- Measurements verified at HEAD `5500478af`: trio 5,281 B, query helpers 1,650 B, verdict vocabulary and
  evidence helpers 2,405 B, move total 9,336 B; expected new-module size about 10.5 KB including its
  docstring and imports, against the 16,000 B target of AC-1.

## Design decisions

- Leaf placement: `repository_state.py`, `format_output.py`, and `write_protection_pipeline.py` import from
  this module (`write_reconciliation` (new)); this module imports at runtime only `scripts/mcp_servers/git/errors.py` (`Rejection`),
  `scripts/shared/write_outcome.py` (`CONFIRMED_NOT_APPLIED`, `OUTCOME_UNKNOWN`, `WriteOutcome`), and
  `scripts/mcp_servers/git/git_ref_validation.py` (`normalize_branch_name`), plus stdlib `re`, `subprocess`,
  `dataclasses.dataclass`, and third-party `git` for the `git.Repo` annotation on the moved `_resolve_remote_url`.
  It reads `RepositoryState` only under `if TYPE_CHECKING:`, the pattern at
  `scripts/mcp_servers/audit.py:45` (REQ-003).
- `__all__` exports exactly `reconcile_write`, `query_remote_ref_shas`, `PostconditionResult` — the three
  names `repository_state.py.__all__` currently exports that move; underscore-prefixed helpers are not
  exported (REQ-001).
- `_reconcile_push` calls `normalize_branch_name` directly: the private wrapper `_normalize_branch_name`
  stays in `repository_state.py` per REQ-002 (the guards and the `git_checkout` branch use it), and a
  runtime import of it would recreate the cycle this Plan exists to remove.
- `_capture_merge_in_progress`, `_capture_rebase_in_progress`, and `_query_or_default` do not move: their
  only callers are `RepositoryState.snapshot()` and the guards, and `query_remote_ref_shas()` never uses it.
  The guard call sites are `scripts/mcp_servers/git/repository_state.py:141-142`,
  and the origin module has 12 `_query_or_default` call sites.

## Alternatives considered

- Issue `UNK-01` option (a) (keep everything in one file): rejected — `repository_state.py` is 32,618 B
  against `DEFAULT_LIMIT = 32768` (`tools/check_module_size.py:43`), so the gate pressure this Plan exists
  to relieve stays.
- Issue `UNK-01` option (b) (trio plus query helpers only): rejected with measured leftovers — it leaves
  `PostconditionResult` and the evidence helpers in `repository_state.py` while `verify_postcondition()`
  calls `reconcile_write` (`:288`) and `reconcile_write` builds the verdict vocabulary (`:545`, `:547`), a
  bidirectional runtime import cycle invisible to `lint-imports` (10 package-level contracts, none inside
  `mcp_servers.git`). Option (a) measures 27,337 B and option (b) 25,243 B leftovers; adopted option (c)
  minus the snapshot helpers.
- Adding an import-linter contract for the new direction: rejected per the Plan's frozen constraint
  (`MUST NOT add an import-linter contract`); the invariant is held by the import direction and the
  import-order smoke run in Phase 5.

## Implementation
### Target file
`scripts/mcp_servers/git/write_reconciliation.py` (new)

### Procedure
1. Create the file with the package's module shape: `#!/usr/bin/env python3`, a module docstring naming the
   file path, the component it owns (the one write-reconciliation component, REQ-001), and the leaf reason
   (the size and cycle facts recorded in the Plan's `Design`), mirroring the docstring density of the
   sibling modules.
2. Write the import block: `from __future__ import annotations`; stdlib `re`, `subprocess`, and
   `dataclasses.dataclass`; then third-party `git`, needed for the `git.Repo` annotation on the moved
   `_resolve_remote_url`; then the package imports `from shared.write_outcome import CONFIRMED_NOT_APPLIED,
   OUTCOME_UNKNOWN, WriteOutcome`, `from mcp_servers.git.errors import Rejection`, and
   `from mcp_servers.git.git_ref_validation import normalize_branch_name`; then `if TYPE_CHECKING: from
   mcp_servers.git.repository_state import RepositoryState`.
   The `# nosec B404` rationale comment travels from `scripts/mcp_servers/git/repository_state.py:21`,
   reworded to this module.
3. Move the ten blocks verbatim in this order: `PostconditionResult` (origin `:385`, with its `rejection`
   property), `_postcondition_passed` (`:435`), `_evidence_gap` (`:440`), `_evidence_contradiction` (`:454`),
   `query_remote_ref_shas` (`:491`), `reconcile_write` (`:522`), `_reconcile_pull` (`:557`), `_reconcile_push`
   (`:591`), `_resolve_remote_url` (`:743`), `_redact_remote_url` (`:751`).
4. Add `__all__ = ["PostconditionResult", "query_remote_ref_shas", "reconcile_write"]` after the dataclass,
   following the package's placement of `__all__`.

### Method
- Route through `skills/python-refactoring` (module split): characterization is already pinned by the
  green moved-component cases (Plan Tests section), so copy each block from the origin file byte-for-byte
  and re-measure block sizes against the Plan's per-block figures.
- The one permitted edit inside a moved block: in `_reconcile_push`, replace the single call
  `_normalize_branch_name(branch or post_state.active_branch or "")` with
  `normalize_branch_name(branch or post_state.active_branch or "")` (Design decision 3). No other body
  edit; signatures, keyword-only shapes, condition codes, verdict values, and message text stay identical.

### Details
- `PostconditionResult` stays a frozen dataclass with `ok`, `message`, `condition`, `outcome` and the derived
  `rejection` property building `Rejection(self.condition, self.message)`; the two condition code literals
  `postcondition_unverifiable` and `postcondition_mismatch` are data carried from `scripts/shared/error_codes.py`'s
  registered set but are written inline exactly as at origin — the vocabulary home does not change (REQ-007's
  boundary).
- `query_remote_ref_shas` keeps its fixed argv `["git", "ls-remote", url, ref_pattern]`, `shell=False`,
  `stdin=subprocess.DEVNULL`, `timeout=timeout`, and the `None` gap mapping for `OSError`/`TimeoutExpired`
  and non-zero exit; the `# nosec B404, B603, B607` comment travels with it.
- `_reconcile_push` reads `post_state._repo` and `post_state.repo` on a `RepositoryState`-typed parameter;
  `from __future__ import annotations` defers that annotation, so the TYPE_CHECKING-only import is sound,
  and the inline comment about the remote URL being repository configuration travels verbatim.
- No configuration reads: the query bound arrives as the `query_timeout` argument computed by
  `GitConfig.query_window()` at the callers (`scripts/mcp_servers/git/git_models.py`); the component never
  imports config (REQ-001 unchanged contract).

## Compatibility considerations

- The moved names are re-exported from no module after the change: consumers import them from this module
  (documents `_02`, `_03`, `_04` for production; `_06`, `_08`, `_10` for tests). `scripts/mcp_servers/git/git_models.py`
  imports only `RepositoryState, normalize_path`, which stay put.
- `tools/check_docstrings.py` (read-only gate) verifies the new module docstring and moved docstrings after
  the change; `tools/generate_reference_table.py --check` does not drift because the generated block lists
  ports and tool names, not modules (Plan Assumptions).

## Security considerations

- The one subprocess call in the package's reconciliation path travels with its fixed-argv, `shell=False`,
  bounded-timeout, and `nosec` annotations unchanged; the authorization model is untouched — the module
  queries only the remote name the caller was authorized for, and `_redact_remote_url` keeps stripping
  embedded credentials before any log or audit field (REQ-005 unchanged contract).
- The new module reads no configuration and no environment, so it adds no new secret surface; the
  secrets-masking citation follow-through is document `_11`.

## Rollback considerations

- `N/A: revert the commit` — the module is created in one commit together with its sibling documents of
  Phase 2/3; deleting the file and reverting the siblings restores the single-module state.

## Validation plan

- `uv run python tools/check_module_size.py` reports `ALL OK` with this module at most 16,000 B and
  `tools/check_module_size_baseline.txt` still 0 bytes (AC-1, REQ-004).
- Import-cycle smoke both ways: `uv run python -c "import mcp_servers.git.repository_state, mcp_servers.git.write_reconciliation"`
  and the reverse order (REQ-003, Plan Phase 5).
- `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` reports `581 passed, 0 failed` once the sibling
  rows are done (AC-2); before the siblings land, the caller-side failures are expected and are fixed by
  documents `_02`-`_10`.
- `uv run lint-imports` keeps 10 contracts; `uv run ruff format --check`, `uv run ruff check`, and
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` are clean on the new file (AC-4).
- Mutation check (Plan Phase 5, REQ-010): relaxing `_reconcile_push` to accept a mismatched remote ref makes
  `tests/mcp_servers/git/test_git_write_postconditions.py::TestPushPostcondition::test_fails_when_the_remote_ref_differs_from_local_head`
  fail, then the change reverts (AC-5).

## Completion criteria

- The file exists with all ten symbols, byte-comparable bodies (the single `normalize_branch_name` call swap
  being the only delta), `__all__` of the three exported names, and a module docstring that `check_docstrings.py`
  accepts.
- The size gate passes at the new module without a baseline entry, and the import-order smoke succeeds in
  both orders.
- After the sibling rows land, the git census is unchanged at `581 passed, 0 failed` with no case renamed or
  deleted.

## Out of Scope

- Changing `scripts/mcp_servers/git/repository_state.py` (document `_02`), the callers (`_03`, `_04`), or
  `scripts/mcp_servers/git/errors.py` (`_05`).
- Any test edit: the moved cases stay in their existing modules with repointed imports and `patch()` targets
  (documents `_06`, `_08`, `_10`, companions `_07`/`_09` of the caller documents).
- Adding an import-linter contract, renaming `reconcile_write` or `PostconditionResult`, or touching
  `deploy/deploy.sh` (deployment sync is Plan Phase 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the moved blocks, import block, and `__all__` per Procedure/Method/Details | Completed | 20261213-180948 | 20261213-181342 | REQ-001, REQ-003 Files: scripts/mcp_servers/git/write_reconciliation.py |
| 2 | No new test file in this document: coverage is carried by the moved cases in documents `_06`, `_08`, `_10` | N/A | — | — | REQ-006 REQ-006 no new test file, coverage carried by documents _06 _08 _10 |
| 3 | Run the validation sequence (`rules/toolchain.md`) for the new file | Completed | 20261213-181342 | 20261213-190030 | REQ-004 REQ-004 gates pass, 10769 B, baseline still 0 B, import-order smoke both ways, lint-imports 10 kept |
| 4 | No documentation edit in this document: the spec citation removal is document `_12` | N/A | — | — | N/A: docs row has its own document REQ-008 docs row has its own document _12 |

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
- **Requirement ID**: REQ-001 (the new module holds the moved component), REQ-003 (no runtime import cycle), REQ-004 (size gate without a baseline)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `scripts/mcp_servers/git/write_reconciliation.py`
