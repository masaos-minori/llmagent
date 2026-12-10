## Goal
Make the shell health pins assert readiness from the derivation: remove the `sh` readiness pin, add the per-prerequisite readiness cases, and keep a startup-posture failure distinct from a runtime degradation (REQ-003, REQ-005, REQ-007, AC-2, AC-3, AC-4).

## Scope
**Release unit**: readiness derivation

The pinned health behavior this Plan changes. Existing pins are updated, not removed, except the `sh` readiness pin, which is the pin for the input this Plan removes.

## Assumptions
- The pins are `test_published_check_ids_cover_shell_s_own_rules` (`tests/mcp_servers/shell/test_shell_health_posture.py`) and `test_gate_refuses_bind_and_logs_reason_codes` (same file); both stay, and the inventory pin gains the four ids plan row 3 publishes.
- Finding recorded 2026-12-10: no `sh` readiness pin exists in the current revision. The `sh` reference was only the health handler's, which plan row 7 removed, and no test ever pinned it, so Step 1 has nothing to remove; AC-4 is asserted by the case that the body carries no readiness input named `sh` and that `sh` absence does not change readiness (owner-confirmed shape, 2026-12-10).
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py`) and this module has no baseline entry, so `tools/check_test_taxonomy.py` reports nothing for it; no marker is added.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 147 passed at the plan's revision; observed 317 passed immediately before this row and 329 with this row's 12 cases. This module alone was 14 passed before the row and is 26 with them.
- A ready body must contain no prerequisite code (AC-2), so the readiness cases assert the absence of codes, not a fixed message.
- The codes asserted are the constants plan row 1 declares, read through `scripts/shared/security/result_dto.py`, so the test does not restate a code value.
- Finding recorded 2026-12-10: no shell static rule emits `warning`, so the shell producer cannot observe a degraded prerequisite state through the handler; the degraded mapping stays pinned by plan row 22's contract row, and this row asserts the separation through the contract rule instead.

## Design decisions
- One case per prerequisite state, each naming its requirement, so a state with no case is visible in the coverage report (AC-8).
- Decision recorded 2026-12-10 (owner-confirmed): the readiness cases assert through the health body only, because this module is the producer-side pin; the cross-reader agreement is plan row 28's module.
- Decision recorded 2026-12-10 (owner-confirmed): the pair is asserted through the contract rule. One case states that an observed option set lacking a required option is a posture failure that refuses the bind, and the other states that the gate-owned code `static_prerequisite_denied` is refused by `derive_readiness()`, so a bind refusal cannot appear as a runtime degradation.
- Decision recorded 2026-12-10: the per-prerequisite cases patch the Audit Writer boundary to the proven state, so `degraded_reasons` carries the observed prerequisite's code alone; `degraded_reasons` is the derivation's codes in name order, and a second unproven prerequisite would put another code in the body and the case could not decide which rule reported it.
- Decision recorded 2026-12-10: the unprovable prerequisite cases assert the absence of a capability entry, which is what the contract states for `not_applicable`, plus the check-level code the contract defines for an unobserved value; the dedup case states both the wired state and the unwired state, because the test fixture wires the store, so the read-only boundary decides which one the body reports.
- The startup-posture case and the runtime-degradation case are separate, because `REQ-007` keeps a bind refusal and a degraded state distinct; a single case asserting both would not decide which path reported it.
- The `sh` pin is removed rather than rewritten to accept `sh` absence, because AC-4 requires no readiness input named `sh`.

## Alternatives considered
- Keep the `sh` pin and assert that absence of `sh` no longer changes readiness: rejected, because that assertion requires `sh` to remain an input, which AC-4 forbids.
- Assert the readiness state through the health body only: rejected, because the cross-reader agreement is asserted by plan row 28, and this module's role is the producer-side pin plus the startup-versus-degradation distinction.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_health_posture.py`
### Procedure
1. State that no readiness input named `sh` remains, and add the case for AC-4: the body carries no `sh` entry and `sh` absence does not change readiness. No pin existed to remove (finding, 2026-12-10).
2. Add one readiness case per prerequisite state: sandbox contract, executable resolution, CWD policy, command-contract coverage, execution identity, resource limits, dedup readiness, and Audit Writer readiness, each asserting the state and the code plan row 1 declares through the health body (AC-2, AC-8).
3. Add the case that a ready body carries no prerequisite code (AC-2).
4. Add the pair that separates the paths through the contract rule: a contract violation is a posture failure that refuses the bind, and `derive_readiness()` refuses the gate-owned code so a bind refusal cannot appear as a runtime degradation (AC-3, `REQ-007`).
5. Update `test_published_check_ids_cover_shell_s_own_rules` (`tests/mcp_servers/shell/test_shell_health_posture.py`) for the four ids plan row 3 publishes, keeping `test_gate_refuses_bind_and_logs_reason_codes` (line 137) passing.
6. Keep the dedup and Audit Writer cases asserting their existing codes, not new ones (`REQ-013`, AC-12).

### Method
Pin updates plus new per-state cases in an existing module; the cases state an observation through
`monkeypatch` on the boundary or the config the handler reads, so no fixture change and no marker.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan rows 3 and 7; `tests/mcp_servers/shell/test_shell_server_endpoints.py` is not a target row, so it must keep passing unchanged apart from the `sh` pin.

## Compatibility considerations
- Depends on plan rows 1, 2, 3, 5, and 7 landing in plan order: the codes, ids, and the derivation the cases read do not exist before those rows.
- `tests/shared/test_security_posture_contract.py` (plan row 22) must agree with the inventory these cases assert.
- The cross-reader agreement is asserted by plan row 28, which runs in the same unit.

## Security considerations
- Cases assert codes and counts, not a message carrying a path or a user name (AC-5).

## Rollback considerations
N/A: restore the removed pin and delete the added cases; no production behavior changes from this row.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_health_posture.py`, `uv run mypy tests/mcp_servers/shell/test_shell_health_posture.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py tests/mcp_servers/shell/test_shell_server_endpoints.py -q` (plan Validation plan), then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` (no findings).

## Completion criteria
- No readiness input named `sh` remains and its absence does not make the server unready (AC-4).
- A ready report proves every static prerequisite and carries no prerequisite code (AC-2).
- A contract violation is reported as a posture failure, not as a runtime degradation (AC-3).

## Out of Scope
- The handler implementation (plan row 7), the derivation (plan row 2), and the published ids (plan row 3).
- The cross-reader agreement, which is plan row 28.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1, 2, 3, 5, and 7. Files: tests/mcp_servers/shell/test_shell_health_posture.py. 12 cases: 8 per-prerequisite readiness cases asserted through the health body, the no-code ready case, the AC-4 case, and the pair asserted through the contract rule. The  pin did not exist in the current revision (finding), so Step 1 is the AC-4 assertion instead of a removal. Owner-confirmed shapes and the finding that no shell rule emits  are recorded in Assumptions and Design decisions; line citations retargeted. Correction to the note above (backticks dropped by the shell): the sh readiness pin did not exist in the current revision, and the finding that no shell rule emits warning is recorded in Assumptions and Design decisions. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan rows 3 and 7. This row is the test row for plan rows 3 and 7; the added cases are the tests. The inventory pin gains the four ids plan row 3 publishes, and test_gate_refuses_bind_and_logs_reason_codes keeps passing. No marker, no baseline entry, no fixture change. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; validation runs with plan rows 17, 18, and 20-28. . Targeted run: 44 passed (26 in this module, 14 before this row). Shell directory: 329 passed. Validators: ruff format/check pass, mypy pass, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Readiness statement is plan row 30, codes plan row 31, recovery plan row 32. N/A: no documentation row matched this procedure's scope; the readiness statement, codes, and recovery are plan rows 30, 31, and 32, each with its own procedure document. |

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
- **Requirement ID**: REQ-003, REQ-005, REQ-007
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/mcp_servers/shell/test_shell_health_posture.py`
