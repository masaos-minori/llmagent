## Goal

Prove INV-23 for each store's owning reporting path: no capacity-critical store is reported as normally available (REQ-010, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/integration/test_capacity_policy_invariant.py` (new).
- This row is a test target in its own right, not a companion, because no Plan row names it as its test file.

## Assumptions
- The test supplies thresholds explicitly, so it does not encode the unconfirmed numeric values (UNK-01); a test that pinned the shipped defaults would assert an unconfirmed decision.
- The reporting paths are the ones the Plan assigns: the Agent's own readiness for `session.sqlite` and `workflow.sqlite`, the health bodies for `rag.sqlite` and `mdq.sqlite`, and the report-only status for `mcp_dedup.sqlite`.

## Design decisions
- One case per store path, so a failure names the path that reports availability for a critical store, which is what the ADR index row cites as evidence.
- The dedup case asserts the report-only path cannot pair a critical level with a claim of normal availability; it does not assert gating, since D-6 keeps dedup report-only.

## Alternatives considered
- One combined case for all stores — rejected: the invariant is per store and per owning reporting path, so a single case cannot name which path failed.

## Implementation
### Target file
`tests/integration/test_capacity_policy_invariant.py` (new)
### Procedure
- Create the test with one case per store's owning reporting path.
- Feed each path a critical level from explicitly supplied thresholds and assert the reported availability is not normal.
### Method
- Reuse the integration style of the existing tests in this directory: build the paths through the public entry points rather than through private helpers.
- The ADR index row (Plan row 51) cites this file as the CI evidence, so the test must run in the CI job.
### Details
- A store with no configured thresholds is out of the invariant: it assigns no level, so no path may report a level for it.

## Compatibility considerations
- New file; no existing test changes. The registry `__init__.py` and `conftest.py` in this directory already apply.

## Security considerations
- N/A: tests only; no runtime behavior.

## Rollback considerations
- N/A: revert the commit. The ADR row and the generated manifest must be reverted with it, since the evidence citation lives there.

## Validation plan
- `uv run pytest tests/integration/test_capacity_policy_invariant.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- Every store's owning reporting path reports a critical store as degraded rather than normally available, and the test is the cited CI evidence for INV-23 (AC-3, AC-5).

## Out of Scope
- The ADR index row, the generated coverage manifest, and the readiness implementations.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1, 18, 36, 37, 38, 39 |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Evidence citation is Plan row 51 |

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
- **Requirement ID**: `REQ-010`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `tests/integration/test_capacity_policy_invariant.py`
