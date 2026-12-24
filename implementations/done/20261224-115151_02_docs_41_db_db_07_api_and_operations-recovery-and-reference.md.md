## Goal
Stop using `four domains` for the stores outside the platform domains (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Line 170, the drill coverage sentence.

## Assumptions
- The stores named there, `mdq.sqlite` and `mcp_dedup.sqlite`, are the stores outside the platform domains of ADR-008.

- Option (a) of the issue is the working choice: `platform database` stays the four stores with a path key (db_08 line 97 states the audit store has none) and `platform domain` (five, ADR-008) is a different term.

## Design decisions
- Use ADR-008's term; keep the list of stores.

## Alternatives considered
- Redefining `platform database` to include the audit store (option b): rejected in the Plan Design (edits ADR-008 and five documents for no stated need).

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure
- Replace `the stores outside the four domains (` by `the stores outside the platform domains (`.

### Method
- Use Edit; the phrase occurs once on line 170.

### Details
- Keep `eventbus.sqlite, the fourth platform database,` unchanged; it uses the db_08 term.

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
- The phrase names the platform domains.

## Out of Scope
- The rest of the drill coverage sentence.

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
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
