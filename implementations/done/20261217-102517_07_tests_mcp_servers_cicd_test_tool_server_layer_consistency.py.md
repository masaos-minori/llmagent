## Goal

- Retarget the function-local aggregator import in `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` (`:124`, inside `_cicd_dispatch()`) to the `cicd_service_business` leaf module.

## Scope
**Release unit**: N/A: not part of a release unit

- Replace the function-local `from mcp_servers.cicd.cicd_service import CiCdService` line with `from mcp_servers.cicd.cicd_service_business import CiCdService`.

## Assumptions

- Anchor: the function-local import token `cicd_service import CiCdService` (unique; `cicd_service_business` lines elsewhere in the file use a different module name).
- The test builds the cicd dispatch table through the import being removed, so it is the first-failure detector if the retarget is wrong (Plan Tests).

## Design decisions

- Match the leaf-import pattern of `_github_dispatch()` at `:133-136` in the same file (frozen plan Implementation Intent item 2).

## Alternatives considered

- N/A: single-line re-point prescribed by the frozen plan.

## Implementation
### Target file
`tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`

### Procedure
1. Replace the function-local import line inside `_cicd_dispatch()` with the leaf import.
2. Run `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` — green.

### Method
- One-line edit; every test body and assertion byte-unchanged.

### Details

- The file is registered at `registry/manifests/invariant_coverage.yaml:114` by file name; the name does not change, so the registry entry is unaffected (REQ-002).
- Runs together with row 06 in Plan Phase 1 (133-test pair).

## Compatibility considerations

- REQ-006: `CiCdService` is the same class object from its owner; the dispatch-table comparison semantics are unchanged.

## Security considerations

- N/A: import re-point only.

## Rollback considerations

- Revert restores the aggregator import; must land before the module deletion (row 01).

## Validation plan

- `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` explicit run → green (REQ-002).
- `rg -n "cicd_service import" tests` → no match after this row and row 06 (REQ-001 acceptance grep).
- `uv run ruff check scripts tests` clean (REQ-007).

## Completion criteria

- Leaf import in place, test green with unchanged count, no body edits (REQ-002, REQ-006).

## Out of Scope

- Any change to the invariant checks this test performs; registry manifest edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | one-line import re-point |
| 2 | Add or update tests per Validation plan | Completed | — | 20261217-105511 | no new tests |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261217-111152 | batch gates: pair 133, cicd 375, check_docstrings 251 grandfathered, lint-imports 10 kept, ruff/mypy/size clean, full suite 19840 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation Impact: N/A |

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
- **Requirement ID**: REQ-002, REQ-006
- **Source issue**: `issues/20261214-174017_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102517
- **Related target files**: `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`
