## Goal
- Make `tools/manage_binaries.py` report a possibly mixed binary set, with the retained previous set and the recovery command, when a swap's compensating restore or a rollback fails, and state the real guarantee (per-file atomic replacement, failed swap restores the previous set, no whole-set atomicity) in the tool docstring, the build script message, and the deployment guide, with tests for the failure points.

## Priority
Medium

## Scope
- **In-Scope**: catch a failure of the restore step in `swap` and of `_replace_files` in `rollback`, print that the set may be mixed, name `prev_dir` and the rollback command, and return the existing failure exit code; add tests with injected `os.replace` failures; correct the `swap` docstring; change the swap failure message of `deploy/build_binaries.sh` and the comment before it so they no longer promise that `BIN_DIR` is unchanged or restored; correct the deployment guide sentence and state the recovery step.
- **Out-of-Scope**: a true whole-set atomic swap (a directory-swap or symlink scheme is a separate design); build, metadata, and freshness logic and the Nuitka build steps of `deploy/build_binaries.sh`; checksum, structural, and freshness checks; `.prev` retention; exit codes of existing outcomes; service startup and readiness gates; the number and names of binaries; failures of the copy into `prev_dir` that precedes the replacement (bin is untouched then).
- **Dependencies**: N/A: none. No open Issue or Plan targets `tools/manage_binaries.py`. The llmgate001 Plan also edits the deployment guide, in a different paragraph (compatible overlap, see Assumptions).

## Background
- `swap` copies the current set into `prev_dir`, then replaces each binary from the stage directory one file at a time (`_replace_files`: copy to `{name}.new`, `os.chmod`, `os.replace`; the binary first, then its build-info file). On `OSError` it restores from `prev_dir` and removes binaries that did not exist before. The restore call is not guarded. `rollback` calls `_replace_files` with no compensating path. In the current file `swap` is at lines 314-343 and `rollback` at lines 346-368 (the Issue cited 274-343 and 350-368).
- The `swap` docstring (line 321) says "all-or-nothing", and the guide says that the `mcp_<server>` set's "swap and rollback are all-or-nothing" (`docs/90_deployment/deployment_01_deployment.md` line 267; the Issue cited 265).
- Reproduced again in Step 2 with two binaries and injected `os.replace` failures: a failure on the second replacement alone gives exit 1 with both old files restored; failures on that replacement and on the first restore replacement leave `agent` new and `mcp_shell` old, and the tool's `main` prints only `error: injected` (`main` catches `OSError` at lines 492-493).
- `deploy/build_binaries.sh` stops on a non-zero swap exit and prints `[FATAL] swap failed; ${BIN_DIR} was left unchanged or restored.` (line 682), and its comment says an intermediate failure leaves `BIN_DIR` unchanged (line 677). Both statements are false after the double failure. The script already stops correctly; only the message overstates. Its `--rollback` option exists (line 59, printed hint at line 699).
- After the double failure `bin.prev` still holds the full previous set, so `bash deploy/build_binaries.sh --rollback` can recover; the tool does not say so.
- Existing tests cover the verification refusal that leaves `bin` untouched (`test_swap_failure_leaves_bin_dir_unchanged`), the ten names moving together (`test_unit_swap_and_rollback_move_the_ten_names_together`), and a clean rollback (`test_rollback_restores_previous_set`). None injects a failure between two replacements.

## Problem
A double failure (for example a full disk or a persistent permission error across the replacement and the restore) leaves the running `bin` directory in a state no build produced, and the output does not say so or how to recover. The documentation promises more than the code, so the operator trusts a state they should inspect.

## Reason for Change
The multi-binary set is what the Agent and its MCP servers start from, and a mixed set can start mismatched components. The condition needs two failures and is recoverable from `bin.prev`, so it is rare; the mismatch between the stated and actual guarantee, and the missing report, make it Medium.

## Implementation Intent
Do not claim whole-set atomicity and do not change the swap strategy. State the guarantee as: each file is replaced atomically, a failed swap restores the previous set, and if that restore also fails the set can be mixed and the previous set is kept for a documented rollback. Write the failure tests first, add the report to `swap` and `rollback`, then correct the wording in the docstring, the build script, and the guide.

## Requirements
- `REQ-001`: When the compensating restore in `swap` raises `OSError`, `swap` MUST print that the set in `bin_dir` may be mixed, name `prev_dir` and the rollback command, return `EXIT_FAIL`, and leave `prev_dir` intact.
- `REQ-002`: When `_replace_files` raises `OSError` in `rollback`, `rollback` MUST report the same mixed-set state, name `prev_dir`, and return `EXIT_FAIL`.
- `REQ-003`: When a replacement fails and the restore succeeds, the previous set MUST be in place and the exit code MUST stay `EXIT_FAIL`; checks, freshness decisions, `.prev` retention, and the exit codes of existing outcomes MUST NOT change.
- `REQ-004`: Tests with injected `os.replace` failures MUST cover: a later replacement failing with a successful restore; a replacement and the restore failing (reported mixed state, `prev_dir` intact); a rollback replacement failing; the mixed-state test MUST fail before the change.
- `REQ-005`: The `swap` docstring, the `deploy/build_binaries.sh` swap failure message and its preceding comment, and the deployment guide MUST describe the same guarantee, and no text MAY claim whole-set atomicity or that `BIN_DIR` is always unchanged or restored after a swap failure; the guide MUST state the recovery step after a reported mixed set.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_manage_binaries.py` | Add injected-`os.replace` tests for the swap restore failure, the later-replacement failure with a working restore, and the rollback failure, using the existing `_make_binary` and `_stage` helpers | No existing test injects a failure between two replacements; the mixed-state test must fail before the tool change | REQ-001, REQ-002, REQ-003, REQ-004; Acceptance Criteria 1, 2, 3, 5 | Existing tests at lines 271, 333, 365, 380, 404; helpers `_make_binary` (line 20) and `_stage` (line 357); the module is imported as `mod` (checked in Step 3) | `tests/tools/test_manage_binaries.py` | Verified |
| `tools/manage_binaries.py` | Guard the restore in `swap` and the replacement in `rollback`, print the mixed-set report, and correct the `swap` docstring | The restore call at line 336 is unguarded, `rollback` has no compensating path (lines 346-368), and the docstring at line 321 says "all-or-nothing" | REQ-001, REQ-002, REQ-003, REQ-005; Acceptance Criteria 1, 2, 3, 4 | `swap` and `rollback` bodies; `EXIT_FAIL = 1`; `main` catches `OSError` at lines 492-493; size 18468 bytes against the 32768-byte gate and no baseline row (checked in Step 3) | `tests/tools/test_manage_binaries.py` | Verified |
| `deploy/build_binaries.sh` | Reword the swap failure message and its preceding comment | Line 682 says `${BIN_DIR}` was left unchanged or restored and line 677 says an intermediate failure leaves it unchanged | REQ-005; Acceptance Criterion 4 | Lines 677-684 of the script (checked in Step 2); the script already exits 1 on a non-zero swap | `tests/tools/test_manage_binaries.py` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Replace "swap and rollback are all-or-nothing" with the real guarantee and the recovery step | Line 267 claims all-or-nothing | REQ-005; Acceptance Criterion 4 | Line 267 (checked in Step 2) | N/A: documentation-only | Verified |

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
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_tool_common.py` | Shared exit constants and helpers used by the tool | REQ-003 |
| `tools/TOOL_DESCRIPTIONS.md` | Its row for the tool ("swap ... with the previous set saved, roll back") stays accurate and is not edited | REQ-005 |
| `tools/check_module_size.py` | Defines the 32768-byte gate the grown tool must stay under | REQ-001 |
| `deploy/deploy.sh` | Calls the tool by its repository path, so no deployed copy needs updating | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-004): after injected failures on a replacement and on the restore, `swap` returns the failure exit code, states that the set may be mixed, names `prev_dir`, and `prev_dir` still holds the full previous set.
- AC-2 (REQ-003, REQ-004): after an injected failure on a replacement with a working restore, the previous set is in place and the exit code is the existing failure code.
- AC-3 (REQ-002, REQ-004): `rollback` reports a failed replacement the same way.
- AC-4 (REQ-005): the docstring, the build script message and comment, and the guide describe the same guarantee, and no text claims whole-set atomicity.
- AC-5 (REQ-004): `uv run pytest tests/tools/test_manage_binaries.py -q` passes, with the new mixed-state tests failing before the tool change.
- AC-6 (REQ-001, REQ-003): ruff, mypy, bandit, and the tools size gate pass for `tools/manage_binaries.py`.

## Tests
- `REQ-001`, `REQ-004`: inject `os.replace` failures (calls into `bin`) so that the second replacement and the first restore replacement fail; assert exit 1, `mixed` and the `prev_dir` path in stderr, `agent` new and `mcp_shell` old in `bin`, and both old files in `prev_dir`.
- `REQ-003`, `REQ-004`: fail the second replacement only; assert both old files in `bin` and exit 1.
- `REQ-002`, `REQ-004`: fail a replacement during `rollback`; assert exit 1, the report naming `prev_dir`, and `prev_dir` intact.
- Mutation check: remove the new handling and confirm the mixed-state test fails.
- `REQ-005`: `test_shell_scripts_parse` (`bash -n`) covers `deploy/build_binaries.sh`; documentation gates cover the guide.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` states, as operator boundaries, the per-file guarantee, the failed-swap restore, the whole-set non-guarantee, and the recovery step after a reported mixed set (REQ-005). The target document is located through `docs/00_index.md`'s "Document References by Task" table.

## Assumptions
- No whole-set atomic scheme is wanted; the stated guarantee suffices (the Issue's assumption; UNK-01).
- The `.info` question of the Issue is resolved by code reading, not left open: `_replace_files` replaces each binary and then its build-info file, so a failure between the two leaves a binary whose recorded checksum differs, which `check` already reports as `mismatch`; the same restore path covers both files, and the new report applies to either.
- Compatible overlap with the llmgate001 Plan: both edit `docs/90_deployment/deployment_01_deployment.md`, in different paragraphs (line 267 here, line 159 there).
- The failure of the copy into `prev_dir` that precedes the replacement keeps `bin_dir` untouched and is left as is (outside the Issue's required changes).
- The Issue's line citations were checked in Step 2; the current lines are given in Background.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a whole-set atomic scheme is wanted at all, or the stated guarantee suffices | No maintainer statement | The Issue assumes the stated guarantee; a separate design Issue if the maintainer wants more | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_manage_binaries.py` | Modify | Low: test module only | 4 | High (100% single author) | not applicable (rsynced) |
| `tools/manage_binaries.py` | Modify | Medium: used by `deploy/deploy.sh` and `deploy/build_binaries.sh` for check, swap, rollback, and the deployed-revision record; only the failure paths change | 3 | High (100% single author) | not applicable (not rsynced) |
| `deploy/build_binaries.sh` | Modify | Medium: build and rollback entry point; only a message and a comment change | 4 | High (100% single author) | not applicable (not rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low: documentation text | 14 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (4 target files), decided in Step 3.
- Architecture and dependency analysis: `tools/manage_binaries.py` imports only the standard library and `tools/_tool_common.py`; callers are `deploy/deploy.sh` and `deploy/build_binaries.sh` (by repository path) and `tests/tools/test_manage_binaries.py`. No `scripts/` module imports it. `lint-imports` does not apply to a standard-library-only tool.
- Resolution sketch (no code prescribed): in `swap`, wrap the compensating block (restore of `existing` and removal of new-only names) in `try/except OSError`; on failure print a message that includes the original error, the restore error, `bin_dir`, `prev_dir`, the words "may hold a mixed set", and `bash deploy/build_binaries.sh --rollback`, then return `EXIT_FAIL`. In `rollback`, wrap `_replace_files(prev_dir, bin_dir, selected)` the same way, naming that `prev_dir` is unchanged and the rollback can be re-run. The existing single-failure message and exit codes stay.
- Reproduction in Step 2 confirms the Issue: failing replacement call 2 alone restores both old files (exit 1); failing calls 2 and 3 leaves `agent` new and `mcp_shell` old.
- Size: the tool is 18468 bytes with no baseline row; adding roughly 25 lines stays far below the 32768-byte gate.
- Consumer scan: no symbol is renamed or removed and no public signature changes (`swap` and `rollback` keep their parameters and return type); the message text is not parsed by any caller (`rg "left unchanged or restored|swap failed" tests tools deploy` found only the two lines being edited) — not affected. Predictable fallout: no tool is added or removed; `tools/TOOL_DESCRIPTIONS.md` row stays accurate; no pinned count or generated block applies.
- Python quality baseline for `tools/manage_binaries.py` (Step 5): `radon cc` and `vulture --min-confidence 80` run once during implementation against the target before the edit; diff-cover is `N/A: coverage measures scripts/ only and no scripts/ file changes`.
- Persisted schema check: not applicable. Operational dependency inspection: no port, lock, or running process is involved; the tool operates on the bin directory only and tests use scratch directories.
- Historical analysis (30 days, commits per file): see the Affected areas table.

## Implementation steps
1. **Phase 1: Add the failure tests**
   - [ ] Add the three injected-failure tests (later-replacement failure with restore, double failure, rollback failure) and confirm the mixed-state tests fail against the current tool (REQ-001, REQ-002, REQ-003, REQ-004; `tests/tools/test_manage_binaries.py`)
2. **Phase 2: Report the mixed set in the tool**
   - [ ] Guard the restore in `swap` and the replacement in `rollback`, print the report, and correct the `swap` docstring (REQ-001, REQ-002, REQ-003, REQ-005; `tools/manage_binaries.py`)
3. **Phase 3: Correct the build script wording**
   - [ ] Reword the swap failure message and the comment before it (REQ-005; `deploy/build_binaries.sh`)
4. **Phase 4: Correct the guide**
   - [ ] Replace the all-or-nothing sentence with the real guarantee and the recovery step (REQ-005; `docs/90_deployment/deployment_01_deployment.md`)
5. **Phase 5: Deployment and verification**
   - [ ] Run ruff, mypy, bandit, the tools size gate, the new tests with the mutation check, `uv run python tools/run_validation_gates.py --full`; the changed `deploy/build_binaries.sh` is a repository script run from the checkout, so hand off to `skills/deploy/SKILL.md` only if the operator wants the deployed tree refreshed: the change must be committed and pushed first, and deploying is the user's decision after its approval gate (REQ-001 to REQ-005; `tools/manage_binaries.py`, `deploy/build_binaries.sh`)

### Release units
**Unit**: binary-swap-report | **Phases**: 1, 2 | **Reason**: the Phase 1 mixed-state tests fail until the Phase 2 tool change lands, so the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_manage_binaries.py` | Unit with `os.replace` injection in scratch directories | `uv run pytest tests/tools/test_manage_binaries.py -q` | New tests fail before Phase 2 and pass after it |
| `tools/manage_binaries.py` | Lint, type, security, size | `uv run ruff format` and `uv run ruff check tools/manage_binaries.py`; `uv run mypy tools/manage_binaries.py`; `uv run bandit tools/manage_binaries.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No findings; no regression |
| `deploy/build_binaries.sh` | Syntax | `bash -n deploy/build_binaries.sh` (covered by `test_shell_scripts_parse`) | Exit 0 |
| `docs/90_deployment/deployment_01_deployment.md` | Documentation gates | `uv run python tools/run_validation_gates.py --full` | Pass |

## Risks
- **Risk**: the new message text is matched by a caller or test → **Mitigation**: `rg` found no consumer of the old messages beyond the lines edited; the new tests assert on stable fragments (`mixed`, the `prev_dir` path).
- **Risk**: a double failure that the new handler catches hides a different state (a failure while removing new-only names) → **Mitigation**: the handler wraps the whole compensating block and states that the set may be mixed, which covers it.
- **Risk**: the added wording overstates a new guarantee (for example that rollback always succeeds) → **Mitigation**: state only per-file atomic replacement, restore on failure, and a reported mixed set with the retained previous set; no whole-set claim.
- **Risk**: the tool grows toward the 32768-byte gate → **Mitigation**: about 25 added lines against 14300 bytes of headroom; measure with the size gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the injected-failure tests in `tests/tools/test_manage_binaries.py` | Completed | — | 20261211-095433 |  |
| 2 | Report the mixed set in `swap` and `rollback` of `tools/manage_binaries.py` | Completed | — | 20261211-095433 |  |
| 3 | Reword the swap failure message and comment in `deploy/build_binaries.sh` | Completed | — | 20261211-095433 |  |
| 4 | Correct the guide in `docs/90_deployment/deployment_01_deployment.md` | Completed | — | 20261211-095433 |  |
| 5 | Verification: lint, type, bandit, size gate, mutation check, validation gates, deploy hand-off | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-093143_01_tests_tools_test_manage_binaries.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-093143_02_tools_manage_binaries.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261211-093143_03_deploy_build_binaries.sh.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261211-093143_04_docs_90_deployment_deployment_01_deployment.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095630_binswap001_binary-swap-atomicity-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-091158
- **Evidence revision**: 4d837de2b32e8150849ad213a3a4e7ff62fe1689
- **Related target files**: `tests/tools/test_manage_binaries.py`, `tools/manage_binaries.py`, `deploy/build_binaries.sh`, `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (restore unguarded) | `tests/tools/test_manage_binaries.py` | 1 | AC-1, AC-6 | Double-failure swap test; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 1; Background (rollback has no compensating path) | `tests/tools/test_manage_binaries.py` | 1 | AC-3 | Rollback failure test | Confirmed by repository evidence |
| REQ-003 | Issue Constraints 1; Acceptance Criteria 2 | `tests/tools/test_manage_binaries.py` | 1 | AC-2, AC-6 | Later-replacement failure test; existing swap and rollback tests | Explicit in issue |
| REQ-004 | Issue Required Changes 2; Testing Expectations | `tests/tools/test_manage_binaries.py` | 1 | AC-1, AC-2, AC-3, AC-5 | `uv run pytest tests/tools/test_manage_binaries.py -q` | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (restore unguarded) | `tools/manage_binaries.py` | 2, 5 | AC-1, AC-6 | Double-failure swap test; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 1; Background (rollback has no compensating path) | `tools/manage_binaries.py` | 2, 5 | AC-3 | Rollback failure test | Confirmed by repository evidence |
| REQ-003 | Issue Constraints 1; Acceptance Criteria 2 | `tools/manage_binaries.py` | 2, 5 | AC-2, AC-6 | Later-replacement failure test; existing swap and rollback tests | Explicit in issue |
| REQ-005 | Issue Required Changes 3-4; Documentation Impact (guide line 267) | `tools/manage_binaries.py` | 2, 5 | AC-4 | `test_shell_scripts_parse`; `uv run python tools/run_validation_gates.py --full` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes 3-4; Documentation Impact (guide line 267) | `deploy/build_binaries.sh` | 3, 5 | AC-4 | `test_shell_scripts_parse`; `uv run python tools/run_validation_gates.py --full` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes 3-4; Documentation Impact (guide line 267) | `docs/90_deployment/deployment_01_deployment.md` | 4 | AC-4 | `uv run python tools/run_validation_gates.py --full` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-093143 -->
