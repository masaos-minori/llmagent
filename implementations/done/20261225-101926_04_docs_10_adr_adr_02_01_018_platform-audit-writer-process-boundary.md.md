## Goal
Sync ADR-018 Decision Detail 7, INV-04 and the Automated Tests list with the lifecycle best-effort rule the owner approved on 2026-12-24 (`REQ-003`: ADR-018 text and test evidence).

## Scope
**Release unit**: N/A: not part of a release unit
Phase 2 of the Plan; the decision is already approved (Approval Record bullet of 2026-12-24), so this edit writes that text into the Decision and adds evidence; it writes no approval text.

## Assumptions
- The 2026-12-24 approval bullet reads: records of a side-effecting, non-denied operation are audit-required; `turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec` and the approval record of a read-only or denied call are best-effort, counted and reported (checked in Step 3).
- `tests/agent/test_lifecycle_audit_best_effort.py` and the best-effort `round_exec` behavior in `tests/agent/test_tool_runner.py` pass (checked in Step 3).

## Design decisions
- Add one sentence to Decision Detail 7 and a short pointer to INV-04; do not change either rule.
- List the tests in Automated Tests with what they pin.

## Alternatives considered
N/A: documentation-only row with no design choice

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Procedure
1. Re-read Decision Detail 7 (line 100), INV-04 (line 236) and the Automated Tests list (line 272).
2. Apply the three edits below.

### Method
Exact-string insertion; keep line wrapping style of the surrounding text.

### Details
- Decision Detail 7: after `never a denial (owner approval of 2026-12-04).` insert `The lifecycle and telemetry records (`turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec`) and the approval record of a read-only or denied call are likewise best-effort, counted, and reported (owner approval of 2026-12-24).`
- INV-04: append at the end of the bullet (after `no event is dropped silently.`) the sentence `Audit-required is defined in Decision Detail 7.`
- Automated Tests: add after the `tests/audit_store/test_ipc_protocol.py` bullet:
  `- `tests/agent/test_lifecycle_audit_best_effort.py`: a refused lifecycle, telemetry or read-only approval append is counted and reported, never raised, while a side-effecting operation stays audit-required.`
  `- `tests/agent/test_tool_runner.py`: a refused intent or completion append denies the side-effecting call (error row, no dispatch), and the best-effort `round_exec` refusal does not propagate out of the round.`

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_lifecycle_audit_best_effort.py tests/agent/test_tool_runner.py -q`.
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_known_deviation_sync.py`, `tools/run_validation_gates.py`.

## Completion criteria
- Decision Detail 7 states the lifecycle best-effort rule; INV-04 points to Decision Detail 7; Automated Tests lists both test files; no Approval Record bullet changed.

## Out of Scope
- The Approval Record, Known Deviations (stays `None open`), and any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit Decision Detail 7, INV-04 and the Automated Tests list | Completed | 20261225-103612 | 20261225-103612 | Files: docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md. |
| 2 | Run the cited tests, the ADR checkers and the documentation gates | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
