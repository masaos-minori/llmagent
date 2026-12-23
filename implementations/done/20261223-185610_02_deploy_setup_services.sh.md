## Goal
Implement REQ-001, REQ-002, REQ-003 of the Plan for this file.

## Scope
**Release unit**: pinning
- The target file and its companions only.

## Assumptions
- The Plan's Design holds.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: the Plan's Design records the choice.

## Implementation
### Target file
`deploy/setup_services.sh`

### Procedure
Add the DEPLOY_ROOT default (production root when its project file exists, else the checkout), pin every `uv run` call to it, and make path overrides absolute.

### Method
Edit in place, smallest change.

### Details
See the Plan's Requirements and Acceptance Criteria for REQ-001, REQ-002, REQ-003.

### Companion test files
- `tests/deploy/test_setup_services_eventbus.py`
  - Procedure: Set the deploy root to the checkout in the sandbox environment.
  - Validation: Run the file.
- `tests/deploy/test_setup_services_llm_gate.py`
  - Procedure: Set the deploy root to the checkout in the sandbox environment.
  - Validation: Run the file.

## Compatibility considerations
N/A: no public interface or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/deploy -n 0`

## Completion criteria
- The validation command passes and the Plan's criteria for REQ-001, REQ-002, REQ-003 hold.

## Out of Scope
- The Plan's Out-of-Scope items.

- Files other than the target and its companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-190022 | 20261223-190022 | Verified: tests/deploy 65 passed, new tests fail without the fix, run_validation_gates pass, bash -n pass; shellcheck not run (not installed). |
| 2 | Add or update tests per Validation plan | Completed | 20261223-190022 | 20261223-190022 | Verified: tests/deploy 65 passed, new tests fail without the fix, run_validation_gates pass, bash -n pass; shellcheck not run (not installed). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-190022 | 20261223-190022 | Verified: tests/deploy 65 passed, new tests fail without the fix, run_validation_gates pass, bash -n pass; shellcheck not run (not installed). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-190022 | 20261223-190022 | Verified: tests/deploy 65 passed, new tests fail without the fix, run_validation_gates pass, bash -n pass; shellcheck not run (not installed). |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-170030_deploy002_pin-uv-run-install.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-175336_deploy002_pin-uv-run-install.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-185610
- **Related target files**: `deploy/setup_services.sh`, `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py`
