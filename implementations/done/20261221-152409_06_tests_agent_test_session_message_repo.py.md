## Goal

Add new cases for `fetch_messages_after` against the real DB fixture covering the strict boundary, tuple values, empty suffix, and the compression re-insert case (REQ-002, REQ-007, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 6 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this test file. Not a companion — it is named in `Related Tests` of two Plan rows (rows 1 and 2), so companion condition 2 fails and this row gets its own document.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `TestStrictModeReplaceMessages` at `tests/agent/test_session_message_repo.py:1049-1063` is the compression-persistence fixture pattern to follow; confirmed.
- Overlap judgment (restated from document 01, Plan Assumptions): sessrev005 adds a guard to `capture_session_image` in the tested module — disjoint from `fetch_messages_after`; either landing order is safe, line-number citations in both plans shift by at most their own additions.

## Design decisions

- New class per the Plan row, run against the real DB fixture (not mocks), so the strict `> marker` semantics and id monotonicity are verified at the storage layer (Plan row 6, AC-5).

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/test_session_message_repo.py`

### Procedure

- New cases for `fetch_messages_after` (row 2's method, document 02): rows strictly `> marker` in `message_id` order; `(messages, marker)` tuple values; empty result and marker 0 for no rows beyond the marker; compression re-insert case — rows re-inserted via `replace_messages` all land above a marker recorded before compression (pattern reference: `TestStrictModeReplaceMessages` at `:1049-1063`).

### Method

Additive cases only; existing locks unchanged.

### Details

- Executed at plan Step 1 together with the row 2 method; the row 1 delegation is exercised through these tests.
- Validation finding recorded in this cycle: the Details claim is inaccurate as executed — the real-DB fixture constructs `SessionMessageRepository` directly, so the row 1 delegation line in `scripts/agent/session.py` is not exercised by these tests (diff-cover reports it uncovered; 97% overall, above the 90 threshold). No test was added outside the frozen row; recorded here and in the plan Step 5 note.

## Compatibility considerations

- No existing case in this file changes; sessrev005's future `capture_session_image` guard cases land above or below these additions without conflict.

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New cases | `uv run pytest tests/agent/test_session_message_repo.py` | Strict `> marker`, id order, empty suffix, post-compression-above-marker cases pass (AC-5) |
| Gates | `uv run python tools/run_validation_gates.py` | No finding |

## Completion criteria

- The four boundary behaviors of `fetch_messages_after` are locked against a real DB (REQ-002, REQ-007, AC-5).

## Out of Scope

- The `fetch_messages_after` method itself (row 2, document 02); the session delegation (row 1, document 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `fetch_messages_after` cases per Procedure (REQ-002, REQ-007, AC-5) | Completed | 20261221-174500 | 20261221-180335 | Changed: `tests/agent/test_session_message_repo.py`; 4 new cases, red-first verified before the row 2 method landed |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-174500 | 20261221-180335 | Gates Pass; 84 passed |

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
- **Requirement ID**: `REQ-002`, `REQ-007`
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `tests/agent/test_session_message_repo.py`
