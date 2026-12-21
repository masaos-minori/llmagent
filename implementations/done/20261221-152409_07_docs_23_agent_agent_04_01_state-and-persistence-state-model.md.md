## Goal

Align the already-finalized guard sentence in this documentation page with the boundary-marker semantics (REQ-001, REQ-002); wording only, no new page.

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 7 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this page, one sentence at line 44.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): the guard sentence at `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44` describes the transition/shutdown path from the snapshot and includes "a session whose history was already finalized is not extracted again from an unchanged history" — the length-proxy wording the Plan restates; confirmed.
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md:64` ("A history already finalized is not extracted again") remains true as written under marker semantics — no edit (Plan row 7).
- Overlap judgment (Plan Assumptions): memrev003 targets `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` at line 164 (injection/retriever dedup sentence). Judged compatible — different sentence, different section.

## Design decisions

- Restate the sentence as boundary semantics: not extracted again until persisted rows exist beyond the finalized boundary (Plan row 7); no terminology change beyond what the sentence requires.

## Alternatives considered

- N/A: wording-only row.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure

Rewrite the guard sentence at line 44: replace the "from an unchanged history" length-proxy clause with the boundary-marker wording (a session is not extracted again until persisted rows exist beyond the finalized boundary marker).

### Method

One sentence; no new page, no cross-page link changes.

### Details

- Land at plan Step 5 after the code steps so the documented behavior matches the implementation.

## Compatibility considerations

- No generated-reference (`docs/23_agent/agent_14_reference-api-*`) entries cite the guard sentence; the doc gates cover this page.

## Security considerations

- N/A: documentation-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Doc gates | `uv run python tools/run_validation_gates.py` | No finding on this page |

## Completion criteria

- Line 44 describes the boundary-marker guard (REQ-001, REQ-002, AC-4); the `agent_11_01` sentence remains unchanged and consistent (Plan check).

## Out of Scope

- `agent_11_01_memory-overview-and-modes.md` (confirmed unchanged); the memrev003 dedup sentence in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` — memrev003's own procedure document covers it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 5 | Align the line 44 guard sentence with the boundary-marker semantics per Procedure and run this document's gates (REQ-001, REQ-002, AC-4, AC-6) | Completed | 20261221-174500 | 20261221-180335 | Changed: line 44 guard sentence; `agent_11_01` sentence confirmed unchanged; the memrev003 landing at line 164 (different sentence) confirmed compatible as judged; batch-end full suite 20270 passed / 1 skipped, diff-cover 97%, doc gates Pass |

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
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
