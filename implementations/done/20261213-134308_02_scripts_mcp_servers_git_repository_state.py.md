## Goal

Trim `scripts/mcp_servers/git/repository_state.py` after the extraction: remove the ten moved symbols,
import the five names the remaining code still uses from `scripts/mcp_servers/git/write_reconciliation.py`,
trim `__all__` and the now-unused imports, and restate the module docstring so it names the moved component
as owned elsewhere (REQ-002: what stays here; REQ-003: one-way imports; REQ-004: the module at most 28,000 B).

## Scope
**Release unit**: extraction-and-follow

- In scope: one file — deletions, one import block, `__all__`, import trimming, and the module docstring.
- Out of scope: the new module itself (document `_01`), the two callers (`_03`, `_04`), `errors.py` (`_05`),
  and all test-side rows (`_06`, `_08`, `_10`, `_11`).

## Assumptions

- This document runs only after document `_01` exists; the added import names come from that module.
- Measurements verified at HEAD `5500478af`: module 32,618 B; `RepositoryState` block 15,804 B; expected
  after-trim size about 23.5 KB against the 28,000 B cap (AC-1); `tools/check_module_size_baseline.txt` is 0
  bytes and stays 0 bytes (REQ-004).
- `verify_postcondition()` builds `PostconditionResult` values directly in its non-pull/push branches, which
  is why it imports the verdict vocabulary and evidence helpers rather than only `reconcile_write`
  (Plan row-2 evidence). The build sites are `scripts/mcp_servers/git/repository_state.py:305`, `:320`, `:342`,
  `:365`.

## Design decisions

- Import exactly `PostconditionResult`, `_postcondition_passed`, `_evidence_gap`, `_evidence_contradiction`,
  and `reconcile_write` from `mcp_servers.git.write_reconciliation`; importing the evidence helpers across
  the module line is the Plan's frozen decision (REQ-002) that keeps `verify_postcondition()`'s other
  branches unchanged.
- `__all__` trims to `["RepositoryState", "normalize_path"]`: the three moved exported names
  (`PostconditionResult`, `query_remote_ref_shas`, `reconcile_write`) leave the module's export surface, and
  consumers name the new module for them (documents `_03`, `_04`, `_08`, `_10`); no re-export is added.
- `import subprocess` and `import re` at `scripts/mcp_servers/git/repository_state.py:20-21` are removed: their
  only runtime use was inside the moved blocks. `subprocess` was used at
  `scripts/mcp_servers/git/repository_state.py:502-510`.
  `re` was used at `scripts/mcp_servers/git/repository_state.py:754`.
  Keep `os` (`normalize_path()` uses it), `git`, `Path`, `Callable`, `dataclass`/`field`, the pydantic schema
  imports, and the `mcp_servers.git.errors` import.
  `os` is used inside `scripts/mcp_servers/git/repository_state.py:423-432`.
  `OK_REJECTION` is used by the guards at `scripts/mcp_servers/git/repository_state.py:209`, `:214`, `:230`, `:240`.
  `CONFIRMED_NOT_APPLIED` and `OUTCOME_UNKNOWN` from `shared.write_outcome` stay, used at
  `scripts/mcp_servers/git/repository_state.py:305`, `scripts/mcp_servers/git/repository_state.py:320`,
  `scripts/mcp_servers/git/repository_state.py:342`, `scripts/mcp_servers/git/repository_state.py:365`.
  `WriteOutcome` is dropped only if the trimmed module no longer references it; `ruff check` (F401) is the arbiter.
- `_normalize_branch_name` stays (REQ-002 lists it): the guards (`:210`) and the `git_checkout` branch use
  it; only the moved `_reconcile_push` switches to the direct `normalize_branch_name` call (document `_01`).

## Alternatives considered

- Re-exporting the moved names from this module to keep old import sites working: rejected — it hides the
  split, leaves the size relief incomplete for consumers, and contradicts the Plan's caller-rewiring rows
  (REQ-005) and test-repointing rows (REQ-006).
- Keeping `subprocess` for future guard queries: rejected — an unused import fails `ruff check` and the gate
  sequence in AC-4.

## Implementation
### Target file
`scripts/mcp_servers/git/repository_state.py`

### Procedure
1. Delete the moved blocks (origin anchors at HEAD: `PostconditionResult` `:385`, `_postcondition_passed`
   `:435`, `_evidence_gap` `:440`, `_evidence_contradiction` `:454`, `query_remote_ref_shas` `:491`,
   `reconcile_write` `:522`, `_reconcile_pull` `:557`, `_reconcile_push` `:591`, `_resolve_remote_url` `:743`,
   `_redact_remote_url` `:751`), leaving `__all__` in place for step 3.
2. Add the import `from mcp_servers.git.write_reconciliation import` with the five names (REQ-002), inside
   the `mcp_servers.git` import group in alphabetical order after `git_ref_validation`.
3. Trim `__all__` (`scripts/mcp_servers/git/repository_state.py:412-418`) to the two names that stay:
   `RepositoryState` and `normalize_path`.
4. Remove `import subprocess` and `import re`; adjust the `shared.write_outcome` import as decided above.
5. Restate the module docstring: the sentence "It also owns the package's one write-reconciliation
   component, `reconcile_write()` (REQ-001), which the formatter, the Stage 7 branches, and the Stage 6
   timeout branch all call" becomes a statement that the component now lives in
   `write_reconciliation.py` and this module imports it for the Stage 7 delegation; the snapshot, path-form,
   and guard ownership sentences stay.

### Method
- `skills/python-refactoring` deletion-first pass: delete, then let `ruff check`/`mypy` find every dangling
  reference instead of hunting them by hand; the characterization census (`581 passed`) before and after
  pins behavior (REQ-009 in Plan Phase 1/5).

### Details
- The `verify_postcondition()` pull/push delegation at `:288` (`return reconcile_write(`) keeps its exact
  arguments — only the defining module of `reconcile_write` changes; the pull/push branch docstrings that
  describe the delegation stay accurate.
- The inline comments at `:271` (the no-second-copy-of-the-rule note) and the snapshot capture comments stay;
  the capture helpers `_capture_merge_in_progress` (`:436` region) and `_capture_rebase_in_progress` (`:476`)
  and `_query_or_default` (`:658`) are not touched (REQ-002 keeps them).
- After the edit, the module's remaining `from mcp_servers.git.errors import OK_REJECTION, Rejection` line
  stays even though `Rejection` is used mainly through the imported `PostconditionResult.rejection` and the
  guard return annotations: annotations are deferred, but the guards' return values carry `Rejection`
  objects at runtime, so keep the name and let F401 confirm.

## Compatibility considerations

- `scripts/mcp_servers/git/git_models.py:24` imports `RepositoryState, normalize_path` from this module —
  unchanged and correct after the trim; `git_service.py` and `git_server.py` import names that stay.
- String patch targets in five test modules that name `mcp_servers.git.repository_state.query_remote_ref_shas`
  or `...repository_state.subprocess.run` must move with this document's change — they are the scope of
  documents `_06`, `_08`, `_10` and the companions of `_03`/`_04`; within the Phase 2/3 unit they land in the
  same batch (Release unit `extraction-and-follow`).
- `tools/check_mock_patch_targets.py` is the gate that fails any leftover target (AC-7).

## Security considerations

- No guard, allow-list, or fail-closed default changes: the 9-stage pipeline inputs and the `_head_is_detached`
  fail-closed-to-True behavior stay; the subprocess capability leaves this module with its moved query
  (document `_01` carries the `nosec` rationale).

## Rollback considerations

- `N/A: revert the commit` — one commit with documents `_01`, `_03`, `_04`; reverting restores the
  single-module state with the census green.

## Validation plan

- `uv run python tools/check_module_size.py`: `ALL OK`, this module at most 28,000 B, baseline file still 0
  bytes, `--update-baseline` not used (AC-1, REQ-004).
- Import-order smoke: `uv run python -c "import mcp_servers.git.repository_state, mcp_servers.git.write_reconciliation"`
  in both orders (REQ-003).
- `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` at `581 passed, 0 failed` once the test-side rows
  land (AC-2); `uv run lint-imports` at `Contracts: 10 kept, 0 broken`; `ruff format --check`, `ruff check`,
  `mypy --no-namespace-packages scripts/ tests/eventbus tools` clean (AC-4).
- `uv run python tools/check_docstrings.py` accepts the restated module docstring.

## Completion criteria

- The ten moved symbols no longer exist in this module, the five imported names resolve, `__all__` lists
  exactly `RepositoryState` and `normalize_path`, and no unused import remains.
- The module measures at most 28,000 B with the baseline file untouched.
- `verify_postcondition()`, the guards, `snapshot()`, and `_query_or_default` are byte-identical apart from
  the docstring restatement and the import block.

## Out of Scope

- Editing the new module (`_01`), the callers (`_03`, `_04`), `errors.py` (`_05`), or any test file.
- Splitting `RepositoryState` or the guards further: REQ-002 freezes what stays, and the guards' 32,768 B
  pressure is relieved by the 9,336 B move alone (measured).
- The Phase 5 mutation check and deployment sync (Plan Implementation steps 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the moved symbols and add the `write_reconciliation` import per Procedure/Method/Details | Completed | 20261213-190030 | 20261213-190030 | REQ-002, REQ-003 REQ-002 REQ-003, 23306 B, WriteOutcome dropped per F401, __all__ two names |
| 2 | No new tests in this document: the moved cases stay in their modules via documents `_06`, `_08`, `_10` | N/A | — | — | REQ-006 REQ-006 no new tests, moved cases stay via _06 _08 _10 |
| 3 | Run the validation sequence (`rules/toolchain.md`) with the size gate at 28,000 B | Completed | 20261213-190030 | 20261213-190030 | REQ-004 REQ-004 gates pass, census 581 passed 0 failed |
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
- **Requirement ID**: REQ-002 (what stays in `repository_state.py`), REQ-003 (one-way imports), REQ-004 (at most 28,000 B)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `scripts/mcp_servers/git/repository_state.py`
