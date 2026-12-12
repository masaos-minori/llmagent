## Goal
Convert the 15 failing guard-rejection assertions in `tests/mcp_servers/git/test_git_security.py` from message-text pins to `Rejection` condition-code pins, so the module asserts the delivered Git policy contract instead of its rendering, and its 17 tests pass unchanged in intent.

## Scope
**Release unit**: N/A: not part of a release unit

Covers Plan row 1 only: assertion-shape migration of `tests/mcp_servers/git/test_git_security.py` (Plan steps 1; census, baseline removal, and gates are Plan step 3, run by `code-implementation` after both rows land).

## Assumptions
- Every one of this module's 15 failures is an assertion-shape failure: `is_within_allowed_paths` returns `path_not_allowed` for the empty-allowlist branch (`scripts/mcp_servers/git/git_security.py:72`), the unresolvable-path branch (`scripts/mcp_servers/git/git_security.py:44,49`), and the not-contained branch (`scripts/mcp_servers/git/git_security.py:84`), and `OK_REJECTION` for a passed check (`scripts/mcp_servers/git/git_security.py:51,82`). Confirmed in Plan Step 2/3a at HEAD `d7022929a`. Each case is still confirmed per case during execution; a case that stays red after conversion is reported, not worked around.
- `TestComponentAwareContainment` (`:114-128`) stays a stdlib-level mechanism check of `PurePosixPath.relative_to()`: converting its two cases to guard-level cases would duplicate `test_sibling_with_dash` (`:54`) and `test_subdir_of_root` (`:22`) in the same module and break Plan AC-6 (Plan Assumptions, `UNK-03` recommendation).
- No new equivalent-spelling case is added: trailing-slash (`:32`) and nested (`:27`) spellings already pass, the posture/request-time spelling half is owned by `tests/mcp_servers/git/test_git_security_validation.py:120`, and the HTTP-level sibling half by `tests/mcp_servers/git/test_git_security_compliance.py:906` (Plan AC-6 split, `UNK-01` recommendation).

## Design decisions
- Passed case asserts `rejection == OK_REJECTION` (sentinel equality from `scripts/mcp_servers/git/errors.py:55`): one expression states the whole passed contract (empty code, empty detail) and matches the sibling style the Plan names.
- Rejected case asserts `rejection.code == "path_not_allowed"`: the code is drawn only from `GIT_DOMAIN_ERROR_CODES` (`scripts/mcp_servers/git/errors.py:21`), mirroring `scripts/shared/error_codes.py` pinned by `tests/shared/test_error_codes.py`.
- The unpacked variable is renamed `err` to `rejection` at every read site, so each assertion names what it reads. No helper is added: each assertion states its code or sentinel explicitly.
- `detail` stays data, never an assertion target: the empty-allowlist and not-contained cases keep their distinct `detail` values without either case reading text.

## Alternatives considered
- Assert only `ok is False` and drop the rejection assertion: rejected — it would drop the code pin the delivered contract requires (Plan `REQ-002`).
- A shared helper such as `assert_denied(rejection)`: rejected — the Issue's AI Implementation Instruction forbids a helper that hides the code being asserted, and the migrated siblings assert inline.
- Converting `TestComponentAwareContainment` to guard calls: rejected per Assumptions (in-module duplication, Plan AC-6).

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security.py`

### Procedure
1. Add `from mcp_servers.git.errors import OK_REJECTION` to the import block (the module already imports `mcp_servers.git.git_security`, resolved through `tests/conftest.py`); `Rejection` itself is never named in this module's assertions, so importing it would be an unused import (ruff F401). Keep `from pathlib import PurePosixPath` for the stdlib-level class. (Step 3b correction 20261212: the first draft listed `Rejection` in the import.)
2. In the 15 guard-reading test methods (6 passed-case and 9 rejected-case sites), unpack `ok, rejection = is_within_allowed_paths(...)`. (Step 3b correction 20261212: the first draft said 11; the module has 17 tests, 15 guard-reading and 2 mechanism checks.)
3. Replace the 6 passed-case pins at `:20,25,30,35,40,102` (`assert err == ""`) with `assert rejection == OK_REJECTION`.
4. Replace the 9 rejected-case pins at `:52,57,62,67,72,85,91,96,108` (`assert "[DENIED]" in err`) with `assert rejection.code == "path_not_allowed"`.
5. Leave `TestComponentAwareContainment` and every class and test name unchanged; leave the `None`-allowlist call's `# type: ignore[arg-type]` comment as is.

### Method
Direct edit of the assertion lines only; no fixture, no parametrization, no case added or removed. The module keeps its three classes (`TestWithinAllowedRoots`, `TestSiblingPathRejection`, `TestEdgeCases`) and the mechanism-check class, so the before/after case census is 17 to 17.

### Details
- Expected guard codes per converted case (confirmed against current source): `test_sibling_with_underscore` to `test_sibling_prefix_shorter` and `test_multiple_roots_no_match` take the not-contained branch (`path_not_allowed`, detail `repo_path not in allowed paths`); `test_empty_allowed_list_returns_false` and `test_none_allowed_list_treated_as_empty` take the fail-closed branch (detail `allowed_repo_paths is empty`); `test_absolute_vs_relative` resolves relative to the pytest cwd and takes the not-contained branch. None takes the unresolvable-path branch, but the pin (`code == "path_not_allowed"`) holds for all three branches.
- Converted passed cases assert the sentinel, not `code == ""`: the sentinel comparison also pins `detail == ""`, which the old `err == ""` pin asserted.
- The module holds no `[DENIED]` literal after step 4 (baseline: 9), satisfying Plan AC-2 for this row.

## Compatibility considerations
- No test module imports `tests/mcp_servers/git/test_git_security.py` (Step 3 rg scan: zero matches); no ADR or index row cites this file's node ids (`docs/10_adr/adr_01_index.md:240` cites only the `test_git_approval_independence.py` classes), so no documentation reference can break.
- The 15 baseline entries for this module in `tools/known_test_failures_baseline.txt` stay registered until Plan step 3 removes them through `uv run python tools/compare_test_baseline.py --update` (Plan AC-5); this document MUST NOT hand-edit that file.
- The module's rules remain asserted: 5 passed spellings, 5 sibling-prefix attacks, 5 edge cases, 2 mechanism checks — same coverage the module verified before, now through the contract vocabulary.

## Security considerations
Read-only test module: fixed path strings against a pure function, no subprocess, network, or filesystem writes; it exercises the fail-closed boundary (`path_not_allowed`) rather than weakening it. No secret or path value is newly exposed in assertion output: the dataclass repr shows only the code and the already-redacted detail the guard itself produces.

## Rollback considerations
Single test file, no production or documentation change: `git checkout tests/mcp_servers/git/test_git_security.py` restores the pre-migration state in one step; the baseline entries are still present at that point, so the suite census is unchanged by the rollback.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security.py -p no:randomly` | 17 passed, 0 failed (baseline: 15 failed / 2 passed) |
| `tests/mcp_servers/git/test_git_security.py` | Determinism | `uv run pytest tests/mcp_servers/git/test_git_security.py` (default random order) | identical result set, 0 failed |
| `tests/mcp_servers/git/test_git_security.py` | Grep gate | `grep -rn "\[DENIED\]" tests/mcp_servers/git/test_git_security.py` | no matches (baseline: 9) |
| `tests/mcp_servers/git/test_git_security.py` | Mutation check (Plan step 3) | relax the containment guard in the Git MCP production module so a sibling prefix passes, then a single-path `git checkout` revert | at least one migrated code pin fails under the relaxed guard |
| changed paths | Gates | `uv run ruff check tests/mcp_servers/git/test_git_security.py`, `uv run mypy tests/mcp_servers/git/test_git_security.py`, `uv run python tools/run_validation_gates.py` | clean / Pass (mypy: no new error for the unpacked `Rejection`) |

## Completion criteria
- `uv run pytest tests/mcp_servers/git/test_git_security.py` reports 17 passed, 0 failed, twice (default and `-p no:randomly`).
- `grep -rn "\[DENIED\]" tests/mcp_servers/git/test_git_security.py` returns nothing, and no assertion in the module compares a rejection value with a string literal or tests membership in it (Plan AC-2, AC-3).
- All 17 pre-existing test cases are present with unchanged names; no case was added or dropped (Plan AC-6 split: this module owns request-time unit containment only).
- No production file is modified in the landing commit (Plan Constraints).

## Out of Scope
- `tests/mcp_servers/git/test_git_approval_independence.py` (Plan row 2, its own procedure document).
- Production code under `scripts/mcp_servers/git/` (the mutation-check edit is reverted before commit and never lands).
- `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py` (baseline removal is a Plan step-3 command outcome, not an edit).
- The other containment surfaces: `tests/mcp_servers/git/test_git_security_validation.py` and `tests/mcp_servers/git/test_git_security_compliance.py` (their sibling procedures already landed in `17fcc8021`).
- `docs/*.md`: no documentation edit is in scope (Plan Documentation Impact).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-213706 | 20261212-213830 | Files: tests/mcp_servers/git/test_git_security.py |
| 2 | Add or update tests per Validation plan | Completed | 20261212-214251 | 20261212-214357 | target module IS the test file: no separate test addition, conversion only module runs: 17 passed (default and -p no:randomly); grep [DENIED]: no matches; testmon-forceselect selected 1465 tests (.testmondata from 20261211, stale) including baseline-registered reds owned by sibling seq 02; targeted scope narrowed to the changed module (test-file-only change, no other test imports it) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-220219 | 20261212-220219 | ruff format/check clean; mypy: 2 errors at :90, both identical to pre-existing errors at HEAD (11 at HEAD, 9 cleared; file outside CI mypy scope scripts/tests.eventbus/tools); run_validation_gates fast: Pass (5 files); hidden runtime-arg gates run by hand: view_workitem_list (both entries), compute_plan_dependency_order (Ready), detect-stale pending at batch end |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261212-214409 | N/A: no documentation edit in scope N/A: no docs/00_index.md task-scope mapping for tests/mcp_servers/git/test_git_security.py; Step 6 skipped (N/A: no documentation changes to validate) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`, `REQ-006`
- **Source issue**: issues/20261211-225748_gittest001_git-guard-test-assertions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-212245_gittest001_git-guard-test-assertions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-213048
- **Related target files**: `tests/mcp_servers/git/test_git_security.py`
