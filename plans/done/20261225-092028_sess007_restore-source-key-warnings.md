## Goal
- Loading a session logs a sanitizing warning only for a stored message that is actually invalid.

## Priority
Medium

## Scope
- **In-Scope**: how the validation-only `source` marker reaches `validate_message` in `ConversationState`; regression tests.
- **Out-of-Scope**: the per-role key whitelist, `TRUSTED_SOURCES`, the `validate_message` signature, and the handling of extra keys on an authorised ephemeral message.
- **Dependencies**: `N/A: none`

## Background
`replace_history` validates each restored message with a sentinel untrusted source. `_append_message_locked` passes that source by copying it into the message's key set.

## Problem
`validate_message` sees an unknown `source` key, so every restored message logs `Sanitizing invalid message ... Unexpected keys: {'source'}`.

## Reason for Change
The warning is the only signal of a tampered or corrupt stored row; one warning per row hides it.

## Implementation Intent
Attach the marker to the validation view only when the message carries an ephemeral key, which is the only case in which `validate_message` reads it.

## Requirements
- `REQ-001`: validating a message that has no ephemeral key MUST NOT add a `source` key to the validated view.
- `REQ-002`: an ephemeral key on a restored row MUST still be rejected, stripped and logged, whatever `source` the row itself carries.
- `REQ-003`: a stored or supplied message that itself carries a `source` key and no ephemeral key MUST still be reported and stripped.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify `_append_message_locked` so the `source` marker is added to `check_view` only when the message is ephemeral. | The marker is added for every message with a source, including the restore sentinel. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `scripts/agent/context.py:152` `check_view`; `:199` `_UNTRUSTED_RESTORE_SOURCE` call in `replace_history` (checked in Step 2) | `tests/agent/test_context_append_message.py`, `tests/agent/test_ephemeral_filtering_security.py` | Verified |
| `tests/agent/test_context_append_message.py` | Modify: add no-warning, tampered-row and embedded-source cases. | No test asserts that a clean restore is silent. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `tests/agent/test_context_append_message.py:157` `replace_history([tampered])` (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_restore.py` | Modify: add a restore from a temporary session database that asserts no sanitizing warning. | The Issue requires a database-backed regression test. | `REQ-001` / `AC-1` | `tests/agent/test_session_restore.py:124` `test_tampered_reserved_key_sanitized_not_crashed` uses a fake context only (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/message_schema.py` | `validate_message` reads `source` only inside the ephemeral-key branch; `is_ephemeral_message` is the predicate to reuse. | `REQ-001`, `REQ-002` |
| `scripts/agent/services/session_restore.py` | `_validated_history` is the restore path that calls `replace_history`. | `REQ-001` |
| `scripts/agent/session_message_repo.py` | `_parse_row` builds restored messages from role, content, tool_calls and tool_call_id only. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): restoring a clean stored session logs no sanitizing warning and returns the stored messages unchanged.
- `AC-2` (`REQ-002`): a restored message with an ephemeral key, with or without an embedded trusted `source`, loses the key and logs one warning.
- `AC-3` (`REQ-003`): a message carrying its own `source` key and no ephemeral key is stripped and logged.

## Tests
- `tests/agent/test_context_append_message.py` (`REQ-001`..`REQ-003`): `replace_history` of clean messages (no log), of an ephemeral row with embedded `source`, and of a row with only an embedded `source`; `append_message` with a source and no ephemeral key (no log).
- `tests/agent/test_session_restore.py` (`REQ-001`): `restore_session` over a temporary session database.

## Documentation Impact
N/A: the documented behaviour (restore sanitizes reserved keys) does not change.

## Assumptions
- Decision D-1: fix in `context.py` instead of changing `validate_message`, which the Issue lists as a target. Rationale: no signature change, the schema module and its security tests stay untouched, and `source` is read only for ephemeral keys, so the outcome is identical for every ephemeral message.
- Restored rows cannot carry `source` or ephemeral keys through `_parse_row`; the untrusted-restore check is defence in depth and is kept.
- Overlap judgment: the cmdrm001 command-removal and ctxasm001 context-assembly Plans also target `context.py` and `test_session_restore.py`. Compatible: their code is in HEAD.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Low: one branch in history validation | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_context_append_message.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_session_restore.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |

## Design
Path A: three files, no interface or schema change.

Verification (throwaway script calling `ConversationState.replace_history` and `validate_message`):
- Two clean messages produced two `Unexpected keys: {'source'}` warnings. Confirmed.
- The same false warning occurs for any `append_message` call with a source and no ephemeral key.
- A tampered ephemeral row with an embedded trusted `source` is rejected today and stays rejected, because the message is ephemeral and the sentinel overrides the embedded value.
- Observed, not changed: a message with an authorised ephemeral key passes even with other unknown keys. It is outside this Issue; restored rows are never authorised.

Design: `check_view = dict(msg, source=source) if source and is_ephemeral_message(msg) else dict(msg)`. `_sanitize_message` is unchanged.

Predictable fallout: `context.py` is 21357 bytes, under the gate; no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Fix**
   - [ ] Change `check_view` in `scripts/agent/context.py` (`REQ-001`, `REQ-002`, `REQ-003`).
2. **Phase 2: Tests**
   - [ ] Add the cases to `tests/agent/test_context_append_message.py` (`REQ-001`, `REQ-002`, `REQ-003`).
   - [ ] Add the database-backed case to `tests/agent/test_session_restore.py` (`REQ-001`).
   - [ ] Run ruff, mypy, `tests/agent` and coverage; hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_context_append_message.py`, `tests/agent/test_session_restore.py` | Unit and integration | `uv run pytest tests/agent/test_context_append_message.py tests/agent/test_session_restore.py -q` | Pass; the silent-restore cases fail without the change | The throwaway script showed the warnings |
| `tests/agent` | Unit and integration | `uv run pytest tests/agent -n logical -q -m "not integration and not production_paths_allowed and not repo_scan"` | No new failure | With `tests/db`: 6552 passed, 3 failed, all in `tests/agent/test_tool_runner.py` |
| `scripts/agent/context.py` | Static and coverage | `uv run ruff check scripts tests && uv run mypy scripts`; `rules/toolchain.md` section 7 | No finding; at least 90% of changed lines | Not run: no `scripts/` diff at plan time |

## Risks
- **Risk**: the change weakens the ephemeral-key check. → **Mitigation**: the marker is still attached whenever an ephemeral key is present; `AC-2` and the existing security tests cover it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fix | In Progress | — | — |  |
| 2 | Tests and verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-115017_01_scripts_agent_context.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-115017_03_tests_agent_test_session_restore.py.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211812_sess007_restore-source-key-warnings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-092028
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/agent/context.py`, `tests/agent/test_context_append_message.py`, `tests/agent/test_session_restore.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; Acceptance Criteria | `scripts/agent/context.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_context_append_message.py`, `tests/agent/test_ephemeral_filtering_security.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `scripts/agent/context.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_context_append_message.py`, `tests/agent/test_ephemeral_filtering_security.py` | Explicit in issue |
| REQ-003 | AI Implementation Instruction | `scripts/agent/context.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_context_append_message.py`, `tests/agent/test_ephemeral_filtering_security.py` | Derived from confirmed evidence |
| REQ-001 | Problem; Acceptance Criteria | `tests/agent/test_context_append_message.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_context_append_message.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tests/agent/test_context_append_message.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_context_append_message.py` | Explicit in issue |
| REQ-003 | AI Implementation Instruction | `tests/agent/test_context_append_message.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_context_append_message.py` | Derived from confirmed evidence |
| REQ-001 | Problem; Acceptance Criteria | `tests/agent/test_session_restore.py` | 2 | AC-1 | `tests/agent/test_session_restore.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-115017 -->
