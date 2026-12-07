## Goal
Make the shell health pins assert readiness from the derivation: remove the `sh` readiness pin, add the per-prerequisite readiness cases, and keep a startup-posture failure distinct from a runtime degradation (REQ-003, REQ-005, REQ-007, AC-2, AC-3, AC-4).

## Scope
**Release unit**: readiness derivation

The pinned health behavior this Plan changes. Existing pins are updated, not removed, except the `sh` readiness pin, which is the pin for the input this Plan removes.

## Assumptions
- The pins are `test_published_check_ids_cover_shell_s_own_rules` (`tests/mcp_servers/shell/test_shell_health_posture.py:62`) and `test_gate_refuses_bind_and_logs_reason_codes` (line 137); both stay, and the inventory pin gains the four ids plan row 3 publishes.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`) and this module has no baseline entry, so `tools/check_test_taxonomy.py` reports nothing for it; no marker is added.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 147 passed; the readiness cases add to that count, and the count may drop only by the `sh` pin this row removes.
- A ready body must contain no prerequisite code (AC-2), so the readiness cases assert the absence of codes, not a fixed message.
- The codes asserted are the constants plan row 1 declares, read through `scripts/shared/security/result_dto.py`, so the test does not restate a code value.

## Design decisions
- One case per prerequisite state, each naming its requirement, so a state with no case is visible in the coverage report (AC-8).
- The startup-posture case and the runtime-degradation case are separate, because `REQ-007` keeps a bind refusal and a degraded state distinct; a single case asserting both would not decide which path reported it.
- The `sh` pin is removed rather than rewritten to accept `sh` absence, because AC-4 requires no readiness input named `sh`.

## Alternatives considered
- Keep the `sh` pin and assert that absence of `sh` no longer changes readiness: rejected, because that assertion requires `sh` to remain an input, which AC-4 forbids.
- Assert the readiness state through the health body only: rejected, because the cross-reader agreement is asserted by plan row 28, and this module's role is the producer-side pin plus the startup-versus-degradation distinction.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_health_posture.py`
### Procedure
1. Remove the `sh` readiness pin, so no case asserts a readiness input named `sh` (AC-4).
2. Add one readiness case per prerequisite state: sandbox contract, executable resolution, CWD policy, command-contract coverage, execution identity, resource limits, dedup readiness, and Audit Writer readiness, each asserting the state and the code plan row 1 declares (AC-2, AC-8).
3. Add the case that a ready body carries no prerequisite code (AC-2).
4. Add the pair that separates the paths: a contract violation is a posture failure that refuses the bind, and an unproven prerequisite during a run is a runtime degradation in the capability block (AC-3, `REQ-007`).
5. Update `test_published_check_ids_cover_shell_s_own_rules` (`tests/mcp_servers/shell/test_shell_health_posture.py:62`) for the four ids plan row 3 publishes, keeping `test_gate_refuses_bind_and_logs_reason_codes` (line 137) passing.
6. Keep the dedup and Audit Writer cases asserting their existing codes, not new ones (`REQ-013`, AC-12).

### Method
Pin updates plus new per-state cases in an existing module; no fixture change, no marker.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1, 2, 3, 5, and 7. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan rows 3 and 7. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit; validation runs with plan rows 17, 18, and 20-28. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Readiness statement is plan row 30, codes plan row 31, recovery plan row 32. |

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
