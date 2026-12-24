# Refactor scripts/audit_store: long functions, idiom, and error handling

## Priority
Low

## Summary
Refactor scripts/audit_store without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/audit_store/maintenance_protocol.py`: 212 C901, 212 PLR0912
- `scripts/audit_store/maintenance_restore.py`: 73 C901
- `scripts/audit_store/writer_config.py`: 169 (load_writer_config, 110 lines)

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/audit_store/identity.py`: 203 PTH105
- `scripts/audit_store/maintenance_backup.py`: 102 PTH103, 103 PTH101, 275 PTH101
- `scripts/audit_store/maintenance_export.py`: 120 PTH103, 122 PTH101
- `scripts/audit_store/maintenance_restore.py`: 177 PTH104, 183 PTH105, 199 PTH105
- `scripts/audit_store/socket_writer.py`: 69 SIM105
- `scripts/audit_store/writer_main.py`: 97 PTH110, 101 PTH108, 156 PTH108
- `scripts/audit_store/writer_server.py`: 110 PTH110, 315 PTH101, 319 PTH101, 353 PTH108

Magic numbers to name:
- `scripts/audit_store/identity.py`: 88 PLR2004
- `scripts/audit_store/socket_writer.py`: 131 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/audit_store/ipc_protocol.py`: 96 ANN401
- `scripts/audit_store/maintenance_protocol.py`: 212 ANN401
- `scripts/audit_store/writer_config.py`: 129 ANN401, 135 ANN401, 160 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/audit_store/identity.py`
- `scripts/audit_store/ipc_protocol.py`
- `scripts/audit_store/maintenance_backup.py`
- `scripts/audit_store/maintenance_export.py`
- `scripts/audit_store/maintenance_protocol.py`
- `scripts/audit_store/maintenance_restore.py`
- `scripts/audit_store/socket_writer.py`
- `scripts/audit_store/writer_config.py`
- `scripts/audit_store/writer_main.py`
- `scripts/audit_store/writer_server.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205528
- **Related target files**: `scripts/audit_store/identity.py`, `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/maintenance_backup.py`, `scripts/audit_store/maintenance_export.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_restore.py`, `scripts/audit_store/socket_writer.py`, `scripts/audit_store/writer_config.py`, `scripts/audit_store/writer_main.py`, `scripts/audit_store/writer_server.py`
