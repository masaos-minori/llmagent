## Goal
- Migrate the 17 failing guard assertions in `tests/mcp_servers/git/test_git_security.py` and `tests/mcp_servers/git/test_git_approval_independence.py` to read the `Rejection` condition codes the delivered Git policy contract emits, keeping what each case verifies unchanged and turning the `Run cited ADR invariant tests` CI step green.

## Priority
High

## Scope
- **In-Scope**: assertion-shape migration of the two modules (passed-case sentinel pins, rejected-case code pins, removal of the 9 `[DENIED]` literals); the sibling containment-case split recorded as a table; the baseline removal of the 17 registered entries via `compare_test_baseline.py --update` recorded in Execution Status after the tests pass.
- **Out-of-Scope**: production code under `scripts/mcp_servers/git/`; `tests/mcp_servers/git/test_git_write_postconditions.py` and its remote-form fixture design (the sibling Issue); the ADR texts `docs/10_adr/adr_01_index.md` and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`; `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py` as modification targets (they change only through the `--update` command); reopening or re-freezing the archived gitreview006 Plan; the accepted-remote-form policy recorded at `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99`.
- **Dependencies**: N/A: none. The two Dependencies the Issue names are ownership notes, not waiting states: the gitreview006 Plan (title, row 15) is already archived in `plans/done/`, and its two named sibling procedures plus row 21's procedure landed in commit `17fcc8021` (measured: `tests/mcp_servers/git/test_git_security_validation.py` and `tests/mcp_servers/git/test_git_security_compliance.py` exist and pass, and `tests/mcp_servers/git/test_git_service_dispatch.py` now holds 0 `[DENIED]` literals, 5 at Issue time). The sibling test-design Issue is still open in `issues/` but neither module touches the other's files.

## Background
- `e1190b048 feat(mcp-git): give the Git server one policy contract and condition codes` changed the guard return shape from `(bool, str)` to `(bool, Rejection)`: `Rejection` is defined at `scripts/mcp_servers/git/errors.py:42`, the passed case returns the sentinel `OK_REJECTION` (`scripts/mcp_servers/git/errors.py:55`), and `is_within_allowed_paths` returns `tuple[bool, Rejection]` (`scripts/mcp_servers/git/git_security.py:55`). Re-verified at HEAD `d7022929a` (checked in Step 2).
- `baa6c02a7` and `f1a36ca17` migrated the other Git MCP test modules to code assertions; the two modules in this Plan were not part of either commit. Verified counts at HEAD: 9 `[DENIED]` literals in `tests/mcp_servers/git/test_git_security.py`, 0 in `tests/mcp_servers/git/test_git_approval_independence.py` (`grep -c`, checked in Step 2).
- The archived gitreview006 Plan row 15 (`plans/done/20261211-072357_gitreview006_git-policy-config-contract.md:72`) owns "Replace exact-message assertions with code assertions and add the equivalent-spelling cases", and its Blocker Log at `:259` records that the row never carried a procedure document and its `[DENIED]` text assertions stayed red (Resolved: no). Row 21 has since been satisfied by `f1a36ca17`. This Plan executes the remaining half of row 15 rather than regenerating a gitreview006 procedure.
- ADR-012 `INV-04` cites `tests/mcp_servers/git/test_git_approval_independence.py::TestStageThreeWithoutApprovalState` and `::TestGitPackageHasNoApprovalDependency` (`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171`), and `docs/10_adr/adr_01_index.md:240` records the invariant as `Confirmed (... passing)`. Measured at HEAD: `uv run python .github/run_cited_adr_tests.py` exits 1 with 136 groups passing and exactly one failing group, `TestStageThreeWithoutApprovalState` (checked in Step 2).

## Problem
- Measured at HEAD `d7022929a` (re-measured 20261212; the Issue measured 17 at `196bf584a`): `uv run pytest tests/mcp_servers/git/ -q -p no:randomly` reports `17 failed, 563 passed`; the 17 are `test_git_security.py` 15 of 17 and `test_git_approval_independence.py` 2 of 5, and `tools/known_test_failures_baseline.txt` holds exactly 17 `tests.mcp_servers.git.*` entries (checked in Step 2).
- Passed-case pins compare a `Rejection` with a string: `assert err == ""` at `tests/mcp_servers/git/test_git_security.py:20,25,30,35,40,102` and `assert reason == ""` at `tests/mcp_servers/git/test_git_approval_independence.py:72` fail with `AssertionError: assert Rejection(code='', detail='') == ''`.
- Rejected-case pins test membership in a non-container: `assert "[DENIED]" in err` at `tests/mcp_servers/git/test_git_security.py:52,57,62,67,72,85,91,96,108` and `assert "protected branch" in reason` at `tests/mcp_servers/git/test_git_approval_independence.py:52` fail with `TypeError: argument of type 'Rejection' is not a container or iterable`.
- The guards behave correctly in every measured case: `is_within_allowed_paths` denies with `path_not_allowed` for the empty-allowlist, unresolvable-path, and not-contained branches (`scripts/mcp_servers/git/git_security.py:44,72,84`) and passes with `OK_REJECTION`; `RepositoryState.verify_authorization` denies a protected destination with `protected_branch_denied` and passes with `OK_REJECTION` (`scripts/mcp_servers/git/repository_state.py:186-211`). The failures are assertion-shape failures, not guard defects.
- The cited-ADR CI step is red, so the full pytest job never runs; `master` CI has failed for at least 40 consecutive runs back to 2026-12-10 (Operationally observed, Issue Background).

## Reason for Change
- CI is red and blocks the suite job: the `lint` job's step `Run cited ADR invariant tests` (`.github/workflows/ci.yml`, `.github/run_cited_adr_tests.py`) fails at HEAD with exactly one failing group, the class this Plan migrates; the step turns green when this Plan lands.
- A Blocking ADR invariant (`docs/10_adr/adr_01_index.md:240`) is recorded as `Confirmed ... passing` while its cited class fails: a documentation/code mismatch an implementer or reviewer can act on.
- These are the only `tests/mcp_servers/git/` failures left; leaving them unowned keeps the baseline file growing for every later Git MCP plan, and the archived gitreview006 Plan records them as unfinished work it never carried a procedure for.

## Implementation Intent
- Change only the shape of the assertions, not what each case verifies: read `Rejection.code` against the closed Git vocabulary (`GIT_DOMAIN_ERROR_CODES` at `scripts/mcp_servers/git/errors.py:21`) and read the passed case through the `OK_REJECTION` sentinel, following the pattern the migrated sibling already uses (`tests/mcp_servers/git/test_git_security_validation.py:146` asserts `rejection.code == "path_not_allowed"`).
- Keep the module responsibilities as they are: `tests/mcp_servers/git/test_git_security.py` stays the request-time containment-rule surface of `is_within_allowed_paths`; `tests/mcp_servers/git/test_git_approval_independence.py` stays the ADR-012 `INV-04` surface, so its cited class and test names are preserved.
- Record which containment cases live in which sibling module so one rule is not asserted in three modules (see Design and AC-5).
- Preserve the distinct rejection reasons as data: the empty-allowlist case and the not-in-allowed-paths case are distinguished by their `code` and `detail` fields, not by message text.

## Requirements
- `REQ-001`: Replace every passed-case pin that compares the rejection value with `""` (`tests/mcp_servers/git/test_git_security.py:20,25,30,35,40,102`; `tests/mcp_servers/git/test_git_approval_independence.py:72`) with an assertion on the passed sentinel form, importing `OK_REJECTION` from `scripts/mcp_servers/git/errors.py` rather than constructing local literals.
- `REQ-002`: Replace the 9 `"[DENIED]" in err` pins (`tests/mcp_servers/git/test_git_security.py:52,57,62,67,72,85,91,96,108`) with `rejection.code == "path_not_allowed"` against the closed vocabulary, keeping each case's own reason as data (the empty-allowlist and not-contained cases keep their `detail` distinction).
- `REQ-003`: Replace `assert "protected branch" in reason` (`tests/mcp_servers/git/test_git_approval_independence.py:52`) with `rejection.code == "protected_branch_denied"`.
- `REQ-004`: Remove every `[DENIED]` literal from both modules so the grep gate returns nothing, and leave no assertion comparing a rejection value with a string literal or testing membership in it.
- `REQ-005`: Preserve the cited ADR node ids exactly: no rename, move, or delete of `TestStageThreeWithoutApprovalState` or `TestGitPackageHasNoApprovalDependency` and their test methods, so `docs/10_adr/adr_01_index.md:240` reads true again through the test fix with no index edit.
- `REQ-006`: Keep the containment-case split recorded in the Design section so one containment rule is not asserted in more than one of the three sibling test modules, and add no equivalent-spelling case to `tests/mcp_servers/git/test_git_security.py` beyond what that split shows is missing.

## Implementation Target Files
**Freeze status**: Frozen (20261212 Step 8b: both rows `Verified` from the Step 2 measurements at HEAD `d7022929a`; `finalize_plan.py --apply` passed the 3 pre-freeze checks including `audit_plan_target_paths.py`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_security.py` | Modify: convert 6 passed-case pins to `OK_REJECTION` equality and 9 rejected-case pins to `rejection.code == "path_not_allowed"`; remove all 9 `[DENIED]` literals | The module still reads the pre-`e1190b048` string-message API; 15 of its 17 tests fail at HEAD with `AssertionError`/`TypeError` assertion-shape errors | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-006`; AC-1 to AC-3, AC-6 | 15 failures measured at HEAD `d7022929a` (`-p no:randomly`); 9 `[DENIED]` literals (`grep -c`); guard codes confirmed at `scripts/mcp_servers/git/git_security.py:44,72,84` (checked in Step 2) | `uv run pytest tests/mcp_servers/git/test_git_security.py` (baseline: 15 failed / 2 passed) | Verified |
| `tests/mcp_servers/git/test_git_approval_independence.py` | Modify: convert `:52` to `rejection.code == "protected_branch_denied"` and `:72` to `OK_REJECTION` equality; cited class and test names unchanged | The module's two rejection-reading sites predate the `Rejection` contract; 2 of its 5 tests fail and the cited ADR-012 `INV-04` group is the only red group in the cited-ADR runner | `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`; AC-1 to AC-4 | 2 failures measured at HEAD `d7022929a`; `run_cited_adr_tests.py` exits 1 with exactly one failing group `TestStageThreeWithoutApprovalState`; cited node ids present at `docs/10_adr/adr_01_index.md:240` and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171` (checked in Step 2) | `uv run pytest tests/mcp_servers/git/test_git_approval_independence.py` (baseline: 2 failed / 3 passed) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/errors.py` | Source of `Rejection` (`:42`), `OK_REJECTION` (`:55`), and `GIT_DOMAIN_ERROR_CODES` (`:21`): the closed vocabulary every converted assertion must name | `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/git/test_git_approval_independence.py`; `REQ-001` to `REQ-003` |
| `scripts/mcp_servers/git/git_security.py` | The guard under test: `is_within_allowed_paths` (`:55`) and its three rejection branches (`:44`, `:72`, `:84`) | `tests/mcp_servers/git/test_git_security.py`; `REQ-002` |
| `scripts/mcp_servers/git/repository_state.py` | `verify_authorization` returns `tuple[bool, Rejection]` (`:186`) and the protected-branch rejection code (`:211`); the Stage-3 surface the cited tests read | `tests/mcp_servers/git/test_git_approval_independence.py`; `REQ-003` |
| `tests/mcp_servers/git/test_git_security_validation.py` | The migrated-sibling assertion style to match (`:146` reads `rejection.code`), and the posture/request-time spelling cases that satisfy the equivalent-spelling half of gitreview006 row 15 | `tests/mcp_servers/git/test_git_security.py`; `REQ-006` |
| `tests/mcp_servers/git/test_git_security_compliance.py` | The HTTP-level containment surface (`TestHTTPSiblingPathRejection`, `:906`) that the split must not duplicate | `tests/mcp_servers/git/test_git_security.py`; `REQ-006` |
| `docs/10_adr/adr_01_index.md` | The `INV-04` row (`:240`) whose cited node ids MUST NOT change | `tests/mcp_servers/git/test_git_approval_independence.py`; `REQ-005` |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | The invariant matrix row (`:171`) citing the two classes | `tests/mcp_servers/git/test_git_approval_independence.py`; `REQ-005` |
| `tools/known_test_failures_baseline.txt` | Holds the 17 registered entries this Plan removes through `compare_test_baseline.py --update` only; never hand-edited | `REQ-001` to `REQ-004`; AC-5 |
| `.github/run_cited_adr_tests.py` | The CI runner that executes each cited node id with `pytest <nodeid> -m "not integration"`; AC-4's measurement instrument | `tests/mcp_servers/git/test_git_approval_independence.py`; `REQ-005` |

## Acceptance Criteria
- `AC-1`: `uv run pytest tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_approval_independence.py` reports 0 failed (baseline at HEAD `d7022929a`: 17 failed). `REQ-001` to `REQ-004`.
- `AC-2`: `grep -rn "\[DENIED\]" tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_approval_independence.py` returns nothing. `REQ-004`.
- `AC-3`: in both modules every rejection assertion names a condition code or the `OK_REJECTION` sentinel; no assertion compares a rejection value with a string literal or tests membership in it. `REQ-001` to `REQ-004`.
- `AC-4`: `uv run python .github/run_cited_adr_tests.py` passes the `tests/mcp_servers/git/test_git_approval_independence.py` groups it cites, and `docs/10_adr/adr_01_index.md` `INV-04` reads as true again with no index edit. `REQ-005`.
- `AC-5`: this Plan's Execution Status records that it discharges gitreview006 row 15 (`plans/done/20261211-072357_gitreview006_git-policy-config-contract.md:72`) and the Blocker Log entry at `:259`, the before/after failure census, and the removal of the 17 baseline entries via `compare_test_baseline.py --update`; the archived Plan file itself is not edited. `REQ-001` to `REQ-004`.
- `AC-6`: the Plan records the containment-case split across the three sibling test modules (Design section), and no containment rule is asserted in more than one of them. `REQ-006`.

## Tests
- Unit: `uv run pytest tests/mcp_servers/git/test_git_security.py` and `uv run pytest tests/mcp_servers/git/test_git_approval_independence.py` from AC-1 (`REQ-001` to `REQ-004`).
- Directory census: `uv run pytest tests/mcp_servers/git/` before and after (baseline measured: 17 failed / 563 passed) (AC-5).
- Determinism: repeat the module runs with `-p no:randomly` and confirm the same result set (`REQ-001` to `REQ-004`).
- Mutation check: temporarily relax one guard (for example, make `is_within_allowed_paths` accept a sibling prefix in `scripts/mcp_servers/git/git_security.py`), confirm the migrated code assertion fails, then revert with a single-path `git checkout` (`REQ-002`). The allowlist guard mutation exercises `tests/mcp_servers/git/test_git_security.py`; the Stage-3 pins of `tests/mcp_servers/git/test_git_approval_independence.py` read `RepositoryState.verify_authorization`, which that mutation does not touch.
- Documentation consistency: `uv run python .github/run_cited_adr_tests.py`, and confirm the cited node ids still exist in `docs/10_adr/adr_01_index.md` (`REQ-005`).
- Baseline: `uv run python tools/compare_test_baseline.py` — expected: 17 fixed entries to remove; run `--update` once they pass (AC-5).
- Full sequence per `rules/toolchain.md`, including `uv run python tools/run_validation_gates.py` (fast and `--full`) and the canonical suite `uv run pytest tests/ -n logical -m "not repo_scan"`. Expected: the 17 `tests/mcp_servers/git/` reds drop to 0, and the quality gate drops from its registered 21 reds to the remaining 4.

## Documentation Impact
No documentation edit is expected while the cited node ids are preserved (`REQ-005`). Two statements are re-verified rather than assumed:
- the test-surface statements in `docs/22_mcp/mcp_04_05_git.md` (lines 46 and 75 describe the guard behavior and codes, which this Plan does not change);
- the ADR-012 `INV-04` rows in `docs/10_adr/adr_01_index.md:240` and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171` become true again through the test fix, not through an edit (ADR text is a decision record).
MUST NOT add a Known Issues or Needs-Confirmation entry for these failures: the fix, not the record, is the outcome.

## Assumptions
- `tests/mcp_servers/git/test_git_approval_independence.py` reads Stage 3 through `RepositoryState.verify_authorization` and `WriteProtectionPipeline`, never the repo-path allowlist guard, so the Plan's example allowlist mutation exercises row 1's assertions; row 2's pins are exercised by the cited-ADR runner (AC-4).
- Every one of the 17 failures is an assertion-shape failure, not a guard defect: confirmed for the guard branches themselves in Step 2 (codes `path_not_allowed` / `protected_branch_denied` / `OK_REJECTION` are what the guards return); each remaining case is confirmed per case during migration, and any case that stays red after migration is reported, not worked around.
- `tests/mcp_servers/git/test_git_security.py::TestComponentAwareContainment` (`:114-128`) is kept as the stdlib-level mechanism check of `PurePosixPath.relative_to()`: converting its two cases to guard-level cases would duplicate `test_sibling_with_dash` (`:54`) and `test_subdir_of_root` (`:22`) in the same module, violating AC-6. This applies the Issue's own recommendation for `UNK-03` per the standing instruction to take recommended options.
- A new Plan owns the file pair and records the gitreview006 row-15 overlap by title, as the Issue's `UNK-02` recommendation states; `tools/check_plan_target_overlaps.py` cannot surface it because it compares only active `plans/*.md`, not `plans/done/` (its docstring).
- No new equivalent-spelling case is needed in `tests/mcp_servers/git/test_git_security.py`: trailing-slash (`:32`) and nested (`:27`) spellings already pass, and the posture/request-time spelling half is owned by `tests/mcp_servers/git/test_git_security_validation.py:120`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Does gitreview006 row 15 require a new equivalent-spelling case in `tests/mcp_servers/git/test_git_security.py` when `tests/mcp_servers/git/test_git_security_validation.py:120` already asserts the posture/request-time spelling and `tests/mcp_servers/git/test_git_security_compliance.py:906` owns the HTTP-level sibling case? | None: the split was measured in Step 2/3 | Resolved by the Design split table; no new case unless migration shows a path-spelling form covered nowhere. Issue `Needs confirmation` taken per its own recommendation under the standing instruction | False |
| UNK-02 | Ownership shape: resume the archived gitreview006 Plan (generate its missing row-15 procedure) or let a new Plan own the file pair | None: `tools/check_plan_target_overlaps.py` reads only active plans, confirmed from its docstring | Resolved: this new Plan owns the pair and records the overlap in Risks and AC-5, the Issue's recommended shape | False |
| UNK-03 | Whether `TestComponentAwareContainment` should be converted to guard-level containment cases or kept as the stdlib-level check | None: its two cases mirror `:54` and `:22` already present in the same module | Resolved per Assumptions: kept, because conversion would duplicate two guard cases in one module and break AC-6. Issue `Needs confirmation` taken per its own recommendation under the standing instruction | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_security.py` | Modify | Low | N/A | N/A | No deploy impact (tests only, not synced) |
| `tests/mcp_servers/git/test_git_approval_independence.py` | Modify | Low | N/A | N/A | No deploy impact (tests only, not synced) |

## Design
Path A Plan: direct verification of the two target modules and their immediate guards (Step 3); no architecture or dependency-graph analysis, but the validation quality baseline and the full validation sequence still apply.

Assertion vocabulary (matching the migrated siblings, no new helper or label):
- Passed case: `assert rejection == OK_REJECTION`, with `OK_REJECTION` and `Rejection` imported from `scripts/mcp_servers/git/errors.py`; no locally constructed literals and no helper that hides the code being asserted.
- Rejected case: `assert rejection.code == "<registered code>"` with the code drawn only from `GIT_DOMAIN_ERROR_CODES` (`scripts/mcp_servers/git/errors.py:21`), which mirrors `scripts/shared/error_codes.py` pinned by `tests/shared/test_error_codes.py`. The `detail` field stays data, not an assertion target.

Containment-case split (AC-6; each rule asserted in exactly one module):
- `tests/mcp_servers/git/test_git_security.py`: request-time unit containment of `is_within_allowed_paths` — roots and spellings that pass (exact, subdir, nested, trailing slash, traversal-resolved), sibling-prefix attacks, fail-closed empty/None allowlist, relative caller path, multi-root match and no-match.
- `tests/mcp_servers/git/test_git_security_validation.py`: startup posture plus request-time normalization agreement (`TestOneNormalizationReadByBothStages`, `:107-163`) and the uninstalled-allowlist posture view (`TestGuardsValidateSecurity::test_uninstalled_allowlist_is_fail_closed`).
- `tests/mcp_servers/git/test_git_security_compliance.py`: HTTP-level rejection through `call_tool` (`TestHTTPSiblingPathRejection`, `:906`) and dispatch-time authorization (`TestLiveCallToolAuthorization`).
- `tests/mcp_servers/git/test_git_approval_independence.py`: Stage-3 protected-branch decision and package-level independence from Agent approval state only; no containment rule.
- `TestComponentAwareContainment` in `tests/mcp_servers/git/test_git_security.py` asserts `PurePosixPath.relative_to()` semantics (the mechanism the guard uses), not a containment rule through the guard, so it does not duplicate a guard-level rule and is kept (Assumptions).

Baseline handling: the 17 ids are already registered with gitreview006 reasons; the Plan MUST NOT add a second entry for any of them. Removal happens only through `uv run python tools/compare_test_baseline.py --update` once the tests pass, recorded in Execution Status (AC-5).

## Implementation steps
1. **Phase 1: migrate `tests/mcp_servers/git/test_git_security.py`** (`REQ-001`, `REQ-002`, `REQ-004`, `REQ-006`; row 1)
   - [ ] Import `OK_REJECTION` and `Rejection` from `scripts/mcp_servers/git/errors.py` into `tests/mcp_servers/git/test_git_security.py` and rename the unpacked `err` to `rejection` at every read site in `tests/mcp_servers/git/test_git_security.py`.
   - [ ] Replace the 6 passed-case pins in `tests/mcp_servers/git/test_git_security.py` (`:20,25,30,35,40,102`) with `assert rejection == OK_REJECTION`.
   - [ ] Replace the 9 `"[DENIED]" in err` pins in `tests/mcp_servers/git/test_git_security.py` (`:52,57,62,67,72,85,91,96,108`) with `assert rejection.code == "path_not_allowed"`, keeping each case's own reason as data; confirm per case that the guard returns that code, and stop and report any case that cannot be fixed without a production change.
   - [ ] Run `uv run pytest tests/mcp_servers/git/test_git_security.py` twice (default order and `-p no:randomly`): expected 17 passed, 0 `[DENIED]` grep matches in `tests/mcp_servers/git/test_git_security.py`.
2. **Phase 2: migrate `tests/mcp_servers/git/test_git_approval_independence.py`** (`REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`; row 2)
   - [ ] In `tests/mcp_servers/git/test_git_approval_independence.py`, replace the protected-branch membership pin at `:52` with `assert rejection.code == "protected_branch_denied"` and the passed-case pin at `:72` with `assert rejection == OK_REJECTION`, importing from `scripts/mcp_servers/git/errors.py`.
   - [ ] Preserve in `tests/mcp_servers/git/test_git_approval_independence.py` the classes `TestStageThreeWithoutApprovalState` and `TestGitPackageHasNoApprovalDependency` and every cited test-method name exactly; the Stage-3 pipeline assertions in the same tests stay unchanged.
   - [ ] Run `uv run pytest tests/mcp_servers/git/test_git_approval_independence.py` (expected 5 passed) and `uv run python .github/run_cited_adr_tests.py` (expected exit 0 with the two cited groups passing); confirm the cited node ids still exist in `docs/10_adr/adr_01_index.md`.
3. **Phase 3: verification, mutation check, baseline removal, gates** (AC-5; no new target file)
   - [ ] Mutation check: temporarily relax the containment guard in the Git MCP production module so a sibling prefix passes, confirm the migrated assertions in `tests/mcp_servers/git/test_git_security.py` fail (the allowlist guard does not feed `tests/mcp_servers/git/test_git_approval_independence.py`), then revert the single production path with `git checkout`; no production file may remain modified in the landing commit.
   - [ ] Directory census and suite: `uv run pytest tests/mcp_servers/git/` (expected 0 failed) and `uv run pytest tests/ -n logical -m "not repo_scan"` (expected: the 17 git reds gone, remaining reds only the 4 non-git baseline entries); then `uv run python tools/compare_test_baseline.py` and `--update` to remove the 17 fixed entries, recording the before/after census and the removal in this Plan's Execution Status (AC-5).
   - [ ] Validation gates: ruff/mypy on the changed paths, `uv run python tools/run_validation_gates.py` (fast and `--full`), and the quality gate `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` — expected to drop from 21 registered reds to 4. No deploy step: no `scripts/` or `config/` change lands (the mutation-check edit is reverted before commit).

### Release units
N/A: no release unit (each phase passes validation alone; the modules are independent)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security.py -p no:randomly` | 17 passed, 0 failed (baseline: 15 failed / 2 passed) |
| `tests/mcp_servers/git/test_git_approval_independence.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_approval_independence.py -p no:randomly` | 5 passed, 0 failed (baseline: 2 failed / 3 passed) |
| both modules | Grep gate | `grep -rn "\[DENIED\]" tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_approval_independence.py` | no matches (baseline: 9) |
| `tests/mcp_servers/git/test_git_approval_independence.py` | CI invariant runner | `uv run python .github/run_cited_adr_tests.py` | exit 0; `TestStageThreeWithoutApprovalState` and `TestGitPackageHasNoApprovalDependency` pass; `docs/10_adr/adr_01_index.md:240` true with no edit |
| containment guard (relaxed, then reverted) | Mutation check | single-path edit in the Git MCP production module, then a single-path `git checkout` revert | the migrated assertions in `tests/mcp_servers/git/test_git_security.py` fail under the relaxed allowlist guard, proving the pins bite |
| `tests/mcp_servers/git/` | Directory census | `uv run pytest tests/mcp_servers/git/ -q -p no:randomly` | 580 passed, 0 failed (baseline: 17 failed / 563 passed) |
| whole suite | Canonical CI suite | `uv run pytest tests/ -n logical -m "not repo_scan"` then `uv run python tools/compare_test_baseline.py` | 17 fixed entries reported; `--update` removes them; no new failures |
| quality gate | Gate | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` | 4 registered reds (down from 21), 0 new |
| changed paths | Gates | `uv run python tools/run_validation_gates.py` (fast, then `--full`) | all gates Pass except the pre-existing non-git baseline reds |

## Risks
- **Risk**: migration hides a real guard defect if a failure was not purely assertion-shape → **Mitigation**: Step 2 already confirmed the guard return codes at `scripts/mcp_servers/git/git_security.py:44,72,84` and `scripts/mcp_servers/git/repository_state.py:186-211`; each case is confirmed per case, and any case that stays red after migration stops the Plan and is reported instead of edited around (Constraints).
- **Risk**: removing the message pins weakens coverage of a rule the old assertions held → **Mitigation**: every replacement pin asserts the same case through the registered code; the Design split table records which sibling module owns each containment rule, and AC-6 plus the per-module runs confirm no rule is dropped or duplicated.
- **Risk**: overlap with the archived gitreview006 row 15 causes duplicate or contradictory ownership (`tools/check_plan_target_overlaps.py` reads only active plans, so it will not surface it) → **Mitigation**: this Plan records the overlap here and in AC-5, executes the remaining half of the row rather than regenerating its procedure, and never edits the archived Plan file.
- **Risk**: baseline drift — a second entry for an already-registered test id, or a premature removal → **Mitigation**: only `compare_test_baseline.py --update` after a measured pass removes entries; the baseline file is Out-of-Scope as a hand-edit target and the census is recorded in Execution Status.
- **Risk**: a converted assertion silently becomes tautological (for example comparing the rejection with itself) → **Mitigation**: the mutation check in Step 3 proves the migrated `tests/mcp_servers/git/test_git_security.py` pins fail when the guard is relaxed, then the edit is reverted.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Migrate `tests/mcp_servers/git/test_git_security.py` to code assertions | Completed | — | 20261212-220240 |  |
| 2 | Migrate `tests/mcp_servers/git/test_git_approval_independence.py` to code assertions | Completed | — | 20261212-220240 |  |
| 3 | Mutation check, suite census, baseline removal, validation gates | Completed | — | 20261212-220240 | AC-5 record: this cycle discharges gitreview006 row 15 (plans/done/20261211-072357_gitreview006_git-policy-config-contract.md:72) and its Blocker Log entry at :259; the archived Plan file was not edited. Census: 17 failed / 563 passed before, 580 passed / 0 failed after (tests/mcp_servers/git/). 17 baseline entries removed through compare_test_baseline.py --update (4 known kept, 2 not run kept, 0 new failures) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261212-213048_01_tests_mcp_servers_git_test_git_security.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261212-213048_02_tests_mcp_servers_git_test_git_approval_independence.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-225748_gittest001_git-guard-test-assertions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-212245
- **Evidence revision**: d7022929afd9f5e9fde5dc94673d709ae52b5985
- **Related target files**: `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/git/test_git_approval_independence.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (passed-case pins `:20,25,30,35,40,102`) | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-1, AC-3, AC-5 | Unit module run + determinism repeat (Validation plan) | Explicit in issue |
| REQ-001 | Required Changes (passed-case pin `:72`) | `tests/mcp_servers/git/test_git_approval_independence.py` | 2 | AC-1, AC-3, AC-5 | Unit module run + determinism repeat (Validation plan) | Explicit in issue |
| REQ-002 | Required Changes (9 `"[DENIED]" in err` pins `:52,57,62,67,72,85,91,96,108`) | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-1, AC-3, AC-5 | Unit module run + mutation check (Validation plan) | Explicit in issue |
| REQ-003 | Required Changes (`"protected branch" in reason` at `:52`) | `tests/mcp_servers/git/test_git_approval_independence.py` | 2 | AC-1, AC-3, AC-5 | Unit module run + cited-ADR runner (Validation plan) | Explicit in issue |
| REQ-004 | Required Changes (remove every `[DENIED]` literal); Constraints | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-2, AC-3 | Grep gate (Validation plan) | Confirmed by repository evidence (9 literals measured at HEAD `d7022929a`) |
| REQ-004 | Required Changes (no string-literal or membership assertion left) | `tests/mcp_servers/git/test_git_approval_independence.py` | 2 | AC-2, AC-3 | Grep gate + module run (Validation plan) | Confirmed by repository evidence (0 literals, 2 membership pins measured) |
| REQ-005 | Constraints and Acceptance Criteria (cited node ids preserved); Background (`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171`) | `tests/mcp_servers/git/test_git_approval_independence.py` | 2 | AC-4 | `uv run python .github/run_cited_adr_tests.py` (Validation plan) | Confirmed by repository evidence (one failing group measured at HEAD `d7022929a`) |
| REQ-006 | Implementation Intent and Unresolved Questions (`UNK-01`, `UNK-03`) | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-6 | Design split table + module run (Validation plan) | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261212-213048 -->
