## Goal
List the Notes-only path in the Implementation References (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `## Implementation References` bullet list.

## Assumptions
- `scripts/eventbus/db_tools.py` is already listed.

- All reported paths exist (checked with `ls` at plan time); the warnings come from `uv run python tools/check_adr_structure.py`.

## Design decisions
- Add one bullet next to the EventBus tools bullet.

## Alternatives considered
- Removing the paths from Implementation Notes: rejected in the Plan Design (loses the pointers of the Notes sentences).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Procedure
- After the bullet `` `scripts/eventbus/db_tools.py` (EventBus-owned create, rotate, verify) `` add `- `scripts/eventbus/db_conn.py` (`open_db()`, the EventBus connection opener)`.

### Method
- Use Edit anchored on that bullet.

### Details
- Run the structure checker; the ADR-008 warning must be gone.

## Compatibility considerations
- Documentation only; only the Implementation References bullets change.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`

## Completion criteria
- No ADR-008 drift warning remains.

## Out of Scope
- Verification, Approval Record, and Notes.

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
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
