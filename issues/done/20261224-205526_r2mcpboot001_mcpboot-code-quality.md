# Refactor MCP server startup: long functions, idiom, and error handling

## Priority
Low

## Summary
Refactor MCP server startup without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/mcp_launcher.py`: 96 C901, 96 PLR0912
- `scripts/mcp_servers/server.py`: 312 C901, 312 (run_http, 125 lines)

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/mcp_servers/file/delete_models.py`: 69 PTH117
- `scripts/mcp_servers/git/git_models.py`: 90 PTH110
- `scripts/mcp_servers/server.py`: 498 SIM102

Magic numbers to name:
- `scripts/mcp_launcher.py`: 208 PLR2004
- `scripts/mcp_servers/cicd/cicd_models.py`: 166 PLR2004

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/mcp_launcher.py`
- `scripts/mcp_servers/cicd/cicd_models.py`
- `scripts/mcp_servers/file/delete_models.py`
- `scripts/mcp_servers/git/git_models.py`
- `scripts/mcp_servers/server.py`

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
- **Generated at**: 20261224-205526
- **Related target files**: `scripts/mcp_launcher.py`, `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/file/delete_models.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/server.py`
