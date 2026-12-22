## Goal
Delete the dead public `ConversationStateManager.tool_override` and the two imports only it uses (`REQ-001`; `REQ-002`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Plan UNK-02 recommendation applies: delete, because the live path is the adapter's own `_tool_override` (`scripts/agent/workflow_engine_adapter.py:443`, entered at `:222`) and no test references the public copy.
- Sequencing: replrev004 and replrev005 edit `handle_history_compression` in this file; this deletion touches a different method. Re-read the cited lines before editing.

## Design decisions
- Pure deletion; the adapter's private copy is untouched.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
- Re-verify before deleting: run `rg -n "<member>" scripts` and confirm the only hits are the definition itself (and the docstring sentence where the procedure names one); if a production caller appears, stop and report instead of deleting.
- Delete `@contextmanager def tool_override(self, allowed: list[str] | None) -> Iterator[None]:` with its body (`scripts/agent/conversation_state_manager.py:340-349`).
- Remove `Iterator` from `from collections.abc import Callable, Iterator` (`:18`) and delete `from contextlib import contextmanager` (`:19`) after confirming with `rg -n "Iterator|contextmanager" scripts/agent/conversation_state_manager.py` that nothing else uses them.

### Method
- If an earlier procedure added a new use of either name, keep that import.

### Details


## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_workflow_engine_adapter.py tests/agent/test_conversation_state_manager.py -q` (the live path and the manager suites stay green).
- `uv run ruff check scripts/agent/conversation_state_manager.py`, mypy, fast gates.

## Completion criteria
- The method and its two imports are gone and the adapter suite is green.

## Out of Scope
- The adapter's `_tool_override`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the method | Completed | 20261222-162746 | 20261222-162746 |  |
| 2 | Remove the two imports | Completed | 20261222-162746 | 20261222-162746 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162746 | 20261222-162746 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `scripts/agent/conversation_state_manager.py`
