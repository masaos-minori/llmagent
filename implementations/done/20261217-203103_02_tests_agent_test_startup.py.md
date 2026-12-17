## Goal

Add one test to `tests/agent/test_startup.py` asserting the new `MCPServer.mcp_tools` base-class default:
`"mcp_tools" in vars(MCPServer)` and `MCPServer.mcp_tools == []` (mcpsrvrev012 REQ-006, and the
Plan Design decision 4 coverage closure).

## Scope
**Release unit**: server.py + test_startup.py

Commit the two Scope paths of this Plan in one commit (Plan `## Release units`): the test asserts
the default added by the sibling `server.py` edit in the same commit. This document covers the test
file; `scripts/mcp_servers/server.py` is covered by this Plan's sibling procedure document (document
seq 02 here).

- In scope (this document): one new test class appended to `tests/agent/test_startup.py`.
- Out of this document: the 17 existing tests in `tests/agent/test_startup.py`, and the `server.py` edit itself.

## Assumptions

- `tests/agent/test_startup.py` is 427 lines with 17 tests collected at revalidation HEAD `ea163c7ab` (Plan Background);
  the file already imports pytest and builds `MCPServer` subclasses inside tests
  (`TestMCPServerFalsyOwnConfigFile` at `:341`), so no new import or fixture is needed.
- The new test reads the base class directly (`vars(MCPServer)`, `MCPServer.mcp_tools`), not a
  subclass — it fails against the current annotation-only declaration (runtime `AttributeError`,
  Plan Background) and passes only once the sibling document's default lands.

## Design decisions

- Registry check plus value check (Plan Tests): `"mcp_tools" in vars(MCPServer)` pins the existence
  of the inherited default (an annotation-only declaration passes neither assertion), and
  `MCPServer.mcp_tools == []` pins the empty-input contract the fail-safe consumers rely on
  (Plan Out-of-Scope consumers' empty-input fail-safes).
- Plain test class (no marker): `tests/agent/test_startup.py` is a file row (no count) in
  `tools/test_taxonomy_baseline.txt:133`, so adding a test moves no baseline row (Plan Background).

## Alternatives considered

- Asserting via a minimal subclass like the neighboring fail-closed test: rejected — a subclass
  always sets `mcp_tools`, so it cannot prove the base default exists (Plan Validation quality
  analysis).
- Extending an existing test function instead of adding one: rejected — the Plan's Testing
  Expectations name one new assertion pair as its own test, keeping AC-5's mutation check scoped to
  a single test.

## Implementation
### Target file
`tests/agent/test_startup.py`
### Procedure
1. Append one test class `TestMCPServerMcpToolsDefault` (new) (module level, near the other
   `MCPServer` tests) with one test method whose docstring names mcpsrvrev012 and asserts
   `"mcp_tools" in vars(MCPServer)` and `MCPServer.mcp_tools == []` (REQ-006).
2. Change nothing else in `tests/agent/test_startup.py`. Sweep: `uv run pytest tests/agent/test_startup.py -q` collects 18 (17 + 1) and all
   pass with the sibling `server.py` edit present (AC-3).
### Method
One appended test class; no changes to the 17 existing tests, fixtures, or imports.
### Details

- The test closes the plan-recorded zero-coverage gap on the base attribute: today
  `MCPServer.mcp_tools` raises `AttributeError`, so this test fails against the pre-change tree by
  design (Plan Validation quality analysis).
- AC-5 mutation check (run during implementation, then reverted): temporarily delete `= []` from
  `server.py`, confirm this test fails, revert, confirm it passes again.

## Compatibility considerations

- `tools/test_taxonomy_baseline.txt:133` registers `tests/agent/test_startup.py` as a file row (no count): the added test
  requires no baseline change (AC-4, REQ-005).
- No runtime code depends on the test; the only cross-file dependency is that it passes only with
  the sibling `server.py` default present (Plan Release units).

## Security considerations

- N/A: test-only change; the auth and startup posture behaviors it sits beside are pinned elsewhere
  (Plan Operational dependency inspection).

## Rollback considerations

- N/A: revert the single 012 commit; reverting only this file would break the release unit (the
  default would ship unpinned) by design (Plan Release units).

## Validation plan

- Scoped, after both release-unit files are edited in the working tree:
  `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py -q` (18 + 5 collected,
  all pass); `uv run ruff check tests/agent/test_startup.py` clean; the AC-5 mutation check described above (AC-3, AC-5).
- Batch gates at end of the release unit (run once for the unit): `uv run pytest tests/mcp_servers
  -k "posture or startup or reconcil or retry or preview"` (412 collected), `uv run pytest
  tests/mcp_servers`, the full marker-filtered suite, and `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- `tests/agent/test_startup.py` contains the new test class, collects 18 tests, and passes with the sibling `server.py`
  edit present (REQ-006, AC-3).
- The test fails against a tree with the `= []` default removed and passes again after revert
  (AC-5).

## Out of Scope

- `scripts/mcp_servers/server.py` (this Plan's sibling procedure document).
- The 17 existing tests in `tests/agent/test_startup.py` and every other test file (Plan Tests: none removed or
  rewritten).
- Any test-taxonomy or baseline edit (file row, no count) and any doc edit (Plan Documentation
  Impact).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-212441 | 20261217-212441 | Appended TestMCPServerMcpToolsDefault asserting vars containment and the empty-list default, 18 collected in test_startup.py |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this document is the test change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-212441 | 20261217-212441 | Scoped validation 2026-12-17: 18 + 5 pass, AC-5 mutation check confirmed the new test fails without the default and passes after revert, ruff clean |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-006
- **Source issue**: `issues/20261214-174012_mcpsrvrev012_declare-mcp-tools-attribute.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-084210_mcpsrvrev012_declare-mcp-tools-attribute.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-203103
- **Related target files**: `tests/agent/test_startup.py`
