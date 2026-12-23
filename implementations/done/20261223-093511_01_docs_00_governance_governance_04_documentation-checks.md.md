## Goal
- Implement REQ-001 and REQ-002: state dated, revision-anchored trigger-set counts.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_04_documentation-checks.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`
### Procedure
- Measure at the current HEAD with the definitions below, then update the `**Trigger set versus scan set:**` paragraph.
### Method
- Edit in place.
### Details
- Regex = the `files:` value of hook `check-compat-shims` in `.pre-commit-config.yaml`; matched over `git ls-tree -r --name-only HEAD`. Scanned = `.py` or `.md`, excluding `.md` under a `done/` directory. Scan set = scanned files under `scripts/`, `docs/`, `tests/`, `tools/`. Never triggered = scan set minus regex matches.
- State the measurement date and `git rev-parse --short=9 HEAD`. Keep the conclusion that the hook's set is the narrower one.
- At `68b9941d0` the values are: regex 1,477; hook-scanned 1,476; scan set 1,644; never triggered 168 (166 `tools/*.py`, `scripts/eventbus/README.md`, `tools/TOOL_DESCRIPTIONS.md`). Re-measure; do not copy them.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- Re-running the measurement at the named revision gives the stated counts.

## Out of Scope
- The hook regex, the scan set, and the dated percentages above the paragraph.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-003418_gov004_trigger-set-count-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072924_gov004_trigger-set-count-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093511
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
