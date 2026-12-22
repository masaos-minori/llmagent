## Goal

State the once-per-process posture-gate rule in one sentence at the posture section of the startup-modes doc (REQ-005, the docs state the once-per-process rule).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan 003 (later in the batch) adds a different sentence on the same page (`store bootstrap` ordering at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:73`); the two sentences do not overlap (recorded compatible in Plan 003's Design).

## Design decisions

- Append the sentence to the paragraph that currently ends "...so no launch route skips it" (`docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124`), phrased as a rule ("runs at most once per process"), not an implementation walkthrough.

## Alternatives considered
N/A: a new subsection was rejected — the Issue asks for one confirming sentence in the existing posture text.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Procedure
Add one sentence after the sentence ending "so no launch route skips it" at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124`: the gate runs at most once per server process — a launch-path gate call after a completed run in the same process is a no-op.

### Method
- Single-sentence append in the same paragraph; no rewording of existing sentences.

### Details
N/A: the wording mirrors the Plan's Goal text; no test pins the wording (Plan Documentation Impact).

## Compatibility considerations
N/A: no test or checker pins this paragraph; static docs checks stay clean.

## Security considerations
N/A: wording-only change; no secrets or paths added.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` (fast mode) for the changed docs file (docs checkers per `rules/tool-gates.md`).

## Completion criteria

- The page states the once-per-process rule in exactly one added sentence and the docs checkers pass.

## Out of Scope

- Plan 003's store-bootstrap ordering sentence (separate row of that Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-120456 | 20261222-120507 | Files: docs/22_mcp/mcp_02_02_startup-modes-and-health.md |
| 2 | Run the docs validation checkers (`rules/toolchain.md`) | Completed | 20261222-121857 | 20261222-121857 | N/A: documentation-only change; replaced by run_validation_gates.py (run for the changed docs file, passed). Full-suite/diff-cover batch-end run follows. |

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
- **Requirement ID**: REQ-005 (the docs state the once-per-process rule)
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101000
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
