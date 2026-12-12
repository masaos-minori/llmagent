## Goal
Convert the two rejection-reading assertions in `tests/mcp_servers/git/test_git_approval_independence.py` from message-text pins to `Rejection` condition-code pins, keeping the ADR-012 `INV-04` surface (cited class and test names, Stage-3 pipeline assertions) exactly as it is, so the cited-ADR CI group turns green.

## Scope
**Release unit**: N/A: not part of a release unit

Covers Plan row 2 only: assertion-shape migration of `tests/mcp_servers/git/test_git_approval_independence.py` (census, baseline removal, and gates are Plan step 3, run by `code-implementation` after both rows land).

## Assumptions
- Both failures are assertion-shape failures: `RepositoryState.verify_authorization` returns `tuple[bool, Rejection]` (`scripts/mcp_servers/git/repository_state.py:186`), denies a protected destination with `protected_branch_denied` (`scripts/mcp_servers/git/repository_state.py:211`), and passes with `OK_REJECTION` (`scripts/mcp_servers/git/repository_state.py:209` and the passed branch below it). Confirmed in Plan Step 2/3a at HEAD `d7022929a`. Each case is confirmed per case during execution; a case that stays red is reported, not worked around.
- The module reads Stage 3 through `RepositoryState.verify_authorization` and `WriteProtectionPipeline.run` (`scripts/mcp_servers/git/write_protection_pipeline.py:185-211`), never the repo-path allowlist guard, so the Plan's example allowlist mutation does not exercise this module; its pins are exercised by the cited-ADR runner.
- `TestGitPackageHasNoApprovalDependency` (`:119-142`) and its `repo_scan` marker pass at HEAD (measured: `[PASS]` in `run_cited_adr_tests.py`) and need no change.

## Design decisions
- Rejected case asserts `rejection.code == "protected_branch_denied"`: the code is drawn only from `GIT_DOMAIN_ERROR_CODES` (`scripts/mcp_servers/git/errors.py:21`), mirroring `scripts/shared/error_codes.py` pinned by `tests/shared/test_error_codes.py`. The old text `"protected branch"` is dropped as an assertion target; the `detail` stays data.
- Passed case asserts `rejection == OK_REJECTION` (sentinel equality from `scripts/mcp_servers/git/errors.py:55`), the same vocabulary row 1 uses, replacing `reason == ""`.
- Import only `OK_REJECTION` from `scripts/mcp_servers/git/errors.py`: `Rejection` itself is never named in this module's assertions, so importing it would be an unused import (ruff F401).
- The unpacked `allowed, reason` pair is renamed `allowed, rejection` at the two read sites; the Stage-3 pipeline assertions (`result.ok`, `result.rejected_at_stage`) stay byte-identical, because they already read data, not text.

## Alternatives considered
- Keep the text pin by reading `rejection.detail`: rejected — the Plan's contract is the code (`REQ-003`), and `detail` is redacted data the sibling modules never assert on.
- Assert the pipeline rejection instead of the `verify_authorization` pair: rejected — the ADR-cited class asserts the decision at both levels; dropping the direct guard-level pin would change what the case verifies.
- Restructure or rename the cited class to fold it into a shared fixture: rejected — the Constraints forbid renaming node ids cited at `docs/10_adr/adr_01_index.md:240` and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171`.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_approval_independence.py`

### Procedure
1. Add `from mcp_servers.git.errors import OK_REJECTION` to the import block (the module already imports `mcp_servers.git.repository_state`, resolved through `tests/conftest.py`).
2. In `test_protected_branch_denied_with_no_approval_state`: unpack `allowed, rejection = state.verify_authorization("git_checkout", PROTECTED, [PROTECTED])` (`:48-50`) and replace `assert "protected branch" in reason` (`:52`) with `assert rejection.code == "protected_branch_denied"`.
3. In `test_non_protected_branch_allowed_with_no_approval_state`: unpack `allowed, rejection = state.verify_authorization("git_checkout", "feature", [PROTECTED])` (`:68-70`) and replace `assert reason == ""` (`:72`) with `assert rejection == OK_REJECTION`.
4. Leave every other line unchanged: the pipeline calls and their `result.ok` / `result.rejected_at_stage` assertions, `test_approval_shaped_input_cannot_reach_the_decision`, `test_protected_config_is_not_read_from_the_agent_config`, the `working_repo` fixture, `_APPROVAL_MARKERS`, and the whole `TestGitPackageHasNoApprovalDependency` scan.

### Method
Direct edit of the two assertion sites and their unpack lines only; no fixture, no case added or removed, no class or test-method rename. The module keeps its two classes and all five tests, so the before/after case census is 5 to 5.

### Details
- The two converted pins are the module's only rejection-reading sites (measured at HEAD: the only string-comparison/membership assertions against the second return value are at `:52` and `:72`).
- `docs/10_adr/adr_01_index.md:240` cites `::TestStageThreeWithoutApprovalState` and `::TestGitPackageHasNoApprovalDependency`; `run_cited_adr_tests.py` executes each cited node id with `pytest <nodeid> -m "not integration"`. After conversion both groups must report `[PASS]` and the runner must exit 0 (baseline: exit 1, exactly one `[FAIL]` group).
- No `[DENIED]` literal exists in this module (baseline: 0), so Plan AC-2 is already satisfied here; the module simply must not gain one.

## Compatibility considerations
- No test module imports `tests/mcp_servers/git/test_git_approval_independence.py` (Step 3 rg scan: zero matches); the only external references are the two ADR node-id citations, whose classes and method names this document preserves, so the ADR texts and `docs/10_adr/adr_01_index.md:240` need no edit — they become true through the test fix (Plan AC-4).
- The 2 baseline entries for this module in `tools/known_test_failures_baseline.txt` (`TestStageThreeWithoutApprovalState::test_protected_branch_denied_with_no_approval_state`, `::test_non_protected_branch_allowed_with_no_approval_state`) stay registered until Plan step 3 removes them through `uv run python tools/compare_test_baseline.py --update` (Plan AC-5); this document MUST NOT hand-edit that file.
- The module's `INV-04` meaning is preserved: the denial still comes from the destination plus the protected configuration, and the passed case still proves no approval state is required.

## Security considerations
Read-only test module over a `tmp_path` git repo created by its own fixture; the AST package scan asserts the absence of Agent approval dependencies rather than weakening any boundary. No secret or credential is involved; the rejection repr exposes only the registered code and the guard's already-redacted detail.

## Rollback considerations
Single test file, no production or documentation change: `git checkout tests/mcp_servers/git/test_git_approval_independence.py` restores the pre-migration state in one step; the 2 baseline entries are still present at that point, so the census is unchanged by the rollback.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_approval_independence.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_approval_independence.py -p no:randomly` | 5 passed, 0 failed (baseline: 2 failed / 3 passed) |
| `tests/mcp_servers/git/test_git_approval_independence.py` | CI invariant runner | `uv run python .github/run_cited_adr_tests.py` | exit 0; `[PASS]` for `TestStageThreeWithoutApprovalState` and `TestGitPackageHasNoApprovalDependency` (baseline: exit 1, one `[FAIL]`) |
| `docs/10_adr/adr_01_index.md` | Citation existence (read-only) | `grep -n "test_git_approval_independence" docs/10_adr/adr_01_index.md` | both cited node ids still present, line unedited |
| changed paths | Gates | `uv run ruff check tests/mcp_servers/git/test_git_approval_independence.py`, `uv run mypy tests/mcp_servers/git/test_git_approval_independence.py`, `uv run python tools/run_validation_gates.py` | clean / Pass (mypy: no new error for the unpacked `Rejection`) |

## Completion criteria
- `uv run pytest tests/mcp_servers/git/test_git_approval_independence.py` reports 5 passed, 0 failed.
- `uv run python .github/run_cited_adr_tests.py` exits 0 with both cited groups `[PASS]`, and `docs/10_adr/adr_01_index.md` `INV-04` reads true with no index edit (Plan AC-4).
- `TestStageThreeWithoutApprovalState`, `TestGitPackageHasNoApprovalDependency`, and all five test methods keep their exact names (Plan `REQ-005`); no assertion in the module compares a rejection value with a string literal or tests membership in it (Plan AC-3).
- No production file is modified in the landing commit (Plan Constraints).

## Out of Scope
- `tests/mcp_servers/git/test_git_security.py` (Plan row 1, its own procedure document).
- Production code under `scripts/mcp_servers/git/` (including `repository_state.py` and `write_protection_pipeline.py`).
- `docs/10_adr/adr_01_index.md` and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (ADR text is a decision record; read-only references here).
- `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py` (baseline removal is a Plan step-3 command outcome, not an edit).
- `tests/mcp_servers/git/test_git_write_postconditions.py` and its remote-form fixture design (the sibling Issue, Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-214424 | 20261212-214447 | Files: tests/mcp_servers/git/test_git_approval_independence.py |
| 2 | Add or update tests per Validation plan | Completed | — | 20261212-215155 | target module IS the test file: conversion only, cited names preserved module runs: 5 passed (default and -p no:randomly); run_cited_adr_tests.py: exit 0, 137 groups PASS, 0 FAIL; cited node ids present at docs/10_adr/adr_01_index.md:240 (unedited) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-220219 | 20261212-220219 | includes the cited-ADR runner ruff format/check clean; mypy clean; run_validation_gates fast: Pass (6 files) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261212-215155 | N/A: ADR rows become true through the test fix, no edit N/A: no docs/00_index.md task-scope mapping for tests/mcp_servers/git/test_git_approval_independence.py; Step 6 skipped (N/A) |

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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261211-225748_gittest001_git-guard-test-assertions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-212245_gittest001_git-guard-test-assertions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-213048
- **Related target files**: `tests/mcp_servers/git/test_git_approval_independence.py`
