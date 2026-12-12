# Extract the Git write-reconciliation component out of repository_state.py

## Priority
Medium

## Summary
`scripts/mcp_servers/git/repository_state.py` is 32,618 B against the 32,768 B module-size gate, so
150 B of headroom is all that remains on the module that now also owns the Git write-reconciliation
component. Move the reconciliation and bounded remote-query component into one leaf module under
`scripts/mcp_servers/git/` as a behavior-preserving refactor, restoring headroom and giving the
component its own owner and test module.

## Background
- `f1a36ca17 test(mcp-git): code-based pins, window and query cases, and two dispatch-pin
  stabilizations` and `83804f18e feat(mcp-git): termination windows, the one reconciliation decision,
  and the query window` (2026-12-12, the gitreview003 landing) put the reconciliation decision inside
  `repository_state.py`: `reconcile_write()` (`:522`), `_reconcile_pull()` (`:557`), `_reconcile_push()`
  (`:591`), and the bounded remote query `query_remote_ref_shas()` (`:491`). The Plan records the row
  ("one reconciliation component", `plans/done/20261211-080921_gitreview003_git-push-timeout-reconcile.md:186`).
  Explicit in code.
- Measured at HEAD `196bf584a`: `repository_state.py` is 32,618 B, the largest module under `scripts/`
  (next largest: `scripts/shared/mcp_health_contract.py` at 31,720 B). The gate is
  `DEFAULT_LIMIT = 32768` (`tools/check_module_size.py:43`) and `tools/check_module_size_baseline.txt`
  is empty (0 entries), so no baselined ceiling covers this module: headroom is 150 B.
  `uv run python tools/check_module_size.py` reports `ALL OK` today. Operationally observed.
- Measured block sizes in that module (line ranges at HEAD `196bf584a`): `reconcile_write` 1,387 B,
  `_reconcile_pull` 1,522 B, `_reconcile_push` 2,378 B (5,287 B, 126 lines for the reconcile trio);
  `query_remote_ref_shas` 1,162 B, `_query_or_default` 446 B, `_redact_remote_url` 212 B,
  `_resolve_remote_url` 280 B; the verdict vocabulary and evidence helpers `PostconditionResult`
  1,555 B, `_postcondition_passed` 164 B, `_evidence_gap` 436 B, `_evidence_contradiction` 574 B,
  `_capture_merge_in_progress` 420 B, `_capture_rebase_in_progress` 505 B. Explicit in code.
- Callers of the component: `scripts/mcp_servers/git/format_output.py:46` (import), `:383`, `:417`;
  `scripts/mcp_servers/git/write_protection_pipeline.py:29` (import), `:261`. Explicit in code.
- Test surface that reaches the component: `tests/mcp_servers/git/test_repository_state.py` imports
  `reconcile_write` (`:28`, cases at `:1281`, `:1463`, `:1478`);
  `tests/mcp_servers/git/test_git_write_postconditions.py` names it in 8 cases;
  `tests/mcp_servers/git/test_format_output.py` in 1. Explicit in code.
- A preserved alternative implementation of this split exists, unpushed, on the local branch
  `wip/gitreview003-local-landing` (commit `aac9022ab`): `scripts/mcp_servers/git/write_reconciliation.py`
  (422 lines: `TerminationWindows` `:60`, `PostconditionResult` `:86`, `ProcessGroupTimeout` `:138`,
  `terminate_process_group` `:158`, `termination_result_of` `:223`, `termination_write_outcome` `:237`,
  `_RemoteRefQuery` `:255`, `_query_remote_ref` `:263`, `redact_remote_url` `:332`, `reconcile_push`
  `:341`, `__all__` `:407`) plus the procedure documents
  `implementations/done/20261211-095110_20_scripts_mcp_servers_git_write_reconciliation.py.md` and
  `implementations/done/20261211-095110_21_scripts_mcp_servers_git_errors.py.md`. That branch was kept
  when the pushed gitreview003 landing superseded the same Plan locally; its production shape predates
  the landed design (it does not use `scripts/mcp_servers/git/errors.py::TerminationResult`).
  Operationally observed (`git show wip/gitreview003-local-landing:...`).
- The import-layer rule does not block the split: `.importlinter` declares 10 package-level contracts
  and none constrains a module inside `mcp_servers.git` beyond `mcp_servers-no-agent` and
  `agent-mcp-config-models`. Explicit in code.

## Problem
- 150 B of headroom means the next edit to `repository_state.py` — a Pending gitreview procedure, a
  test-side fix, or any added guard — can fail `tools/check_module_size.py` for reasons unrelated to
  the change being made.
- The module now holds three responsibilities in one file: the `RepositoryState` snapshot and its
  guard helpers (`:43-384`), the Stage 7 verdict vocabulary and evidence helpers (`:385-490`), and the
  interrupted-write reconciliation plus its bounded remote query (`:491-647`). `docs/22_mcp/mcp_04_05_git.md:144`
  describes `git_push`'s Stage 7 check as running through `reconcile_write()`, a component the same
  file also uses for path, ref, and protected-branch checks.
- The component has no test module of its own: its cases live inside the 68,674 B
  `tests/mcp_servers/git/test_repository_state.py`, the largest test module under `tests/`, which is
  also the file the Pending gitreview007 procedure
  `implementations/20261211-131037_3_tests_mcp_servers_git_test_repository_state.py.md` edits.

## Reason for Change
- The size pressure is created by the landing that just closed gitreview003 and will be paid by every
  later Git MCP change to this module; extracting now is cheaper than splitting under time pressure
  when a gate failure blocks an unrelated Plan.
- Behavior-preserving splits are safest immediately after a landing that added tests pinning the
  current behavior: `83804f18e` and `f1a36ca17` added the reconciliation and query cases that serve as
  characterization tests for this refactor.
- Ownership clarity: `reconcile_write` is called from two modules (`format_output.py`,
  `write_protection_pipeline.py`) and is the entry point the write-outcome contract documents, yet it
  currently shares a file with the repository guards.

## Implementation Intent
- Route the work through `skills/python-refactoring` (module split / cross-file move), not as a feature
  change: lock current behavior with characterization tests first, then move code, then re-measure.
- Move the interrupted-write component — `reconcile_write`, `_reconcile_pull`, `_reconcile_push`, and
  the bounded remote-query helpers they use — from `repository_state.py` into one new leaf module under
  `scripts/mcp_servers/git/`, keeping the delivered signature and verdict values unchanged.
- Keep `RepositoryState`, its snapshot and capture helpers, and the path/ref/protected-branch guards in
  `repository_state.py`, and keep the closed error vocabulary and `TerminationResult`/`Rejection`
  definitions in `scripts/mcp_servers/git/errors.py`.
- Decide the extraction boundary (see `UNK-01`) against the measured numbers in `Background`: the
  reconcile trio alone frees 5,287 B; adding the query and evidence helpers frees 12,041 B.
- Give the moved component its own test module so the reconciliation cases stop inflating the largest
  test module, and import the moved names from the two caller modules (`format_output.py:46`,
  `write_protection_pipeline.py:29`).
- Use the `wip/gitreview003-local-landing` branch and its two procedure documents as a reference for
  module shape and `__all__`, not as a source to merge.

## Target Files or Areas
- `scripts/mcp_servers/git/repository_state.py`
- `scripts/mcp_servers/git/write_reconciliation.py` (new leaf module; name subject to `UNK-02`)
- `scripts/mcp_servers/git/format_output.py` (import site only)
- `scripts/mcp_servers/git/write_protection_pipeline.py` (import site only)
- `tests/mcp_servers/git/test_repository_state.py`
- one new Git test module for the moved reconciliation cases (name subject to `UNK-03`)
- `docs/22_mcp/mcp_04_05_git.md`

## Required Changes
- Extract `reconcile_write`, `_reconcile_pull`, `_reconcile_push` and, per `UNK-01`, the bounded remote
  query helpers from `scripts/mcp_servers/git/repository_state.py` into one new leaf module.
- Update the two import sites (`scripts/mcp_servers/git/format_output.py:46`,
  `scripts/mcp_servers/git/write_protection_pipeline.py:29`) to the new module; keep the call shapes at
  `format_output.py:383,417` and `write_protection_pipeline.py:261` unchanged.
- Move the reconciliation cases out of `tests/mcp_servers/git/test_repository_state.py` into the new
  test module, keeping each case's subject unchanged.
- Re-measure both modules with `tools/check_module_size.py` after the move and record the numbers.
- Remove the implementation-location pointer in `docs/22_mcp/mcp_04_05_git.md:144` rather than pointing
  it at the new module, per `skills/DESIGN.md` "Docs content policy — remove".
- Record the before/after sizes and test census in the Plan's `Execution Status`.

## Constraints
- MUST NOT change behavior, exported names, verdict values, or the call sites' arguments: this is a
  behavior-preserving refactor, and `AC-2` is the gate on that.
- MUST NOT grow `tools/check_module_size_baseline.txt` or run `check_module_size.py --update-baseline`
  to pass: both the shrunk module and the new module must sit under the 32,768 B limit on their own
  (`tools/check_module_size.py:10-16`).
- MUST NOT move `Rejection`, `OK_REJECTION`, `TerminationResult`, or `GIT_DOMAIN_ERROR_CODES` out of
  `scripts/mcp_servers/git/errors.py`.
- MUST NOT re-apply the `wip/gitreview003-local-landing` production shape as a merge: it predates the
  landed design and replaces `scripts/mcp_servers/git/errors.py::TerminationResult`
  (`git diff --numstat 196bf584a..wip/gitreview003-local-landing -- scripts/mcp_servers/git/errors.py`
  reports `+8/-32`).
- MUST NOT add an import-linter contract unless the Plan proves one is needed; `mcp_servers-no-agent`
  and `agent-mcp-config-models` already bound the new module.
- MUST NOT touch `tools/known_test_failures_baseline.txt` or the 17 registered failures this refactor
  inherits.
- MUST NOT reopen `plans/done/20261211-080921_gitreview003_git-push-timeout-reconcile.md` or its
  archived procedures.

## Acceptance Criteria
- `AC-1`: `uv run python tools/check_module_size.py` reports `ALL OK` and `scripts/mcp_servers/git/repository_state.py`
  measures at most 28,000 B (HEAD: 32,618 B), with the new module at most 16,000 B.
- `AC-2`: `uv run pytest tests/mcp_servers/git/ -p no:randomly` reports the same totals as at HEAD
  `196bf584a` (17 failed, the rest passing), with no case deleted or renamed except for the module
  prefix of the moved reconciliation cases, and `uv run python tools/compare_test_baseline.py` reports
  `new failures: 0`.
- `AC-3`: `scripts/mcp_servers/git/format_output.py` and `scripts/mcp_servers/git/write_protection_pipeline.py`
  reach the moved component through one import each, with unchanged call arguments and unchanged
  verdict handling.
- `AC-4`: the full quality gate sequence passes: `uv run pytest tests/ -n logical -m "not repo_scan"`,
  `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not
  production_paths_allowed and not repo_scan"`, `uv run lint-imports` (10 contracts kept),
  `uv run ruff check .`, `uv run mypy .`, and `uv run python tools/run_validation_gates.py`.
- `AC-5`: mutation check per `skills/python-refactoring`: temporarily break one moved decision (for
  example make `_reconcile_push` accept a mismatched remote ref) and confirm a moved case fails, then
  revert.
- `AC-6`: `docs/22_mcp/mcp_04_05_git.md` no longer states the behavior is implemented in a named file,
  and `uv run python tools/check_adr_reference.py` and `uv run python tools/check_adr_invariant_matrix.py`
  pass.

## Testing Expectations
- Characterization first (before the move): run `uv run pytest tests/mcp_servers/git/` and record the
  passing set, and confirm the reconciliation cases at `tests/mcp_servers/git/test_repository_state.py:1281,1463,1478`
  and `tests/mcp_servers/git/test_git_write_postconditions.py` are green.
- After the move: the same command per `AC-2`, plus the two caller modules
  (`uv run pytest tests/mcp_servers/git/test_format_output.py tests/mcp_servers/git/test_git_write_postconditions.py`).
- Determinism: repeat with `-p no:randomly` and confirm the result set is unchanged.
- Static: `tools/check_module_size.py`, `lint-imports`, `ruff`, `mypy`, and the coverage gate at 90 %
  for the changed lines (`diff-cover coverage.xml --compare-branch=master --fail-under=90`).
- Documentation consistency: `uv run python .github/run_cited_adr_tests.py` — its result must stay as it
  is at HEAD (136 groups passing, the single failing group being the one
  `issues/20261211-225748_gittest001_git-guard-test-assertions.md` owns).
- Full sequence per `rules/toolchain.md`, including `uv run python tools/run_validation_gates.py`.

## Documentation Impact
- `docs/22_mcp/mcp_04_05_git.md`: the Stage 7 row at `:144` currently names `reconcile_write()`; after
  the move, drop the implementation-location statement instead of re-pointing it, per
  `skills/DESIGN.md` "Docs content policy — remove" and "Avoid implementation-reference duplication".
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` names
  `scripts/mcp_servers/git/repository_state.py` in its Components row (`:68`) and implementation list
  (`:217`) for `RepositoryState` and `RepositoryState.snapshot()`. Those citations stay valid as long as
  `RepositoryState` is not moved; `UNK-01` option (c) would move it and must then update the ADR and re-run
  `check_adr_reference.py` and `check_adr_invariant_matrix.py`.
- No new Known Issues or Needs-Confirmation marker is expected.

## Out of Scope
- The reconciliation algorithm, its windows, its query behavior, and the termination-result values.
- The accepted-remote-form policy and every other production module under `scripts/mcp_servers/git/`.
- The 17 `[DENIED]`/`Rejection` assertion migrations owned by
  `issues/20261211-225748_gittest001_git-guard-test-assertions.md`, and the guard-patch removal owned by
  `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md`.
- The Pending gitreview005 / 001 / 007 procedures and their target files.
- Splitting any other module that approaches the 32,768 B limit, and `tools/check_module_size.py` itself.
- `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py`.

## Dependencies
- `implementations/20261211-131037_3_tests_mcp_servers_git_test_repository_state.py.md` and
  `implementations/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md`
  (`Pending`) — `depends on`: land them before this refactor edits the same test modules, or record the
  edit order in the Plan.
- `issues/20261211-225748_gittest001_git-guard-test-assertions.md` and
  `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md` — `blocks` in part: this
  Issue's `AC-2` baseline is the census those Issues change, so the Plan must state which lands first.
- `plans/done/20261211-080921_gitreview003_git-push-timeout-reconcile.md` and its procedures —
  `blocked by` nothing here: the landed design is the starting point and is not reopened.
- Branch `wip/gitreview003-local-landing` (`aac9022ab`) — reference only, not a merge source.

## Unresolved Questions
- `UNK-01` (Needs confirmation, owner decision): the extraction boundary —
  - (a) the reconcile trio only (`reconcile_write`, `_reconcile_pull`, `_reconcile_push`): frees 5,287 B,
    leaves `repository_state.py` at about 27.3 KB;
  - (b) the trio plus the bounded remote-query helpers (`query_remote_ref_shas`, `_query_or_default`,
    `_resolve_remote_url`, `_redact_remote_url`): frees about 7.2 KB, leaves about 25.4 KB;
  - (c) (b) plus the verdict vocabulary and evidence helpers (`PostconditionResult`, `_evidence_gap`,
    `_evidence_contradiction`, `_postcondition_passed`, the two capture helpers): frees about 12.0 KB,
    leaves about 20.6 KB, and moves `PostconditionResult`, which `RepositoryState.verify_postcondition`
    and several test modules import.
  Recommendation: (b). It restores roughly 7 KB of headroom without moving a public type that the
  postcondition surface and its tests already import. Needs confirmation before implementation.
- `UNK-02` (不明): the new module's name. `write_reconciliation.py` is what the preserved branch used; the
  Plan must confirm it does not collide with a future gitreview row of the same name.
- `UNK-03` (`Needs confirmation`): whether the moved cases go into a new `tests/mcp_servers/git/` module or
  stay in `test_repository_state.py` importing from the new module. A new test module keeps the split
  visible but adds a file the Pending gitreview007 rows do not know about.
- Assumption (Medium confidence): the size pressure is the reason to act now, and no behavior change is
  wanted. If the owner wants the reconciliation redesign — for example a different query window or a
  storeless path — that is a separate Plan, not this Issue.

## AI Implementation Instruction
- Do not implement until `UNK-01` is answered and the Pending gitreview007 procedures for the same test
  modules have landed or the Plan records the edit order.
- Use `skills/python-refactoring`: declare refactoring-intent, write or confirm characterization tests
  before moving code, and keep the public API stable.
- Move code; do not rewrite it. No new decisions, no new guard conditions, no renames of `reconcile_write`
  or `PostconditionResult`.
- Keep `errors.py` as the only home of the closed condition vocabulary.
- Do not merge from `wip/gitreview003-local-landing`; read it for shape only.
- Report the measured byte sizes of both modules before and after in the Plan's `Execution Status`.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-113251
- **Related target files**: `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_reconciliation.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_repository_state.py`, `docs/22_mcp/mcp_04_05_git.md`
