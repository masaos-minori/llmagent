## Goal
- Add the package-contract test that names the declared audit contract: the package imports nothing from `agent`, `mcp_servers`, `rag`, or `db`, and the test reads the contract from `.importlinter` rather than restating it (REQ-010 layer contract, REQ-013 test coverage; AC-8, AC-11).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The repository keeps a test that names the declared contract, per the Plan's row; the closest existing pattern is the AST-based boundary test `tests/mcp_servers/mdq/test_mdq_rag_boundary.py`, which decides from the parsed tree so comment text cannot produce a violation.
- The test runs after procedures 2-5 create modules; with only the marker (procedure 1) it asserts on an empty package.

## Design decisions
- Read the `.importlinter` root packages and the audit contract from `.importlinter` at test time, so the test fails when the contract is removed or narrowed; do not duplicate the forbidden-module list in the test.
- Scan import statements through `ast` over `scripts/audit_store/`, consistent with the existing boundary-test style.

## Alternatives considered
- Shelling out to `lint-imports` inside the test: rejected, CI already runs it separately (AC-8), and a subprocess test would not name the declared contract as the Plan's row requires.

## Implementation
### Target file
`tests/audit_store/test_package_contract.py` (new)

### Procedure
- Create the test: parse `.importlinter`, locate the contract whose `source_modules` is `audit_store`, and assert the forbidden modules are exactly `agent`, `mcp_servers`, `rag`, `db`.
- Parse each module in `scripts/audit_store/` with `ast` and assert no top-level import resolves into a forbidden package.

### Method
- Use the `tests/` conventions: module docstring naming the source plan, deterministic paths from the repo root, no production paths.

### Details
- The test is a `contract` test in the taxonomy gate (Plan Tests section).

## Compatibility considerations
- No existing test reads `.importlinter`; adding this one does not change any current assertion.

## Security considerations
- N/A: test only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_package_contract.py -q` passes (AC-8, AC-11).

## Completion criteria
- The test names the declared contract and fails if the package imports a forbidden package or the `.importlinter` contract is removed.

## Out of Scope
- The `.importlinter` contract itself (procedure 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tests/audit_store/test_package_contract.py` per Procedure/Method | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: REQ-010, REQ-013 (declared-contract test)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `tests/audit_store/test_package_contract.py`
