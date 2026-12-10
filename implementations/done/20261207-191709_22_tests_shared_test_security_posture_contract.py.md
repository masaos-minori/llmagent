## Goal
Update the shell check-id inventory for the prerequisite ids this Plan publishes, so the pinned inventory matches the ids the startup gate emits (REQ-005, AC-2).

## Scope
**Release unit**: closed vocabulary

The pinned inventory for `REQUIRED_CHECK_IDS`. The change is the expected inventory for the shell entry; no gate semantics change.

## Assumptions
- The pin is the `REQUIRED_CHECK_IDS` inventory test in `tests/shared/test_security_posture_contract.py` (`TestRequiredCheckIds`), parametrized over every server key; the shell entry gains the four ids plan row 3 publishes.
- Adversarial verification against the current source, recorded 2026-12-10: the pin compares `REQUIRED_CHECK_IDS[server_key]` against `COMMON_CHECK_IDS + SERVER_CHECK_IDS[server_key]`, where `SERVER_CHECK_IDS` is a mirror table the test module owns, so the pin is an exact ordered comparison against the mirror rather than a presence check. The assumption that extra checks are allowed therefore cannot be asserted by this pin as it stands; the row updates the mirror with the four ids and asserts presence through the mapping, which is the assertion that keeps the mirror reading the contract. The pin fails at the current revision because the contract's shell entry already carries the four ids, which is the state plan row 3 landed.
- Finding recorded 2026-12-10: the contract declares constants only for the three common ids, so the four new ids have no constant to reference in `scripts/shared/security/posture_contract.py`; the constants exist in `scripts/mcp_servers/shell/shell_service_static_helpers.py` (plan row 5). The mirror therefore keeps the ids as names, and the mapping `PREREQUISITE_NAME_BY_CHECK_ID` (plan row 2) is what the test reads to decide which prerequisite each id reports.
- `tests/shared` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Finding recorded 2026-12-10: this module has one pre-existing mypy error on an unchanged line (`Value of type "object" is not indexable`, line 189), outside mypy's CI-covered set (`pyproject.toml` `files = ["scripts/", "tests/eventbus", "tools"]`). The fix is not this row's scope; the added lines are mypy-clean on their own.
- The order the inventory asserts is the emission order `scripts/shared/security/posture_contract.py` documents: the common checks, then the server's own checks. Adversarial verification against the current source, recorded 2026-12-10: the contract's shell entry places the four new ids after `server.execution_identity`, at the end, so the mirror gains them at the end rather than after `server.resource_limits`; this is the append order recorded for procedures 3 and 5.
- Baseline at the current revision: `uv run pytest tests/shared/test_security_posture_contract.py -q` fails only on the shell inventory pin (59 passed, 1 failed) because plan row 3 landed before this row. The module has 23 test functions and 60 collected cases before the row, and 25 functions with 62 collected cases after it.
- Extra checks are allowed by the contract, so the assertion is that the required ids are present, not that the inventory is exactly the required list.

## Design decisions
- The mirror table stays the test's own record of each server row, because the pin's purpose is that a change to the contract table is a decision; what the row adds is that the prerequisite an id reports is read through `PREREQUISITE_NAME_BY_CHECK_ID`, so the module does not hold a second definition of the mapping.
- Decision recorded 2026-12-10: the mapping cases are a standalone class in the same module rather than a method of the parametrized inventory class, because the inventory class's methods are parametrized over every server key and a case that names the shell entry cannot take the parametrized argument. Two cases: one asserts the mapping the four ids carry, one asserts the ready derivation's proof and the absence of a code.
- Keep the `SERVER_CHECK_IDS` key-coverage comparison case unchanged, because the Agent-side key coverage is not this Plan's decision.

## Alternatives considered
- Assert the ids in `tests/mcp_servers/shell/test_shell_health_posture.py` only: rejected, because the plan names this module as the pinned inventory, and the shell posture pin (plan row 19) asserts the readiness surface, not the inventory.
- Assert an exact inventory: rejected, because the contract permits extra checks, so an exact assertion would fail for a check the contract allows.

## Implementation
### Target file
`tests/shared/test_security_posture_contract.py`
### Procedure
1. Add `server.sandbox_contract`, `server.sandbox_option_support`, `server.sandbox_version_policy`, and `server.capability_support` to the expected shell inventory in the mirror table, at the end of the shell entry, which is the order the contract's shell entry carries them (AC-3).
2. Keep `test_server_keys_cover_the_agent_mcp_keys` (`tests/shared/test_security_posture_contract.py:361`) passing unchanged.
3. Add the case that the derivation proves every prerequisite a required shell id maps to, read through `PREREQUISITE_NAME_BY_CHECK_ID` and `prerequisites_by_name()` (`scripts/shared/mcp_health_contract.py`), so a ready derivation carries no prerequisite code (AC-2). The case asserts the mapping the contract owns, not a restated id-to-prerequisite list.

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
- The shell inventory mirror contains the four new ids at the end of the shell entry, in the order the contract's shell entry carries them (AC-3).
- A ready posture proves every required id and carries no prerequisite code (AC-2).

## Out of Scope
- The published ids themselves (plan row 3) and the checks that emit them (plan row 5).
- The readiness derivation (plan row 2) and the shell posture pin (plan row 19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan row 3. Files: tests/shared/test_security_posture_contract.py. Mirror shell entry gains the four ids at the end, which is the order the contract carries them (assumption corrected from after server.resource_limits). The pin compares the contract table against the mirror, so the mirror update is the pin; presence is asserted through PREREQUISITE_NAME_BY_CHECK_ID in a standalone class because the inventory class methods are parametrized over server keys. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 3. Test row for plan row 3: 62 collected cases (60 before the row), including the two mapping cases that read the contract mapping and the grouping helper. test_server_keys_cover_the_agent_mcp_keys passes unchanged. No marker, no baseline entry, no fixture change. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Closed-vocabulary unit: validation runs with plan rows 20 and 21. . Targeted run: 62 passed. ruff format/check pass, mypy reports only the pre-existing error on the unchanged line 189 (recorded as a finding), check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Codes are enumerated by plan row 31. N/A: no documentation row matched the scope of this procedure; codes are enumerated by plan row 31 with its own procedure document. |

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
