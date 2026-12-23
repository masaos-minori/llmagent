## Goal
The turn cleanup uses the predicate and the duplicate constant and property are gone (REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/conversation_state_manager.py`.
- Out of scope: The trusted-source policy, `validate_message`, `is_trusted_source`, `get_allowed_ephemeral_keys`, and the `_memory_injected`-only read in `llm_turn_runner.py`.

## Assumptions
- Plan order: sessref005 and sessref003 are implemented first (state manager parameters, removal of the unused bulk write path).
- `is_ephemeral_message(msg)` is true when any key of `_ALL_EPHEMERAL_KEYS` is present (key presence); every production producer sets `True`, so the change of semantics for a falsy value is latent.
- Both enforcement points stay: `validate_message` and the persistence filter.

## Design decisions
- One key-presence predicate next to the key set, used at all three filter sites.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
Use `is_ephemeral_message` in `clear_previous_turn_ephemeral_messages` and delete `_EPHEMERAL_KEYS`, the class attribute, and the `ephemeral_keys` property.

### Method
Edit the file.

### Details
- Import `is_ephemeral_message` from `agent.message_schema` (the module already imports `validate_message` from it).
- Comprehension: `if not is_ephemeral_message(m)`.
- `rg -n "ephemeral_keys|_EPHEMERAL_KEYS" scripts tests` shows no other reader (the Plan records none).

## Compatibility considerations
Messages of existing producers are filtered as before; a message with a falsy flag value is now filtered at every site.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent -q -p no:randomly` for the touched modules: pass.
- `uv run mypy` on the touched files: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`, `AC-3`: the filter site uses the predicate and the search finds nothing in this module.

## Out of Scope
- The trusted-source policy, `validate_message`, `is_trusted_source`, `get_allowed_ephemeral_keys`, and the `_memory_injected`-only read in `llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-115301 | 20261223-115301 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-115301 | 20261223-115301 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-003103_sessref004_single-ephemeral-predicate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014711_sessref004_single-ephemeral-predicate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-114901
- **Related target files**: `scripts/agent/conversation_state_manager.py`
