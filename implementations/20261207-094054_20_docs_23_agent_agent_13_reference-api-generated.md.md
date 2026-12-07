## Goal
Regenerate the generated Agent API reference so it no longer lists the removed duplicate `AuditUnavailableError` (REQ-002, REQ-006). Documentation-only, produced by the generator.

## Scope
**Release unit**: N/A: not part of a release unit
One generated document; never edited by hand.

## Assumptions
- The reference row for the class comes from the docstrings of `scripts/agent/tool_exceptions.py`; it disappears when the class is removed by the first procedure of this Plan, which MUST be applied first.
- `uv run python tools/generate_reference_table.py --check` reported no drift before the change (Plan Step 3), so any diff after regeneration comes from this Plan's code rows.

## Design decisions
- Fix a defect in generated output only by running the generator; do not hand-edit generated blocks (`skills/DESIGN.md`).

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`
### Procedure
1. After the `scripts/agent/tool_exceptions.py` procedure is applied, run `uv run python tools/generate_reference_table.py`.
2. Confirm `git diff` for `docs/23_agent/agent_13_reference-api-generated.md` shows only the removal of the `AuditUnavailableError` row (and any row whose docstring this Plan's other code rows changed).
3. Run `uv run python tools/generate_reference_table.py --check` and confirm no drift.

### Method
Run the generator; commit its output. No manual edit.

### Details
- If the generator also rewrites other generated documents because of this Plan's code rows, those diffs are expected fallout of the same change and are reported, not reverted.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` reports no drift.
- `uv run python tools/check_docs_structure.py docs/23_agent/agent_13_reference-api-generated.md`.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The reference no longer lists the removed class and the generator check is clean (REQ-002, REQ-006).
- No hand edit was made (REQ-002).

## Out of Scope
- Any change to the generator or to other generated references not affected by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Pending | — | — |  |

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
- **Requirement ID**: REQ-002 (regenerated reference after the duplicate exception is removed) and REQ-006 (generated-reference check is clean)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
