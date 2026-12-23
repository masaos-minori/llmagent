## Goal
The manager calls the function and appends the block inside its own failure boundary; the three helpers are gone (REQ-002).

## Scope
**Release unit**: reference extraction
- In scope: `scripts/agent/conversation_state_manager.py`.
- Out of scope: Selection or framing rules; other manager methods.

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
`scripts/agent/conversation_state_manager.py`

### Procedure
Replace `_inject_repository_reference`, `_exact_count_lookup`, and `_measure_candidate_counts` by one slim method `_append_repository_reference` (new) and delete their imports and docstring paragraph.

### Method
Edit the file.

### Details
- `handle_memory_injection` awaits `self._append_repository_reference(line)` after `_inject_episodic_memory` (order unchanged).
- `_append_repository_reference` (new): `try: block = await build_repository_reference(ctx, line); if block is not None: await ctx.conv.append_message({"role": "system", "content": block, "_memory_injected": True}, source="memory_injection")`, `except Exception as e:  # noqa: BLE001 — ...` keeps the existing justification and logs `Repository context injection skipped: %s` at debug.
- Remove imports no longer used (`httpx`, `resolve_repo_root`, `TokenizerUnavailableError`, `get_exact_token_count`, `REASON_TOKENIZER_FAILURE`, the `repository_context` names, `SnapshotSection`); keep `Callable` only if still used; trim the module docstring paragraph about exact counts and the class responsibility line.
- `rg -n "_inject_repository_reference|_exact_count_lookup|_measure_candidate_counts" scripts/agent/conversation_state_manager.py`: no hit.

## Compatibility considerations
Appended messages, recorded counters, and fail-closed behavior are identical to before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_repository_reference.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/conversation_state_manager.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`: none of the three names remain and the memory block still precedes the repository block.

## Out of Scope
- Selection or framing rules; other manager methods.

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-003105_sessref006_extract-reference-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014737_sessref006_extract-reference-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-115644
- **Related target files**: `scripts/agent/conversation_state_manager.py`
