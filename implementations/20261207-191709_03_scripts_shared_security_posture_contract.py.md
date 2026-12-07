## Goal
Publish the check ids for the static prerequisites this Plan validates, so the readiness derivation has a named posture surface to read and a startup-posture failure stays distinct from a runtime degradation (REQ-005, REQ-007, AC-2, AC-3).

## Scope
**Release unit**: closed vocabulary

Constant addition only: the shell entry of `REQUIRED_CHECK_IDS` gains the ids for the states this Plan validates. The ids shellmcp001 already publishes for CWD policy, execution identity, contract coverage, and executable resolution are not added here.

Ids this row appends, in the order the startup flow emits them: `server.sandbox_contract`, `server.sandbox_option_support`, `server.sandbox_version_policy`, `server.capability_support`.

## Assumptions
- The id literals are the same strings the startup flow emits in `scripts/mcp_servers/shell/shell_service_static_helpers.py` (plan row 5), so there is no second naming path between the contract and the emitter.
- The order matters: `REQUIRED_CHECK_IDS` is documented as the common checks plus that server's own checks in emission order (`scripts/shared/security/posture_contract.py:33-34`), so the new ids are appended after `server.resource_limits`.
- Extra checks are allowed by the contract, so a server may report more ids than the required list (AC-3 does not require an exact inventory beyond the required ids).

## Design decisions
- The ids name the validation states this Plan owns (contract shape, option support, version policy, capability support), not the policy states shellmcp001 owns, because shellmcp001's rows 4 and 8 already carry those ids and this Plan re-decides neither the policy nor the check set (REQ-015, plan Assumptions).
- The inventory stays a constant mapping; no logic is added to this module.

## Alternatives considered
- Reuse `server.sandbox_binary` for the version policy: rejected, because `scripts/mcp_servers/shell/shell_service_static_helpers.py:147-175` reports presence only, and AC-3 requires the contract validation to be reportable as its own posture failure.
- Add one aggregated `server.sandbox_contract` id for all prerequisite states: rejected, because AC-8 requires one code per state, and an aggregated id cannot distinguish a startup refusal from a runtime degradation (`REQ-007`).

## Implementation
### Target file
`scripts/shared/security/posture_contract.py`
### Procedure
1. Append the four ids above to `REQUIRED_CHECK_IDS["shell"]` after `server.resource_limits` (`scripts/shared/security/posture_contract.py:35-42`).
2. Keep `COMMON_CHECK_IDS` and every other server entry unchanged.

### Method
Constant extension only; no logic in this module changes.

### Details
- The module publishes the authoritative contract version through `scripts/shared/security/result_dto.py` (`scripts/shared/security/posture_contract.py:19`), and `assert_non_secret` guards the result values; the new ids carry no secret.
- The pinned mirror of the shell inventory is the `SERVER_CHECK_IDS` comparison in `tests/shared/test_security_posture_contract.py`, updated by plan row 22.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the inventory test is plan row 22 and the shell posture pin is plan row 19; both carry their own documents, so this row has no companion.

## Compatibility considerations
- The startup gate reads the required ids through `shared.security.startup_flow`; adding ids changes what a posture must carry, so the emitter in plan row 5 must emit them in the same pass, otherwise the inventory test and the gate disagree.
- `tests/shared/test_security_posture_contract.py` keeps its baseline classification (`tools/test_taxonomy_baseline.txt`); no taxonomy marker is added.

## Security considerations
N/A: constant values only; no result value, path, or username is introduced.

## Rollback considerations
N/A: revert the commit; the ids have no consumer until plan rows 5 and 8 read them.

## Validation plan
- `uv run ruff check scripts/shared/security/posture_contract.py`, `uv run mypy scripts/shared/security/posture_contract.py`.
- `uv run pytest tests/shared/test_security_posture_contract.py -q` (plan Validation plan).
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` for the published-id pin (plan row 19).

## Completion criteria
- `REQUIRED_CHECK_IDS["shell"]` contains the four new ids after `server.resource_limits`, in emission order (AC-3).
- A ready posture proves every required id, so no prerequisite code appears in a ready body (AC-2).

## Out of Scope
- The checks that emit these ids (plan rows 4 and 5) and the pinned inventory test (plan row 22).
- The CWD, identity, coverage, and executable-resolution ids, owned by the frozen shellmcp001 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Id literals must match plan row 5's emitter. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Inventory mirror is plan row 22; this row writes no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Closed-vocabulary unit: validation runs with plan row 21. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Readiness prerequisites are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-005, REQ-007
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/shared/security/posture_contract.py`
