## Goal
Make the shell health handler report readiness from the single derivation instead of a local check, publish the capability block with codes and counts, and read tool availability from the same derivation, so the four readers cannot disagree for the same state (REQ-003, REQ-005, REQ-008, AC-4, AC-6, AC-8).

## Scope
**Release unit**: readiness derivation

Three changes in one handler: the `sh` readiness input is removed, the capability block is emitted through the shared renderer, and the availability derivation is replaced by a call to `derive_readiness()` (plan row 2). No policy rule is decided here.

## Assumptions
- `shutil.which("sh")` at `scripts/mcp_servers/shell/shell_server.py` is the only `sh` reference in `scripts/` (plan Background, REQ-003), so removing it removes the dependency rather than documenting it.
- The capability block is emitted through `scripts/mcp_servers/health_response.py` (plan row 8); this row supplies the prerequisite states and counts, it does not build the payload shape.
- `scripts/mcp_servers/server.py` `build_tools_response()` continues to exclude a disabled tool unless `include_disabled=True`; the rule is preserved, not redefined (REQ-008, AC-7).
- `_shell_tool_availability` (`scripts/mcp_servers/shell/shell_server.py`, used at line 188) is a second implementation of the same predicate; it becomes a call to the shared derivation, so the handler keeps its response shape and loses its computation.
- The pins this row changes live in `tests/mcp_servers/shell/test_shell_health_posture.py` (plan row 19) and `tests/mcp_servers/shell/test_shell_server_endpoints.py`; the latter is not a target row, so it must keep passing unchanged apart from the `sh` pin.

## Design decisions
- The handler reports, it does not decide: readiness, codes, and counts come from `scripts/shared/mcp_health_contract.py` (plan row 2), which is the file both sides already read as the single definition.
- The startup-posture failure and the runtime degradation stay distinct: the handler emits the capability block for a runtime state, while a contract violation is a bind refusal raised by the startup gate (plan rows 3, 5, `REQ-007`).
- No path, user name, or binary location appears in the response: codes and counts only (AC-5).
- Decision recorded 2026-12-09 (order swap): this row runs after plan row 8 by owner approval, because row 8 defines the interface this row supplies prerequisites through.
- Decision recorded 2026-12-09: the prerequisite results are the grouped check results through `PREREQUISITE_NAME_BY_CHECK_ID` and `prerequisites_by_name()` (plan row 2), and `dedup_readiness` and `audit_writer_readiness` are built from their existing boundaries through `prerequisite_result()` — the dedup read completing is `ok`, no store or config is `not_applicable`, and a bound audit client that accepts work is `ok`, an unbound one is `failed` with `capability_unavailable`. Only `command_contract_coverage` carries a supplied count, the number of allowlist entries the contract covers; the derivation adds `prerequisites_proven` itself.
- Decision recorded 2026-12-09: availability reads the derivation state, and the published wording table is read first for a rule the derivation does not read, so `test_empty_command_allowlist_disables_shell_run` (`tests/mcp_servers/shell/test_shell_server_endpoints.py:118`) keeps its documented reason.
- Decision recorded 2026-12-09: the audit-emission pin `test_an_unavailable_writer_refuses_the_call_before_the_handler_runs` (`tests/mcp_servers/shell/test_shell_audit_emission.py:445`) is updated by this row, because availability now reports the Audit Writer prerequisite state, which is what AC-8 requires the four readers to agree on; the refusal is reported through the code instead of a typed failure at the boundary, and the handler is still never reached.

## Alternatives considered
- Keep `sh` as a readiness input and document it as a dependency: rejected, because the Issue's "confirm" item resolves to removable by repository evidence (plan Assumptions, REQ-003), and AC-4 requires no readiness input named `sh`.
- Compute availability in the handler and let the derivation feed only `/health`: rejected, because AC-8 requires `/health`, `/v1/tools`, the status display, and dispatch to agree, which a second derivation cannot guarantee.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. Remove the `sh` readiness branch at `scripts/mcp_servers/shell/shell_server.py`, so the handler reports readiness only through the derivation.
2. Pass the prerequisite states, codes, and counts to `scripts/mcp_servers/health_response.py` (plan row 8) so the capability block is emitted with `health_schema_version` 1 instead of a legacy body.
3. Replace the computation in `_shell_tool_availability` (line 113) with the result of `derive_readiness()` (plan row 2), keeping the call site at line 188 and the default exclusion of a disabled tool in `scripts/mcp_servers/server.py`.

### Method
Read-only change: one removed branch, one argument pass-through, one computation replaced by a call. No new state, no I/O.

### Details
- The handler stays coverage-omitted in `pyproject.toml`, so the observable behavior is asserted by plan rows 19 and the endpoints module.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the health-posture pins are plan row 19 and carry their own document; `tests/mcp_servers/shell/test_shell_server_endpoints.py` is not a target row, so it must keep passing unchanged apart from the `sh` pin.

## Compatibility considerations
- The Agent reads the shell body as a legacy report today (`is_legacy`, `health_schema_version` 0); emitting the capability block changes what `parse_health_body()` proves, so the Agent-side readers (plan rows 9, 10, 11, 12) must read the derivation in the same unit (AC-6).
- `scripts/agent/shared/health_models.py` is read unchanged.
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` line 176 states the `sh` dependency; that row is regenerated by `tools/generate_reference_table.py` (plan row 30), not hand-edited.

## Security considerations
- Codes and counts only, so the response cannot expose a path or a username (AC-5).
- Readiness is not proof of execution: `liveness` alone is never proof, and the required-capability proof stays with the capability state (plan row 12).

## Rollback considerations
N/A: revert the commit; the handler has no state and no consumer other than the health and tools routes.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py`, `uv run mypy scripts/mcp_servers/shell/shell_server.py`, `uv run bandit -r scripts/mcp_servers/shell/shell_server.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py tests/mcp_servers/shell/test_shell_server_endpoints.py -q` (plan Validation plan).
- Cross-reader agreement: `uv run pytest tests/mcp_servers/shell/test_readiness_agreement.py -q` (plan row 28).

## Completion criteria
- `sh` being absent does not make the server unready, and no readiness input named `sh` remains (AC-4).
- A ready report proves every static prerequisite and carries no prerequisite code (AC-2).
- `/health` and `/v1/tools` report the same state, code, and counts as the status display and dispatch (AC-8).

## Out of Scope
- The derivation itself (plan row 2) and the payload shape (plan row 8).
- The policy rules owned by the frozen shellmcp001 Plan and the plan shape owned by shellmcp004.
- The disabled-tool visibility rule, which `scripts/mcp_servers/server.py` already implements.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan row 2 for the derivation and plan row 8 for the payload shape. Files: scripts/mcp_servers/shell/shell_server.py. Order swap with plan row 8 recorded by owner approval 2026-12-09. sh branch removed and the shutil import with it; the handler passes prerequisites and counts to plan row 8; _shell_tool_availability reads derive_readiness(). Supply decisions recorded in Design decisions (grouped ids through the contract mapping, dedup/audit from existing boundaries through prerequisite_result(), coverage count only). Line citations retargeted to symbol-only form. |
| 2 | Add or update tests per Validation plan | Completed | — | — | sh pin removal is plan row 19; agreement is plan row 28. Audit-emission pin updated per decision recorded 2026-12-09 (tests/mcp_servers/shell/test_shell_audit_emission.py:445): the refusal is now the availability derivation reporting capability_unavailable, handler not awaited, no record. The sh pin the plan cites is not present at the recorded revision, so plan row 19 records the removal as a verification. Per-prerequisite readiness cases stay with plan row 19. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; validation runs with plan rows 17-28. ; targeted run tests/mcp_servers/shell/test_shell_health_posture.py + test_shell_server_endpoints.py + test_shell_audit_emission.py: 47 passed. Cross-reader agreement is plan row 28. Validators: ruff format/check pass, mypy pass, bandit 0, lint-imports 10 kept/0 broken, check_module_size pass, run_validation_gates pass (only plan row 4 new_target_exists state remains, resolved at batch close). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The `sh` row is regenerated by plan row 30. N/A: the sh documentation row is regenerated by plan row 30, which carries its own procedure document; tools/generate_reference_table.py --check passes. |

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
- **Requirement ID**: REQ-003, REQ-005, REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
