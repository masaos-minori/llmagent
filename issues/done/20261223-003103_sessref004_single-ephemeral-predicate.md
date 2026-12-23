# Define the ephemeral-message predicate once

## Priority
Low

## Summary
The set of ephemeral keys and the test for an ephemeral message are restated in several session modules with different semantics.

## Background
Verification 2026-12-23: **Confirmed**.
- The three filter sites differ as described (`session_message_repo.py` mixed, `conversation_state_manager.py` presence, `undo_service.py` truthiness at two places). `rg` finds no reader of `ConversationStateManager.ephemeral_keys` / `_EPHEMERAL_KEYS` outside that class.
- Every production producer sets the literal `True` (`mode_classification.py`, `llm_turn_runner.py`, two sites in `conversation_state_manager.py`), so the difference is latent: no current bug. Presence semantics changes no production behavior and matches the persistence test that uses a dict value for `_ephemeral`.
- `llm_turn_runner.py` also reads `_memory_injected` alone for a different purpose; it is not an ephemeral filter and stays.
- `replrev007` (done) keeps `is_trusted_source` / `get_allowed_ephemeral_keys` and requires two enforcement points; this issue does not touch either.

## Problem
`conversation_state_manager._EPHEMERAL_KEYS` repeats the key set that `message_schema` derives from `TRUSTED_SOURCES` (`_ALL_EPHEMERAL_KEYS`). `SessionMessageRepository.replace_messages` tests truthiness of `_memory_injected` but presence of `_ephemeral`; `ConversationStateManager.clear_previous_turn_ephemeral_messages` tests key presence; `undo_service` tests truthiness (Explicit in code). The `ephemeral_keys` property and class attribute have no external reader.

## Reason for Change
Adding a third ephemeral key, or a key with a false value, would be handled differently by persistence, turn cleanup and undo.

## Implementation Intent
Publish one predicate (key presence) next to the key set in `message_schema` and use it at the three filter sites; remove the duplicate constant and the unread property.

## Target Files or Areas
- `scripts/agent/message_schema.py`
- `scripts/agent/conversation_state_manager.py`
- `scripts/agent/session_message_repo.py`
- `scripts/agent/services/undo_service.py`

## Required Changes
- Add a public predicate and replace the local conditions.
- Remove `_EPHEMERAL_KEYS` and `ephemeral_keys` from `ConversationStateManager`.
- Use key presence and add a test with a falsy flag value.

## Constraints
`validate_message` and the persistence filter are two separate enforcement points that must both remain (`replrev007` record). Keep `is_trusted_source` and `get_allowed_ephemeral_keys`.

## Acceptance Criteria
- The key names are listed in one place.
- All three filters use the same predicate.
- Existing producers' messages are filtered as before.

## Testing Expectations
Message schema, conversation state manager, session repository and undo tests.

## Documentation Impact
`agent_04_01` and `agent_04_02` already name both keys; no change expected. Regenerate `agent_13_reference-api-generated.md` if the gate requires it for the new public function.

## Out of Scope
Trusted-source policy.

## Dependencies
N/A: none. Shares `session_message_repo.py` with sessref003; no required order.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep key-presence semantics; do not change trusted-source validation.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003103
- **Related target files**: `scripts/agent/message_schema.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/services/undo_service.py`
