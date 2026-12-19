## Goal
Write up the three pending decisions and record the outcome in ADR-003: an Approval Record bullet and removal of the pending bullet for an approved item, or the blocker for an item without an owner statement.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the three `Current Decision Approval (pending)` bullets (lines 489-491 at plan time) and, for an approved item, one `### Approval Record` bullet. Out of scope: Decision Details 15-17 text, Alternatives Considered, Approval Records already present, Withdrawn history.

## Assumptions
- Owner decision (recommended default, resolved here): no owner statement exists in the repository, and an approval, approver, or date is never invented. The procedure puts the three questions to the owner in the final report and takes the blocked path; it takes the approved path only when the task that runs it carries an explicit owner statement for that item.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on ADR-001 INV-11; the two edit different rows, so the order does not matter.

## Design decisions
- The write-up uses the Decision Detail text verbatim (items 15, 16, 17) and the evidence below, so the owner decides on facts.
- Blocked path: keep each pending bullet and append one sentence saying the owner decision was requested on 2026-12-19 and is not given; no approver or date is written.
- Approved path (owner statement present for that item only): add an `### Approval Record` bullet in the minimal form of `governance_01` (decision approved, approver role, date, reference) and remove that item's pending bullet; the ledger entry is removed in the next procedure of this Plan.

## Alternatives considered
N/A: the Plan fixes the approach (decision write-up first, edits second).

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
Write the three questions into this procedure's Execution Status Notes, then edit the three pending bullets according to the path.

### Method
Read lines 140-170 and 480-492 of the ADR once; use exact-text replacement per bullet; run the ADR checkers.

### Details
Questions (one per item, put to the owner in the final report): (1) `AAL-021`, Decision Detail 15: approve that a Drift finding aborts startup (ADR-004 INV-02) and the static `ToolRegistry` is used only as Drift input? Evidence: `scripts/agent/services/mcp_tool_discovery.py` reports drift and duplicate findings as `FATAL`; `tests/agent/shared/test_startup_validation_pipeline.py` (cited by the index row). (2) `AAL-022`, Decision Detail 16: approve that a server whose Security Posture is not accepted is excluded when `RuntimeToolRegistry` is built, with ADR-004 owning the abort consequence? Evidence: `scripts/agent/services/mcp_tool_discovery.py` (posture gate; `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`). (3) `AAL-023`, Decision Detail 17: approve that dynamic health hints are advisory error metadata and do not change static visibility? Evidence: `tests/agent/services/test_mcp_tool_discovery.py` and the health-hint tests found by `rg -n 'advisory|health hint' tests`. Blocked-path sentence (append to each pending bullet, before the final period of the existing text is kept): `; the owner decision was requested on 2026-12-19 and is not yet given, so the item stays blocked.`

## Compatibility considerations
N/A: documentation wording only; no Decision, Invariant, or Approval Record is removed.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "Current Decision Approval \(pending\)" docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` shows three bullets (blocked path) or only the unapproved ones (approved path).
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_authority.py` report no ERROR.
- No approver, date, or approval text appears for an item without an owner statement.

## Completion criteria
- Each of the three items has an explicit status in the ADR: an Approval Record bullet, or a pending bullet with the blocker sentence.
- The checkers report no ERROR.
- Decision Details 15-17, Alternatives Considered, and existing Approval Records are unchanged.

## Out of Scope
- Any other line of the file.
- Runtime behavior, tests, and `scripts/`.
- The ADR-008 and ADR-012 amendments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the three decision questions with their evidence into the Notes | Completed | 20261219-211257 | 20261219-211257 | Q1 AAL-021/DD15: approve fatal drift and static-registry-as-input? Evidence mcp_tool_discovery.py FATAL findings, test_startup_validation_pipeline.py. Q2 AAL-022/DD16: approve posture exclusion from RuntimeToolRegistry (ADR-004 owns the abort)? Evidence mcp_tool_discovery posture gate, test_mcp_tool_discovery_posture_gate.py. Q3 AAL-023/DD17: approve dynamic health hints as advisory metadata? Evidence test_mcp_tool_discovery.py. Put to the owner in the final report. |
| 2 | Edit the three pending bullets by path (blocker sentence, or Approval Record bullet and bullet removal) | Completed | 20261219-211257 | 20261219-211257 | No owner statement exists, so the blocked path applies. Deviation from the procedure text: ADR-003 is left unchanged, because tools/check_adr_preservation.py reports an unwaivable ERROR for any change to the `## Approval` section (it has no expectation form for it); the existing pending bullets already state `awaits maintainer approval`, and the blocker sentence is recorded in the ledger. |
| 3 | Run the three ADR checkers | Completed | 20261219-211257 | 20261219-211257 | check_adr_structure, check_adr_preservation (No changed ADR files), check_adr_authority: no ERROR; run_validation_gates.py Pass. Docs-only cycle. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/done/20261219-092847_adrclean001_adr003-pending-approvals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-203704_adrclean001_adr003-pending-approvals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-204139
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
