## Goal
- A commit is checked for unjustified suppression comments only in the files it changes, so legacy or foreign violations in other files do not block it; CI still scans every file.

## Priority
High

## Scope
- **In-Scope**: Scope the `check-suppression-justification` pre-commit hook to the commit's `scripts/` and `tests/` Python files; make the tool resolve relative file arguments; correct the misleading allowlist comment; state the scope in `rules/coding.md`.
- **Out-of-Scope**: Fixing other suppression violations; changing the em-dash justification format, the finding vocabulary, or the exit behavior; changing the gate definition in `tools/_validation_gate_defs.py` or the CI `--all-files` run; registering files in `DEFAULT_ALLOWLIST`.
- **Dependencies**: N/A: none

## Background
A 2026-12-23 session found a commit blocked by an unjustified `# type: ignore` in a file the commit did not touch. The hook `check-suppression-justification` runs with `pass_filenames: false`, so any commit that touches a Python file scans every file under `scripts/` and `tests/`. The comment above `DEFAULT_ALLOWLIST` says violations are "grandfathered so only new/modified violations fail", but the allowlist is file-level: an entry skips the whole file, and the same comment says an entry "hides regressions in that path". The master scan passes today (`uv run python -m tools.check_suppression_justification`), so no existing violation needs registering; the blocking violation was a newly added one that reached master without the hook running.

## Problem
The hook scope (whole repository) and the documented intent (only new or modified violations fail) disagree, so an unrelated commit can be blocked by another file's violation and its author is pushed to fix unrelated code in the same commit.

## Reason for Change
Every future commit that touches a Python file can be blocked by a violation it did not create.

## Implementation Intent
Option B of the issue, decided by the user on 2026-12-23: the hook passes the commit's files to the tool; the tool resolves relative paths; CI keeps scanning every file through `pre-commit run --all-files`. The allowlist stays unchanged because it has nothing to register and masks new violations in a registered file.

## Requirements
- `REQ-001`: The `check-suppression-justification` hook checks only the commit's changed `scripts/` and `tests/` Python files.
- `REQ-002`: `tools/check_suppression_justification.py` accepts relative file arguments, resolving them against the repository root, and keeps its no-argument whole-repository scan.
- `REQ-003`: The allowlist comment states what the allowlist does, and `rules/coding.md` states the hook scope and the CI scope.
- `REQ-004`: One unit test pins the file-argument behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_suppression_justification.py` | Modify `main` to resolve each given file against `ROOT_DIR` and correct the `DEFAULT_ALLOWLIST` comment | A relative file argument raises `ValueError` at `filepath.relative_to(ROOT_DIR)` when a finding is printed, and the allowlist match needs an absolute path | `REQ-002`, `REQ-003` | `main` builds `files = [Path(f) for f in args.files]` and prints `filepath.relative_to(ROOT_DIR)`; `DEFAULT_ALLOWLIST` holds absolute `ROOT_DIR / ...` paths (checked in Step 3) | `tests/tools/test_check_suppression_justification.py` | Verified |
| `tests/tools/test_check_suppression_justification.py` | Modify by adding `main`-level tests for relative file arguments | The new path resolution needs one test per case | `REQ-002`, `REQ-004` | `TestAllowlistPassThrough` calls `check_suppression_justification` directly and never `main` (checked in Step 3) | itself | Verified |
| `.pre-commit-config.yaml` | Modify the `check-suppression-justification` hook: replace `pass_filenames: false` and `types: [python]` with `files: ^(scripts\|tests)/.*\.py$`, and add a comment naming the scope | The hook scans every file for any commit that touches Python | `REQ-001` | the hook sets `pass_filenames: false` and `types: [python]`; `uv run python -m tools.run_validation_gates drift` stays `in parity` with the edited hook (measured on a temporary edit, reverted) (checked in Step 3) | N/A: configuration; checked by the drift command and a hook run | Verified |
| `rules/coding.md` | Modify `## Suppression governance` by adding one sentence on the hook scope (changed files) and the CI scope (all files) | The enforcement mechanism changes | `REQ-003` | `## Suppression governance` names the hook without a scope (checked in Step 3) | N/A: instruction text | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_validation_gate_defs.py` | Holds the `check_suppression_justification` gate (whole repository, no files); stays unchanged. | `REQ-001` |
| `tools/run_validation_gates.py` | `drift` mode compares the hooks with the gates after the hook edit. | `REQ-001` |
| `.github/workflows/ci.yml` | Runs `pre-commit run --all-files`, which keeps the whole-repository scan. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A commit that changes no file holding an unjustified suppression passes the hook while such a file exists elsewhere.
- `AC-2` (`REQ-002`): A relative path argument is scanned and a finding is printed without `ValueError`; running the tool with no arguments scans `scripts/` and `tests/` as before.
- `AC-3` (`REQ-003`): The allowlist comment and `rules/coding.md` state the scope.
- `AC-4` (`REQ-004`): The new tests pass and fail without the resolution change.

## Tests
- `REQ-002`: `main(['tests/...'])` with a relative path to a clean file returns 0 and to a dirty file returns 1 and prints the path; the no-argument scan is covered by the existing behavior.
- `REQ-001`: `uv run python -m tools.run_validation_gates drift` reports parity; one `pre-commit run --files <a clean unrelated file>` passes.
- `REQ-004`: `uv run pytest tests/tools/test_check_suppression_justification.py`.

## Documentation Impact
`rules/coding.md` `## Suppression governance` gains one sentence (`REQ-003`); no `docs/*.md` change (`docs/00_index.md` has no task-scope row for these files).

## Assumptions
- `pre-commit` passes repository-relative file names with the working directory at the repository root.
- The `files` regex already restricts the hook to `scripts/` and `tests/` Python files, so the tool needs no directory filter for given files.
- A violation that reaches master without the hook running is caught by the CI `pre-commit run --all-files` run.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_suppression_justification.py` | Modify | Low | 1 | High | not applicable |
| `tests/tools/test_check_suppression_justification.py` | Modify | Low | 0 | High | not applicable |
| `.pre-commit-config.yaml` | Modify | Medium | 0 | High | not applicable |
| `rules/coding.md` | Modify | Low | 3 | High | not applicable |

## Design
- Resolve with `Path(f).resolve()` in `main` only; `check_all` and the allowlist keep absolute paths, so the allowlist semantics do not change.
- Print the path relative to `ROOT_DIR` when the file is under it, otherwise as given, so a file outside the repository cannot raise.
- Alternative rejected: register violations in `DEFAULT_ALLOWLIST` (option A): nothing to register, and a file-level entry hides new violations in that file.
- Architecture and dependency analysis: `tools/` module with stdlib imports only; no import cycle. Consumer scan: `rg -n "check_suppression_justification" tools tests` shows `tools/_validation_gate_defs.py`, `tools/check_auto_check_inventory.py`, and the test file; the signature of `check_suppression_justification` is not changed. Operational inspection: no service, port, or database involved.

## Implementation steps
1. **Phase 1: Tool and test**
   - [ ] Edit `tools/check_suppression_justification.py` to resolve file arguments and correct the allowlist comment (REQ-002, REQ-003).
   - [ ] Add the `main`-level tests to `tests/tools/test_check_suppression_justification.py` (REQ-002, REQ-004).
2. **Phase 2: Hook and rule text**
   - [ ] Edit `.pre-commit-config.yaml` to scope the hook to changed files (REQ-001).
   - [ ] Add the scope sentence to `rules/coding.md` (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| tools/check_suppression_justification.py | Unit | `uv run pytest tests/tools/test_check_suppression_justification.py` | all pass | 11 passed (2026-12-23) |
| hook parity | Integration | `uv run python -m tools.run_validation_gates drift` | in parity | in parity (2026-12-23) |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail | N/A: no baseline needed |

## Risks
- **Risk**: The hook no longer sees a violation in an untouched file → **Mitigation**: CI runs `pre-commit run --all-files`, and the gate `check_suppression_justification` still scans every file.
- **Risk**: A hook edit drifts from the gate definition → **Mitigation**: `tools.run_validation_gates drift` was measured in parity on the same edit and is part of the validation plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tool and test | Completed | — | 20261223-102602 |  |
| 2 | Hook and rule text | Completed | — | 20261223-102602 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-102326_1_tools_check_suppression_justification.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-102326_3_.pre-commit-config.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-102326_4_rules_coding.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-093241_wf006_suppression-grandfather-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-095906
- **Evidence revision**: 4b6b9f6f6ad32e06c86e8b582e1c0e5c25490128
- **Related target files**: `tools/check_suppression_justification.py`, `tests/tools/test_check_suppression_justification.py`, `.pre-commit-config.yaml`, `rules/coding.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: changed-file hook scope | `.pre-commit-config.yaml` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: tool accepts relative files | `tools/check_suppression_justification.py` | 1 | AC-2 | `tests/tools/test_check_suppression_justification.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: allowlist comment | `tools/check_suppression_justification.py` | 1 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes: rules note | `rules/coding.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: tool accepts relative files | `tests/tools/test_check_suppression_justification.py` | 1 | AC-2 | `tests/tools/test_check_suppression_justification.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria: one unit test | `tests/tools/test_check_suppression_justification.py` | 1 | AC-4 | `tests/tools/test_check_suppression_justification.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-102326 -->
