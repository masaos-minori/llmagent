## Goal
- Move the Git write-reconciliation component out of `scripts/mcp_servers/git/repository_state.py`
  into one new leaf module `scripts/mcp_servers/git/write_reconciliation.py` as a behavior-preserving
  refactor, restoring module-size headroom (measured 32,618 B against the 32,768 B gate) and giving the
  component one owner, two rewired callers, and its own import surface.

## Priority
Medium

## Scope
- **In-Scope**:
  - Move `reconcile_write`, `_reconcile_pull`, `_reconcile_push`, `query_remote_ref_shas`,
    `_resolve_remote_url`, `_redact_remote_url`, `PostconditionResult`, `_postcondition_passed`,
    `_evidence_gap`, and `_evidence_contradiction` into `scripts/mcp_servers/git/write_reconciliation.py`
    with unchanged signatures, verdict values, and messages.
  - Rewire the two production import sites (`scripts/mcp_servers/git/format_output.py`,
    `scripts/mcp_servers/git/write_protection_pipeline.py`) with unchanged call arguments and unchanged
    verdict handling.
  - Update every test-side import and `patch()` target that names a moved symbol (12 patch sites,
    5 in-test local imports, 4 test modules' import statements).
  - Update the attribution-point reference in `scripts/mcp_servers/git/errors.py` and remove the
    named-file implementation statement in `docs/22_mcp/mcp_04_05_git.md`.
  - Re-measure both modules, re-run the census, and run the mutation check.
- **Out-of-Scope**: the reconciliation algorithm, its windows, its query behavior, and the
  termination-result values; the accepted-remote-form policy; `scripts/shared/mcp_health_contract.py`
  and every other module near the size gate; `tools/check_module_size.py` itself;
  `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py`; the migration cases the
  two archived git guard Issues owned; ADR-012 and its Invariant Matrix; the `wip/*` branches as a merge
  source.
- **Dependencies**: the two pending procedure rows the Issue named are already landed (see `Background`),
  and the two test-assertion Issues the Issue said `blocks` this work are archived with their baseline
  entries removed, so no ordering dependency on another Plan or Issue remains: `N/A: none`.

## Background
- `repository_state.py` is 32,618 B against `DEFAULT_LIMIT = 32768` (`tools/check_module_size.py:43`),
  150 B of headroom, and `tools/check_module_size_baseline.txt` is 0 bytes (no baselined ceiling covers
  it). `uv run python tools/check_module_size.py` reports `ALL OK - every scripts/ module is at most
  32768 B.` Re-measured at HEAD `98094f3b6a54f428e54212f63597bedf538d9db9`: 32,618 B, the largest module
  under `scripts/` (next: `scripts/shared/mcp_health_contract.py` at 31,720 B), byte-identical to the
  Issue's measurement at `196bf584a`.
- Measured block sizes at HEAD, AST-measured (`reconcile_write` 1,385 B, `_reconcile_pull` 1,520 B,
  `_reconcile_push` 2,376 B = 5,281 B / 120 lines; `query_remote_ref_shas` 1,160 B, `_query_or_default`
  444 B, `_resolve_remote_url` 278 B, `_redact_remote_url` 212 B; `PostconditionResult` 1,237 B,
  `_postcondition_passed` 162 B, `_evidence_gap` 434 B, `_evidence_contradiction` 572 B,
  `_capture_merge_in_progress` 418 B, `_capture_rebase_in_progress` 503 B). The Issue's numbers are
  confirmed within its decorator/docstring accounting (trio 5,287 vs measured 5,281);
  `PostconditionResult` is 1,237 B, not 1,555 B.
- Callers: `scripts/mcp_servers/git/format_output.py` imports `RepositoryState`, `_redact_remote_url`,
  `_resolve_remote_url`, and `reconcile_write` and calls `reconcile_write` in `format_pull()` and
  `format_push()`; `scripts/mcp_servers/git/write_protection_pipeline.py` imports `RepositoryState` and
  `reconcile_write` and calls it on the Stage 6 timeout path with `interrupted=True`. The Issue named
  only the two `reconcile_write` import sites; the two remote-URL helpers are imported by `format_output.py`
  too, and `scripts/mcp_servers/git/git_models.py` and `scripts/mcp_servers/git/git_service.py` import
  only names that stay put.
- Test surface that reaches the moved names: `tests/mcp_servers/git/test_repository_state.py` (module
  imports of `query_remote_ref_shas` and `reconcile_write`; five function-level imports of
  `_resolve_remote_url`/`_redact_remote_url`; three `patch()` sites on
  `mcp_servers.git.repository_state.query_remote_ref_shas`; three on `mcp_servers.git.repository_state.subprocess.run`);
  `tests/mcp_servers/git/test_format_output.py` (2 patch sites); `tests/mcp_servers/git/test_git_write_postconditions.py`
  (imports `PostconditionResult`, 1 patch site, plus a `patch.object(write_protection_pipeline, "reconcile_write")`
  spy that follows the pipeline's import automatically); `tests/mcp_servers/git/test_git_service_dispatch.py`
  (imports `PostconditionResult`, 1 patch site); `tests/mcp_servers/git/test_git_security_compliance.py`
  (imports `PostconditionResult`, 2 module-object patch sites); `tests/agent/test_secrets_masker.py` cites
  `_redact_remote_url in mcp_servers/git/repository_state.py` in a test comment.
- Landed state of the Issue's dependencies: `implementations/done/20261211-131037_3_tests_mcp_servers_git_test_repository_state.py.md`
  and `implementations/done/20261211-130137_4` counterpart named in the Issue as `Pending` are both under
  `implementations/done/` (landed by `62ca1c1a4`), and the two test-assertion Issues the Issue listed as
  partial blockers are under `issues/done/`. `tools/known_test_failures_baseline.txt` now holds 6 entries
  (all legacy-memory or `/memory`-command fences): the 17 git entries the Issue inherited were removed by
  `3d4600774` (`git show --numstat` reports `0 17` for that file).
- Census baselines measured for this Plan: `uv run pytest tests/mcp_servers/git/ -p no:randomly` at HEAD
  reports `581 passed, 0 failed`; the same node set at `196bf584a` through
  `uv run python tools/run_tests_at_ref.py 196bf584a tests/mcp_servers/git/` reports `17 failed, 546 passed`,
  which confirms the Issue's `AC-2` baseline as a statement about that ref, not about HEAD.
  `uv run python .github/run_cited_adr_tests.py` at HEAD reports `All 137 cited ADR invariant tests passed`
  (exit 0), not the Issue's `136 groups passing` with one failing group.
- Step 3a re-verification in the 20261213 procedure pass re-ran every measurement at HEAD `5500478af`:
  `repository_state.py` 32,618 B byte-identical to `98094f3b6`, `check_module_size.py` `ALL OK`,
  `lint-imports` `Contracts: 10 kept, 0 broken`, `check_mock_patch_targets.py` no finding, the census
  `581 passed, 0 failed`, and every `path:LINE` citation of this Plan printed back to its cited text
  (`check_plan_citations.py`; the bare `repository_state.py:LINE` cites were checked against both
  revisions by hand). The only corrections: the verdict-family sum is 2,405 B, not 2,399 B, so the move
  total is 9,336 B (the per-block figures are exact); `REQ-001` reads three exported names because
  `repository_state.py.__all__` holds exactly three moved public names, and the private helpers were never
  exported; `Background`, `Design`, and the row-1 evidence state the corrected values. Nothing under `scripts/mcp_servers/git/`, `tests/mcp_servers/git/`, or
  `docs/22_mcp/mcp_04_05_git.md` changed between `98094f3b6` and this HEAD, so all cited text stands.
- A preserved alternative shape of this split exists on the local branch
  `wip/gitreview003-local-landing` (`aac9022ab`): `scripts/mcp_servers/git/write_reconciliation.py` plus
  `implementations/done/20261211-095110_20_scripts_mcp_servers_git_write_reconciliation.py.md` and
  `implementations/done/20261211-095110_21_scripts_mcp_servers_git_errors.py.md`. `git diff --numstat
  196bf584a..wip/gitreview003-local-landing -- scripts/mcp_servers/git/errors.py` reports `8 32`, confirming
  that branch replaces `scripts/mcp_servers/git/errors.py::TerminationResult`: reference for shape only.

## Problem
- 150 B of headroom on `scripts/mcp_servers/git/repository_state.py` means the next unrelated edit can
  fail `tools/check_module_size.py`. Verified at HEAD: 32,618 B, largest module under `scripts/`.
- One file holds three responsibilities: the `RepositoryState` snapshot and its guards
  (`RepositoryState`, `normalize_path`, the path/ref/protected-branch guards), the Stage 7 verdict
  vocabulary and evidence helpers, and the interrupted-write reconciliation plus its bounded remote query.
  `RepositoryState.verify_postcondition()` delegates the `git_pull`/`git_push` branches to `reconcile_write`
  inside the same file.
- The Issue's own boundary proposal has a defect the measurements expose: `verify_postcondition()` calls
  `reconcile_write` (`repository_state.py:288`) while `reconcile_write` returns `PostconditionResult` and
  builds it through `_evidence_gap()`, `_evidence_contradiction()`, and `_postcondition_passed()`. Moving
  only the trio plus the query helpers (the Issue's `UNK-01` option (b)) therefore requires a runtime
  import in both directions between the two modules, which is a package-internal import cycle that
  `lint-imports` cannot see: `.importlinter` declares 10 package-level contracts
  (`uv run lint-imports`: `Contracts: 10 kept, 0 broken`) and none constrains a module inside
  `mcp_servers.git`.
- Two helpers the Issue's option (b) would move are not the component's: `_query_or_default` is used by 12
  snapshot and guard queries (`repository_state.py:106-138`, `:330`, `:473`, `:482`, `:677`, `:709`) and not
  by `query_remote_ref_shas()`, which runs its own bounded `subprocess.run`; `_capture_merge_in_progress`
  and `_capture_rebase_in_progress` are called only from `snapshot()` (`:141-142`). Moving them would pull
  `snapshot()` into the cycle.
- The component has no test module of its own. The Issue's stated motive — that
  `tests/mcp_servers/git/test_repository_state.py` is the largest test module under `tests/` — is not
  correct at HEAD: it is 69,015 B, while `tests/agent/test_orchestrator.py` is 174,195 B and
  `tests/mcp_servers/git/test_git_security_compliance.py` is 144,326 B. No size gate applies under `tests/`
  (`tools/check_module_size.py` measures `scripts/` only).

## Reason for Change
- The size pressure was created by the landing that closed gitreview003 and is paid by every later Git MCP
  change to this module; splitting now, while the reconciliation and query cases that pin the current
  behavior are fresh, is cheaper than splitting under gate pressure.
- Ownership: `reconcile_write` is the entry point the write-outcome contract documents and is called from
  two modules, yet it shares a file with the repository guards. The extraction is safe only after the
  landed gitreview007 contract synchronization (`62ca1c1a4`) and the gittest001 code pins (`3d4600774`),
  both of which are in `HEAD`.
- The gate that enforces the test-side consequence of the move exists: `tools/check_mock_patch_targets.py`
  (`rules/tool-gates.md` row 41) exits 1 when a `patch()` names the origin module while the code under test
  imports the symbol at module level, so the 12 patch sites must move with the code.

## Implementation Intent
- Route the work through `skills/python-refactoring` (module split / cross-file move): record the
  characterization census first, move code verbatim, rewire imports, then re-measure. No new decisions, no
  new guards, no renames of `reconcile_write` or `PostconditionResult`.
- Extract the reconcile trio **plus** the bounded remote-query helpers **plus** the verdict vocabulary and
  its three evidence helpers (the Issue's option (c), minus the two snapshot capture helpers and minus
  `_query_or_default`), because that is the smallest boundary that keeps every runtime import pointing one
  way. `RepositoryState`, `snapshot()` and its capture helpers, `_query_or_default`, and the
  path/ref/protected-branch guards stay in `scripts/mcp_servers/git/repository_state.py`.
- Read `RepositoryState` from the new module through the `if TYPE_CHECKING:` form only
  (precedent: `scripts/mcp_servers/audit.py:45`), so the runtime import graph stays acyclic:
  `repository_state.py`, `format_output.py`, and `write_protection_pipeline.py` import from the new module;
  the new module imports only `scripts/mcp_servers/git/errors.py` and `scripts/shared/write_outcome.py` at
  runtime.
- Keep `scripts/mcp_servers/git/errors.py` as the only home of the closed condition vocabulary; do not move
  `Rejection`, `OK_REJECTION`, `TerminationResult`, or `GIT_DOMAIN_ERROR_CODES`.
- Keep the moved cases in their existing test modules and change only their import and `patch()` targets:
  the Issue's own motive for a new test module does not survive measurement (see `Problem`), and a new test
  module would add a `tools/check_test_taxonomy.py` subject the landed gitreview007 rows do not know about.
- Use the `wip/gitreview003-local-landing` branch and its two procedure documents as a shape reference only
  (`git show wip/gitreview003-local-landing:scripts/mcp_servers/git/write_reconciliation.py`), never as a merge
  source.

## Requirements
- `REQ-001`: `scripts/mcp_servers/git/write_reconciliation.py` holds `reconcile_write`, `_reconcile_pull`,
  `_reconcile_push`, `query_remote_ref_shas`, `_resolve_remote_url`, `_redact_remote_url`,
  `PostconditionResult`, `_postcondition_passed`, `_evidence_gap`, and `_evidence_contradiction`, moved
  verbatim: signatures, keyword-only shapes, verdict values, condition codes, and message text unchanged,
  and the module exports through `__all__` exactly the three moved names the package already exported
  (`reconcile_write`, `query_remote_ref_shas`, `PostconditionResult`); the underscore-prefixed helpers stay
  unexported.
- `REQ-002`: `scripts/mcp_servers/git/repository_state.py` keeps `RepositoryState`, `RepositoryState.snapshot()`,
  `normalize_path`, `_query_or_default`, `_capture_merge_in_progress`, `_capture_rebase_in_progress`,
  `_head_is_detached`, `_matches_protected`, `_is_protected_branch`, `_validate_ref`, `_normalize_branch_name`,
  the Stage 3-5 guards, and the `verify_postcondition()` delegation whose arguments and return handling stay
  as they are; its module docstring names the component as the moved owner instead of itself.
- `REQ-003`: no runtime import cycle: the new module reads `RepositoryState` only under
  `if TYPE_CHECKING:`, imports `scripts/mcp_servers/git/errors.py` and `scripts/shared/write_outcome.py` at
  runtime, and `uv run lint-imports` keeps 10 contracts.
- `REQ-004`: `scripts/mcp_servers/git/repository_state.py` measures at most 28,000 B (HEAD: 32,618 B) and
  `scripts/mcp_servers/git/write_reconciliation.py` at most 16,000 B; `tools/check_module_size_baseline.txt`
  stays 0 bytes and `check_module_size.py --update-baseline` is not used.
- `REQ-005`: the two production callers reach the component through one import block each with unchanged
  call arguments and unchanged verdict handling: `scripts/mcp_servers/git/format_output.py` imports
  `reconcile_write`, `_resolve_remote_url`, and `_redact_remote_url` from the new module while keeping
  `RepositoryState` from `repository_state.py`; `scripts/mcp_servers/git/write_protection_pipeline.py`
  imports `reconcile_write` from the new module while keeping `RepositoryState`.
- `REQ-006`: every test-side reference to a moved name follows it: the 7 `patch()` string targets on
  `mcp_servers.git.repository_state.query_remote_ref_shas`, the 3 on
  `mcp_servers.git.repository_state.subprocess.run`, the 2 module-object patch sites in
  `tests/mcp_servers/git/test_git_security_compliance.py`, the 5 function-level imports of
  `_resolve_remote_url`/`_redact_remote_url`, the module import statements of the five test modules, and the
  citation comment in `tests/agent/test_secrets_masker.py`; `uv run python tools/check_mock_patch_targets.py`
  reports no finding.
- `REQ-007`: `scripts/mcp_servers/git/errors.py` updates the `WriteOutcomeError` docstring pointer that
  names `scripts/mcp_servers/git/repository_state.py` as the postcondition attribution point to the new
  module, and moves no vocabulary out of the file.
- `REQ-008`: `docs/22_mcp/mcp_04_05_git.md` stops stating that the reconciliation behavior is implemented in
  a named file: the `git_push` policy paragraph's `reconcile_write()` / `query_remote_ref_shas()` file-path
  citation is removed rather than re-pointed, and the `Postcondition verification: implemented` paragraph
  keeps only the citations that stay accurate (`RepositoryState.verify_postcondition`,
  `RepositoryState.snapshot()`). ADR-012 is not edited.
- `REQ-009`: the census is unchanged against HEAD: `uv run pytest tests/mcp_servers/git/ -p no:randomly`
  reports `581 passed` with no case deleted or renamed, `uv run python tools/compare_test_baseline.py`
  reports `new failures: 0`, and the full gate sequence in `Acceptance criteria` passes.
- `REQ-010`: one moved decision is broken temporarily (make `_reconcile_push` accept a remote ref that does
  not match the expected SHA) and a moved case fails, then the change is reverted.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) and the overlap report
(`tools/check_plan_target_overlaps.py`: no overlap with another Frozen Plan) passed.)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/write_reconciliation.py` | Create | New leaf module that receives the moved reconcile trio, the bounded remote-query helpers, `PostconditionResult`, and the three evidence helpers, with a module docstring, the `if TYPE_CHECKING: RepositoryState` read, and `__all__` | `REQ-001`, `REQ-003`, `REQ-004`, `AC-1`, `AC-3`, `AC-7` | Measured block sizes at HEAD: trio 5,281 B, query helpers 1,650 B, verdict vocabulary and evidence helpers 2,405 B (9,336 B total before imports); `scripts/mcp_servers/git/` holds no file of this name | `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Modify | Remove the moved symbols, import `reconcile_write`, `PostconditionResult`, `_postcondition_passed`, `_evidence_gap`, and `_evidence_contradiction` from the new module, trim `__all__` and `subprocess`, and restate the module docstring so the component is no longer described as owned here | `REQ-002`, `REQ-003`, `REQ-004`, `AC-1`, `AC-3` | 32,618 B at HEAD, `DEFAULT_LIMIT = 32768` at `tools/check_module_size.py:43`, `tools/check_module_size_baseline.txt` is 0 bytes; `verify_postcondition()` delegates at `:288`; `_query_or_default` is called at `:106-138`, `:330`, `:473`, `:482`, `:677`, `:709`; the capture helpers are called at `:141-142` | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Modify | Split one import block: keep `RepositoryState` from `repository_state.py`, read `reconcile_write`, `_resolve_remote_url`, and `_redact_remote_url` from the new module; call arguments and verdict handling unchanged | `REQ-005`, `AC-3` | `:42-47` imports all four names from `repository_state.py`; calls at `:415` (`format_pull`) and `:449-456` (`format_push`, with `cfg.query_window(timeout)`); `_resolve_remote_url`/`_redact_remote_url` used at `:286-287` | `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_write_postconditions.py` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Read `reconcile_write` from the new module, keeping `RepositoryState` from `repository_state.py`; the Stage 6 timeout call keeps `interrupted=True` and every other argument | `REQ-005`, `AC-3` | `:29` imports `RepositoryState, reconcile_write`; the Stage 6 timeout branch calls `reconcile_write(..., interrupted=True)` inside the per-repository lock | `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/mcp_servers/git/errors.py` | Modify | Update the `WriteOutcomeError` docstring's attribution-point citation to the new module; no vocabulary, exception, or constant changes | `REQ-007`, `AC-6` | `:83` names `scripts/mcp_servers/git/errors.py:83`'s attribution point as `scripts/mcp_servers/git/repository_state.py`; the file is 5,344 B and owns `GIT_DOMAIN_ERROR_CODES`, `Rejection`, `OK_REJECTION`, `GitPolicyError`, `WriteOutcomeError`, `TerminationResult` | `tests/mcp_servers/git/test_git_security_compliance.py` (error-code pins) | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Import the moved names from the new module, repoint the 3 `query_remote_ref_shas` patch targets and the 3 `subprocess.run` patch targets, and repoint the 5 function-level imports of `_resolve_remote_url`/`_redact_remote_url`; no case renamed or deleted | `REQ-006`, `AC-2`, `AC-7` | 69,015 B; module imports at `:23-28`; patch targets at `:1366`, `:1381`, `:1397`, `:1527`, `:1540`, `:1555`; function-level imports at `:518`, `:525`, `:533`, `:541`, `:549`; `TestRemoteQueryShape` (`:1521`) and `TestPostconditionEvidenceGaps` (`:1260`) hold the moved-component cases | this row | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Repoint the 2 `mcp_servers.git.repository_state.query_remote_ref_shas` patch targets to the new module | `REQ-006`, `AC-2`, `AC-7` | Patch targets at `:109` and `:845`; the module already documents that `_resolve_remote_url` is reached through the mock repository (`:68`) | this row | Verified |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Import `PostconditionResult` from the new module and repoint the 1 `query_remote_ref_shas` patch target; leave the `patch.object(write_protection_pipeline, "reconcile_write")` spy untouched, because it patches the caller's own attribute | `REQ-006`, `AC-2`, `AC-5`, `AC-7` | `:43` imports `PostconditionResult, RepositoryState`; patch target at `:610`; the spy at `:658-687` asserts the reconcile-before-release order | this row | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Import `PostconditionResult` from the new module and repoint the 1 `query_remote_ref_shas` patch target | `REQ-006`, `AC-2`, `AC-7` | `:41` imports `PostconditionResult, RepositoryState`; patch target at `:1585` | this row | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Import `PostconditionResult` from the new module and repoint the 2 module-object patch sites that patch `query_remote_ref_shas` onto `repository_state` | `REQ-006`, `AC-2`, `AC-7` | `:33` imports `PostconditionResult, RepositoryState`; `patch.object(..., "query_remote_ref_shas", ...)` at `:3012` and `:3062`; the file is 144,326 B and is the highest-churn git test file (12 commits in 30 days) | this row | Verified |
| `tests/agent/test_secrets_masker.py` | Modify | Update the citation comment that states `_redact_remote_url` lives in `mcp_servers/git/repository_state.py` | `REQ-006`, `AC-6` | The comment at `:296` names `_redact_remote_url in mcp_servers/git/repository_state.py`; moving the helper makes the statement false | this row | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Remove the named-file implementation statement for the reconciliation component in the `git_push` policy paragraph instead of re-pointing it, and keep the Stage 7 paragraph's citations that stay accurate | `REQ-008`, `AC-6` | `:99` cites `reconcile_write()` and `query_remote_ref_shas()` with the `scripts/mcp_servers/git/repository_state.py` path; `:140` cites `RepositoryState.verify_postcondition()` with that path, which stays correct; `:146` names `reconcile_write()` with no path | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | `GitConfig.query_window()` computes the bound the component receives as an argument and never reads configuration itself; the move must not change that | `REQ-001`, `REQ-005` |
| `scripts/mcp_servers/git/git_service.py` | Supplies `query_timeout` to the pipeline (`:145`, `:192`, `:367`, `:401`); its imports of `RepositoryState` stay put | `REQ-002`, `REQ-005` |
| `scripts/mcp_servers/git/git_ref_validation.py` | `_normalize_branch_name()` is the single branch form the moved `_reconcile_push` calls | `REQ-001` |
| `scripts/shared/write_outcome.py` | Supplies `CONFIRMED_NOT_APPLIED`, `OUTCOME_UNKNOWN`, `WriteOutcome` to the moved verdict vocabulary | `REQ-001` |
| `scripts/mcp_servers/audit.py` | Precedent for the `if TYPE_CHECKING:` read of a sibling module's type | `REQ-003` |
| `tools/check_module_size.py` | The size gate the acceptance numbers are measured with, including its baseline rules | `REQ-004` |
| `tools/check_mock_patch_targets.py` | The gate that fails a left-behind patch target | `REQ-006` |
| `implementations/done/20261211-095110_20_scripts_mcp_servers_git_write_reconciliation.py.md` | Shape reference for the module layout and `__all__` from the unpushed local landing | `REQ-001` |
| `implementations/done/20261211-095110_21_scripts_mcp_servers_git_errors.py.md` | Shows what the earlier shape did to `errors.py`, which this Plan forbids copying | `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-004`): `uv run python tools/check_module_size.py` reports `ALL OK`,
  `scripts/mcp_servers/git/repository_state.py` is at most 28,000 B (HEAD 32,618 B; expected about 23.5 KB
  after a 9,336 B move), and `scripts/mcp_servers/git/write_reconciliation.py` is at most 16,000 B
  (expected about 10.5 KB).
- `AC-2` (`REQ-009`): `uv run pytest tests/mcp_servers/git/ -p no:randomly` reports the same totals as at
  HEAD `98094f3b6a54f428e54212f63597bedf538d9db9`: `581 passed`, `0 failed`, with no case deleted or renamed.
  The Issue's `17 failed` baseline was verified against `196bf584a` with
  `uv run python tools/run_tests_at_ref.py` and is superseded by the HEAD numbers recorded in `Background`.
- `AC-3` (`REQ-005`): `scripts/mcp_servers/git/format_output.py` and
  `scripts/mcp_servers/git/write_protection_pipeline.py` each reach the component through one import block,
  with unchanged call arguments and unchanged verdict handling.
- `AC-4` (`REQ-009`): the full sequence passes: `uv run pytest tests/ -n logical -m "not repo_scan"`,
  `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not
  production_paths_allowed and not repo_scan"` with `uv run coverage xml` and
  `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, `uv run lint-imports`
  (10 contracts kept), `uv run ruff format --check` and `uv run ruff check` on the changed files,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and
  `uv run python tools/run_validation_gates.py`.
- `AC-5` (`REQ-010`): the mutation check makes `_reconcile_push` accept a mismatched remote ref,
  `tests/mcp_servers/git/test_git_write_postconditions.py::TestPushPostcondition::test_fails_when_the_remote_ref_differs_from_local_head`
  fails, and the change is reverted.
- `AC-6` (`REQ-007`, `REQ-008`): `docs/22_mcp/mcp_04_05_git.md` no longer states the reconciliation behavior
  is implemented in a named file; `uv run python tools/check_adr_reference.py`,
  `uv run python tools/check_adr_invariant_matrix.py`, and
  `uv run python .github/run_cited_adr_tests.py` (HEAD: `All 137 cited ADR invariant tests passed`) pass.
- `AC-7` (`REQ-006`): `uv run python tools/check_mock_patch_targets.py` reports no finding for any moved
  symbol, and no test carries a `# mock-patch-ok:` dismissal.

## Tests
- Characterization before the move (`REQ-009`): record
  `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` at HEAD (`581 passed, 0 failed`) and the moved
  component's cases green today: `tests/mcp_servers/git/test_repository_state.py::TestRemoteQueryShape`,
  `::TestPostconditionEvidenceGaps`, `::TestPerOperationPostconditions`, and
  `tests/mcp_servers/git/test_git_write_postconditions.py::TestPullPostcondition`, `::TestPushPostcondition`.
- After the move (`REQ-006`, `REQ-009`): the same command, plus the caller-facing modules run together:
  `uv run pytest tests/mcp_servers/git/test_format_output.py tests/mcp_servers/git/test_git_write_postconditions.py
  tests/mcp_servers/git/test_git_service_dispatch.py tests/mcp_servers/git/test_git_security_compliance.py
  tests/agent/test_secrets_masker.py -q`
- Determinism (`REQ-009`): repeat with `-p no:randomly` and confirm the result set is unchanged.
- Static (`REQ-004`, `REQ-003`, `REQ-006`): `tools/check_module_size.py`, `lint-imports`, `ruff`, `mypy`, and
  `tools/check_mock_patch_targets.py`.
- Coverage (`REQ-009`): the moved lines stay covered — `uv run diff-cover coverage.xml
  --compare-branch=master --fail-under=90` after the `--cov=scripts` run.
- Documentation consistency (`REQ-008`): `uv run python .github/run_cited_adr_tests.py` must stay at
  `All 137 cited ADR invariant tests passed`, and `tools/check_docs_consistency.py --domain mcp` must pass.
- Mutation (`REQ-010`): the relaxed decision breaks exactly the moved remote-ref case, then reverts.

## Documentation Impact
- Documentation must be updated, driven by `REQ-008`: the MCP server spec task scope in
  `docs/00_index.md` (`MCP server spec (overview, design, known issues)`) resolves to the git MCP server
  document, whose `git_push` policy paragraph stops naming the implementing file, per `skills/DESIGN.md`
  "Docs content policy — remove" and "Avoid implementation-reference duplication". No new Known Issues or
  Needs-Confirmation marker is expected, and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
  is not edited because `RepositoryState` and `RepositoryState.snapshot()` stay where that ADR cites them.

## Assumptions
- `HEAD` moving from `196bf584a` to `98094f3b6a54f428e54212f63597bedf538d9db9` does not change the module:
  its size is byte-identical (32,618 B) and its symbol map is unchanged, so the Issue's block measurements
  carry over (High confidence, measured with an AST pass over both blobs).
- A behavior-preserving split is safe because the reconciliation and query cases added by `83804f18e` and
  `f1a36ca17` still pin the current behavior: they pass at HEAD (`Confirmed by repository evidence`).
- `patch()` targets that name a module attribute keep working after the move when the module named is the
  module whose global the code reads; the plan therefore repoints them instead of adding dismissals
  (`High confidence`, enforced by `tools/check_mock_patch_targets.py`).
- The generated `AUTO-GENERATED` block in `docs/22_mcp/mcp_01_tool_ownership_matrix.md` lists ports and tool
  names only and no module names, so `tools/generate_reference_table.py --check` (currently `No drift found`)
  does not drift when a module is added (`Confirmed by repository evidence`).
- The git-mcp server is not running on this host: nothing listens on its configured `8014`
  (`ss -ltnp` shows only `8006`), so no live process holds these files (`Confirmed by repository evidence`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The Issue's `UNK-01` extraction boundary. The Issue recommends option (b) (trio plus query helpers). Measured: option (b) leaves `PostconditionResult` and the evidence helpers in `repository_state.py` while `reconcile_write` builds them and `verify_postcondition` calls `reconcile_write`, so a runtime import cycle appears between the two modules. | None missing: both directions are in the source at HEAD (`repository_state.py:288`, `:545`, `:547`, `:600-645`). | Adopted recommended option: option (c) minus `_capture_merge_in_progress`, `_capture_rebase_in_progress`, and `_query_or_default`, which the measurements show belong to `snapshot()`. The alternatives (a) and (b) are recorded here as rejected with their measured leftovers (27,337 B and 25,243 B). | False |
| UNK-02 | The new module's name. `write_reconciliation.py` is what the unpushed local landing used, and `implementations/done/20261211-095110_20_scripts_mcp_servers_git_write_reconciliation.py.md` records that row. | None missing: `scripts/mcp_servers/git/` contains no file of that name, and no active Plan names it as a target row. | Adopted recommended option: `scripts/mcp_servers/git/write_reconciliation.py`. Re-check before the implementation cycle that no newer gitreview row claims it. | False |
| UNK-03 | The Issue's `UNK-03`: a new test module for the moved cases, or the existing modules with repointed imports. | The Issue's stated motive is contradicted by measurement: `tests/mcp_servers/git/test_repository_state.py` is 69,015 B while `tests/agent/test_orchestrator.py` is 174,195 B, and no size gate reads `tests/`. | Adopted recommended option: keep the cases in their existing modules and change imports and `patch()` targets only. The alternative (a new `tests/mcp_servers/git/` module) is recorded in `Implementation Intent` with its extra `tools/check_test_taxonomy.py` cost. | False |
| UNK-04 | The Issue's census baselines are ref-specific, not HEAD-specific: `17 failed` at `196bf584a` (confirmed), 17 baseline entries (now 6), `136 groups with one failing` (now `All 137 passed`). | None missing: `tools/run_tests_at_ref.py` and `.github/run_cited_adr_tests.py` both ran at their stated refs. | Recorded in `Background`, `Problem`, `AC-2`, and `AC-6` as HEAD `98094f3b6a54f428e54212f63597bedf538d9db9` baselines. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/write_reconciliation.py` | Create | 2 production callers, 5 test modules, 1 doc | N/A: new file | N/A: new file | `rsync -av --delete` to `/opt/llm/scripts/` (`deploy/deploy.sh:75-80`) |
| `scripts/mcp_servers/git/repository_state.py` | Modify | also `git_models.py`, `git_server.py`, `git_service.py` read names that stay | 5 | Medium (2 authors, 59% top author) | same rsync (`deploy/deploy.sh:75-80`) |
| `scripts/mcp_servers/git/format_output.py` | Modify | ADR-012 Implementation References name `format_push()` | 6 | Medium (2 authors, 71% top author) | same rsync |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | ADR-012 Implementation References name `WriteProtectionPipeline.run()` | 6 | Medium (2 authors, 57% top author) | same rsync |
| `scripts/mcp_servers/git/errors.py` | Modify | every git module imports it; docstring only | 3 | Medium (2 authors, 80% top author) | same rsync |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | ADR-012 Invariant Matrix cites 4 of its classes | 8 | Medium (2 authors, 60% top author) | `rsync -av --delete` to `/opt/llm/tests/` (`deploy/deploy.sh:203-208`) |
| `tests/mcp_servers/git/test_format_output.py` | Modify | cited by ADR-012 Implementation References | 5 | Medium (2 authors, 85% top author) | same tests rsync |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | cited by ADR-012 Stage 7 rows | 6 | Medium (2 authors, 50% top author) | same tests rsync |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | cited by ADR-012 Implementation References | 7 | Medium (2 authors, 57% top author) | same tests rsync |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | 12 commits in 30 days; ADR-012 cites 19 of its cases | 12 | Medium (2 authors, 52% top author) | same tests rsync |
| `tests/agent/test_secrets_masker.py` | Modify | comment line only | 2 | Medium (2 authors, 63% top author) | same tests rsync |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | ADR-012 and `mcp_05_01_access-control-and-allowlists.md` cross-reference it | 14 | Medium (2 authors, 71% top author) | `rsync -av --delete` to `/opt/llm/docs/` (`deploy/deploy.sh:211-212`) |

## Design
- Boundary: the new module owns the reconcile trio, the bounded remote query (`query_remote_ref_shas`,
  `_resolve_remote_url`, `_redact_remote_url`), the verdict vocabulary (`PostconditionResult`), and the three
  evidence helpers (`_postcondition_passed`, `_evidence_gap`, `_evidence_contradiction`). The measured move is
  9,336 B; `repository_state.py` keeps `RepositoryState` (15,804 B), `normalize_path`, `_query_or_default`,
  the two capture helpers, and the guards, and imports the verdict vocabulary and `reconcile_write` from the
  new module.
- Cycle control: `repository_state.py`, `format_output.py`, and `write_protection_pipeline.py` import from
  `write_reconciliation.py`; `write_reconciliation.py` imports `mcp_servers.git.errors`,
  `shared.write_outcome`, and `git_ref_validation.normalize_branch_name` at runtime, and reads
  `RepositoryState` only inside `if TYPE_CHECKING:` — the pattern already used at `scripts/mcp_servers/audit.py:45`.
  `.importlinter` has no contract constraining a module inside `mcp_servers.git`, so this invariant is held by
  the import direction and a smoke import run, not by a new contract: `MUST NOT add an import-linter contract`
  per the Issue's constraint.
- Why the capture helpers and `_query_or_default` stay: `_capture_merge_in_progress()` and
  `_capture_rebase_in_progress()` are called only from `RepositoryState.snapshot()` and fill snapshot fields
  the moved verdict reads; `_query_or_default()` is the snapshot and guard query fallback (12 call sites) and
  `query_remote_ref_shas()` does not use it — it runs its own bounded `subprocess.run` and maps
  `OSError`/`TimeoutExpired` and a non-zero exit to the `None` gap marker.
- Unchanged contracts: the `PostconditionResult(ok, message, condition, outcome)` shape and its derived
  `rejection` property, the two condition codes `postcondition_unverifiable` and `postcondition_mismatch`,
  the `CONFIRMED_NOT_APPLIED` / `OUTCOME_UNKNOWN` attributions, and `GitConfig.query_window()` as the only
  computation of the bound — the component keeps taking the bound as an argument and reads no configuration.
- Module docstrings and `__all__` follow the package's existing shape; `tools/check_docstrings.py` verifies
  them read-only after the change.
- Predictable fallout check: the module-size gate is satisfied without a baseline entry (`REQ-004`); no skill
  size ceiling, pinned count, tool inventory, or generated block is affected (`docs/22_mcp/mcp_01_tool_ownership_matrix.md`
  lists tools, not modules); `tools/check_contract_drift.py` is out of scope because no `TOOL_LIST` entry or
  config key changes; the pre-existing 6 baseline-registered test failures are untouched and
  `tools/known_test_failures_baseline.txt` is not edited.

## Implementation steps
1. **Phase 1: Characterization baseline (no file change)**
   - [ ] Record `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` (`581 passed, 0 failed`) and
     `wc -c scripts/mcp_servers/git/repository_state.py` (32,618 B) as the before numbers (REQ-009; no
     `Implementation Target Files` row is touched in this phase)
   - [ ] Confirm the moved-component cases are green: `tests/mcp_servers/git/test_repository_state.py`
     `TestRemoteQueryShape`, `TestPostconditionEvidenceGaps`, `TestPerOperationPostconditions`, and
     `tests/mcp_servers/git/test_git_write_postconditions.py` `TestPullPostcondition`, `TestPushPostcondition`
     (REQ-009; rows `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`)
2. **Phase 2: Extraction and caller rewiring**
   - [ ] Create the new leaf module with the moved symbols verbatim, the `if TYPE_CHECKING:` read of
     `RepositoryState`, and `__all__` (REQ-001, REQ-003; row `scripts/mcp_servers/git/write_reconciliation.py`)
   - [ ] Remove the moved symbols from `scripts/mcp_servers/git/repository_state.py`, import them from the new
     module, trim `__all__` and the `subprocess` import, and restate its module docstring (REQ-002, REQ-003,
     REQ-004; row `scripts/mcp_servers/git/repository_state.py`)
   - [ ] Rewire `scripts/mcp_servers/git/format_output.py` and `scripts/mcp_servers/git/write_protection_pipeline.py`
     import blocks with unchanged calls (REQ-005; rows `scripts/mcp_servers/git/format_output.py`,
     `scripts/mcp_servers/git/write_protection_pipeline.py`)
   - [ ] Update the attribution-point citation in `scripts/mcp_servers/git/errors.py` without touching any
     vocabulary (REQ-007; row `scripts/mcp_servers/git/errors.py`)
3. **Phase 3: Test-side import and patch-target follow-through**
   - [ ] Repoint the module and function-level imports and the 6 patch targets in
     `tests/mcp_servers/git/test_repository_state.py` (REQ-006; row `tests/mcp_servers/git/test_repository_state.py`)
   - [ ] Repoint the 2 patch targets in `tests/mcp_servers/git/test_format_output.py` (REQ-006; row
     `tests/mcp_servers/git/test_format_output.py`)
   - [ ] Repoint the `PostconditionResult` import and the 1 patch target in
     `tests/mcp_servers/git/test_git_write_postconditions.py`, leaving the pipeline spy patch as is (REQ-006;
     row `tests/mcp_servers/git/test_git_write_postconditions.py`)
   - [ ] Repoint the `PostconditionResult` import and the 1 patch target in
     `tests/mcp_servers/git/test_git_service_dispatch.py` (REQ-006; row `tests/mcp_servers/git/test_git_service_dispatch.py`)
   - [ ] Repoint the `PostconditionResult` import and the 2 module-object patch sites in
     `tests/mcp_servers/git/test_git_security_compliance.py` (REQ-006; row `tests/mcp_servers/git/test_git_security_compliance.py`)
   - [ ] Update the citation comment in `tests/agent/test_secrets_masker.py` (REQ-006; row
     `tests/agent/test_secrets_masker.py`)
4. **Phase 4: Documentation citation removal**
   - [ ] Remove the named-file implementation statement for `reconcile_write()` / `query_remote_ref_shas()` in
     the `git_push` policy paragraph without re-pointing it, and re-check the Stage 7 paragraph's remaining
     citations (REQ-008; row `docs/22_mcp/mcp_04_05_git.md`)
5. **Phase 5: Full validation, mutation check, and deployment sync**
   - [ ] Run `uv run python tools/check_module_size.py`, `uv run lint-imports`,
     `uv run python tools/check_mock_patch_targets.py`, `uv run python tools/check_test_taxonomy.py`,
     `uv run python tools/check_docstrings.py`, `uv run python tools/generate_reference_table.py --check`,
     `uv run ruff format --check` and `uv run ruff check` on the changed files,
     `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and the import-cycle smoke
     `uv run python -c "import mcp_servers.git.repository_state, mcp_servers.git.write_reconciliation"`
     (REQ-003, REQ-004, REQ-006; no new row)
   - [ ] Run `uv run pytest tests/ -n logical -m "not repo_scan"`,
     `uv run python tools/compare_test_baseline.py`, the `--cov=scripts` run with `uv run coverage xml` and
     `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`,
     `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py`,
     `uv run python tools/check_docs_consistency.py --domain mcp`,
     `uv run python .github/run_cited_adr_tests.py`, and `uv run python tools/run_validation_gates.py`
     (REQ-009, REQ-008; no new row)
   - [ ] Run the mutation check on the moved decision and revert it (REQ-010; row
     `scripts/mcp_servers/git/write_reconciliation.py`)
   - [ ] Deploy: run `deploy/deploy.sh` so `scripts/`, `tests/`, and `docs/` reach `/opt/llm/` with the new
     module, then confirm the deployed pair exists and no process holds the files (git-mcp listens on 8014 and
     nothing listens there today) (REQ-009; rows `scripts/mcp_servers/git/write_reconciliation.py`,
     `scripts/mcp_servers/git/repository_state.py`, `docs/22_mcp/mcp_04_05_git.md`)

### Release units
**Unit**: extraction-and-follow | **Phases**: 2, 3 | **Reason**: Phase 2 breaks the package import and the test-side mocks until Phase 3 repoints the imports and patch targets, so neither member passes validation alone; Phase 4 and Phase 5 are validated on their own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/write_reconciliation.py` | Static size gate plus import-cycle smoke | `uv run python tools/check_module_size.py`; `uv run python -c "import mcp_servers.git.repository_state, mcp_servers.git.write_reconciliation"` | `ALL OK`; the new module is at most 16,000 B; both imports succeed in either order |
| `scripts/mcp_servers/git/repository_state.py` | Static size gate | `uv run python tools/check_module_size.py` | at most 28,000 B with `tools/check_module_size_baseline.txt` still 0 bytes |
| `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/write_protection_pipeline.py` | Unit (existing caller cases) | `uv run pytest tests/mcp_servers/git/test_format_output.py tests/mcp_servers/git/test_git_write_postconditions.py -q` | unchanged pass counts, no new failure |
| `scripts/mcp_servers/git/errors.py` | Static plus docstring check | `uv run python tools/check_docstrings.py`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | clean; the vocabulary inventory unchanged |
| `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/agent/test_secrets_masker.py` | Unit plus patch-target gate | `uv run pytest tests/mcp_servers/git/ -p no:randomly -q`; `uv run python tools/compare_test_baseline.py`; `uv run python tools/check_mock_patch_targets.py`; `uv run python tools/check_test_taxonomy.py` | `581 passed`, `new failures: 0`, no mock-patch finding, taxonomy clean |
| `docs/22_mcp/mcp_04_05_git.md` | Documentation consistency gates | `uv run python tools/check_docs_consistency.py --domain mcp`; `uv run python tools/check_adr_reference.py`; `uv run python tools/check_adr_invariant_matrix.py`; `uv run python .github/run_cited_adr_tests.py`; `uv run python tools/generate_reference_table.py --check` | all pass; `All 137 cited ADR invariant tests passed`; `No drift found` |
| whole diff | Full gate sequence and coverage | `uv run pytest tests/ -n logical -m "not repo_scan"`; `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`; `uv run coverage xml`; `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`; `uv run lint-imports`; `uv run python tools/run_validation_gates.py` | suite unchanged against HEAD's registered 6 baseline failures; coverage at or above 90 % on changed lines; 10 contracts kept; every selected gate `Pass` |

## Risks
- **Risk**: a left-behind `patch()` target silently stops intercepting, so a case that must fail would pass →
  **Mitigation**: `REQ-006` enumerates the 12 patch sites from the consumer scan, the
  `tools/check_mock_patch_targets.py` gate is in `AC-7`, and `AC-5` proves the moved decision is still covered
  by a failing mutation.
- **Risk**: the `if TYPE_CHECKING:` read is mistaken for a runtime import and `PostconditionResult` ends up in
  both modules, creating the cycle the Plan exists to avoid → **Mitigation**: `REQ-003` plus the import-order
  smoke run in Phase 5; the runtime imports of the new module are fixed to `errors.py`, `shared.write_outcome`,
  and `git_ref_validation`.
- **Risk**: the docs citation removal trips a stale-claim gate (`check_docs_consistency.py --domain mcp`,
  `check_adr_reference.py`) → **Mitigation**: only the named-file statement in the `git_push` paragraph is
  removed; citations that stay accurate (`RepositoryState.verify_postcondition`, `RepositoryState.snapshot()`)
  and ADR-012 are left untouched, and the gates run in Phase 5.
- **Risk**: moving a snapshot helper by mistake (the capture helpers or `_query_or_default`) reintroduces a
  two-way import → **Mitigation**: `REQ-002` names them as staying, with the call-site evidence recorded in
  `Design`.
- **Risk**: `tools/generate_reference_table.py --check` reports drift because `scripts/mcp_servers/` is a
  generated-reference domain (`rules/tool-gates.md` row 45) → **Mitigation**: the guarded block lists ports and
  tool names only and the tool inventory does not change; if the gate reports drift, the generator refresh
  belongs to a follow-up work item rather than to this Plan's frozen rows.
- **Risk**: the pre-existing baseline-registered failures (6 entries, legacy-memory and `/memory` fences)
  change the suite totals and hide a real regression → **Mitigation**: `tools/compare_test_baseline.py` is the
  gate that separates registered failures from new ones; the baseline file is not edited.
- **Risk**: the deployed copy under `/opt/llm/scripts/mcp_servers/git/` keeps the old single-file layout while
  the repository splits → **Mitigation**: Phase 5 runs `deploy/deploy.sh` and confirms both deployed modules;
  nothing listens on the git-mcp port 8014 today, so no live process holds the files.
- **Risk**: a later gitreview row claims `write_reconciliation.py` → **Mitigation**: `UNK-02` re-checks the
  name before the implementation cycle starts.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterization baseline: record the HEAD census and module size, confirm the moved-component cases are green | Completed | 20261213-190030 | 20261213-190030 | REQ-009 REQ-009 HEAD baseline 581 passed 0 failed recorded before the move, 32618 B, zero delta after the move |
| 2 | Extract into `scripts/mcp_servers/git/write_reconciliation.py`, trim `scripts/mcp_servers/git/repository_state.py`, rewire the two callers, update `scripts/mcp_servers/git/errors.py` | Completed | 20261213-190030 | 20261213-190030 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-007 REQ-001 REQ-002 REQ-003 REQ-004 REQ-005 REQ-007, new module 10769 B, repository_state 23306 B, both callers rewired, errors citation re-pointed, moved bodies byte-identical except the normalize_branch_name swap |
| 3 | Follow the move through the test modules' imports and patch targets | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 12 patch sites, 5 in-test imports, 4 module import statements repointed, no mock-patch finding, no dismissal added |
| 4 | Remove the named-file implementation statement in `docs/22_mcp/mcp_04_05_git.md` | Completed | 20261213-190030 | 20261213-190030 | REQ-008 REQ-008 the parenthetical path citation removed, remaining citations resolve |
| 5 | Full validation, mutation check, and `deploy/deploy.sh` sync | Completed | 20261213-190030 | 20261213-190030 | REQ-003, REQ-004, REQ-006, REQ-008, REQ-009, REQ-010 REQ-004 REQ-006 REQ-009 REQ-010, full suite 19575 passed 0 new failures against the 6-entry baseline, diff-cover 98 percent, 10 contracts kept, AC-5 mutation caught. Deploy not run per the operator decision, the deploy step is left to the user after commit and push |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-134308_01_scripts_mcp_servers_git_write_reconciliation.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261213-134308_02_scripts_mcp_servers_git_repository_state.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261213-134308_03_scripts_mcp_servers_git_format_output.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-134308_04_scripts_mcp_servers_git_write_protection_pipeline.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-134308_05_scripts_mcp_servers_git_errors.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-134308_06_tests_mcp_servers_git_test_repository_state.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261213-134308_08_tests_mcp_servers_git_test_git_write_postconditions.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261213-134308_10_tests_mcp_servers_git_test_git_security_compliance.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-134308_11_tests_agent_test_secrets_masker.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-134308_12_docs_22_mcp_mcp_04_05_git.md.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-073522
- **Evidence revision**: 5500478af47ebd3bd4e73aa9fc20fa1f86cb40c9
- **Related target files**: `scripts/mcp_servers/git/write_reconciliation.py`,
  `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/format_output.py`,
  `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/errors.py`,
  `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_format_output.py`,
  `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`,
  `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/agent/test_secrets_masker.py`,
  `docs/22_mcp/mcp_04_05_git.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` row 1 and `Implementation Intent` row 2; measured block sizes in `Background` | `scripts/mcp_servers/git/write_reconciliation.py` | Phase 2 | AC-1, AC-3, AC-7 | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q`, `uv run python tools/check_module_size.py` | Explicit in issue |
| REQ-002 | Issue `Implementation Intent` row 3; measured call sites of `_query_or_default` and the capture helpers | `scripts/mcp_servers/git/repository_state.py` | Phase 2 | AC-1 | `uv run pytest tests/mcp_servers/git/test_repository_state.py -q` | Confirmed by repository evidence |
| REQ-003 | `repository_state.py:288` delegation, `:545`, `:547`, `:600-645` verdict construction; `scripts/mcp_servers/audit.py:45` precedent | `scripts/mcp_servers/git/write_reconciliation.py` | Phase 2 | AC-3, AC-4 | `uv run lint-imports`, the import-order smoke run | Derived from confirmed evidence |
| REQ-003 | same evidence, repository side of the import direction | `scripts/mcp_servers/git/repository_state.py` | Phase 2 | AC-3, AC-4 | `uv run lint-imports`, the import-order smoke run | Derived from confirmed evidence |
| REQ-004 | Issue `Constraints` row 2; `tools/check_module_size.py:43`, 0-byte baseline | `scripts/mcp_servers/git/write_reconciliation.py` | Phase 2, Phase 5 | AC-1 | `uv run python tools/check_module_size.py` | Explicit in issue |
| REQ-004 | same gate, shrinking side | `scripts/mcp_servers/git/repository_state.py` | Phase 2, Phase 5 | AC-1 | `uv run python tools/check_module_size.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` row 2; `format_output.py:42-47`, `write_protection_pipeline.py:29` | `scripts/mcp_servers/git/format_output.py` | Phase 2 | AC-3 | `uv run pytest tests/mcp_servers/git/test_format_output.py -q` | Explicit in issue |
| REQ-005 | same requirement, pipeline side | `scripts/mcp_servers/git/write_protection_pipeline.py` | Phase 2 | AC-3 | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q` | Explicit in issue |
| REQ-006 | consumer scan over `reconcile_write`, `query_remote_ref_shas`, `PostconditionResult`; `rules/tool-gates.md` row 41 | `tests/mcp_servers/git/test_repository_state.py` | Phase 3 | AC-2, AC-7 | `uv run python tools/check_mock_patch_targets.py`, `uv run pytest tests/mcp_servers/git/test_repository_state.py -q` | Derived from confirmed evidence |
| REQ-006 | patch targets at `:109`, `:845` | `tests/mcp_servers/git/test_format_output.py` | Phase 3 | AC-2, AC-7 | `uv run python tools/check_mock_patch_targets.py` | Derived from confirmed evidence |
| REQ-006 | `:43` import, `:610` patch target, `:658-687` spy | `tests/mcp_servers/git/test_git_write_postconditions.py` | Phase 3 | AC-2, AC-5, AC-7 | `uv run python tools/check_mock_patch_targets.py`, `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q` | Derived from confirmed evidence |
| REQ-006 | `:41` import, `:1585` patch target | `tests/mcp_servers/git/test_git_service_dispatch.py` | Phase 3 | AC-2, AC-7 | `uv run python tools/check_mock_patch_targets.py` | Derived from confirmed evidence |
| REQ-006 | `:33` import, `:3012`, `:3062` module-object patches | `tests/mcp_servers/git/test_git_security_compliance.py` | Phase 3 | AC-2, AC-7 | `uv run python tools/check_mock_patch_targets.py` | Derived from confirmed evidence |
| REQ-006 | comment at `:296` naming the moved helper's module | `tests/agent/test_secrets_masker.py` | Phase 3 | AC-6 | `uv run pytest tests/agent/test_secrets_masker.py -q` | Derived from confirmed evidence |
| REQ-007 | `errors.py:83` attribution-point citation | `scripts/mcp_servers/git/errors.py` | Phase 2 | AC-6 | `uv run python tools/check_docstrings.py`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Derived from confirmed evidence |
| REQ-008 | Issue `Documentation Impact` row 1; `mcp_04_05_git.md:99` | `docs/22_mcp/mcp_04_05_git.md` | Phase 4 | AC-6 | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python .github/run_cited_adr_tests.py` | Explicit in issue |
| REQ-009 | Issue `Acceptance Criteria` `AC-2`/`AC-4`; measured HEAD census (581 passed) and the 17-failed census at `196bf584a` | `tests/mcp_servers/git/test_repository_state.py` | Phase 1, Phase 5 | AC-2, AC-4 | `uv run pytest tests/mcp_servers/git/ -p no:randomly -q`, `uv run python tools/compare_test_baseline.py` | Confirmed by repository evidence |
| REQ-009 | census on the caller-facing modules | `tests/mcp_servers/git/test_git_write_postconditions.py` | Phase 1, Phase 5 | AC-2, AC-4 | `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` | Confirmed by repository evidence |
| REQ-009 | suite-wide totals against the 6 registered baseline entries | `scripts/mcp_servers/git/write_reconciliation.py` | Phase 5 | AC-4 | `uv run pytest tests/ -n logical -m "not repo_scan"`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Confirmed by repository evidence |
| REQ-010 | Issue `Acceptance Criteria` `AC-5` | `scripts/mcp_servers/git/write_reconciliation.py` | Phase 5 | AC-5 | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py::TestPushPostcondition::test_fails_when_the_remote_ref_differs_from_local_head -q` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-134308 -->
