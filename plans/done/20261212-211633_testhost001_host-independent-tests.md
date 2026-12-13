## Goal
- Add `tools/run_tests_isolated.py`, which runs the suite with the writable-state roots under `/opt/llm` empty inside an unprivileged mount namespace and reports the tests whose result differs from the recorded baseline, so a host-dependent test is found on a development host before it reaches a deployed host; make the session database-fingerprint guard of `tests/conftest.py` skip its comparison during such a run so the reported findings are attributable to the tests that caused them.

## Priority
Low (the Issue's priority)

## Scope
- **In-Scope**: the new tool `tools/run_tests_isolated.py` (capability probe, tmpfs over the writable-state roots only, the documented local selection with `-p no:randomly`, JUnit XML, comparison through `tools/compare_test_baseline.py`, exit-code mapping); its test module `tests/tools/test_run_tests_isolated.py`; the env-var gate in the autouse fingerprint guard of `tests/conftest.py`; the behavior test in `tests/test_production_isolation.py`; the `WEAK_VERB_TOOLS` entry in `tools/check_tool_descriptions_sync.py`; the tool row and the pinned weak-verb count in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: fixing the tests the tool reports (the Issue's Out of Scope); changing production paths; adding a CI step or a `rules/tool-gates.md` row (the tool runs ad hoc at no defined trigger point, `routing.md:68-70`); adding a sentence to `rules/toolchain.md` (the Issue allows one only if the wrapper becomes part of the sequence, and it does not); renaming `run_tests_isolated.py`; extending `tools/compare_test_baseline.py`.
- **Dependencies**: `N/A: none`
  - **Depends on**: N/A: none. The pinned weak-verb count test added by the sibling Plan for the previous cycle covers this change's own count update (that Plan is processed first per the memo order); whichever Plan edits `tools/TOOL_DESCRIPTIONS.md` second must re-read the file before editing.

## Background
- The archived incident (`issues/done/20261211-104228_testhost001_host-independent-tests.md`, and `issues/done/20261211-100603_testfail001_audit-restore-test-host-store.md`) is a test that passed on an empty host and failed on a deployed one. `tests/conftest.py` already isolates writable-state paths by rewriting them into a temporary root and by failing a test that *opens* a path under `/opt/llm` (`tests/conftest.py:47-51`, `tests/conftest.py:507`, `tests/conftest.py:216`), so the escape route is a test that only *checks existence* (`store_path.is_file()`), which no guard sees.
- Measured on this host: `unshare -rm` works (probe `unshare -rm true` exit 0). `unshare -m` alone fails with EPERM, and `unshare -Um` cannot mount because the uid is unmapped (`mount: superuser required`), so the unprivileged path is `unshare -rm`, which maps the caller to uid 0 inside the namespace.
- Full-tree run with every root under `/opt/llm` on tmpfs: 47 failed / 19352 passed / 40 skipped, 290.96 s pytest, 295 s wall, exit 1. 19 of those findings come from removing read-only resources, 6 of them the `sqlite-vec` extension load (`/opt/llm/sqlite-vec/vec0.so`), which `tests/conftest.py:47-51` documents as a resource that must keep its real path. So the isolation scope must be the writable-state roots only: `db`, `storage`, `offsets`, `deadletter`, `rag-src`, `logs`, `memory` (`tests/conftest.py:49-51`).
- Full-tree run with the writable-state roots only: 24 failed / 19405 passed / 10 skipped / 4 errors, 296.45 s pytest, 304 s wall, exit 1; `uv run python tools/compare_test_baseline.py` exit 1 with 7 findings not in the baseline, 2 baseline entries not run, 21 known. Against the normal run at `b8f2ccf25` (22 failed / 19416 passed / 1 skipped, 327.90 s, exit 1; `tools/known_test_failures_baseline.txt` has 23 entries) the isolated run adds no measurable overhead, which also answers the Issue's measure-before-and-after constraint. Re-measured at `98094f3b6` with the `rules/toolchain.md:136` selection: 6 failed / 19443 passed / 10 skipped / 4 errors in 314.80 s, exit 1; `compare_test_baseline.py` exit 1 with 6 findings not in the baseline, 2 entries not run, 4 known (the baseline holds 6 entries at HEAD, not 23). The isolated run is faster than the normal run at HEAD (314.80 s against 334.90 s), so the no-overhead conclusion holds.
- Classification of those 7 findings in this cycle: 5 are teardown errors of the session fingerprint guard, because inside the namespace the db directory exists but is empty, so `tests/conftest.py:265-271` records an empty baseline and any production-path write is reported as "added" by `tests/conftest.py:278-283`; each of the 5 tests passes when run alone inside the namespace (measured, exit 0), so the finding cannot be attributed to them. 2 are uid-mapping artifacts: as uid 0 a mode-`000` file is readable (re-measured at `98094f3b6`, still true), and the uid cannot be dropped to an unmapped id inside the namespace (`os.setuid(65534)` fails; re-measured at `98094f3b6` the error is `OSError(22, 'Invalid argument')` (EINVAL), not `EPERM`, so the plan's conclusion holds with the corrected errno), so tests that assert a permission denial fail in the namespace by construction. Re-measured at `98094f3b6` the class counts are 4 guard teardown errors (`tests/tools/test_write_changed_coverage_xml.py` 3 tests, `tests/shared/test_transport_dto.py` 1 test) and 2 permission artifacts (`tests/shared/test_config_loader.py::TestCustomExceptionTypes::test_unreadable_file_raises_config_read_error`, `tests/shared/test_execution_snapshot.py::TestMissingDeployedRev::test_build_succeeds_with_unknown_identity[unreadable]`); the 4 error tests pass when their modules are run alone inside the namespace (148 passed, only the 2 permission artifacts failed, exit 0), so the attribution conclusion holds with 6 findings instead of 7.
- Genuine host-dependent findings on the current tree: none. The incident's test (`tests/audit_store/test_maintenance_cli.py:517`) passes in both modes on this host because `/opt/llm/db/audit.sqlite` does not exist here; its module passes in both modes (36 passed in 0.41 s normally, 36 passed in 0.38 s isolated). The module gained two lines in that test after this measurement (`5b7763629`; the plan recorded `2722c6160`, which is the pre-rebase hash of the same change and is not reachable from HEAD), so the isolated-mode number needs re-running in the implementation phase; the normal-mode claim was re-checked at `2722c6160` and holds, and re-measured at `98094f3b6` it also holds (36 passed in 0.41 s, exit 0).
- CI cannot be measured from here. GitHub runners have no `/opt/llm` at all, so CI is already the empty-host case (`.github/workflows/ci.yml:11` `ubuntu-latest`), and CI runs every test including the `integration` marker (`.github/workflows/ci.yml:95`, `pyproject.toml:150`); whether unprivileged user namespaces are permitted there is `不明`.
- The wrapper never needs root and never writes under `/opt/llm`: the tmpfs is private to the namespace, and the real directory was unchanged after both runs. `/usr/bin/mount` is setuid root (`-rwsr-xr-x root`), so the tool must only mount while it is inside its own namespace.
- Bandit on a fixed-argv, absolute-path, no-shell form reports only `B404` and `B603`, the categories already carried with justification by `tools/_tool_common.py:16`; the `sh -c` form adds `B607`. So the tool uses the no-shell form. `run` is not in `ALLOWED_VERBS` (`tools/check_tool_descriptions_sync.py:46`), so the tool needs a `WEAK_VERB_TOOLS` entry (`tools/check_tool_descriptions_sync.py:54`, entry rules at `tools/check_tool_descriptions_sync.py:107-115` after the testref001 change shifted them from `:91`), and the prose count on `tools/TOOL_DESCRIPTIONS.md:5` goes from 7 to 8 after the previous cycle.
- `uv run python tools/check_conftest_integrity.py` reports no findings at HEAD; the gate is a pre-commit hook, and the Issue's constraint is that it keeps passing. The plan changes the behavior inside an existing autouse fixture, so `REQUIRED_AUTOUSE_FIXTURES` (`tools/check_conftest_integrity.py:76`) is unchanged.

## Problem
The suite's result depends on the deployment state of the host, and the existing conftest guard only sees a test opening a production path, not a test whose behavior changes because a production file exists. A clean CI run therefore does not prove a deployed host's run is clean.

## Reason for Change
The incident was found only on a deployed host. A one-command isolated run turns that class of failure into something a development host can see, and the first run of this cycle showed that the current tooling cannot attribute findings at all: 5 of 7 findings were guard artifacts of the empty namespace rather than test failures.

## Implementation Intent
Add the tool as an ad hoc CLI in the documented convention (`main(argv) -> int`, exit `0` pass / `1` findings / `2` usage or environment error, `tools/TOOL_DESCRIPTIONS.md:17`), reusing `tools/_tool_common.py` for `REPO_ROOT` and the exit-code constants; make the isolated run attributable by gating the session fingerprint comparison on an env var the tool sets; keep the baseline comparison in `tools/compare_test_baseline.py`; record the weak-verb exception and the reconciled count; and test with an injected fake runner plus one `integration` run.

## Requirements
- `REQ-001`: one command runs the suite with the writable-state roots under `/opt/llm` empty; the tool's root list equals the roots of `tests/conftest.py:49-51`, and read-only resources keep their real paths.
- `REQ-002`: the tool needs no root and never writes under `/opt/llm`; mounts happen only in its own namespace, and it refuses to mount when it is not inside a user namespace.
- `REQ-003`: the tool probes the namespace capability; when it is unavailable it exits `2` with a message naming the existing open-guard as the lighter fallback, and when `/opt/llm` does not exist it reports the host as already isolated and runs without mounts.
- `REQ-004`: the run uses the documented local selection (`rules/toolchain.md:136`) with `-p no:randomly` (`pyproject.toml:64`) and writes a JUnit XML; the comparison is delegated to `tools/compare_test_baseline.py` (`rules/tool-gates.md:72`) so no baseline logic is duplicated.
- `REQ-005`: findings not in the baseline are printed as follow-up items, each with its failure text, and exit is `1` when there are findings and `0` when there are none.
- `REQ-006`: `tests/conftest.py` skips the session database-fingerprint comparison when the tool's isolated-run env var is set, while the in-process production-path guard stays active; `REQUIRED_AUTOUSE_FIXTURES` is unchanged.
- `REQ-007`: the tool's module is tested with an injected fake runner (no real namespace, no network), following `tests/tools/test_check_ci_results.py:4-5`; one `integration` run executes the tool for real and skips when the namespace is unavailable or `/opt/llm` is absent; the new-tool sequence of `routing.md` passes.
- `REQ-008`: `tools/TOOL_DESCRIPTIONS.md` gains the tool row, `run_tests_isolated.py` gets a `WEAK_VERB_TOOLS` entry with a reason, and the pinned weak-verb count matches `len(WEAK_VERB_TOOLS)`.

## Implementation Target Files
**Freeze status**: Frozen (all six rows `Verified` per Initial validation; the overlap check below lists candidates only)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_run_tests_isolated.py` | Create | New characterization test module, written first against the intended contract: injected fake runner for the capability probe, the already-isolated path, the root constant against the parsed conftest roots, the mount refusal outside a namespace, the recorded argv and delegation, and the exit mapping; plus one guarded `integration` run | REQ-001, REQ-003, REQ-004, REQ-005, REQ-007, AC-1, AC-3, AC-4, AC-5, AC-7 | Convention of `tests/tools/test_check_ci_results.py:4-5`; `integration` marker `pyproject.toml:150`; module does not exist at HEAD (`b8f2ccf25`) | the module itself | Verified |
| `tools/run_tests_isolated.py` | Create | New ad hoc tool: probe, no-shell re-exec into its own mount namespace, tmpfs over the seven writable-state roots only, the documented local selection with `-p no:randomly`, JUnit XML, delegation to `tools/compare_test_baseline.py`, the fixed artifact note, and the 0/1/2 exit mapping | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-007, AC-1, AC-2, AC-3, AC-4, AC-5 | Does not exist at HEAD (`b8f2ccf25`); `routing.md:50` "Adding a new tool"; reuses `tools/_tool_common.py:16,21,24-26`; comparison semantics `rules/tool-gates.md:72` | `tests/tools/test_run_tests_isolated.py` | Verified |
| `tests/test_production_isolation.py` | Modify | Add the red-first test for the conftest gate: the fingerprint guard skips the comparison when the isolated-run env var is set and reports the added file when it is not | REQ-006, AC-6 | Existing stand-in-directory tests at `tests/test_production_isolation.py:251`; module exists at HEAD | the new test in this module | Verified |
| `tests/conftest.py` | Modify | Add the skip condition in `_guard_production_db_files` for the isolated run, keeping the fixture name and `REQUIRED_AUTOUSE_FIXTURES` unchanged and keeping `_forbid_production_paths` active | REQ-006, AC-6 | `tests/conftest.py:473`, `tests/conftest.py:507`, `tools/check_conftest_integrity.py:76`; the Issue names this file as a target | `tests/test_production_isolation.py` | Verified |
| `tools/check_tool_descriptions_sync.py` | Modify | Add the `run_tests_isolated.py` entry to `WEAK_VERB_TOOLS` with the reason, because `run` is not an allowed verb and a rename needs the maintainer's confirmation | REQ-008, AC-8 | `tools/check_tool_descriptions_sync.py:46,54,107-115` (entry rules; `:91` at the recorded revision, shifted by the testref001 entry) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Add the tool row and reconcile the pinned weak-verb count, which the previous cycle raised from 6 to 7 and this change raises to 8 | REQ-008, AC-8 | `tools/TOOL_DESCRIPTIONS.md:5`; the checker compares the catalog against the live directory (`tools/check_tool_descriptions_sync.py:64-70`) | `uv run python tools/check_tool_descriptions_sync.py`; the count-drift test already exists at HEAD (`tests/tools/test_check_tool_descriptions_sync.py:88,96-103`), so this row needs no new test | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_tool_common.py` | `REPO_ROOT` (`tools/_tool_common.py:21`), exit-code constants (`tools/_tool_common.py:24-26`), and the `subprocess` nosec convention (`tools/_tool_common.py:16`) the tool reuses | `tools/run_tests_isolated.py`, REQ-002, REQ-005 |
| `tools/compare_test_baseline.py` | The only owner of the baseline comparison the tool delegates to (`tools/compare_test_baseline.py:112`, `tools/compare_test_baseline.py:140`) | `tools/run_tests_isolated.py`, REQ-004, REQ-005 |
| `tools/known_test_failures_baseline.txt` | The recorded baseline the isolated run is compared against; the tool neither reads nor writes it directly | REQ-005 |
| `tests/test_production_isolation.py` | The module that already tests the conftest guards (`tests/test_production_isolation.py:76`, `tests/test_production_isolation.py:251`); the gate test is added there | `tests/test_production_isolation.py`, REQ-006 |
| `tests/tools/test_check_conftest_integrity.py` | The parsing style the drift test follows for comparing the tool's constant with `tests/conftest.py` | `tests/tools/test_run_tests_isolated.py`, REQ-001 |
| `pyproject.toml` | `pytest-randomly` (`pyproject.toml:64`) and the `integration` marker (`pyproject.toml:149-156`) | REQ-004, REQ-007 |
| `.github/workflows/ci.yml` | `ubuntu-latest` runners (`.github/workflows/ci.yml:11`) and the fact that CI runs every test (`.github/workflows/ci.yml:95`) | REQ-007, Unknowns |
| `rules/toolchain.md` | The documented local selection the tool must use (`rules/toolchain.md:136`) | REQ-004 |
| `rules/tool-gates.md` | The exit-code semantics of the comparison step the tool delegates to (`rules/tool-gates.md:72`) | REQ-004, REQ-005 |
| `routing.md` | The new-tool validation sequence (`routing.md:50-70`) | REQ-007 |
| `tools/check_conftest_integrity.py` | The manifest the conftest change must not disturb (`tools/check_conftest_integrity.py:76`) | REQ-006 |
| `issues/done/20261211-100603_testfail001_audit-restore-test-host-store.md` | The incident that motivated the Issue and the class of test the tool must catch | Background, Reason for Change |

## Acceptance Criteria
- AC-1: `uv run python tools/run_tests_isolated.py` runs the suite in one command with the seven writable-state roots empty, and the tool's root constant matches `tests/conftest.py:49-51` (tested by parsing the conftest text).
- AC-2: no write to the real `/opt/llm` is possible: the tool mounts only inside a namespace it created, refuses outside one, and the real directory is unchanged after the run.
- AC-3: capability probe failure exits `2` with a message naming the open-guard fallback; an absent `/opt/llm` is reported as already isolated and the run continues without mounts.
- AC-4: the recorded pytest argv contains the documented local selection markers and `-p no:randomly`, and the JUnit XML is written; the tool invokes `tools/compare_test_baseline.py` instead of re-implementing the comparison.
- AC-5: findings not in the baseline are printed as follow-up items; exit `1` when there are findings, `0` when there are none, `2` for a usage or environment error.
- AC-6: with the isolated-run env var set the fingerprint guard reports nothing for a stand-in directory that gains a file, and without it the same test reports the added file; `uv run python tools/check_conftest_integrity.py` still reports no findings.
- AC-7: the tool's unit module is red before the tool exists and green after it; the `integration` run skips on a host without the capability or without `/opt/llm` and runs in CI.
- AC-8: `uv run python tools/check_tool_descriptions_sync.py` passes with the row, the weak-verb entry, and the reconciled count.

## Tests
- `tests/tools/test_run_tests_isolated.py` (unit, injected fake runner, no network and no real namespace, following `tests/tools/test_check_ci_results.py:4-5`): capability probe, the no-mount path when `/opt/llm` is absent, the root constant against the parsed conftest roots, the refused mount outside a namespace, the recorded argv for the local selection and `-p no:randomly`, delegation to `tools/compare_test_baseline.py`, the artifact note, and the 0/1/2 exit codes (REQ-001, REQ-003, REQ-004, REQ-005, REQ-007, AC-1, AC-3, AC-4, AC-5, AC-7).
- One `integration` test in the same module that runs the tool for real on one small module (for example `tests/audit_store/test_maintenance_cli.py`, 36 tests, 0.4 s) and asserts exit 0 in both modes; it skips when `unshare -rm` is unavailable or `/opt/llm` is absent (`pyproject.toml:150`, `.github/workflows/ci.yml:95`, AC-7).
- `tests/test_production_isolation.py`: a red-first test that the fingerprint guard skips the comparison when the isolated-run env var is set and reports an added file when it is not, using the existing stand-in-directory pattern of `tests/test_production_isolation.py:251` (REQ-006, AC-6).
- Mutation check: remove the env-var gate and confirm the guard test fails; remove `-p no:randomly` from the recorded argv and confirm its test fails; remove the weak-verb entry and confirm `check_tool_descriptions_sync.py` reports the naming violation (REQ-007, REQ-008, AC-8).
- Tool validation sequence of `routing.md` "Adding a new tool": ruff format and check, `uv run mypy tools/run_tests_isolated.py`, `uv run bandit tools/run_tests_isolated.py`, and a smoke run on live data, with commands and exit codes recorded (REQ-007).
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term` and `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`; the tool's probe, mount-refusal, and exit-mapping branches move from uncovered to covered (REQ-007).

## Documentation Impact
- `tools/TOOL_DESCRIPTIONS.md` gains the tool row and the reconciled weak-verb count (the Issue's Documentation Impact).
- `docs/*.md`: `N/A: no docs document the tools/ naming convention, the exit-code convention, or namespace isolation; the tool row is the documentation for this change`.
- `rules/toolchain.md`: no sentence, because the tool is not part of the validation sequence (the Issue allows one only if it becomes part of the sequence).
- `rules/tool-gates.md`: no row, because the tool runs ad hoc at no defined trigger point (`routing.md:68-70`).

## Assumptions
- The baseline file represents the normal run, so "fails in isolation but passes normally" is expressed as "not in the baseline"; a baseline entry that disappears in isolation is also reported, which is the same comparison `rules/tool-gates.md:72` already performs.
- Permission-denial tests are a permanent limit of the namespace approach on any unprivileged host, because only uid 0 is mapped and the uid cannot be dropped; the tool prints this as a fixed note instead of trying to classify those tests.
- `tests/tools/` is outside the classified test areas, so the new module needs no taxonomy marker and carries the Plan and REQ citation in its docstring, following `tests/tools/test_check_ci_results.py:4-5`.
- The env var is read by conftest at call time, in the same way `_PRODUCTION_DB_DIR` is (`tests/conftest.py:54`), and it is not added to `_ISOLATION_ENV_VARS` (`tests/conftest.py:202`), because the guard is only in the parent session process.
- Step 8b overlap judgment (`check_plan_target_overlaps.py`, report-only): `tools/TOOL_DESCRIPTIONS.md` is also targeted by `plans/20261212-190041_kdsync001_known-deviation-sync-scope.md`, `plans/20261212-192638_ovlap001_show-overlap-row-details.md`, and `plans/20261212-203059_testref001_run-tests-at-ref.md`; `tools/check_tool_descriptions_sync.py` is also targeted by `plans/20261212-203059_testref001_run-tests-at-ref.md`. Judged compatible: each Plan adds its own tool row, and the weak-verb entries of the two new tools do not overlap; only the pinned prose count is written by both, and the count test added by that Plan is the one that keeps this change's own update from drifting, so no sequencing dependency is needed beyond re-reading the file before editing. Re-measured at `98094f3b6`, after kdsync001, ovlap001 and testref001 were archived or landed: the remaining active plan is `plans/20261213-004519_adrpres001_adr-preservation-mode.md`, and its design writes only the `check_adr_preservation.py` summary row (`tools/TOOL_DESCRIPTIONS.md:120`) and detail row (`tools/TOOL_DESCRIPTIONS.md:289`), both verified at HEAD, while this plan writes the `run_tests_isolated.py` row and the pinned count on line 5 — row-disjoint, and adrpres001 itself records that its pinned-count test is not affected because it adds no tool and does not change `WEAK_VERB_TOOLS`. Whichever Plan edits the file last re-reads it first.
- The count-drift test that keeps this change's count honest already exists at HEAD (`tests/tools/test_check_tool_descriptions_sync.py:88,96-103`), so row 6 needs no new test; changing the prose from "seven" to "eight" is validated by that test and by `tools/check_tool_descriptions_sync.py`.
- `tools/detect_stale_references.py` reports `source_missing: Source file does not exist: /opt/llm` for this plan, because it resolves the citation from the repository root rather than the filesystem root (`tools/detect_stale_references.py:544-558`). It is a checker limitation, not a stale reference: the deployment root exists, and the finding also appears on the plan's pre-correction text. No plan change is made for it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether unprivileged user namespaces are permitted on the CI runner | Cannot be measured from this host; CI has no `/opt/llm` at all, so it is already the empty-host case (`issues/done/20261211-104228_testhost001_host-independent-tests.md` Unresolved Questions, `.github/workflows/ci.yml:11`) | Recommended option adopted: the tool probes at runtime and exits `2` with the fallback named, and the `integration` test skips when the probe fails. Reported for owner confirmation | False |
| UNK-02 | Whether the tool should deselect the permission-denial tests it cannot pass as mapped root, or only report them as artifacts | 2 findings in the first run are permission artifacts (measured: mode-`000` file readable as uid 0; `setuid` to an unmapped uid fails, `OSError(22, 'Invalid argument')` when re-measured at `98094f3b6`); there is no reliable way to identify that class | Recommended option adopted: report them as a fixed artifact note and list the 2 tests as follow-up items; the alternative is a deselect list, which needs a maintenance owner. Reported for owner confirmation | False |
| UNK-03 | Whether the tool should also run the suite normally to compare both directions | The first run used the baseline as the record of the normal run; a symmetric comparison would double the run time (measured 304 s per run) | Recommended option adopted: single isolated run compared with the baseline. Reported for owner confirmation | False |
| UNK-04 | Whether the 5 session-fingerprint findings should be excluded by a tool-side note instead of by a conftest gate | The 5 tests pass individually inside the namespace (measured), so the finding is attributable only to the guard, not to the tests | Recommended option adopted: the conftest gate, because it makes the run attributable on any future run; the alternative is a tool-side note that cannot attribute findings. Reported for owner confirmation | False |

## Affected areas

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/run_tests_isolated.py` | Create | Low, ad hoc CLI with no callers | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_run_tests_isolated.py` | Create | Low, new module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/conftest.py` | Modify | Medium, runs in every test session and is compared with `REQUIRED_AUTOUSE_FIXTURES` by a pre-commit hook | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/test_production_isolation.py` | Modify | Low, existing module | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/check_tool_descriptions_sync.py` | Modify | Medium, run as a pre-commit hook and a CI `lint` step | 3 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low, catalog text compared against the live directory by the checker | 141 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (6 target files), decided in Step 3. The reasons: the tool starts real subprocesses and changes what a test session observes, which is runtime-facing for the whole suite; and the pre-commit hook and the CI `lint` step read `tools/TOOL_DESCRIPTIONS.md`, so the count reconciliation is runtime-facing for those gates.
- Architecture: one new CLI module with one responsibility, the isolated run. Baseline comparison stays owned by `tools/compare_test_baseline.py`; namespace-entry and mount mechanics are owned by the tool; conftest keeps ownership of the isolation guards and gains only a skip condition. No import graph change: `tools/` is not in an import-linter contract and no module imports the new file.
- Execution model: the tool re-executes itself inside the namespace (`/usr/bin/unshare -rm <python> tools/run_tests_isolated.py --inside-namespace`), then mounts each writable-state root with fixed argv `/usr/bin/mount -t tmpfs tmpfs /opt/llm/<root>`, then runs pytest, and the outer phase compares the XML. No shell is used, so the file stays inside the `# nosec B404`/`# nosec B603` categories already justified in `tools/_tool_common.py:16` (measured: no-shell absolute-path form reports only B404/B603; the `sh -c` form adds B607). The inside phase refuses to mount unless `/proc/self/uid_map` maps only uid 0, so the setuid `/usr/bin/mount` binary can never act on the real `/opt/llm`.
- Public contract: `main(argv: list[str] | None = None) -> int`; positional none; options `--roots` (defaults to the constant list matching `tests/conftest.py:49-51`), `--junitxml PATH` (default a path under `/tmp/opencode/`), `--baseline PATH` (default `tools/known_test_failures_baseline.txt`), `--python PATH` (the interpreter used for the child), `--inside-namespace` (internal flag), and an injected runner parameter for tests. The tool prints the mode, the roots, the comparison report, and the fixed artifact note.
- Attribution: the tool sets `LLMAGENT_ISOLATED_RUN=1` for the child. `tests/conftest.py`'s `_guard_production_db_files` (`tests/conftest.py:473`) skips `_assert_production_db_unchanged()` when that variable is set, because in an isolated run no real production file can change; `_forbid_production_paths` (`tests/conftest.py:507`) stays active and is what detects a test that touches a production path.
- Error handling: an unavailable namespace, a missing `/opt/llm` with `--strict`, or a mount failure outside the tool's own namespace are environment errors (`return 2`); findings are `return 1`; a clean isolated run is `return 0`.
- Tests: red-first fixture tests with an injected fake runner, plus one `integration` run guarded by the capability probe.

## Implementation steps
1. **Phase 1: red contract tests**
   - [ ] Write `tests/tools/test_run_tests_isolated.py` against the intended contract with an injected fake runner (capability probe, the already-isolated path, the root constant against the parsed conftest roots, the mount refusal outside a namespace, the recorded argv and delegation, and the exit mapping) and the guarded `integration` run, so the assertions are red before Phase 2 exists (`REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`, AC-1, AC-3, AC-4, AC-5, AC-7)
2. **Phase 2: tool implementation**
   - [ ] Implement `tools/run_tests_isolated.py` on top of `tools/_tool_common.py` — probe, no-shell re-exec into the namespace, mounts of the seven roots only when inside its own namespace, the documented selection with `-p no:randomly`, the JUnit XML, delegation to `tools/compare_test_baseline.py`, the artifact note, and the exit mapping (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`, AC-1, AC-2, AC-3, AC-4, AC-5)
3. **Phase 3: red gate test**
   - [ ] Add the red-first test for the conftest gate in `tests/test_production_isolation.py` (the guard skips the comparison when the env var is set and reports the added file when it is not) (`REQ-006`, AC-6)
4. **Phase 4: conftest gate**
   - [ ] Add the skip condition in `_guard_production_db_files` in `tests/conftest.py`, leaving the fixture name and the manifest unchanged (`REQ-006`, AC-6)
5. **Phase 5: weak-verb entry**
   - [ ] Add the `run_tests_isolated.py` entry to `WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py` with its reason (`REQ-008`, AC-8)
6. **Phase 6: catalog row and count**
   - [ ] Add the tool row and reconcile the pinned weak-verb count in `tools/TOOL_DESCRIPTIONS.md` (`REQ-008`, AC-8)
7. **Phase 7: validation**
   - [ ] Run the new-tool sequence of `routing.md`, the coverage and diff-cover commands of `rules/toolchain.md`, `uv run python tools/check_conftest_integrity.py`, and `uv run python tools/run_validation_gates.py`; record commands and exit codes (`routing.md:66`, `REQ-007`). No target file is modified by this phase.

### Release units
**Unit**: red tests first | **Phases**: 1, 2, 3, 4 | **Reason**: Phase 1 cannot be validated until Phase 2 exists, and Phase 3 cannot be validated until Phase 4 exists, so neither test phase can be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_run_tests_isolated.py` | Unit, injected fake runner | `uv run pytest tests/tools/test_run_tests_isolated.py` | Red before row 2; green after it |
| `tests/tools/test_run_tests_isolated.py` | Integration, real namespace | `uv run pytest tests/tools/test_run_tests_isolated.py -m integration` | Skips on a host without the capability or without `/opt/llm`; passes here and in CI, exit 0 |
| `tools/run_tests_isolated.py` | Tool sequence | `uv run ruff format tools/run_tests_isolated.py`, `uv run ruff check tools/run_tests_isolated.py --fix`, `uv run mypy tools/run_tests_isolated.py`, `uv run bandit tools/run_tests_isolated.py` | Clean; only the `# nosec B404`/`# nosec B603` justifications of `tools/_tool_common.py:16` remain |
| `tools/run_tests_isolated.py` | Live data smoke run | `uv run python tools/run_tests_isolated.py` | Namespace created, the seven writable roots empty, read-only resources keep their real paths, the comparison report is printed, findings listed as follow-up items; on this host the report is expected to reproduce this cycle's measurement (24 failed, 7 findings, all in the two artifact classes, no genuine host-dependent finding), exit 1 because findings exist. Re-measured at `98094f3b6`: 6 failed / 19443 passed / 10 skipped / 4 errors, 6 findings (4 guard teardown artifacts, 2 permission artifacts), exit 1 — the two artifact classes and the absence of a genuine host-dependent finding hold |
| `tools/run_tests_isolated.py` | Safety check | run the mount path outside a namespace | Refused, exit 2; the real `/opt/llm` unchanged (compare the directory listing before and after) |
| `tests/test_production_isolation.py` | Unit | `uv run pytest tests/test_production_isolation.py` | Red before row 4, green after it; the whole module stays green |
| `tests/conftest.py` | Hook parity | `uv run python tools/check_conftest_integrity.py` | No findings, exit 0 (the manifest is unchanged) |
| `tools/TOOL_DESCRIPTIONS.md` | Documentation consistency | `uv run python tools/check_tool_descriptions_sync.py` | Passes with the row, the weak-verb entry, and the reconciled count |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py`, plus `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90` | Lint, type, security, and coverage gates pass; the tool's probe, refusal, and exit-mapping branches are covered |

## Risks
- **Risk**: the tool's mount step uses the setuid `/usr/bin/mount` binary, which on an unprivileged host outside a namespace could alter the real `/opt/llm` → **Mitigation**: mounts are executed only in the tool's own namespace phase, the inside phase verifies its uid map before mounting, and the acceptance criteria name the refusal; the tool never mounts a path outside the seven constant roots.
- **Risk**: the permission-denial false positives make the isolated run report findings that are not host-dependent (measured 2 in the first run, 21 test modules use `chmod(0` probes) → **Mitigation**: the tool prints a fixed note naming the class, and the plan records the 2 tests as follow-up items for owner confirmation; the alternative deselect list is named in Unknowns.
- **Risk**: the conftest gate disables a guard that protects production state, so a future isolated run could hide a real production write → **Mitigation**: the skip applies only when the tool's env var is set, the in-process open guard remains active, and the test asserts both sides of the gate.
- **Risk**: the isolated run is slower and cannot be added to the validation sequence, so it may be skipped by executors → **Mitigation**: measured overhead is negative (304 s wall isolated versus 331 s wall normal at HEAD), the tool stays ad hoc, and no `rules/tool-gates.md` row is added, so no gate depends on it.
- **Risk**: the root constant can drift from `tests/conftest.py:49-51` → **Mitigation**: the test parses the conftest text and compares, following `tests/tools/test_check_conftest_integrity.py`.
- **Risk**: the pinned weak-verb count is shared with the previous cycle's Plan (`tools/TOOL_DESCRIPTIONS.md`) → **Mitigation**: both plans only add rows and entries; whichever lands second re-reads the file, and the count test added by that Plan covers this change.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `tests/tools/test_run_tests_isolated.py` against the contract | Completed | 20261213-150038 | 20261213-150038 | red-first module, red at import because the tool did not exist; green after row 2, 19 passed |
| 2 | Implement `tools/run_tests_isolated.py` | Completed | 20261213-150038 | 20261213-150038 | implemented at HEAD; bandit clean after one justified B108 suppression on the pinned /tmp/opencode default |
| 3 | Add the conftest gate test in `tests/test_production_isolation.py` | Completed | 20261213-150038 | 20261213-150038 | gate test red before row 4 and green after it; the fixture needed a module-level seam because pytest refuses a direct fixture call |
| 4 | Add the skip condition in `tests/conftest.py` | Completed | 20261213-150038 | 20261213-150038 | skip condition added inside the fixture through the seam it calls; fixture name and manifest unchanged, open guard still active |
| 5 | Add the `WEAK_VERB_TOOLS` entry | Completed | 20261213-150038 | 20261213-150038 | entry added after run_tests_at_ref.py; count 6 to 7 at HEAD, this row's 7 to 8 claim was stale at the evidence revision because 3521c9bd6 retired one entry |
| 6 | Add the tool row and reconcile the pinned count | Completed | 20261213-150038 | 20261213-150038 | row added in the Validation runner group and the pinned prose count reconciled six to seven, the same stale-count correction |
| 7 | Run the new-tool sequence, coverage, conftest integrity, and the validation gates | Completed | 20261213-150038 | 20261213-150038 | ruff, mypy, and bandit clean; tool coverage 94% and diff-cover 94% exit 0 at fail-under 90; check_conftest_integrity, check_test_taxonomy, check_tool_descriptions_sync, check_module_size, and run_validation_gates all exit 0; end-of-batch full suite 4 known failures / 19556 passed / 1 skipped, compare_test_baseline exit 0; live smoke run exit 0 and the mount path outside a namespace refused with exit 2, /opt/llm unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-075927_02_tools_run_tests_isolated.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-075927_04_tests_conftest.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261213-075927_05_tools_check_tool_descriptions_sync.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261213-075927_06_tools_TOOL_DESCRIPTIONS.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261211-104228_testhost001_host-independent-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-211633
- **Evidence revision**: 8284174624eb7588a7f6de0ffc295041ac4e80da
- **Related target files**: `tests/tools/test_run_tests_isolated.py`, `tools/run_tests_isolated.py`, `tests/test_production_isolation.py`, `tests/conftest.py`, `tools/check_tool_descriptions_sync.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `tests/tools/test_run_tests_isolated.py` | 1 | AC-1 | root-constant test parsing `tests/conftest.py:49-51` | Planned |
| REQ-001 | Constraints, Acceptance Criteria | `tools/run_tests_isolated.py` | 2 | AC-1 | one-command run, seven roots, read-only resources kept | Planned |
| REQ-002 | Constraints | `tools/run_tests_isolated.py` | 2 | AC-2 | refusal test plus before/after listing of the real `/opt/llm` | Planned |
| REQ-003 | Required Changes, Implementation Intent, Unresolved Questions | `tools/run_tests_isolated.py` | 2 | AC-3 | capability-probe test, already-isolated path, exit 2 | Planned |
| REQ-004 | Testing Expectations | `tools/run_tests_isolated.py` | 2 | AC-4 | recorded argv test, delegation test, `-p no:randomly` | Planned |
| REQ-005 | Required Changes, Acceptance Criteria | `tools/run_tests_isolated.py` | 2 | AC-5 | findings and exit-code tests | Planned |
| REQ-006 | Constraints (hook keeps passing), Target Files | `tests/conftest.py` | 4 | AC-6 | `uv run python tools/check_conftest_integrity.py`, no findings | Planned |
| REQ-006 | Target Files | `tests/test_production_isolation.py` | 3 | AC-6 | red-first gate test, both sides of the gate | Planned |
| REQ-007 | Testing Expectations | `tests/tools/test_run_tests_isolated.py` | 1 | AC-7 | fake-runner module, guarded `integration` run, mutation check, new-tool sequence, coverage | Planned |
| REQ-008 | Testing Expectations, Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 6 | AC-8 | `uv run python tools/check_tool_descriptions_sync.py` | Planned |
| REQ-008 | `tools/check_tool_descriptions_sync.py:46,54,91` | `tools/check_tool_descriptions_sync.py` | 5 | AC-8 | existing weak-verb tests plus the count test of the previous cycle | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-075927 -->
