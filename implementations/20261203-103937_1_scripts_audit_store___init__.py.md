## Goal
- Make `scripts/audit_store/` an importable package through a marker file that imports nothing, so the layer contract for the new leaf package holds before any module exists (REQ-010, the package-layer rule; AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The package `audit_store` (new) and its directory do not exist yet; this procedure creates them as part of the same commit.
- Package-marker style follows the existing markers: `scripts/eventbus/__init__.py`, `scripts/db/__init__.py`, `scripts/shared/__init__.py` are single-docstring files with no imports.

## Design decisions
- Docstring only, zero import statements: the contract in procedure 11 forbids imports from `agent`, `mcp_servers`, `rag`, and `db`, and a marker with no imports cannot violate it.

## Alternatives considered
- N/A: single-file package marker, no design choice.

## Implementation
### Target file
`scripts/audit_store/__init__.py` (new)

### Procedure
- Create the file as a package marker: one module docstring naming the package role (event contract, canonical DDL, store identity, append-only store), no import statements.

### Method
- Follow the existing marker shape (`scripts/eventbus/__init__.py`: `"""scripts/audit_store/__init__.py — {role summary}"""`), written in English, within the repository line-length limit.

### Details
- No `__all__`, no re-exports: later procedures (2-5) own the modules, and re-exporting from `__init__.py` would create a circular import surface.

## Compatibility considerations
- No existing consumer can import the package before procedures 2-5 add modules; the package appears in `lint-imports` only after procedure 11 adds it to the `.importlinter` root packages.

## Security considerations
- N/A: marker file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `PYTHONPATH=scripts uv run lint-imports` passes once the contract from procedure 11 exists.
- `uv run pytest tests/audit_store/test_package_contract.py -q` (created by procedure 10) asserts no import from `agent`, `mcp_servers`, `rag`, `db`.

## Completion criteria
- The package is importable, `lint-imports` reports the audit contract KEPT, and the package-contract test passes.

## Out of Scope
- Any module inside the package (procedures 2-5); the `.importlinter` contract itself (procedure 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the package directory and marker file | Pending | — | — | |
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
- **Requirement ID**: REQ-010 (package layer contract)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `scripts/audit_store/__init__.py`
