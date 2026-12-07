## Goal
Make shell discovery, health, and the bind gate report the policy the service enforces, by deriving tool availability and the published posture from the same validated result (REQ-010).

## Scope
**Release unit**: fail-closed posture set
One module, the consumer of the validation result. The tests pinned by the published check ids and the dispatch payloads are separate rows of this Plan (rows 20, 21), so this document has no companion.

## Assumptions
- The validation result is produced by `scripts/mcp_servers/shell/shell_service_static_helpers.py` (row 4) with the ids declared in `scripts/shared/security/posture_contract.py` (row 8); this row consumes both and does not add check ids.
- `vulture` reports `scripts/mcp_servers/shell/shell_server.py:113: unused variable 'tool_name' (100%)`, which is the evidence that availability ignores the tool it is asked about (Plan Design).
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Availability is decided from the validated result, not from the allowlist alone, so a tool that the service would deny is not published as available (REQ-010, AC-6).
- The bind gate keeps its current behavior (`_enforce_posture_gate` refuses bind on a failed posture, `scripts/mcp_servers/shell/shell_server.py:273-292`) and only gains the new ids through row 8.

## Alternatives considered
N/A: the Plan requires one validation result for both posture and availability; a second decision path would recreate the divergence AC-6 removes.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. Change `_shell_tool_availability` (`scripts/mcp_servers/shell/shell_server.py:113-117`) to decide from the validated result, using `tool_name` to identify the tool's contract and the result's policy fields.
2. Publish the posture check ids from the same result, so the ids reported by health are the ids the startup flow emitted.

### Method
Read the validated result object produced by row 4 and use it for both outputs; no new gate, no new check.

### Details
- `_build_security_posture` (`scripts/mcp_servers/shell/shell_server.py:90`) is the function that publishes the posture; the module's highest-complexity function is `call_tool` at radon A (5), so no split threshold applies, and the module is 11,700 B against the 32,768 B gate.
- The published ids must match `REQUIRED_CHECK_IDS["shell"]` (row 8) and the mirror in `tests/shared/test_security_posture_contract.py` (row 13); `tests/mcp_servers/shell/test_shell_health_posture.py:62` pins them.
- The refused-bind reason codes are reported through the same result, which is what `tests/mcp_servers/shell/test_shell_health_posture.py:137` asserts.
- Executed 2026-12-08. The evidence is confirmed: `tool_name` was unused at `scripts/mcp_servers/shell/shell_server.py:113` before the change, so the `vulture` finding was real. `_shell_tool_availability` now reads `tool_name` against `TOOL_LIST` and decides from `_shell_checks(cfg)`, the same validated result the posture publishes, so the finding is closed.
- Fixed at implementation: `_DISABLED_REASON_BY_CODE` maps a failed result's reason code to the published disabled reason, which keeps the existing `allowlist_empty` wording while the decision comes from the result. A tool name the server does not declare is reported available, because the dispatch path reports it as unknown rather than disabled.
- Rows 20 and 21 pin the published ids and the payloads; the shell suite (197 tests) passes and `tools/check_mock_patch_targets.py` reports no finding.

## Compatibility considerations
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pins the shell tool-name sets; the tool names do not change, so it is not affected.
- The shell-mcp binary `mcp_shell` must be rebuilt for the deployed copy (`deploy/build_binaries.sh:161`).

## Security considerations
- Publishing a tool as available when its execution would be denied is a fail-open statement to callers; this row removes that possibility (REQ-010).

## Rollback considerations
N/A: revert the commit. The ids it reports are defined by row 8, so the two must roll back together.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py`, `uv run mypy scripts/mcp_servers/shell/shell_server.py`, `uv run bandit -ll scripts/mcp_servers/shell/shell_server.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py tests/mcp_servers/shell/test_shell_server_endpoints.py -q` (rows 20 and 21).
- `uv run lint-imports` for the module, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Discovery, health, and the bind gate report the same policy the service enforces (REQ-010, AC-6).
- The published check ids equal the ids emitted by the startup flow, including the new ones.

## Out of Scope
- Declaring the check ids in `scripts/shared/security/posture_contract.py` (row 8).
- The tests that pin the published ids and the dispatch payloads (rows 20, 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the vulture finding is closed, availability is decided from the same validated result the posture publishes; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; the pinning tests are separate rows (20, 21). Executed 2026-12-08: the vulture finding is closed, availability is decided from the same validated result the posture publishes; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the vulture finding is closed, availability is decided from the same validated result the posture publishes; full suite and diff-cover pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (rows 27, 29 own it). |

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
- **Requirement ID**: REQ-010 (one typed validation result serves discovery, posture, health, preview, and dispatch)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
