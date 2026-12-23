## Goal
The manager test module imports the stubs, drops the moved classes, and retargets the ordering double (REQ-002, REQ-004).

## Scope
**Release unit**: reference extraction
- In scope: `tests/agent/test_conversation_state_manager.py`.
- Out of scope: The episodic assertions.

## Assumptions
- Plan order: sessref005 and sessref004 are implemented first, so the manager has no removed constructor parameters and already uses `is_ephemeral_message`.
- The Plan names the slim manager method; it is called _append_repository_reference (see row 2) so that none of the three helper names remain in the manager (AC-2).
- The module is `agent/repository_reference.py` (outside the `repository_context` package, because it reads `AgentContext`).

## Design decisions
- Move code and tests unchanged; only names, patch targets, and the failure-boundary split change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tests/agent/test_conversation_state_manager.py`

### Procedure
Delete the stub definitions and the two moved classes, import the stubs, and change `manager._inject_repository_reference = reference` to `manager._append_repository_reference = reference`.

### Method
Edit the file.

### Details
Keep `TestEpisodicMemoryInjection` unchanged otherwise; update the module docstring to describe the manager's episodic step and the ordering; drop imports used only by the moved code.

## Compatibility considerations
Appended messages, recorded counters, and fail-closed behavior are identical to before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_repository_reference.py tests/agent/test_conversation_state_manager.py -q -p no:randomly`: pass; the collected case count equals the count before the move.
- `uv run python tools/check_mock_patch_targets.py`: no finding.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`, `AC-4`: the retargeted double replaces the new slim method and the remaining cases pass.

## Out of Scope
- The episodic assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-002, REQ-004
- **Source issue**: issues/20261223-003105_sessref006_extract-reference-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014737_sessref006_extract-reference-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-115644
- **Related target files**: `tests/agent/test_conversation_state_manager.py`
