## Goal
- Add `tools/run_tests_at_ref.py`, which runs the named test node IDs in a temporary `git worktree` created from a ref and always removes that worktree, so a failure observed at a ref is a property of that commit rather than of files carried over from the working tree; record the weak-verb exception for the tool name and make the tool index's pinned weak-verb count accurate.

## Priority
Low (the Issue's priority)

## Scope
- **In-Scope**: the new tool `tools/run_tests_at_ref.py` (worktree from a ref only, linked venv, `-p no:randomly`, named node IDs, exit-code mapping, cleanup on every path); its test module `tests/tools/test_run_tests_at_ref.py`; the `tools/TOOL_DESCRIPTIONS.md` row and the weak-verb count on `tools/TOOL_DESCRIPTIONS.md:5`; the `WEAK_VERB_TOOLS` entry in `tools/check_tool_descriptions_sync.py`; the count-drift test in `tests/tools/test_check_tool_descriptions_sync.py`.
- **Out-of-Scope**: re-running the whole suite at a ref (the Issue's Out of Scope); repairing the archival-rename incidents recorded in `issues/done/20261211-104222_gitrename001_detect-split-archival-renames.md`; changing `tools/compare_test_baseline.py`; adding a CI step or a `rules/tool-gates.md` row (the tool runs ad hoc, not at a defined trigger point); renaming `run_tests_at_ref.py`.
- **Dependencies**: `N/A: none`
  - **Depends on**: N/A: none

## Background
- The Issue's recorded procedure is a detached worktree in the scratchpad with the project `.venv` linked, `uv run --frozen pytest` run there, and the worktree removed (`issues/done/20261211-104227_testref001_run-tests-at-ref.md:10`, Operationally observed).
- No tool creates a worktree: `uv run python tools/find_tool.py worktree` returns only `tools/compare_worktree_with_remote.py`, which compares content and never executes anything; `tools/compare_test_baseline.py` compares a JUnit XML with the recorded baseline and never runs pytest (`tools/compare_test_baseline.py:6`, `tools/compare_test_baseline.py:201`). So the Issue's tool is still needed.
- The `stash` incident the Issue cites (`issues/done/20261211-104227_testref001_run-tests-at-ref.md:12`) is recorded at `issues/done/20261211-104222_gitrename001_detect-split-archival-renames.md:7` and `:10`, and that issue's fix names `git worktree` instead of `git stash` for baseline checks (`:21`, `:31`). This plan is the concrete tool for that recommendation.
- Measured in this cycle at `b8f2ccf25` in a scratch worktree: `git worktree add --detach` 1204 ms; one node run with `uv run --frozen pytest -p no:randomly` 2749 ms wall (8 passed, 0.32 s of pytest time); `git worktree remove --force` 209 ms, exit 0. Removal without `--force` exits 128 because the run leaves `.pytest_cache`, `.hypothesis`, and `.benchmarks` inside the worktree, so the tool's cleanup path needs `--force` for its own directory. Re-measured at `329a048b0`: add 1204 ms, `remove --force` 209 ms exit 0, plain `remove` exit 128 — the timings and the `--force` need hold at HEAD.
- `uv run --frozen` in a worktree with no `.venv` creates one (276 packages installed, observed in this cycle), which conflicts with the Issue's "the venv is linked, not recreated" constraint (`issues/done/20261211-104227_testref001_run-tests-at-ref.md:35`); a symlinked `.venv` runs exit 0, and calling the linked interpreter directly also runs exit 0.
- `pytest-randomly` is installed (`pyproject.toml:64`), so the single-node run must pass `-p no:randomly` for comparable output (`issues/done/20261211-104227_testref001_run-tests-at-ref.md:21`).
- Tool naming gate: `run` is not in `ALLOWED_VERBS` (`tools/check_tool_descriptions_sync.py:46`), so `run_tests_at_ref.py` needs a `WEAK_VERB_TOOLS` entry (`tools/check_tool_descriptions_sync.py:54`); an entry must name an existing tool, carry a reason, and keep its verb outside `ALLOWED_VERBS` (`tools/check_tool_descriptions_sync.py:91`).
- `tools/TOOL_DESCRIPTIONS.md:5` says "the five tools" while `WEAK_VERB_TOOLS` holds 6 entries at HEAD and 7 after this change, so the pinned count is already stale; the checker does not read the prose, so nothing fails today. Re-measured at `329a048b0` the prose still said five with 6 entries; at the current HEAD `98094f3b6` it reads "the seven tools" and `len(WEAK_VERB_TOOLS)` is 7, so the drift this plan identified was fixed by the change that landed in `125121392`.
- Baseline measured at `b8f2ccf25` before implementation (`rules/toolchain.md:136` command): 22 failed, 19416 passed, 1 skipped in 327.90 s (331 s wall), exit 1; `tools/known_test_failures_baseline.txt` held 23 entries then; at the current HEAD it holds 6 entries after the gittest001 removal (`3d4600774`), and the tool reports whatever the baseline holds at run time as "not mine". Re-measured at `329a048b0` with the same command: 4 failed, 19435 passed, 1 skipped in 334.90 s, exit 1; the 4 observed failures are 4 of the 6 baseline entries, so the other 2 are stale — `tests.docs.test_command_docs_sync.TestCommandDocsSync::test_memory_commands_in_registry` does not exist (the test at HEAD is `test_memory_commands_not_in_registry` and it passes), and `tests.tools.test_legacy_memory_surface_inventory::test_legacy_token_owners_match_the_enumeration` is not observed because the documented local command deselects the `repo_scan` marker. `uv run vulture scripts/ --min-confidence 80` reports 8 findings (exit 3); `uv run bandit -q -c pyproject.toml -r scripts/` exits 1 with 43 findings; the sibling `uv run bandit -q -c pyproject.toml tools/check_tool_descriptions_sync.py` is clean, so the new file must stay clean.
- Tools-test convention: an injected fake runner with no network and no real subprocess (`tests/tools/test_check_ci_results.py:4`); real subprocess execution is the `integration` marker (`pyproject.toml:150`), which CI runs (`tests/tools/` through `.github/workflows/ci.yml:95`) and local runs deselect (`rules/toolchain.md:136`). No module under `tests/tools/` carries the `integration` marker today, so this module is the first.
- `tools/` is not inside any import-linter contract (`importlinter` in `.importlinter`: no `tools` entry), and `tools/_tool_common.py` is the shared non-CLI helper that provides `REPO_ROOT` (`tools/_tool_common.py:21`), `run_git` (`tools/_tool_common.py:30`), the exit-code constants (`tools/_tool_common.py:24-26`), and the `subprocess` nosec pattern (`tools/_tool_common.py:16`).

## Problem
The check "is this failure also failing without my change?" is manual, easy to get wrong, and tempts `git stash`, which has already damaged an archival rename once. A hand-made directory can also contain files that are not in the ref, so a failure cannot be attributed to the commit being examined.

## Reason for Change
The same question arises in every full run that has an unrelated failure, and the workflows tell the executor to classify it against the baseline (`skills/code-implementation/workflow.md:426`, `rules/tool-gates.md:72`). A tool that builds the tree from the ref only, and that never touches the working tree, index, or stash, makes the answer attributable and removes the `stash` temptation.

## Implementation Intent
Add the tool as an ad hoc CLI in the documented convention (`main(argv) -> int`, exit `0` pass, `1` findings, `2` usage or environment error, `tools/TOOL_DESCRIPTIONS.md:17`), reuse `tools/_tool_common.py` for the git calls and exit codes, add its characterization test module with an injected fake runner plus one `integration` run at `HEAD`, add the `WEAK_VERB_TOOLS` entry with a reason, and reconcile the stale pinned count with a test that keeps it from drifting again.

## Requirements
- `REQ-001`: the worktree is created from the ref with `git worktree add --detach`; no file is copied from the working tree.
- `REQ-002`: the venv is linked, never recreated, and the tool makes no network access.
- `REQ-003`: the run executes the given node IDs with `-p no:randomly`.
- `REQ-004`: the worktree is removed on the success path and on every failure path, through a `finally` block, using `--force` because the run leaves cache directories inside the tool's own directory.
- `REQ-005`: a failing node is reported with pytest's exit code, and the process exit code follows the tool convention mapping in `tools/TOOL_DESCRIPTIONS.md:17`.
- `REQ-006`: the tool never modifies the working tree, index, or stash; the only repository-state change is the worktree metadata that `git worktree add` and `remove` maintain for its own directory.
- `REQ-007`: `tools/TOOL_DESCRIPTIONS.md` gains the tool row, `run_tests_at_ref.py` gets a `WEAK_VERB_TOOLS` entry with a reason, and the pinned weak-verb count on line 5 matches the entry count.
- `REQ-008`: the test modules are red before the change and green after it, the real subprocess run carries the `integration` marker, and the new-tool sequence of `routing.md` passes.

## Implementation Target Files
**Freeze status**: Frozen (all five rows `Verified` per Initial validation; the overlap check below lists candidates only)

**Verification note (duplicate cycle, 20261213)**: this plan was processed twice — once at `b8f2ccf25` (this document, archived) and once again in the `memo2.md` cycle at `329a048b0`. The second pass produced no new target-file rows and no new procedure document, so the procedures of prefix `20261212-233454` remain the output of this plan. The second pass's findings are recorded above: the `tests/conftest.py` citation, the baseline re-measurement, the pinned weak-verb count, and the re-measured overlap. The duplicate documents generated by the second pass were removed.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_run_tests_at_ref.py` | Create | New characterization test module for the tool, written first against the intended contract: injected fake runner for argv, ref resolution, worktree lifecycle, cleanup on failure, and exit mapping; plus one real single-node run at `HEAD` marked `integration` | REQ-008, AC-6, AC-7 | Convention of `tests/tools/test_check_ci_results.py:4`; `integration` marker `pyproject.toml:150`; module does not exist at HEAD (`b8f2ccf25`, checked in Step 8b) | the module itself | Verified |
| `tools/run_tests_at_ref.py` | Create | New ad hoc tool: resolves a ref, creates a detached worktree from that ref only, links the venv, runs the named node IDs with `-p no:randomly`, prints the result and pytest's exit code, and removes the worktree in `finally` | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, AC-1, AC-2, AC-3, AC-4, AC-5 | Does not exist at HEAD (`b8f2ccf25`, checked in Step 8b); `routing.md:50` "Adding a new tool"; reuses `tools/_tool_common.py:21,24-26,30` | `tests/tools/test_run_tests_at_ref.py` | Verified |
| `tools/check_tool_descriptions_sync.py` | Modify | Add the `run_tests_at_ref.py` entry to `WEAK_VERB_TOOLS` with the reason, because `run` is not an allowed verb and a rename needs the maintainer's confirmation | REQ-007, AC-8 | `tools/check_tool_descriptions_sync.py:46,54,91` | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Add the tool row, and reconcile the weak-verb prose count on line 5, which is stale at HEAD (says five, `WEAK_VERB_TOOLS` holds 6, becomes 7) | REQ-007, AC-8 | `tools/TOOL_DESCRIPTIONS.md:5`; the checker compares the catalog against the live directory (`tools/check_tool_descriptions_sync.py:64-70`) | `uv run python tools/check_tool_descriptions_sync.py` | Verified |
| `tests/tools/test_check_tool_descriptions_sync.py` | Modify (Fallout) | Add the test that keeps the pinned weak-verb count in `tools/TOOL_DESCRIPTIONS.md` equal to `len(WEAK_VERB_TOOLS)`, so this change's own count update cannot drift again | REQ-007, AC-8 | The count is already stale at HEAD; the existing tests in this module exercise `find_naming_violations` (`tests/tools/test_check_tool_descriptions_sync.py:65,71,74`) | the new test in this module | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_tool_common.py` | Shared `REPO_ROOT`, `run_git`, and exit-code constants the tool must reuse instead of re-implementing a git runner | `tools/run_tests_at_ref.py`, REQ-005, REQ-006 |
| `tools/known_test_failures_baseline.txt` | The recorded known-failure set the tool's result is compared against by the caller; the tool does not read or change it | REQ-005 |
| `tests/conftest.py` | Explains why running in a worktree is safe: the isolation root is built from `config/` and `schemas/` relative to the file's own repository root (`tests/conftest.py:64-69`); `tests/conftest.py:38-40` is the `sys.path` block for `scripts/` and `tools/`, not the isolation root | `tools/run_tests_at_ref.py`, REQ-006 |
| `pyproject.toml` | `pytest-randomly` (`pyproject.toml:64`) and the `integration` marker definition (`pyproject.toml:149-156`) | REQ-003, REQ-008 |
| `.github/workflows/ci.yml` | Confirms CI runs every test including `integration`, so no new CI step is needed (`.github/workflows/ci.yml:95`) | REQ-008, Assumptions |
| `rules/toolchain.md` | The documented local sequence and the timings the tool's measurements are compared against (`rules/toolchain.md:115,136,143`) | Validation plan |
| `routing.md` | The new-tool validation sequence (`routing.md:50-70`) | REQ-008 |
| `issues/done/20261211-104222_gitrename001_detect-split-archival-renames.md` | The incident that names `git worktree` as the replacement for `git stash` in baseline checks (`:21,31`) | Background, Reason for Change |

## Acceptance Criteria
- AC-1: the worktree path is created by `git worktree add --detach <path> <ref>` and no copy operation touches the working tree.
- AC-2: the venv is linked (symlink), and the tool never runs an install or sync command.
- AC-3: the executed argv contains `-p no:randomly` and exactly the node IDs given on the command line.
- AC-4: the worktree is removed on the success path and on a failing-run path; the removal uses `--force` only for a directory the tool created.
- AC-5: a failing node prints pytest's exit code and the process exits `1`; a usage or environment error exits `2`; a passing node exits `0`.
- AC-6: the new test module is red before the tool exists and green after it.
- AC-7: the real single-node run at `HEAD` passes in CI and is skipped locally under the documented local selection.
- AC-8: `uv run python tools/check_tool_descriptions_sync.py` passes with the row, the weak-verb entry, and the reconciled count, and the count test fails when the prose number and the entry count disagree.

## Tests
- `tests/tools/test_run_tests_at_ref.py` (characterization, injected fake runner, no network and no real subprocess, following `tests/tools/test_check_ci_results.py:4`): ref resolution, argv construction, `-p no:randomly`, symlink-not-copy of the venv, the `--detach` form, cleanup on a failing run and on an exception, and the exit-code mapping (REQ-001, REQ-003, REQ-004, REQ-005, REQ-006, AC-1, AC-3, AC-4, AC-5, AC-6).
- One `integration` test in the same module that runs a trivial node at `HEAD` through the tool and asserts the reported exit code; the test skips when its own module is not yet in `HEAD`, so it is deterministic before the commit lands and runs in CI afterwards (`pyproject.toml:150`, `.github/workflows/ci.yml:95`, AC-7).
- `tests/tools/test_check_tool_descriptions_sync.py`: a test that the weak-verb prose count equals `len(WEAK_VERB_TOOLS)` after this change (REQ-007, AC-8).
- Mutation check: remove the `finally` cleanup and confirm the cleanup test fails; remove `-p no:randomly` and confirm its test fails; remove the weak-verb entry and confirm `check_tool_descriptions_sync.py` reports the naming violation (REQ-008, AC-8).
- Tool validation sequence of `routing.md` "Adding a new tool": `uv run ruff format tools/run_tests_at_ref.py`, `uv run ruff check tools/run_tests_at_ref.py --fix`, `uv run mypy tools/run_tests_at_ref.py`, `uv run bandit tools/run_tests_at_ref.py`, and a smoke run on live data (`uv run python tools/run_tests_at_ref.py HEAD <node id>`), with commands and exit codes recorded (REQ-008).
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term` and `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`; the tool's exit-mapping and cleanup branches move from uncovered to covered (REQ-008).

## Documentation Impact
- `tools/TOOL_DESCRIPTIONS.md` gains the tool row and the reconciled weak-verb count (the Issue's Documentation Impact, `tools/TOOL_DESCRIPTIONS.md:5`).
- `docs/*.md`: `N/A: no docs document the tools/ naming convention, the exit-code convention, or worktree execution; the tool row is the documentation for this change`.

## Assumptions
- The worktree metadata under `.git/worktrees/` is an accepted state change, because the Issue explicitly permits `git worktree add --detach` and the removal of its own directory (`issues/done/20261211-104227_testref001_run-tests-at-ref.md:34`).
- Cache directories written by pytest are inside the tool's own worktree, so `--force` can never discard a user file outside it.
- The `tools/` overlap with the kdsync001 Plan (`tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_check_tool_descriptions_sync.py`) is compatible: both plans add rows, and whichever lands second must re-read the file before editing.
- `tests/tools/` is outside the classified test areas, so the new module needs no taxonomy marker; it carries the Plan and REQ citation in its docstring, following `tests/tools/test_check_ci_results.py:4`.
- Step 8b overlap judgment (`check_plan_target_overlaps.py`, report-only): `tools/TOOL_DESCRIPTIONS.md` is also targeted by `plans/20261212-190041_kdsync001_known-deviation-sync-scope.md` and `plans/20261212-192638_ovlap001_show-overlap-row-details.md`. Judged compatible: each Plan edits a different row of the catalog (this Plan adds the `run_tests_at_ref.py` row and reconciles the weak-verb count on `tools/TOOL_DESCRIPTIONS.md:5`, kdsync001 extends that tool's own row, ovlap001 names options on the overlap and finalize rows), and none of them changes the checker's behavior, so no sequencing dependency is needed; whichever Plan lands second must re-read the file before editing. Re-measured at `329a048b0`, after kdsync001 and ovlap001 were archived: the only active plan still targeting `tools/TOOL_DESCRIPTIONS.md` is `plans/20261212-211633_testhost001_host-independent-tests.md`, and the same compatibility judgment applies to it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the linked `.venv` is enough on every host, including the CI runner | Worked on this host only (`issues/done/20261211-104227_testref001_run-tests-at-ref.md:55`) | Recommended option adopted: link the venv from the repository's `.venv` by default with a `--venv` override, and exit `2` when the link target does not exist. Reported for owner confirmation; the alternative is calling the linked interpreter directly, which was also measured exit 0 | False |
| UNK-02 | Whether the process exit code should be pytest's raw code or the convention mapping, since pytest can exit 3, 4, and 5 for internal, collection, and usage errors | The Issue's Acceptance Criteria say "reported with the pytest exit code" (`:38`), while `tools/TOOL_DESCRIPTIONS.md:17` fixes 0/1/2 and callers map any non-zero to `Fail` | Recommended option adopted: print pytest's raw exit code and map it to 0/1/2; recorded as a deviation, not a change to the convention. Reported for owner confirmation | False |
| UNK-03 | Whether the pinned weak-verb count test is in scope, since the Issue asked only for the tool row | No checker compares the prose count with `len(WEAK_VERB_TOOLS)` today; the count is stale at HEAD | Recommended option adopted: reconcile the count and add the test; the minimum alternative is updating the number only. Reported as the Fallout row of `Implementation Target Files` | False |
| UNK-04 | Whether CI needs a dedicated step for this tool | No measurement of a CI-only gate; CI already runs every test at `.github/workflows/ci.yml:95` | Recommended option adopted: no CI change and no `rules/tool-gates.md` row, because the tool runs ad hoc at no defined trigger point (`routing.md:68-70`). Reported for owner confirmation | False |

## Affected areas

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/run_tests_at_ref.py` | Create | Low, ad hoc CLI with no callers | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_run_tests_at_ref.py` | Create | Low, new module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/check_tool_descriptions_sync.py` | Modify | Medium, run as a pre-commit hook and a CI `lint` step | 3 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low, catalog text compared against the live directory by the checker | 141 | Low (68.6% top author) | not applicable (not rsynced) |
| `tests/tools/test_check_tool_descriptions_sync.py` | Modify | Low, existing module | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (5 target files), decided in Step 3 and recorded here. The reasons: a new tool's observable behavior is runtime-facing for the pre-commit hook and the CI `lint` step that read `tools/TOOL_DESCRIPTIONS.md`, and the change starts real subprocesses (`git` and `pytest`), which is runtime-facing for the `integration` suite that CI runs.
- Architecture: one new CLI module with no new responsibility. Git access stays owned by `tools/_tool_common.py`; the tool owns only the worktree lifecycle. No import graph change: `tools/` is not in an import-linter contract and no module imports the new file (consumer scan: `grep` for `run_tests_at_ref` finds no importer).
- Public contract: `main(argv: list[str] | None = None) -> int`, `__main__` calls `sys.exit(main(...))`, `main(None)` does not read the caller's `sys.argv` unless documented (`tools/TOOL_DESCRIPTIONS.md:17`). Positional arguments are `ref` and one or more `node_id`s; options are `--venv PATH` (default `REPO_ROOT/.venv`) and `--worktree-dir PATH` (default a fresh temporary directory), and `--json` is not added because the CLI convention lists it only for existing tools.
- Data ownership: nothing is persisted. The tool owns the worktree path and the exit-code mapping; the caller owns the comparison with `tools/known_test_failures_baseline.txt`.
- Error handling: an unresolvable ref, a missing venv link target, and a worktree path that is not inside the tool's own temporary root are usage or environment errors (`return 2`), following the explicit-`return 2` examples named in `tools/TOOL_DESCRIPTIONS.md:17`; a failing node is a finding (`return 1`). `subprocess` use keeps the fixed-argv, no-shell pattern with the `# nosec B404`/`# nosec B603` comments used by `tools/_tool_common.py:16,58`.
- Cleanup: `git worktree remove --force` in `finally`, then `git worktree prune` only when the removal itself failed. Only a directory the tool created is removed.
- Tests: red-first fixture tests with an injected fake runner, plus one `integration` run at `HEAD` guarded by a check that the module exists in the ref, so the module is deterministic before the commit lands.

## Implementation steps
1. **Phase 1: Red-first companion test module**
   - [ ] Write `tests/tools/test_run_tests_at_ref.py` against the contract with an injected fake runner (argv, ref resolution, `--detach`, venv symlink, cleanup on the success path and on a failing run, exit-code mapping) and the `integration` single-node run at `HEAD` with the ref-existence guard, so the assertions are red before row 2 exists (REQ-008, AC-3, AC-4, AC-5, AC-6, AC-7; row 1).
2. **Phase 2: Tool implementation**
   - [ ] Implement `tools/run_tests_at_ref.py` on top of `tools/_tool_common.py` — ref resolution, `git worktree add --detach`, the venv link, the `-p no:randomly` run, printing the result and pytest's exit code, and cleanup in `finally` with `--force` limited to the tool's own temporary root (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, AC-1, AC-2, AC-3, AC-4, AC-5; row 2).
3. **Phase 3: Weak-verb entry**
   - [ ] Add the `run_tests_at_ref.py` entry to `WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py` with its reason (REQ-007, AC-8; row 3).
4. **Phase 4: Catalog row and pinned count**
   - [ ] Add the tool row to `tools/TOOL_DESCRIPTIONS.md` and reconcile the weak-verb prose count on `tools/TOOL_DESCRIPTIONS.md:5` (REQ-007, AC-8; row 4).
5. **Phase 5: Count-drift test**
   - [ ] Add to `tests/tools/test_check_tool_descriptions_sync.py` the test that keeps the prose count equal to `len(WEAK_VERB_TOOLS)` (REQ-007, AC-8; row 5).
6. **Phase 6: Validation sequence**
   - [ ] Run the new-tool sequence of `routing.md`, the coverage and diff-cover commands of `rules/toolchain.md`, and `uv run python tools/run_validation_gates.py`; record commands and exit codes (`routing.md:66`, REQ-008). This phase modifies no target file.

### Release units
**Unit**: red tests first | **Phases**: 1, 2 | **Reason**: row 1 cannot pass until row 2 exists, so Phase 1 cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_run_tests_at_ref.py` | Unit, fixture-first with an injected fake runner | `uv run pytest tests/tools/test_run_tests_at_ref.py` | Red before Phase 2; green after it; the cleanup, `-p no:randomly`, symlink, and exit-mapping tests pass |
| `tests/tools/test_run_tests_at_ref.py` | Integration, real subprocess | `uv run pytest tests/tools/test_run_tests_at_ref.py -m integration` | Skipped locally before the commit lands (the module is not in `HEAD`); passes in CI and after the commit, exit 0 |
| `tools/run_tests_at_ref.py` | Tool sequence | `uv run ruff format tools/run_tests_at_ref.py`, `uv run ruff check tools/run_tests_at_ref.py --fix`, `uv run mypy tools/run_tests_at_ref.py`, `uv run bandit tools/run_tests_at_ref.py` | Clean, no new finding (the sibling `tools/check_tool_descriptions_sync.py` is clean at HEAD) |
| `tools/run_tests_at_ref.py` | Live data smoke run | `uv run python tools/run_tests_at_ref.py HEAD tests/tools/test_check_tool_descriptions_sync.py` | Worktree created from `HEAD` only, node runs, the result and pytest's exit code are printed, the worktree is removed; exit 0 on this host; timings consistent with the measured 1.2 s add and 0.2 s remove |
| `tools/run_tests_at_ref.py` | Mutation check | remove the `finally` cleanup, then re-run the unit module; remove `-p no:randomly`, then re-run | Each removal makes its own test fail |
| `tests/tools/test_check_tool_descriptions_sync.py` | Unit | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` | Green; the new count test fails when the prose number is changed without changing the entry count |
| `tools/TOOL_DESCRIPTIONS.md` | Documentation consistency | `uv run python tools/check_tool_descriptions_sync.py` | Passes with the row, the weak-verb entry, and the reconciled count |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py`, plus `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90` | Lint, type, security, and coverage gates pass; the tool's cleanup and exit-mapping branches are covered |

## Risks
- **Risk**: the tool's cleanup needs `--force`, which contradicts the general rule against force operations, because pytest writes cache directories inside the worktree (measured exit 128 without it) → **Mitigation**: `--force` is applied only to a path the tool created inside its own temporary root; the tool refuses to remove any path outside that root, and the acceptance criteria name this scope.
- **Risk**: `uv run --frozen` recreates a venv when the worktree has none, which violates the Issue's "linked, not recreated" constraint and makes the run depend on network access → **Mitigation**: the tool links the venv and runs the recorded venv interpreter, so no install or sync command is executed; the fallback that calls the linked interpreter directly is also measured exit 0 on this host.
- **Risk**: the single-node test that runs at `HEAD` is red until the commit lands, and its node is inside the module under test → **Mitigation**: the test skips when its own module is absent from `HEAD`, and the inner run executes a trivial node that does not call the tool, so there is no recursion; CI runs the real path on the committed tree.
- **Risk**: UNK-01 stays open for other hosts, so the tool may fail on a CI runner that has no `.venv` in the repository root → **Mitigation**: `--venv` override plus exit `2` with a message naming the missing link target; the recommended option is recorded in Unknowns and the failure is reported rather than hidden by creating a venv.
- **Risk**: the pinned count test in UNK-03 is a scope addition beyond the Issue's requirement, so a reviewer may consider it unrelated → **Mitigation**: it is recorded as a Fallout row with the reason that this change itself changes the count, and the minimum alternative (update the number only) is named in Unknowns for owner confirmation.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `tests/tools/test_run_tests_at_ref.py` against the contract | Completed | — | 20261213-001759 | red before row 2 exists procedures 20261212-233454_02/03/04 generated 20261212-233454; rows 1 and 5 covered as companions |
| 2 | Implement `tools/run_tests_at_ref.py` | Completed | — | 20261213-001759 | reuse `tools/_tool_common.py` procedures 20261212-233454_02/03/04 generated 20261212-233454; rows 1 and 5 covered as companions |
| 3 | Add the `WEAK_VERB_TOOLS` entry | Completed | — | 20261213-001759 | `run` is not an allowed verb procedures 20261212-233454_02/03/04 generated 20261212-233454; rows 1 and 5 covered as companions |
| 4 | Add the tool row and reconcile the pinned weak-verb count | Completed | — | 20261213-001759 | the count is stale at `tools/TOOL_DESCRIPTIONS.md:5` procedures 20261212-233454_02/03/04 generated 20261212-233454; rows 1 and 5 covered as companions |
| 5 | Add the count-drift test | Completed | — | 20261213-001759 | Fallout row, see Risks procedures 20261212-233454_02/03/04 generated 20261212-233454; rows 1 and 5 covered as companions |
| 6 | Run the new-tool sequence, coverage, and the validation gates | Completed | — | — | record commands and exit codes check-only step carried out by this cycle: routing new-tool sequence (ruff/mypy/bandit clean), smoke run exit 0, diff-cover 96% (fail-under 90), run_validation_gates.py all Pass, compare_test_baseline.py exit 0 (known failures: 4) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|---|---|---|---|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261212-233454_02_tools_run_tests_at_ref.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261212-233454_03_tools_check_tool_descriptions_sync.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261212-233454_04_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability

- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261211-104227_testref001_run-tests-at-ref.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-203059
- **Evidence revision**: b8f2ccf252d06a32744800c439eb52564f2e6251
- **Related target files**: `tools/run_tests_at_ref.py`, `tests/tools/test_run_tests_at_ref.py`, `tools/check_tool_descriptions_sync.py`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_check_tool_descriptions_sync.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:21,34` | `tools/run_tests_at_ref.py` | 2 | AC-1 | fake-runner test asserting `git worktree add --detach` and no copy operation | Planned |
| REQ-002 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:35` | `tools/run_tests_at_ref.py` | 2 | AC-2 | fake-runner test asserting the venv is linked and no install command runs | Planned |
| REQ-003 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:21` | `tools/run_tests_at_ref.py` | 2 | AC-3 | argv test for `-p no:randomly` and the node IDs | Planned |
| REQ-004 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:21,30,39` | `tools/run_tests_at_ref.py` | 2 | AC-4 | cleanup tests on the success path and on a failing run | Planned |
| REQ-005 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:38`, `tools/TOOL_DESCRIPTIONS.md:17` | `tools/run_tests_at_ref.py` | 2 | AC-5 | exit-code mapping tests for 0, 1, and 2 | Planned |
| REQ-006 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:30,34` | `tools/run_tests_at_ref.py` | 2 | AC-1, AC-4 | no write, copy, stash, reset, or index operation in the recorded argv | Planned |
| REQ-007 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:26,40` | `tools/TOOL_DESCRIPTIONS.md` | 4 | AC-8 | `uv run python tools/check_tool_descriptions_sync.py` | Planned |
| REQ-007 | `tools/TOOL_DESCRIPTIONS.md:5`, `tools/check_tool_descriptions_sync.py:54` | `tools/check_tool_descriptions_sync.py` | 4 | AC-8 | existing weak-verb tests plus the new count test | Planned |
| REQ-007 | `tools/TOOL_DESCRIPTIONS.md:5` | `tests/tools/test_check_tool_descriptions_sync.py` | 4 | AC-8 | new test comparing the prose count with `len(WEAK_VERB_TOOLS)` | Planned |
| REQ-008 | `issues/done/20261211-104227_testref001_run-tests-at-ref.md:31,43` | `tests/tools/test_run_tests_at_ref.py` | 1, 3 | AC-6, AC-7 | red-first unit module, the `integration` run at `HEAD`, the mutation check, the new-tool sequence, coverage | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261212-233454 -->
