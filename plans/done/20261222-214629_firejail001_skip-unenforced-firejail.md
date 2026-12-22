## Goal
- On a host whose Firejail does not create a sandbox, the real-run isolation cases skip with a stated reason instead of failing or passing vacuously.

## Priority
Medium

## Scope
- **In-Scope**: Enforcement detection, its unit test, and the skip in one test module.
- **Out-of-Scope**: The contract, its arguments, the production shell service, host configuration, and the `firejail_on_path` stub.
- **Dependencies**: N/A: none

## Background
On the WSL2 host of the Issue, Firejail reports an existing sandbox and runs the program without isolation. The module skips only for a missing binary or runtime directory.

## Problem
Three cases fail there and read as broken isolation. The DNS case passes there without proving anything, because `example.invalid` never resolves.

## Reason for Change
A red full run hides real findings.

## Implementation Intent
Ask one observable question before each real-run case: did a trivial run with the contract's vector get its own mount namespace?

## Requirements
- `REQ-001`: Detection compares the child's `/proc/self/ns/mnt` with the parent's, using the contract's vector.
- `REQ-002`: When the two are equal, the network, DNS, inherited-descriptor, and host-path cases skip with a reason in the existing shape and with no host value.
- `REQ-003`: A failed or unreadable probe counts as enforced, so the cases run and fail loudly.
- `REQ-004`: Unit tests cover enforced, not enforced, and failed probe without a real Firejail.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/integration/test_shell_firejail_isolation.py` | Modify the module to add the detection, its unit tests, the skip, and the docstring note. | The module has no check for a Firejail that does not enforce. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` | `MISSING_BINARY` and `PROBE_ROOT` are the only host preconditions; `_executed_vector` and `_state` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/shell_sandbox_contract.py` | Contract vector; must not change. | `REQ-001` |
| `tests/conftest.py` | `real_firejail_binary` fixture; unchanged because the check stays local. | `REQ-002` |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Already says the test skips on a host that cannot run the contract. | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-002`): On the WSL2 host, the four cases skip with requirement, element, and precondition, and the module has 0 failures.
- AC-2 (`REQ-001`): On an enforcing host, the four cases run with their current assertions.
- AC-3 (`REQ-003`, `REQ-004`): The unit tests pass without Firejail.

## Tests
- `REQ-004`: Stub `subprocess.run` for the three outcomes.
- `REQ-002`: `uv run pytest tests/integration/test_shell_firejail_isolation.py -q` on the WSL2 host (manual).
- `REQ-001`: `uv run pytest tests/mcp_servers -q`; ruff and mypy per `rules/toolchain.md`.

## Documentation Impact
N/A: the existing sentence in the shell doc already covers a host that cannot run the contract.

## Assumptions
- Firejail always gives a sandboxed child its own mount namespace, whatever arguments it receives.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Behavior on an enforcing host and on the WSL2 host. | The verification host has no Firejail binary. | The user runs the module on the WSL2 host; an enforcing-host run is an operator check. | False |
| UNK-02 | Whether the production host enforces the sandbox. | Operator-only fact. | Operator runs the module on the production host; a skip there is a separate high-priority finding. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/integration/test_shell_firejail_isolation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Add a helper that runs `_executed_vector` with a probe printing `os.readlink('/proc/self/ns/mnt')` and compares the last stdout line with the parent's link, so a banner does not matter. Return enforced on a non-zero exit, timeout, or unparsable output. A module helper supplies the skip decision for the four cases. It runs only after the existing missing-binary check, so a host without Firejail never spawns the probe. A regression in a contract argument still yields a new namespace, so the case runs and fails. Rejected: matching Firejail's warning text, which depends on wording; kernel-name checks, which identify a host and not a behavior.

## Implementation steps
1. **Phase 1: Detection and skip**
   - [ ] Add the helper, the precondition constant, the skip in four cases, and the docstring note (REQ-001, REQ-002, REQ-003; `tests/integration/test_shell_firejail_isolation.py`).
2. **Phase 2: Unit tests**
   - [ ] Add the three stubbed outcome tests (REQ-004; `tests/integration/test_shell_firejail_isolation.py`).
3. **Phase 3: Verification**
   - [ ] Run the validation plan and hand the WSL2 run to the user. No deploy step: no `scripts/` or `config/` change (REQ-002; `tests/integration/test_shell_firejail_isolation.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/integration/test_shell_firejail_isolation.py` | Unit and integration | `uv run pytest tests/integration/test_shell_firejail_isolation.py -q` | 0 failed |
| `tests/integration/test_shell_firejail_isolation.py` | Regression | `uv run pytest tests/mcp_servers -q` | All pass |

## Risks
- **Risk**: The skip hides a host that should enforce, including production. → **Mitigation**: The skip reason states the missing enforcement, and `UNK-02` tracks the production check.
- **Risk**: The DNS case stays weak on an enforcing host, because the name never resolves. → **Mitigation**: Out of scope; reported to the owner as a follow-up.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Detection and skip | Completed | — | 20261222-224343 |  |
| 2 | Unit tests | Completed | — | 20261222-224343 |  |
| 3 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-220517_01_tests_integration_test_shell_firejail_isolation.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-150122_firejail001_skip-unenforced-firejail.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-214629
- **Evidence revision**: 9ea62586a426042316ada1f405d678b259d7335c
- **Related target files**: `tests/integration/test_shell_firejail_isolation.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Issue verification results | `tests/integration/test_shell_firejail_isolation.py` | 1, 2, 3 | AC-2 | `tests/integration/test_shell_firejail_isolation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Issue verification results | `tests/integration/test_shell_firejail_isolation.py` | 1, 2, 3 | AC-1 | `tests/integration/test_shell_firejail_isolation.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; Issue verification results | `tests/integration/test_shell_firejail_isolation.py` | 1, 2, 3 | AC-3 | `tests/integration/test_shell_firejail_isolation.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; Issue verification results | `tests/integration/test_shell_firejail_isolation.py` | 1, 2, 3 | AC-3 | `tests/integration/test_shell_firejail_isolation.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-220517 -->
