## Goal

Add the reportability statement to the startup-validation section of the operations documentation (REQ-002: the doc states when the routing-tier-drift stage can report findings).

## Scope
**Release unit**: N/A: not part of a release unit

- One sentence in the startup-validation section stating that the drift stage reports findings only when the live registry is populated, so at startup it has no data until tool discovery.

## Assumptions

- Cross-plan overlap recorded by `tools/check_plan_target_overlaps.py`: this doc is also targeted by plans/20261219-223013_startuprev005_stale-stage-comments.md. Judged compatible, not a conflict: that plan corrects one citation of a stage comment in the same section, this document adds a distinct sentence; either order is safe.
- The existing always-FATAL statement stays unchanged (AC-2).

## Design decisions

- Place the sentence in the bullet that already states the mandatoriness and drift checks record no outcome when they find nothing, so the no-data condition reads as an extension of the existing "silence means healthy" text.

## Alternatives considered

N/A: single-sentence documentation change; the rejected alternative (relocating the stage after discovery) is recorded in the Plan's Design.

## Implementation
### Target file
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Procedure
Add one English sentence to the startup-validation section.

### Method
- Extend the no-outcome bullet: state that the routing-tier-drift check can report findings only when the live `RuntimeToolRegistry` is populated, and that at startup the live registry is empty until the tool-discovery stage, so the startup report cannot show drift findings.

### Details
- No new file paths or symbol names beyond `RuntimeToolRegistry`, which exists in current source.
- Keep the paragraph's existing claims (config-only stage order, always-FATAL policy) verbatim.

## Compatibility considerations

N/A: documentation-only change; the generated reference table has no row for this file.

## Security considerations

N/A: documentation-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Changed doc | Documentation gate | `uv run python tools/run_validation_gates.py` | Pass (doc-quality checker for the changed `docs/` file) |

## Completion criteria

- The statement exists in the startup-validation section and matches the test locked by Plan row 1.
- The existing always-FATAL statement is unchanged (AC-2); the documentation gate passes.

## Out of Scope

- The characterizing test (Plan row 1, covered by its own procedure document).
- The stage-comment citation fixed by the startuprev005 plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the statement per Procedure/Method/Details | Completed | 20261220-001312 | 20261220-001622 | Changed files: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` |
| 2 | Run the documentation checkers (`rules/tool-gates.md`, via `tools/run_validation_gates.py`) | Completed | 20261220-001622 | 20261220-001622 | Fast-mode gates Pass incl. docs checkers; full-suite run shared at batch end |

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
- **Requirement ID**: `REQ-002` (documentation statement of the drift stage's reportability)
- **Source issue**: issues/done/20261219-215113_startuprev001_routing-drift-dead-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-220841_startuprev001_routing-drift-dead-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-225828
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
