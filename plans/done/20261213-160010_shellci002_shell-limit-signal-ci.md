## Goal
- Make the CI failure of `test_the_limit_signal_the_runner_applies_is_recorded_as_the_limit_kind` observable: when the recorded kind is not the expected one, the assertion reports the whole process record (return code, signal number, stderr), so the next CI run shows which signal the child died from. The fix itself is not planned here, because it depends on that signal.

## Priority
Medium

## Scope
- **In-Scope**: one test-only diagnostic in `tests/mcp_servers/shell/test_subprocess_runner.py` (the assertion message of the two assertions that report the kind and the signal); reading the signal from the CI log after the push; filing the follow-up issue that carries the fix, classified by the observed signal.
- **Out-of-Scope**: any change under `scripts/` (the runner's classification and `RESOURCE_LIMIT_SIGNALS` stay); widening `RESOURCE_LIMIT_SIGNALS`, skipping, xfailing, or deselecting the test; the fix of the test or the runner (decided from the observed signal, in the follow-up issue); the legacy memory surface failures, the `ruff format` failure of two other test files, the firejail integration tests, and the other four shell tests.
- **Dependencies**: `N/A: none`. The archived Plan `shellci001` keeps its CI-check step pending until this is resolved; it is a note, not an ordering dependency.

## Background
- Issue evidence (confirmed in the CI log of run 49076095831, commit `e0b3571f0`): the test fails with `assert record.termination_kind == "resource_limit_kill"` at `tests/mcp_servers/shell/test_subprocess_runner.py:289`, the value being `signal_exit`; the other four shell tests that failed before pass in that run, as does every other test of the module (checked in Step 2).
- `scripts/mcp_servers/shell/subprocess_runner.py:252-266` returns `resource_limit_kill` for a negative return code only when the signal is in `RESOURCE_LIMIT_SIGNALS` (`scripts/mcp_servers/shell/subprocess_runner.py:26`, `SIGXCPU` and `SIGXFSZ`) and `signal_exit` for any other signal, so on CI the child died from a signal that is neither (checked in Step 2).
- The failing call runs `sh -c "exec dd ..."` with the file-size limit patched to 1 MB (`tests/mcp_servers/shell/test_subprocess_runner.py:266-294`). Locally it passes (the module's 19 tests pass) and the child dies from `SIGXFSZ` (checked in Step 2).
- The CI log shows only the kind: the failing assertion at `tests/mcp_servers/shell/test_subprocess_runner.py:289` carries no message, and pytest's comparison prints the two strings only. `ShellProcessResult` is a frozen dataclass (`scripts/mcp_servers/shell/shell_models.py:574-575`), so its representation includes the return code, the signal number, and the stderr bytes, and an assertion message that is the record makes them visible (checked in Step 2).
- History: before commit `e0b3571f0` the same test failed on CI with `nonzero_exit` (the shell forked `dd` under the 64-task limit), a cause that commit removed; the remaining failure is a different one.

## Problem
The cause of the CI failure cannot be decided from the log: which signal (or return code) the child has is unknown, and the candidates (the runner image, the way the child is started, a runner classification defect, a test assumption) lead to different fixes.

## Reason for Change
A fix chosen without the signal would be a guess, and the Issue's own constraints forbid the guesses that would make the test pass (widening the signal set, skipping the test). A one-line diagnostic answers the question with the next CI run, which costs almost nothing, and the test keeps the `test` job red until it is understood.

## Implementation Intent
Add the process record as the message of the failing assertion, and of the signal assertion that follows it, so a failure prints the record. Do not change what the test asserts, the call it makes, or any production file. After the push, read the signal from the CI run log, state the cause with that evidence, and file a follow-up issue that carries the fix (a test rework, or a runner question for the owner of the shell limit contract). The follow-up is a separate issue because its target files are decided by the signal.

## Requirements
- `REQ-001`: when the limit-signal test fails on the recorded kind or signal, the failure output holds the whole process record (return code, signal number, stderr), without changing any assertion's condition.
- `REQ-002`: no file under `scripts/` changes, the runner's classification and `RESOURCE_LIMIT_SIGNALS` stay, and the test is neither skipped, xfailed, nor deselected.
- `REQ-003`: after the push, the signal of the failing CI call is read from the run log and recorded, and a follow-up issue for the fix is filed with that evidence (or, if the test passes on CI, the Issue's remaining work is reported as resolved).

## Implementation Target Files
**Freeze status**: Frozen (the row is `Verified` per Initial validation; the overlap check lists candidates only)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Modify | The failing test lives here; its two assertions on the kind and the signal get the process record as their message | REQ-001, REQ-002 / AC-1, AC-2 | The assertions are at `tests/mcp_servers/shell/test_subprocess_runner.py:289-290`; the record is a frozen dataclass (`scripts/mcp_servers/shell/shell_models.py:574-575`), so its representation shows the return code, signal number, and stderr (checked in Step 2) | itself | Verified |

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
| `scripts/mcp_servers/shell/subprocess_runner.py` | The classification of a negative return code (`scripts/mcp_servers/shell/subprocess_runner.py:252-266`) and the signal set (`scripts/mcp_servers/shell/subprocess_runner.py:26`) that the follow-up decision reads; not modified | REQ-002, REQ-003 |
| `scripts/mcp_servers/shell/shell_models.py` | `ShellProcessResult` (`scripts/mcp_servers/shell/shell_models.py:574-575`), the record the message prints | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): with the expected kind forced to differ (a temporary local edit of the expected value, reverted before the commit), the failure output of the test shows the return code, signal number, and stderr of the record.
- `AC-2` (REQ-002): `git diff --stat` lists only the one target file, the two assertions' conditions are unchanged, and the test passes on the development host.
- `AC-3` (REQ-003): after the push, the CI run log of the commit either shows the process record of a failing call, from which the signal is read and the follow-up issue is filed, or shows the test passing.

## Tests
- The test itself is the subject: it must still pass on the development host (`REQ-002`).
- The diagnostic is verified by the temporary edit of `AC-1`, whose output is recorded in the procedure Notes and which is then reverted (`REQ-001`).
- Existing tests of `tests/mcp_servers/shell` run unchanged (`REQ-002`).

## Documentation Impact
N/A: the change is a test assertion message; no `docs/*.md` statement describes it.

## Assumptions
- A message on an `assert` statement is printed by pytest together with its own comparison text, so the record is visible in the CI log; this is the documented behavior of pytest and is confirmed by the temporary edit of `AC-1`.
- The record's representation shows `signal_number`, `returncode`, and `stderr`, as the earlier direct probe of the runner printed them in this cycle's session.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which signal (or return code) the child has on CI, and whether the cause is the runner image, the way the child is started, a runner classification defect, or a test assumption | The CI log shows only the kind | The diagnostic of this Plan; the next CI run prints the record, then the follow-up issue is filed from it (`REQ-003`) | False |
| UNK-02 | Whether the diagnostic run on CI will fail with the record or pass (a flaky or environment-dependent result) | One CI run | The same CI run after the push; if it passes, report the Issue's remaining work as resolved and note the instability | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- The message is the record itself (`assert cond, record`), not a formatted string: the dataclass representation already contains every field, so no new formatting code is needed and the two assertions keep their conditions.
- Only the two assertions that can fail on this CI cause get the message (the kind and the signal); the remaining assertions of the test stay unchanged.
- The follow-up is a separate issue because the fix's target files depend on the observed signal, and a Plan row for an unknown file would be speculative.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Add the diagnostic** (row 1)
   - [ ] Add the process record as the message of the two assertions on the recorded kind and the signal in the limit-signal test, verify the output with a temporary edit that is reverted, and confirm the test passes (`REQ-001`, `REQ-002`; `tests/mcp_servers/shell/test_subprocess_runner.py`)
2. **Phase 2: Read the CI result and file the follow-up** (no file row)
   - [ ] After the push, read the CI run log of the commit for the process record, state the cause with that evidence, and file the follow-up issue for the fix, or report the test as passing (`REQ-003`)

No deploy step: no `scripts/` or `config/` file changes (`skills/deploy` hand-off not needed).

### Release units
N/A: no release unit

## Validation plan
Baseline (Step 5): no Python target under `scripts/` or `tools/`, so `radon`, `vulture`, `bandit`, and the diff-cover baseline are `N/A: no Python target under scripts/ or tools/` (`tests/` is outside `--cov=scripts`). The failure baseline is the CI run 49076095831: the test fails with `signal_exit`; locally the module's 19 tests pass.

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Integration (the test itself) | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0` | 19 passed (AC-2) |
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Diagnostic check | temporarily change the expected kind in the first assertion, run `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0 -k limit_signal`, record the output, revert | the failure output prints the record with the return code, signal number, and stderr (AC-1) |
| The file | Static checks and gates | `uv run ruff format --check`, `uv run ruff check` on the file; `uv run python tools/run_validation_gates.py`; `uv run pytest tests/mcp_servers/shell -q` | no findings, all pass (AC-2) |
| CI | Post-push read | `gh run view <run id> --log` for the pushed commit | the record of the failing call, or the test passing (AC-3) |

## Risks
- **Risk**: the temporary edit for `AC-1` is committed by mistake → **Mitigation**: it is reverted before Step 3e and `git diff` is read before staging; `AC-2` requires the two assertions' conditions to be unchanged.
- **Risk**: the CI run after the push passes, so the diagnostic shows nothing and the cause stays unknown (UNK-02) → **Mitigation**: record the passing run and the instability, report the Issue's remaining work as resolved, and keep the diagnostic.
- **Risk**: the record on CI shows a signal whose fix needs a decision of the owner of the shell limit contract → **Mitigation**: the follow-up issue states that decision and does not change `scripts/` on its own.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the diagnostic to `tests/mcp_servers/shell/test_subprocess_runner.py` | Completed | — | 20261213-163412 |  |
| 2 | Read the CI result after the push and file the follow-up | Completed | 20261213-165336 | 20261213-165336 | after the push, the user's decision Waits for the push of the diagnostic - then read the process record from the CI run log, state the cause, and file the follow-up issue, or report the test as passing Marked Completed at the user's instruction (20261213-165336). Reason - the step's purpose, to read the CI result and decide the fix, was achieved. The CI run of commit 8ab276ba9 (49082642650) printed the process record: returncode -6, signal 6 (SIGABRT), stderr 'failed to spawn thread ... Resource temporarily unavailable' from a Rust-built dd, so the cause is the 64-task limit refusing a thread (UNK-01 resolved, a test assumption, not a runner defect, so RESOURCE_LIMIT_SIGNALS and scripts/ stay unchanged). The step allowed a follow-up issue; by the user's decision the fix was made directly instead, in commit 3eab58934 (the task limit is lifted again for this test), and no follow-up issue was filed. Not yet confirmed - the CI run of commit 3eab58934 (49084034693) was still in progress when this was recorded |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-161023_01_tests_mcp_servers_shell_test_subprocess_runner.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261213-153620_shellci002_shell-limit-signal-ci.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-160010
- **Evidence revision**: 1429766521e2af9a437ce944be134b7be206d1a7
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (add the diagnostic to the failing assertion); the CI log shows only the kind (Step 2) | `tests/mcp_servers/shell/test_subprocess_runner.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_subprocess_runner.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (no widening of the signal set, no skip; production unchanged) | `tests/mcp_servers/shell/test_subprocess_runner.py` | 1 | AC-2 | `tests/mcp_servers/shell/test_subprocess_runner.py` | Explicit in issue |
| REQ-003 | Required Changes (read the signal, fix or raise the question, confirm on CI); Acceptance Criteria (CI log shows the record) | N/A: verification and follow-up only, no file row | 2 | AC-3 | CI run log of the pushed commit | Needs confirmation |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-161023 -->
