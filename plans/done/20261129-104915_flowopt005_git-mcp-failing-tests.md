## Goal
- Make the three failing git MCP tests self-contained by giving the repositories they create their own git identity, and remove their entries from the known-failure baseline.

## Priority
Medium

## Scope
- **In-Scope**: the identity for the stub's marker commit in `_stub_git`, the identity for the conflict setup in `test_pull_postcondition_fails_on_unresolved_conflict`, and the baseline entries that now pass.
- **Out-of-Scope**: any change under `scripts/` (the pull postcondition is correct, see Background); other failing tests; the production git MCP behavior.
- **Dependencies**: N/A: none.

## Background
- Reproduced (checked in Step 2): the three tests fail alone and with `-p no:randomly` on HEAD. Host: `git version 2.47.3`; the global configuration holds credential helpers and `pull.rebase=true` and no `user.name` or `user.email`; the passwd entry has an empty name, so git cannot derive an identity (`fatal: empty ident name (for <masaos@MASAOS06.ant.co.jp>) not allowed`). Only the `llmagent` checkout has a repository-local identity.
- Cause of the two `applied` failures: the stub `git` of `_stub_git` (`tests/mcp_servers/git/test_git_service_dispatch.py:874-879`) runs `git commit -m marker --allow-empty && touch applied` inside a repository that has no identity, so the commit fails, `touch` never runs, and `applied.exists()` is false (checked in Step 2 by running the same commands in a scratch repository).
- Cause of the third failure: `test_pull_postcondition_fails_on_unresolved_conflict` (`tests/mcp_servers/git/test_repository_state.py:1160-1190`) creates the conflict with `git merge --no-commit`, which aborts with the same identity error before it writes the conflict (0 unmerged entries in a scratch reproduction, 3 with an identity), so `unmerged_blobs()` is empty and the postcondition correctly reports success.
- Not a product defect (the Issue's suspicion, checked in Step 2): `scripts/mcp_servers/git/repository_state.py:217-220` and `scripts/mcp_servers/git/format_output.py:294-296` fail the pull postcondition when `repo.index.unmerged_blobs()` is non-empty and never read the output text. With `GIT_AUTHOR_*` and `GIT_COMMITTER_*` set, all 14 tests of `TestWriteOffloadAndTimeout` and `TestPerOperationPostconditions` pass. So no security or data-loss effect exists and the Issue's stop condition does not apply.
- The known-failure baseline `tools/known_test_failures_baseline.txt` lists these three and three more tests that `compare_test_baseline.py` reports as now passing (two `test_read_service` stat-race tests and `test_commit_postcondition_fails_when_the_author_is_not_the_configured_one`); all six cite the open Issue testbase001.

## Problem
The suite is never clean on a host without a git identity, so each full run needs a manual baseline check.

## Reason for Change
A clean suite makes a new failure visible; the tests depend on the host's git identity, not on the code.

## Implementation Intent
Give the test repositories their own identity (the stub commit through `git -c`, the conflict setup through the repository-local configuration), then remove the entries that pass from the baseline with the tool built for it.

## Requirements
- `REQ-001`: the stub's marker commit carries `-c user.name=... -c user.email=...`, so `test_pull_timeout_near_success_reports_outcome_unknown` and `test_push_timeout_near_success_reports_outcome_unknown` do not depend on the host identity.
- `REQ-002`: `test_pull_postcondition_fails_on_unresolved_conflict` sets a repository-local identity before it creates the conflict, with its assertions unchanged.
- `REQ-003`: after a full run, `compare_test_baseline.py --update` removes the entries that pass; nothing is skipped, xfailed, or deselected.
- `REQ-004`: the cause of each failure is stated in the change description.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify: add an inline identity to the stub's marker commit in `_stub_git` | The commit fails on a host without an identity | `REQ-001`, `REQ-004`; AC-1, AC-4 | `_stub_git` at `:845-897`, `apply_line` at `:874-879`; scratch reproduction of the failing commit (checked in Step 2) | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify: set a repository-local identity before the conflict is created | `git merge --no-commit` aborts without an identity | `REQ-002`, `REQ-004`; AC-2, AC-4 | test at `:1160-1190`; scratch merge gives 0 unmerged entries without and 3 with an identity (checked in Step 2) | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `tools/known_test_failures_baseline.txt` | Modify: remove the entries that now pass, with `compare_test_baseline.py --update` | The entries no longer describe a failure | `REQ-003`; AC-3 | six entries citing testbase001; `compare_test_baseline.py` lists all six as fixed or to remove once the three are fixed (checked in Step 2) | `N/A: data file, checked by compare_test_baseline.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/repository_state.py` | The pull postcondition (`:217-220`), unchanged | `REQ-002` |
| `scripts/mcp_servers/git/format_output.py` | The second postcondition site (`:294-296`), unchanged | `REQ-002` |
| `tools/compare_test_baseline.py` | `--update` and its rules | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the two `near_success` tests pass alone and with `-p no:randomly` on this host (no global identity).
- AC-2 (`REQ-002`): `test_pull_postcondition_fails_on_unresolved_conflict` passes with its assertions unchanged.
- AC-3 (`REQ-003`): the full suite shows none of the three as failing and `compare_test_baseline.py` exits 0; the baseline file holds no entry whose test passes.
- AC-4 (`REQ-004`): the commit message names the missing host identity as the cause of all three.

## Tests
- `REQ-001`, `REQ-002`: the three tests, then `tests/mcp_servers/git/`, then the full suite once.
- `REQ-003`: `compare_test_baseline.py` on the full run's JUnit file.

## Documentation Impact
N/A: tests and a data file only; the postcondition behavior is unchanged.

## Assumptions
- Setting the identity per test repository (not a session-wide `GIT_*` variable) keeps the tests independent of each other and of `test_commit_postcondition_fails_when_the_author_is_not_the_configured_one`, which sets its own `user.name`.
- Removing the three entries that already pass (two stat-race tests and the author test) is what `compare_test_baseline.py --update` does by rule ("Remove an entry when its test passes"); their causes are outside this Issue.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the CI runner has a git identity, since `.github/workflows/ci.yml` sets none and the same tests would fail there | No CI log was read | The fix removes the dependency, so the answer does not change the work; a later CI run confirms | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Low: two tests of one class | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Low: one test | N/A | N/A | not applicable (rsynced) |
| `tools/known_test_failures_baseline.txt` | Modify | Low: the baseline comparison only | N/A | N/A | not applicable (not rsynced) |

## Design
- Path A (3 target rows, no interface or schema change). Direct verification: the stub is a shell script written by `_stub_git`; adding `-c user.name=Test -c user.email=test@example.invalid` to its `git commit` line changes only the marker commit. The conflict test writes the identity with `repo.config_writer("repository")`, as the neighboring author test already does.
- Predictable fallout check: module size not affected (test files, no gate); skill size, pinned counts, tool inventory, and generated blocks not affected.
- Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Test identities (`REQ-001`, `REQ-002`)**
   - [ ] Add the inline identity to the stub's marker commit in `tests/mcp_servers/git/test_git_service_dispatch.py` (`REQ-001`).
   - [ ] Set the repository-local identity in `tests/mcp_servers/git/test_repository_state.py` before the conflict setup (`REQ-002`).
2. **Phase 2: Baseline (`REQ-003`)**
   - [ ] Run the full suite once with `--junitxml`, then `compare_test_baseline.py --update` on `tools/known_test_failures_baseline.txt` (`REQ-003`).
3. **Phase 3: Validation (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`)**
   - [ ] Run the three tests alone and with `-p no:randomly`, `tests/mcp_servers/git/`, ruff, mypy, and bandit on the two test files; no deploy step, since no `scripts/` or `config/` file changes (`REQ-004`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_repository_state.py` | Unit | the three tests alone and with `-p no:randomly`; `uv run pytest tests/mcp_servers/git/`; `ruff`, `mypy`, `bandit` | all pass |
| `tools/known_test_failures_baseline.txt` | Baseline | full suite with `--junitxml`, `uv run python tools/compare_test_baseline.py <xml>` | exit 0, no entry for a passing test |

## Risks
- **Risk**: the identity hides a real dependency of the product on the host identity → **Mitigation**: the product code is unchanged and its postcondition is verified in Background; only the test repositories get an identity.
- **Risk**: the stub's quoting breaks with the added `-c` arguments → **Mitigation**: the values contain no spaces or quotes, and the tests run the stub.
- **Risk**: `--update` removes entries of other Issues → **Mitigation**: it removes only entries whose tests pass, by rule, and the removal is listed in the report.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Test identities | Completed | — | 20261129-110723 |  |
| 2 | Baseline | Completed | — | 20261129-110723 |  |
| 3 | Validation | Completed | — | 20261129-110600 | three tests pass alone and with -p no:randomly; full suite 16502 passed, 0 failed; compare_test_baseline exits 0 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-105302_01_tests_mcp_servers_git_test_git_service_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-105302_02_tests_mcp_servers_git_test_repository_state.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-105302_03_tools_known_test_failures_baseline.txt.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120103_flowopt005_git-mcp-failing-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-104915
- **Evidence revision**: 21d42dea527e979eb672ba6fea7f150c2bd651b6
- **Related target files**: `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_repository_state.py`, `tools/known_test_failures_baseline.txt`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 2 (test depends on the environment); Background | `tests/mcp_servers/git/test_git_service_dispatch.py` | 1 | AC-1 | the two tests | Confirmed by repository evidence |
| REQ-002 | Required Changes 2; Problem (suspected defect refuted) | `tests/mcp_servers/git/test_repository_state.py` | 1 | AC-2 | the conflict test | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria 3 | `tools/known_test_failures_baseline.txt` | 2 | AC-3 | full run; `compare_test_baseline.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria 2 | `tests/mcp_servers/git/test_git_service_dispatch.py` | 3 | AC-4 | commit message | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-105302 -->