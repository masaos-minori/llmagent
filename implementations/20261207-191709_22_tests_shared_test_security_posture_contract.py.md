## Goal
Update the shell check-id inventory for the prerequisite ids this Plan publishes, so the pinned inventory matches the ids the startup gate emits (REQ-005, AC-2).

## Scope
**Release unit**: closed vocabulary

The pinned inventory for `REQUIRED_CHECK_IDS`. The change is the expected inventory for the shell entry; no gate semantics change.

## Assumptions
- The pin is the `REQUIRED_CHECK_IDS` inventory test in `tests/shared/test_security_posture_contract.py` (`TestRequiredCheckIds`, line 340), parametrized over every server key; the shell entry gains the four ids plan row 3 publishes.
- `tests/shared` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- The order the inventory asserts is the emission order `scripts/shared/security/posture_contract.py:33-34` documents: the common checks, then the server's own checks, so the new ids are asserted after `server.resource_limits`.
- Baseline at the current revision: `uv run pytest tests/shared/test_security_posture_contract.py -q` passes; the added ids change the expected inventory for shell only.
- Extra checks are allowed by the contract, so the assertion is that the required ids are present, not that the inventory is exactly the required list.

## Design decisions
- Assert the inventory through the contract constants, not through a restated tuple, so the test reads the same mapping the gate reads.
- Keep the `SERVER_CHECK_IDS` comparison case unchanged, because the Agent-side key coverage is not this Plan's decision.

## Alternatives considered
- Assert the ids in `tests/mcp_servers/shell/test_shell_health_posture.py` only: rejected, because the plan names this module as the pinned inventory, and the shell posture pin (plan row 19) asserts the readiness surface, not the inventory.
- Assert an exact inventory: rejected, because the contract permits extra checks, so an exact assertion would fail for a check the contract allows.

## Implementation
### Target file
`tests/shared/test_security_posture_contract.py`
### Procedure
1. Add `server.sandbox_contract`, `server.sandbox_option_support`, `server.sandbox_version_policy`, and `server.capability_support` to the expected shell inventory, in the emission order after `server.resource_limits` (AC-3).
2. Keep `test_server_keys_cover_the_agent_mcp_keys` (`tests/shared/test_security_posture_contract.py:343`) passing unchanged.
3. Assert that a ready posture proves every required id, so no prerequisite code appears in a ready body (AC-2).

### Method
Inventory update in an existing module; no marker, no baseline entry, no fixture change.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 3; the shell-side readiness pin is plan row 19 and carries its own document.

## Compatibility considerations
- Depends on plan row 3 landing in plan order; the inventory fails until the ids exist.
- `tests/mcp_servers/shell/test_shell_health_posture.py` (plan row 19) asserts the same ids through the shell posture surface, so the two pins must read one mapping.
- Other servers' inventories are unchanged.

## Security considerations
- Ids carry no value, path, or user name, so the inventory assertion cannot expose an operational detail (AC-5).

## Rollback considerations
N/A: restore the shell inventory to the four existing ids; no production behavior changes from this row.

## Validation plan
- `uv run ruff check tests/shared/test_security_posture_contract.py`, `uv run mypy tests/shared/test_security_posture_contract.py`.
- `uv run pytest tests/shared/test_security_posture_contract.py -q` (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).

## Completion criteria
- The shell inventory contains the four new ids after `server.resource_limits`, in emission order (AC-3).
- A ready posture proves every required id and carries no prerequisite code (AC-2).

## Out of Scope
- The published ids themselves (plan row 3) and the checks that emit them (plan row 5).
- The readiness derivation (plan row 2) and the shell posture pin (plan row 19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan row 3. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Closed-vocabulary unit: validation runs with plan rows 20 and 21. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Codes are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-005
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/shared/test_security_posture_contract.py`
