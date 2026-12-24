## Goal
Name the stores outside the Agent runtime's persistence domains without the ambiguous `these four domains` (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Line 38, the clause `the full store inventory, including the stores outside these four domains`.

## Assumptions
- The four are the Agent runtime's persistence domains named earlier in the same sentence.

- Option (a) of the issue is the working choice: `platform database` stays the four stores with a path key (db_08 line 97 states the audit store has none) and `platform domain` (five, ADR-008) is a different term.

## Design decisions
- Reference the four persistence domains by name.

## Alternatives considered
- Redefining `platform database` to include the audit store (option b): rejected in the Plan Design (edits ADR-008 and five documents for no stated need).

## Implementation
### Target file
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`

### Procedure
- Replace `including the stores outside these four domains,` by `including the stores outside the four persistence domains named above,`.

### Method
- Use Edit; the phrase occurs once.

### Details
- Keep the preceding sentence that defines `platform database`.

## Compatibility considerations
- Documentation only. Both defined terms stay as they are; only phrases that mix them change.

## Security considerations
N/A: documentation only; no approval text is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n -i "outside (the|these) four domains" docs` (expect no hit)
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The clause no longer implies the platform-domain count.

## Out of Scope
- The rest of the paragraph.

- The definitions of `platform database` and `platform domain`, ADR-008 text, configuration keys, store counts, and the five-versus-six per-store attribute count.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-115435 | 20261224-115435 | Documentation edits applied; ADR checkers and validation gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261224-115435 | 20261224-115435 | Documentation edits applied; ADR checkers and validation gates pass |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-113003_adrfu002_platform-database-term.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114058_adrfu002_platform-database-term.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115151
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
