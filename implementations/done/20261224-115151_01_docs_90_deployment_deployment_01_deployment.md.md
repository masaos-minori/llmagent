## Goal
Cite the ADR-008 heading that exists (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Line 327, the parenthesis citing `Stores Outside the Four Platform Domains`.

## Assumptions
- The ADR-008 heading is `### Stores Outside the Platform Domains` (line 147).

- Option (a) of the issue is the working choice: `platform database` stays the four stores with a path key (db_08 line 97 states the audit store has none) and `platform domain` (five, ADR-008) is a different term.

## Design decisions
- Change only the quoted heading text.

## Alternatives considered
- Redefining `platform database` to include the audit store (option b): rejected in the Plan Design (edits ADR-008 and five documents for no stated need).

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure
- Replace `Stores Outside the Four Platform Domains` by `Stores Outside the Platform Domains`.

### Method
- Use Edit; the phrase occurs once in the file.

### Details
- Run `rg -n "Four Platform Domains" docs`; expect no hit. Leave `outside the four platform databases in the scope` untouched (it uses the db_08 term correctly).

## Compatibility considerations
- Documentation only. Both defined terms stay as they are; only phrases that mix them change.

## Security considerations
N/A: documentation only; no approval text is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The cited heading exists in ADR-008.

## Out of Scope
- The `five per-store attributes` phrase on the same line.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-113003_adrfu002_platform-database-term.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114058_adrfu002_platform-database-term.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115151
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
