## Goal
- Record the measured wall times of the commit-time hook run and the full suite on the current development host, correct the two timing statements the measurement disconfirms, and file the slow contributors that need code changes as separate Issues per the Issue's Required Changes.

## Priority
Low (the Issue's priority)

## Scope
- **In-Scope**: the measurement record (per-hook wall times on the full tree and on a typical staged set, the slowest tests from `--durations=25`, the commit-time gate run); the timing statements in `rules/toolchain.md` sections 6, 7, and 8; the stale hook-duration clause at `skills/git-commit-and-sync/workflow.md:209`; the stale `run_cited_adr_tests.py` duration statement at `rules/toolchain.md:150` (found during the Step 3a re-measurement); the `tools/check_skill_size.py --headroom` check before and after each edit.
- **Out-of-Scope**: speeding up any hook, tool, or test (the Issue's Out of Scope); any change to `.pre-commit-config.yaml`, because the measurement found no one-line configuration win; dropping, reordering, or bypassing a hook, or using `--no-verify` (the Issue's Constraints); adding `--durations=25` to the standard validation sequence. The speed work itself is out of this Plan and belongs to the follow-up Issues filed at Step 6.
- **Dependencies**: `N/A: none`
  - **Depends on**: N/A: none.

## Background
- The Issue's premise is that every commit in the 2026-12-11 session exceeded the 120-second command limit because the pre-commit hooks ran longer than 120 s. Measured on the current tree (`b8f2ccf25`), that is not reproducible: `uv run pre-commit run --all-files` took 55.670 s (exit 0, 27 hooks, sequential), and the commit-time path on the current staged set took 5.106 s for the hooks (`uv run pre-commit run`, exit 0, 7 hooks ran and 20 skipped) plus 2.154 s for `uv run python tools/run_validation_gates.py` (exit 0), so the commit-time hooks and gates together cost 7.26 s — an order of magnitude below the limit. The seven runs of that session cannot be verified from repository evidence; the full validation run is the only measured step in the sequence that exceeds the limit.
- Per-hook wall times on the full tree, measured one hook per run with `uv run pre-commit run <id> --all-files` on a 4-thread Intel N100 host (2026-12-12), top five of 27: `mypy` 21.29 s, `check-compat-shims` 19.83 s, `archived-procedure-status` 2.89 s, `workitem-traceability` 2.36 s, `mock-patch-targets` 2.18 s. The top two are 41.12 s, 74% of the 55.670 s aggregate. The sum of all 27 isolated times (55.4 s) equals the aggregate total, which is the evidence that hooks run sequentially, and each isolated time includes about 0.3 s of `uv` and `pre-commit` startup.
- Full suite, `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan" --durations=25 -q` on the same commit and host: 22 failed / 19416 passed / 1 skipped, 433.60 s pytest time (436.068 s wall), exit 1. The same command without `--durations=25` measured 327.90 s at the same commit earlier in this batch; the 105.7 s difference is not attributed to the flag alone, so the plan records both numbers without assigning a cause.
- The Issue's 529.59 s measurement (19116 passed, 2026-12-11) cannot be reproduced here; the test count differs by 300 and the host differs. `rules/toolchain.md:143` states 165 s with `-n logical` and 139 s with `repo_scan` also deselected on a 2-core, 4-thread host — that host description does not match this host (`nproc` 4, `Intel(R) N100`, `/proc/cpuinfo` siblings 4, no hyper-threading), so the numbers are stale for this host.
- The CI numbers at `rules/toolchain.md:143` (3 min 6 s parallel against 7 min 51 s serial on a 4-CPU runner) cannot be measured from this host and are kept as recorded.
- The Issue's Unresolved Question, which hook is the slowest, is resolved by the measurement: `mypy`, 21.29 s. Each isolated per-hook run exited 0. At HEAD the pair reversed and is within run-to-run noise (`check-compat-shims` 24.97 s, `mypy` 24.56 s), so the answer is a pair of dominant hooks rather than one hook (see the re-measurement below).
- `skills/git-commit-and-sync/workflow.md:209` states that hooks can take over two minutes; the measured maximum on this host is 55.670 s, so that clause is the second stale timing statement.
- Single-node check of the slowest non-benchmark test after the rebase, at `2722c6160` on the same host: / 0.36 s setup / 0.02 s teardown, 1 passed, exit 0. The cost is in the call, not in
  fixture construction; the single-statement floor of the polling stand-in is 12.00 s plus the 5.0 s
  drain, so 48.8 s needs attribution to the number of stand-in statements the flow runs. That module
  gained a fixture after the 433.60 s measurement (`2722c6160`), so the recorded top-five numbers
  belong to `b8f2ccf25` and this single-node number belongs to `2722c6160`.
- Post-measurement drift, recorded so each number keeps its own revision: `gittest001` landed at
  `3d4600774` and removed 17 git guard entries from `tools/known_test_failures_baseline.txt`, which is
  13 entries at that commit and 6 entries at HEAD `6004242a7` (measured), so the recorded 22-failure run cannot be reproduced at HEAD;
  `check_evidence_freshness.py` reports that file as changed since `b8f2ccf25` for the plans that cite
  it.
- Covered-instruction-file size, checked with `uv run python tools/check_skill_size.py --headroom` before the edit (`rules/tool-gates.md:44`): `rules/toolchain.md` 11538 B, ceiling 20480 B, headroom 8942 B; `skills/git-commit-and-sync/workflow.md` 22891 B, ceiling 22914 B (baseline), headroom 23 B. The second file has almost no room, so its edit must be a replacement whose wording fits inside 23 B, and the headroom must be re-checked after the edit.
- Re-measurement at HEAD `6004242a7` on 2026-12-13 on the same host (`Intel(R) N100`, `nproc` 4), which supersedes the `b8f2ccf25` numbers for what the implementation writes: `uv run pre-commit run --all-files` took 66.005 s (exit 0, 27 hooks). Isolated per-hook runs: `check-compat-shims` 24.97 s, `mypy` 24.56 s, `archived-procedure-status` 3.70 s, `mock-patch-targets` 2.80 s, `workitem-traceability` 2.77 s. The two dominant hooks are 0.41 s apart, inside run-to-run noise, and both grew from the `b8f2ccf25` pair (21.29 s and 19.83 s) as the tree grew.
- Docs-only staged set at HEAD, `uv run pre-commit run --files rules/toolchain.md skills/git-commit-and-sync/workflow.md`: 5.116 s, 7 hooks ran and 20 skipped, so the `b8f2ccf25` record (5.106 s, 7 ran, 20 skipped) reproduces. `uv run python tools/run_validation_gates.py` took 4.209 s at HEAD against the recorded 2.154 s, so the commit-time hooks and gates together cost 9.3 s, still an order of magnitude below the 120 s limit.
- Full suite at HEAD with the same command and `--durations=25`: 4 failed / 19485 passed / 1 skipped, 260.15 s pytest time (268.31 s wall). The four failures are the `tests/tools/test_legacy_memory_surface_inventory.py` entries registered in `tools/known_test_failures_baseline.txt` (6 entries at HEAD), so the run is the registered baseline state, not a new failure. The recorded 433.60 s is 173 s above this measurement, so section 7 must state the HEAD numbers and keep the `b8f2ccf25` pair (433.60 s and 327.90 s) as separately attributed history.
- Top five `--durations=25` entries at HEAD: `tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain` 60.61 s call; `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_index[concurrency-32]` 38.72 s call; `tests/mcp_servers/git/test_repository_state.py::TestGuardDelegation::test_two_remotes_sharing_a_branch_name_are_decided_independently` 9.70 s call; `tests/agent/test_lifecycle.py::TestProcessGroupShutdown::test_start_records_pgid_in_record_before_health_poll` 8.04 s call; `tests/mcp_servers/git/test_git_security_compliance.py::TestDryRunAndDetachedHeadLivePath::test_push_dry_run_skips_dirty_precondition_pull_does_not` 6.34 s call. The `b8f2ccf25` list's `test_index[concurrency-8]` 66.76 s, `tests/db/test_recovery_drill.py::test_session_orphaned_relation_fails_drill_with_integrity_ok` 20.73 s setup, and `tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes` 20.21 s are no longer in the top 25 at HEAD, where that setup-services test is a 4.91 s call.
- Third stale timing statement found during the re-measurement: `rules/toolchain.md:150` states "about 2.5 minutes" for `uv run python .github/run_cited_adr_tests.py`. Measured at HEAD: 335.24 s and 336.17 s in two runs, 137 cited ADR invariant tests, all passed, exit 0. The statement is 2.2x low, and the Plan's Background had never checked it, so it is added as `REQ-008` and `AC-7` under the existing `REQ-004` rule that every documented timing statement matches the measurement.
- Size headroom re-measured at HEAD with the same command: `rules/toolchain.md` 11538 B (headroom 8942 B) and `skills/git-commit-and-sync/workflow.md` 22891 B, ceiling 22914 B, headroom 23 B — unchanged from the record above. Measured candidate wording for the line 209 clause ("hooks measured 66 s on this host on 2026-12-13", 46 B) is 15 B longer than the 31 B clause it replaces, so the 23 B headroom is sufficient by measurement and UNK-03 does not need a ceiling change.

## Problem
The documented timings do not match what the current tree and host measure, so the documentation cannot be used to tell whether a slowdown occurred, and the plan that relies on the 120-second limit assumes a cost the hooks no longer have.

## Reason for Change
A measured baseline is the precondition for any speed work, and two documented timing statements are already contradicted by measurement. Correcting them also records which parts of the commit path actually dominate, which the Issue's premise attributed to the wrong step.

## Implementation Intent
Record the measurements with host, date, and test count, then replace the stale statements with the measured values: the suite timing in `rules/toolchain.md` section 7, the hook timings in section 8, the slowest tests in section 6, and the hook-duration clause in `skills/git-commit-and-sync/workflow.md`. No configuration or code changes, no hook reordering, and no new gate: the measurement findings that need code changes are listed as follow-up items for the owner.

## Requirements
- `REQ-001`: record the five slowest hooks with wall times, measured both on the full tree and on a typical staged set, and state that hooks run sequentially.
- `REQ-002`: record the slowest tests from a `--durations=25` run of the documented coverage command, with the host, date, and pass/fail counts.
- `REQ-003`: `rules/toolchain.md` section 7 states the measured numbers and names the host, keeping the earlier measurement and the CI measurement as separately attributed numbers.
- `REQ-004`: every documented timing statement matches the measurement; `skills/git-commit-and-sync/workflow.md:209` is corrected to the measured values (the section 8 `run_cited_adr_tests.py` statement is carried by `REQ-008`).
- `REQ-005`: the size headroom of each covered instruction file is recorded before the edit and confirmed after it, and no file passes its ceiling.
- `REQ-006`: no hook is dropped, reordered, or bypassed, and `.pre-commit-config.yaml` is unchanged because no one-line configuration win was found.
- `REQ-007`: each slow hook or test that needs a code change is recorded as a follow-up item with its measured time, not fixed in this Plan.
- `REQ-008`: the `run_cited_adr_tests.py` duration statement at `rules/toolchain.md:150` states the measured 335.24 s and 336.17 s runs with the host and the date instead of "about 2.5 minutes", and the command line itself is unchanged.

## Implementation Target Files
**Freeze status**: Frozen (all two rows `Verified` per Initial validation; both rows re-verified at HEAD `6004242a7` per `rules/workflow-lifecycle.md` Revalidation, row 1 with the `REQ-008` addition recorded in Background; the overlap check below lists candidates only and names neither row)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Replace the stale suite timing in section 7 with the measured numbers and the host, add the five slowest tests, and add the five slowest hooks with the aggregate total in section 8, and replace the "about 2.5 minutes" statement for `run_cited_adr_tests.py` at line 150 with the measured run | REQ-001, REQ-002, REQ-003, REQ-005, REQ-008, AC-1, AC-2, AC-4, AC-7 | `rules/toolchain.md:129`, `rules/toolchain.md:143`, `rules/toolchain.md:145-151`, `rules/toolchain.md:150`; headroom 8942 B recorded before the edit and re-measured at HEAD `6004242a7` (checked in Step 2 and Step 3a) | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Verified |
| `skills/git-commit-and-sync/workflow.md` | Modify | Replace the "hooks can take over two minutes" clause with the measured values, in wording that fits the file's 23 B headroom | REQ-004, REQ-005, AC-3, AC-4 | `skills/git-commit-and-sync/workflow.md:209`; `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` reports 22891 B, ceiling 22914 B, headroom 23 B (checked in Step 2 and re-measured at HEAD `6004242a7`); the measured candidate replacement is 15 B longer than the clause it replaces | `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/tool-gates.md` | The `check_skill_size.py` row that governs a covered-instruction-file edit and its ceiling (`rules/tool-gates.md:44`) | REQ-005, AC-4 |
| `rules/skill-runtime.md` | The Change-impact table values used in `Affected areas` (`rules/skill-runtime.md:61-62`) | Affected areas |
| `pyproject.toml` | `pytest-xdist` and `pytest-randomly` are the plugins that make the measured run comparable (`pyproject.toml:64`); the `integration` and `repo_scan` markers in the measured selection (`pyproject.toml:149-156`) | REQ-002 |
| `.github/workflows/ci.yml` | The CI run whose recorded timings are kept unchanged (`runs-on: ubuntu-latest`, `.github/workflows/ci.yml:11`; the CI pytest step, `.github/workflows/ci.yml:95`) | REQ-003, Unknowns |
| `routing.md` | The task mapping that names the gates for a documentation change (`routing.md:66`) | REQ-005, Validation plan |
| `tools/check_skill_size.py` | The checker that must report no finding before and after each edit | REQ-005, AC-4 |
| `tools/check_docs_quality.py` | Its scan scope is `docs/` only (`tools/check_docs_quality.py:43`), so a `rules/` or `skills/` edit is not content-checked by it | Documentation Impact, Validation plan |
| `tests/tools/test_run_validation_gates.py` | The test that reads `.pre-commit-config.yaml` for gate parity (`tests/tools/test_run_validation_gates.py:50`); it stays green because the config is unchanged | REQ-006 |
| `tests/tools/test_no_compatibility_policy_gate.py` | Reads `.pre-commit-config.yaml` (`tests/tools/test_no_compatibility_policy_gate.py:231`); unchanged config, so no row | REQ-006 |

## Acceptance Criteria
- AC-1: `rules/toolchain.md` section 7 states the measured HEAD `6004242a7` run (260.15 s with `--durations=25`, 4 failed / 19485 passed / 1 skipped) and keeps the `b8f2ccf25` numbers (433.60 s with the flag, 327.90 s without it) as separately attributed history, each number naming its host, date, and counts, and does not attribute the difference between the two `b8f2ccf25` runs to the flag.
- AC-2: the five slowest hooks and the five slowest tests are recorded with wall times measured at HEAD `6004242a7` (aggregate hook total 66.005 s), the sequential-execution evidence is stated with them, and the `b8f2ccf25` aggregate (55.670 s) is kept as attributed history.
- AC-3: `skills/git-commit-and-sync/workflow.md:209` no longer states a hook duration that the measurement contradicts; the replacement fits the file's headroom.
- AC-4: `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/git-commit-and-sync/workflow.md` reports no finding after the edits, and the skill file stays at or below its 22914 B ceiling.
- AC-5: `.pre-commit-config.yaml` is unchanged, no hook is dropped, reordered, or bypassed, and `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py` still exit 0.
- AC-6: the follow-up items are listed with their measured times, and none of them is implemented by this Plan.
- AC-7: `rules/toolchain.md` section 8 no longer states "about 2.5 minutes" for `uv run python .github/run_cited_adr_tests.py`; the replacement names the measured 335.24 s and 336.17 s runs, the host, and the date, and the command line itself is unchanged.

## Tests
- No code test is added: this Plan changes two instruction files only, and no test asserts their timing wording. The validation is the measurement record plus the gates.
- `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/git-commit-and-sync/workflow.md` before and after the edits (REQ-005, AC-4).
- `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py` after the edits, with commands and exit codes recorded (REQ-006, AC-5).
- The recorded measurements themselves are the evidence for AC-1, AC-2, and AC-7; every number in the Plan names its host, date, and test count.
- `uv run python .github/run_cited_adr_tests.py` re-run at implementation time (REQ-008, AC-7): exit 0 with all cited ADR invariant tests passed; the recorded HEAD numbers are 335.24 s and 336.17 s.

## Documentation Impact
- `rules/toolchain.md` sections 6, 7, and 8, and `skills/git-commit-and-sync/workflow.md` (the Issue's Documentation Impact, extended by the stale clause found during verification).
- `docs/*.md`: `N/A: no docs document the hook set, the suite timing, or the commit-time cost; the timing statements live only in the two covered instruction files` (`tools/check_docs_quality.py:43` scans `docs/` only).

## Assumptions
- Path A (two target rows): a documentation-only change with no interface, no module, and no schema change; the validation quality baseline is `N/A: no Python target`.
- Hooks run sequentially in a full-tree run, taken from the sum of the isolated per-hook times (55.4 s) matching the aggregate total (55.670 s).
- A typical commit is the docs-only staged set measured here (7 hooks ran); a commit that changes a `scripts/` or `tools/` file additionally triggers `mypy` (21.29 s) and `check-compat-shims` (19.83 s), which is why the full-tree total is the worst case rather than the typical one.
- The commit workflow's background-run guidance stays in place: the limit is an environment limit, not a project rule, and the measurement does not justify changing it.
- The recorded numbers are a snapshot of this host at `b8f2ccf25`, so each recorded statement names the host, the date, and the test count instead of asserting a general duration.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What caused the seven >120 s commit runs in the 2026-12-11 session | No repository evidence of that session; the measured commit path (7.26 s) is far below the limit, and only the full validation run (327.90 s or 433.60 s) exceeds it | Recommended option adopted: record the measurement, correct the stale clause, and leave the commit workflow's timeout guidance unchanged. Reported for owner confirmation | False |
| UNK-02 | Whether `--durations=25` accounts for the 105.7 s difference between the two runs of the same command | The two runs are on the same commit but at different times, so host load is not controlled | Recommended option adopted: record both numbers without attributing the difference. Reported for owner confirmation | False |
| UNK-03 | Whether the stale clause in `skills/git-commit-and-sync/workflow.md` can be corrected within its 23 B headroom or needs a ceiling change, which needs approval | Resolved by measurement at HEAD `6004242a7`: the candidate wording "hooks measured 66 s on this host on 2026-12-13" is 46 B, 15 B longer than the 31 B clause it replaces, inside the 23 B headroom | Resolved: use the measured candidate wording; no ceiling change is needed, so no ceiling-change approval is requested. Reported for owner confirmation of the wording itself | False |
| UNK-04 | Whether the CI timings in `rules/toolchain.md:143` should be re-measured | CI cannot be measured from this host | Recommended option adopted: keep the CI numbers as recorded and keep their runner description. Reported for owner confirmation | False |
| UNK-05 | Whether `mypy`'s `--no-incremental` can be dropped, since it is one of the two largest hook costs (`mypy` 24.56 s and `check-compat-shims` 24.97 s at HEAD `6004242a7`, 0.41 s apart and inside run-to-run noise) | The documented reason at `rules/toolchain.md:64` covers `--no-namespace-packages`, not `--no-incremental`; no ADR or Known Deviation records a reason for the incremental flag | Recommended option adopted: leave the hook unchanged and report it as a follow-up item, because removing it changes whether the hook's verdict matches CI. Filed as `mypyhook001` (open) | False |
| UNK-06 | Whether `check-compat-shims` (19.83 s at `b8f2ccf25`, 24.97 s at HEAD `6004242a7`, marginally the slowest hook at HEAD) can narrow its scan | The tool is out of this Plan's scope (the Issue excludes speeding up tools) | Recommended option adopted: record as a follow-up item. Filed as `compatshim001` (open) | False |

## Affected areas

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low: instruction text read by executors, not executed | N/A (Path A) | N/A (Path A) | not applicable (not rsynced) |
| `skills/git-commit-and-sync/workflow.md` | Modify | Low: instruction text read by executors, not executed | N/A (Path A) | N/A (Path A) | not applicable (not rsynced) |

## Design
- Path A (two target rows), decided in Step 3. Reasons: no file is executed by the change, no public or runtime interface changes, and no schema change. The validation quality baseline is `N/A: no Python target`.
- Predictable fallout check (the Plan adds text to two covered instruction files, `skills/issue-to-plan/workflow-edge.md` Step 3): skill size — `rules/toolchain.md` 11538 B with 8942 B headroom, `skills/git-commit-and-sync/workflow.md` 22891 B with 23 B headroom, recorded in Background; the second file needs a replacement rather than an addition, which is why its row states a compact wording. Pinned counts — no test in `tests/` pins the hook count or any timing statement, so no test row (re-verified at HEAD `6004242a7`: `rg` finds the recorded timing strings only in the two target files, and `.pre-commit-config.yaml` holds 27 `- id:` entries); `tests/tools/test_run_validation_gates.py:50` and `tests/tools/test_no_compatibility_policy_gate.py:231` read `.pre-commit-config.yaml` for gate parity only, and the config is unchanged since `b8f2ccf25` (`git log --oneline b8f2ccf25..HEAD -- .pre-commit-config.yaml pyproject.toml .github/workflows/ci.yml rules/tool-gates.md` is empty). Module size — `N/A: no Python target`. Tool inventory — `N/A: no tool added or removed`. Generated blocks — `N/A: neither file is a generated-reference domain`.
- No record of these numbers is kept in a checker: the plan and the two instruction files are the record, so each statement carries its host, date, and test count.
- No configuration change: the two dominant hooks cannot be improved by a one-line change without changing what the hook verifies (UNK-05, UNK-06), which the Issue excludes.
- Follow-up items recorded for the owner, each needing a code change and therefore filed as a separate Issue at Step 6 per the Issue's Required Changes (ids, not paths, because `Scope` dependencies record ordering only): `mypyhook001` — the `mypy` hook, 21.29 s, `--no-incremental` has no recorded justification (UNK-05); `check-compat-shims` — 19.83 s full-tree scan, `pass_filenames: false`, needs a tool change, filed as `compatshim001`; the mdq cancellation drain test, 60.94 s in the suite run and 60.80 s call on its own node, whose controllable part is the polling stand-in, filed as `cancelexec001`. All three were filed on 2026-12-12 and are open: `issues/20261212-215343_mypyhook001_measure-the-mypy-hook.md`, `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`, `issues/20261212-215343_cancelexec001_the-mdq-cancellation-drain.md`. At HEAD `6004242a7` the drain test is still the slowest test (60.61 s call), while the two hooks are 24.97 s and 24.56 s, so `compatshim001` now names the marginally slower of the two. Not filed: `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_index[concurrency-8]` 66.76 s, whose cost is the measurement itself and whose thresholds are already an owner decision in that module's docstring, so no code change is available without changing what it measures; `tests/db/test_recovery_drill.py::test_session_orphaned_relation_fails_drill_with_integrity_ok` 20.73 s setup and `tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes` 20.21 s, whose cost is subprocess startup and has no controllable part. The re-measurement found no new follow-up item, because the entries that left the top 25 at HEAD (the benchmark entry and the two subprocess-startup entries) have no controllable part either. None of these is implemented by this Plan (REQ-007, AC-6).

## Implementation steps
1. **Phase 1: correct `rules/toolchain.md` timing statements**
   - [ ] Write the measured numbers into section 7 (the HEAD `6004242a7` `--durations=25` run and the two
     `b8f2ccf25` runs, each with its host, date, and counts), the five slowest tests into section 6, and the
     aggregate hook total plus the five slowest hooks into section 8 (REQ-001, REQ-002, REQ-003, AC-1, AC-2).
   - [ ] Replace the "about 2.5 minutes" statement for `uv run python .github/run_cited_adr_tests.py` at line 150 of
     `rules/toolchain.md` with the measured 335.24 s and 336.17 s runs in prose outside the code block
     (REQ-008, AC-7).
2. **Phase 2: correct the stale hook-duration clause in `skills/git-commit-and-sync/workflow.md`**
   - [ ] In `skills/git-commit-and-sync/workflow.md`, replace the clause at line 209 with the measured values in
     wording that fits the 23 B headroom: the
     measured candidate "hooks measured 66 s on this host on 2026-12-13" grows the 31 B clause by 15 B
     (REQ-004, REQ-005, AC-3, AC-4).
3. **Phase 3: run and record the gates**
   - [ ] Run `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and
     `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` after both edits,
     then `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`, and record the
     commands and exit codes (REQ-005, REQ-006, AC-4, AC-5).
   - [ ] List the follow-up items in the Plan; do not implement them (REQ-007, AC-6).

### Release units
N/A: no release unit; each step is independently revertable.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `rules/toolchain.md` | Documentation consistency | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Passes before and after; growth stays inside the 8942 B headroom, exit 0 |
| `skills/git-commit-and-sync/workflow.md` | Documentation consistency | `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` | Passes before and after; the file stays at or below 22914 B, exit 0 |
| `rules/toolchain.md` | Gate parity | `uv run pre-commit run gates-hook-parity --all-files` | No finding, exit 0; `rules/tool-gates.md` is not changed |
| Both target files | Reference resolution | `uv run pre-commit run skills-references --all-files` | No finding, exit 0 |
| `.pre-commit-config.yaml` (unchanged) | Gate parity | `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py -q` | Green, exit 0; no hook was dropped, reordered, or bypassed |
| Both target files | Full gate run | `uv run python tools/run_validation_gates.py` | No finding, exit 0 |
| Measured numbers | Re-runnable measurement | `uv run pre-commit run --all-files` and `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan" --durations=25 -q` | Re-measurement within the recorded order of magnitude; recorded values are attributed to this host and date, and exit codes are reported. Measured at HEAD `6004242a7`: 66.005 s for the hook run and 260.15 s (268.31 s wall) with 4 failed / 19485 passed / 1 skipped for the suite run. The four failures are the `tests/tools/test_legacy_memory_surface_inventory.py` entries registered in `tools/known_test_failures_baseline.txt` (6 entries at HEAD), so the exit code is judged against the current baseline, not against the recorded 22 failures at `b8f2ccf25` |
| `rules/toolchain.md` section 8, `run_cited_adr_tests.py` timing | Re-runnable measurement | `uv run python .github/run_cited_adr_tests.py` | Exit 0, all 137 cited ADR invariant tests passed; 335.24 s and 336.17 s measured at HEAD `6004242a7`, which is the value the replacement states |

## Risks
- **Risk**: recorded numbers go stale as the tree grows, and no checker enforces them → **Mitigation**: each statement names the host, the date, and the test count, and the plan names the commit `b8f2ccf25`; the Issue's follow-up list keeps the speed work visible rather than embedding a number as a promise.
- **Risk**: the skill file's 23 B headroom can be exceeded by the corrected clause, which fails the size gate → **Mitigation**: the replacement is worded to fit within 23 B, measured at HEAD `6004242a7` as a 15 B growth over the 31 B clause it replaces (UNK-03); if a later edit makes it exceed, the row is dropped and the clause is reported as a follow-up item rather than raising the ceiling.
- **Risk**: the Issue's premise is disconfirmed, so the corrected text could read as denying the incident → **Mitigation**: the plan states that the session's seven runs cannot be verified from repository evidence and that only the full validation run exceeds the limit; the commit workflow's background-run guidance is not changed.
- **Risk**: a single-host measurement is presented as a general timing → **Mitigation**: every recorded number names its host and date, and the CI numbers keep their own runner description (UNK-04).
- **Risk**: no test pins the hook count or the timing statements, so a future edit can silently reintroduce a stale number → **Mitigation**: the recorded statements cite the measurement command that produced them, so a re-measurement is a one-command check; no new gate is added because the Issue excludes code changes.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the measured numbers into `rules/toolchain.md` sections 6, 7, and 8, and correct the `run_cited_adr_tests.py` duration statement at line 150 | Completed | — | 20261213-123425 | host, date, and counts named in each statement |
| 2 | Replace the stale clause at `skills/git-commit-and-sync/workflow.md` line 209 | Completed | — | 20261213-123425 | wording must fit the 23 B headroom |
| 3 | Run the size, parity, and reference gates and record the commands and exit codes | Pending | — | — | follow-up items listed, not implemented |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-113724_01_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-113724_02_skills_git-commit-and-sync_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261211-104229_hookperf001_hook-and-suite-timing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-214456
- **Evidence revision**: 6004242a70b5a2da7efcf5079bafaea50b31eaca
- **Related target files**: `rules/toolchain.md`, `skills/git-commit-and-sync/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `rules/toolchain.md` | 1 | AC-2 | section 8 recorded values from the per-hook measurement, exit 0 | Planned |
| REQ-002 | Required Changes, Acceptance Criteria | `rules/toolchain.md` | 1 | AC-1, AC-2 | `--durations=25` run recorded with host, date, and counts | Planned |
| REQ-003 | Required Changes, Documentation Impact | `rules/toolchain.md` | 1 | AC-1 | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Planned |
| REQ-004 | Background, Acceptance Criteria | `skills/git-commit-and-sync/workflow.md` | 2 | AC-3 | `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` | Planned |
| REQ-005 | Constraints, Testing Expectations | `rules/toolchain.md` | 3 | AC-4 | headroom check before and after, exit 0 | Planned |
| REQ-005 | Testing Expectations | `skills/git-commit-and-sync/workflow.md` | 3 | AC-4 | headroom check before and after, exit 0 | Planned |
| REQ-006 | Constraints | `skills/git-commit-and-sync/workflow.md` | 3 | AC-5 | `uv run pre-commit run --all-files`, exit 0 | Planned |
| REQ-006 | `tests/tools/test_run_validation_gates.py:50` gate-parity test against the unchanged config | `skills/git-commit-and-sync/workflow.md` | 3 | AC-5 | `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py -q`, exit 0 | Planned |
| REQ-007 | Required Changes, Acceptance Criteria | `rules/toolchain.md` | 3 | AC-6 | follow-up items listed with measured times, none implemented | Planned |
| REQ-008 | Step 3a re-measurement: `rules/toolchain.md:150` states "about 2.5 minutes" while `uv run python .github/run_cited_adr_tests.py` measured 335.24 s and 336.17 s at HEAD `6004242a7` | `rules/toolchain.md` | 1 | AC-7 | re-running `uv run python .github/run_cited_adr_tests.py`, exit 0 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-113724 -->
