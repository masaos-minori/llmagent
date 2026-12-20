## Goal

Rename TestLatencySummarySensitivity: the class body tests that convenience event content persists without leaking secrets and never touches latency, so after the helper is removed the name is a name-level claim no code can back and is renamed rather than left in place (REQ-005, REQ-006; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 11 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this test file, one class name at `:150`. No assertion changes.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: class at `:150`, docstring "Convenience event methods persist without leaking secrets", no patch of `agent.session_persister._latency_summary` anywhere in the file; the plan's earlier Step 2 reading attributed the helper patch here, corrected during re-verification — the only helper pin is `test_payload_defect_warning_carries_the_type_name` at `tests/agent/test_session_persister.py:212`, covered by row 10.
- The class's existing event-content assertions stay green under the rename.

## Design decisions

- Rename, not delete: the security point the class covers (no secret leakage in stored event content) stands; only the name is unbacked.

## Alternatives considered

- Leaving the name in place: rejected by REQ-005, name-level claims that no test can back are removed rather than left.

## Implementation
### Target file
`tests/agent/test_diagnostic_store_security.py`

### Procedure

Rename the class at `:150` to a name its body supports (event content structure without secret leakage). No body, assertion, or patch changes.

### Method

Name-level cleanup in the same commit as the helper removal (row 4).

### Details

- The write-failure containment path stays covered by the retargeted case in `tests/agent/test_session_persister.py` (row 10).

## Compatibility considerations

- No other file references this class name.

## Security considerations

- N/A under the rename; the class's existing coverage is unchanged.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Existing cases | `uv run pytest tests/agent/test_diagnostic_store_security.py` | Green under the rename |
| Gates | `uv run python tools/run_validation_gates.py` | Pass; mock.patch targets reach the code under test |

## Completion criteria

- No name-level claim in this file asserts latency behavior the code cannot back (REQ-005, AC-004).

## Out of Scope

- The helper removal itself (row 4); the helper-patch case in `tests/agent/test_session_persister.py` (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Rename the class at `:150` per Procedure (REQ-005, REQ-006) | Completed | 2026-12-20 | 2026-12-21 | TestLatencySummarySensitivity `:150` renamed to `TestEventContentNoSecretLeakage` at the landing commit; rename only, the body and the docstring "Convenience event methods persist without leaking secrets" are unchanged, and the file contains no latency patch |
| 9 | Run the validation sequence including this document's gates (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/agent/test_diagnostic_store_security.py` green; the write-failure path stays covered (the real helper pin is `tests/agent/test_session_persister.py:212`, retargeted by row 10) |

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
- **Requirement ID**: `REQ-005`, `REQ-006`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `tests/agent/test_diagnostic_store_security.py`
