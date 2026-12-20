## Goal

Record in the startup document that a required server whose declared capability is not proven is refused at startup and the timeout reason names the capability and its last observed state, so an operator can diagnose the refusal from the log line alone (REQ-006: refusal-with-reason behavior, intent-level).

## Scope
**Release unit**: reason-and-tripwire

- In scope: one added bullet in the Startup Readiness Rule section of `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (the rule bullets at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:36-39`).
- Out of scope: the timeout-values section below it, the gate-wrapper convention documented further down the file, and any wording that quotes the exact reason-string format.

## Assumptions

- The behavior described is plan row 3's shipped state (Phase 2 lands before Phase 3): the capability and last state are named only when the body was non-legacy and the server has a resolved `required_capability`; legacy bodies keep the plain timeout report.

## Design decisions

- One bullet under the existing rule, phrased as an operator-visible consequence (the reason names the refused capability and its last observed state, or that the name was absent from the last capability block): stating the literal suffix format was rejected — the Issue caps this document at intent level and a format quote would drift with the code.

## Alternatives considered

- N/A: docs-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
### Procedure
After the four rule bullets ending with the not-JSON bullet (line 39), add one bullet stating the refusal consequence and the diagnosability added for non-legacy bodies, with the legacy exception named in the same sentence.
### Method
One inserted bullet; do not restate the proof rule bullets above it.
### Details
- Re-anchor by the section heading text if a sibling plan's edit has shifted line numbers before this row executes: the Startup Readiness Rule heading is the stable anchor.

## Compatibility considerations

- `plans/20261220-003309_mcpstartrev002_gate-getattr-contract.md` also targets this file (its gate-convention section further down); the two edits touch disjoint sections, and this Plan lands first per the Plan's Design note, so the sibling procedure is regenerated against the post-implementation revision.

## Security considerations

- N/A: documentation-only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Documentation gates | `uv run python tools/run_validation_gates.py` (documentation checkers per `rules/tool-gates.md`) | No stale-claim or link failure |

## Completion criteria

- A reader of the Startup Readiness Rule can state that a non-legacy body whose required capability is unproven ends startup with a reason naming the capability and its last state (or its absence), while legacy-read servers keep the plain timeout report; the documentation gates pass.

## Out of Scope

- The naming-convention document (plan row 9) and the gate-convention section of this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | One bullet appended to the Startup Readiness Rule section (heading anchor used; line numbers had shifted) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-20 | 2026-12-20 | `detect_stale_references` on the doc: not stale; `run_validation_gates.py`: all Pass |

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
- **Requirement ID**: REQ-006 (document refusal-with-reason at startup)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
