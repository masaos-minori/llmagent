## Goal
List the five Notes-only paths in the Implementation References (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `## Implementation References` bullet list.

## Assumptions
- The list ends with a `Tests —` bullet listing three test files.

- All reported paths exist (checked with `ls` at plan time); the warnings come from `uv run python tools/check_adr_structure.py`.

## Design decisions
- Add one bullet for `scripts/shared/tool_catalog.py` and extend the Tests bullet.

## Alternatives considered
- Removing the paths from Implementation Notes: rejected in the Plan Design (loses the pointers of the Notes sentences).

## Implementation
### Target file
`docs/10_adr/adr_02_01_002_platform-config-isolation.md`

### Procedure
- Before the `- Tests — ...` bullet add `- `scripts/shared/tool_catalog.py` — the catalog reader named in the Exceptions entry for the catalog`.
- Extend the Tests bullet with `tests/agent/test_mcp_health_posture.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/test_http_lifecycle_health_check.py`, and `tests/agent/test_startup_mcp_starter.py`.

### Method
- Use Edit anchored on the Tests bullet; read it first.

### Details
- Run `uv run python tools/check_adr_structure.py`; the five ADR-002 warnings must be gone.

## Compatibility considerations
- Documentation only; only the Implementation References bullets change.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`

## Completion criteria
- No ADR-002 drift warning remains.

## Out of Scope
- Implementation Notes.

- Decision Details, Invariants, Approval Records, and the Implementation Notes text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-122335_adrimp003_adr-notes-drift-warnings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122814_adrimp003_adr-notes-drift-warnings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-125532
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
