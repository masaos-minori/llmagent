## Goal
Define the package public API so consumers import the package, not its internal modules (REQ-002, REQ-003;
Decision D1: the package boundary is the import contract).

## Scope
- New file exposing only the public API: the snapshot types from row 7, the candidate-build and swap entry
  point from row 9, the selection entry point from row 11, the framing entry point from row 12, and the
  aggregate counters read by rows 14 to 16.
- No logic in this module: re-exports only.
**Release unit**: N/A: not part of a release unit

## Assumptions
- Consumers (rows 10, 13, 14, 15, 16, 26) import `agent.repository_context` only; internal module names
  are not part of the contract.
- The package sits inside the `agent` root package, so no new `lint-imports` contract is needed; the
  existing `agent-no-mdq` contract keeps the package from importing `mcp_servers`.

## Design decisions
- The public API is the three verbs Decision D1 names: snapshot access, selection, and aggregate counters.
  Nothing else is re-exported, so a consumer cannot reach a selector result without the framing boundary.
- Re-export list is explicit (named imports), not `import *`, so the boundary is readable and the stale
  reference check can resolve it.

## Alternatives considered
- Importing internal modules directly from command handlers. Rejected by Decision D1: the framing and
  secret rules are content rules that must stay inside the package.

## Implementation
### Target file
`scripts/agent/repository_context/__init__.py` (new)

### Procedure
1. Re-export `SnapshotSourceEntry`, `SnapshotSection`, `RepositoryContextSnapshot` (row 7).
2. Re-export the candidate-build and atomic-swap entry point (row 9).
3. Re-export the selection entry point (row 11) and the framing entry point (row 12).
4. Re-export the aggregate counters accessor (row 7 snapshot field access, exposed as the package's
   diagnostics surface).

### Method
- Keep the file as a pure re-export surface with a module docstring stating the boundary rule; no
  function is defined here.

### Details
- Import direction: this module imports only within the package and `shared`; it must not import
  `agent.commands` (Decision D1, no cycle).

## Compatibility considerations
- Additive; no existing module imports this package before Phase 2.

## Security considerations
- The re-export surface does not expose content printing; consumers read counters through the snapshot
  (`skills/DESIGN.md` No secrets in output).

## Rollback considerations
Remove the file; the package has no persisted state.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_loader.py -v` — the public-API import boundary is
  asserted in the loader test module (row 21, Validation plan row 3).
- `PYTHONPATH=scripts uv run lint-imports` — 9 contracts kept, 0 broken (Validation plan row 6).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- The package exports only the named public API; no consumer imports an internal module.

## Out of Scope
- Loader, selector, and framing behavior (rows 9, 11, 12).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the package docstring and the explicit re-export block | Pending | — | — | — |
| 2 | Tests: asserted through row 21 (`tests/agent/repository_context/test_loader.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/repository_context/__init__.py`
