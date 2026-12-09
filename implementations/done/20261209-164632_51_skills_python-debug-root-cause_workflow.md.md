## Goal
Remove the retired `audit.log` item from the log list without growing the file (`REQ-009`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 7. The skill-size ceiling for this file is 30767 B and the headroom was 15 B (`tools/check_skill_size.py --headroom`), so the edit must shrink the text.
- This edit corrects a pointer to a file that no longer exists; it is a procedure-text correction of the skill (`routing.md` Documentation row exception), not a code-behavior document, so it does not route through `python-documentation`.

## Design decisions
- Delete only the list item `` `audit.log` (turn-level events, JSON-lines), `` so the sentence lists the per-service MCP logs and the ingestion logs.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`skills/python-debug-root-cause/workflow.md`

### Procedure
1. Edit the sentence at line 109 (plan time) from ``: `audit.log` (turn-level events, JSON-lines), the per-service MCP logs`` to ``: the per-service MCP logs``.

### Method
- Keep the line wrapping valid Markdown; the replacement is shorter than the original.

### Details
- `rg -n -i "audit\.log" skills` prints nothing afterwards (AC-9).

## Compatibility considerations
Skill text only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py`
- `uv run python tools/check_skills_references.py`
- `uv run python tools/check_compat_shims.py`

## Completion criteria
- The skill names no retired audit file and `check_skill_size.py` passes.

## Out of Scope
Other skill text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the sentence | Completed | 20261210-010216 | 20261210-010216 | Closed 2026-12-10 in memo3 batch: Phase 7 landed; docs rg criteria clean; reference-table/docs-consistency/skill-size gates clean |
| 2 | Run `check_skill_size.py`, `check_skills_references.py`, and `check_compat_shims.py` | Completed | 20261210-010216 | 20261210-010216 | Closed 2026-12-10 in memo3 batch: Phase 7 landed; docs rg criteria clean; reference-table/docs-consistency/skill-size gates clean |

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
- **Requirement ID**: `REQ-009`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `skills/python-debug-root-cause/workflow.md`
