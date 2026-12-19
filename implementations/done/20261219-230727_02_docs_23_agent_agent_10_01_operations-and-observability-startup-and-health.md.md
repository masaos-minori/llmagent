## Goal

Update the one documentation citation of a numbered stage comment so it agrees with the renumbered comment (REQ-002: `("1b. MCP authentication check")` becomes `("1. MCP authentication check")`).

## Scope
**Release unit**: N/A: not part of a release unit

- One citation string in the `mcp_auth` entry of the startup-validation section.

## Assumptions

- Cross-plan overlap recorded by `tools/check_plan_target_overlaps.py`: this file is also targeted by plans/done/20261219-220841_startuprev001_routing-drift-dead-check.md, which adds a separate sentence to the same section. Judged compatible, not a conflict; either order is safe.
- No other `docs/` citation of a numbered stage comment exists (Plan Step 3 check), so this is the only citation to change.

## Design decisions

- Change only the citation text, keeping the surrounding `mcp_auth` paragraph verbatim, so the doc stays a faithful quote of the renumbered comment.

## Alternatives considered

N/A: single citation string; the numbering-vs-stage-name form was decided in Plan row 1's document.

## Implementation
### Target file
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Procedure
Replace the citation string in the `mcp_auth` bullet.

### Method
- `("1b. MCP authentication check")` to `("1. MCP authentication check")`.

### Details
- The rest of the bullet, including the config-only stage order statement and the always-FATAL policy, is unchanged.
- English-only documentation per `rules/skill-runtime.md` Output language.

## Compatibility considerations

- Documentation-only change; the generated reference table has no row for this file. The renumbered source comment in `scripts/agent/startup_validation.py` is Plan row 1's work, so this citation must be updated in the same commit or after row 1 lands.

## Security considerations

N/A: documentation-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Changed doc | Documentation gate | `uv run python tools/run_validation_gates.py` | Pass (doc-quality checker for the changed `docs/` file) |
| Citation vs source comment | Cross-check | read the renumbered `check_config` comment | Citation text matches the source comment exactly (AC-2) |

## Completion criteria

- The `mcp_auth` citation reads `("1. MCP authentication check")` and matches the renumbered comment (AC-2).
- No other citation of a numbered stage comment is introduced; the documentation gate passes.

## Out of Scope

- The comment renumbering in `scripts/agent/startup_validation.py` (Plan row 1, covered by its own procedure document).
- The ADR section heading "6. Non-Persistence of Startup Validation Results".

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the citation per Procedure/Method/Details | Completed | 20261220-075159 | 20261220-075159 | Changed files: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`; citation matches renumbered comment (AC-2) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`, via `tools/run_validation_gates.py`) | Completed | 20261220-075159 | 20261220-075159 | Fast-mode gates Pass incl. docs checkers; full-suite run shared at batch end |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (documentation citation agrees with the renumbered comment)
- **Source issue**: issues/done/20261219-215117_startuprev005_stale-stage-comments.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-223013_startuprev005_stale-stage-comments.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-230727
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
