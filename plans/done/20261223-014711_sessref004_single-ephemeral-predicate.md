## Goal
- One public predicate, next to the trusted-source table, decides whether a history message is ephemeral, and the three filter sites use it.

## Priority
Low

## Scope
- **In-Scope**: Add the predicate in `message_schema`, use it in the state manager, repository, and undo service with key-presence semantics, remove the duplicate constant and unread property, add tests, and regenerate the reference.
- **Out-of-Scope**: The trusted-source policy, `validate_message`, `is_trusted_source`, `get_allowed_ephemeral_keys`, and the `_memory_injected`-only read in `llm_turn_runner.py`.
- **Dependencies**: Runs after the state-manager parameter Plan (sessref005) and the write-path removal Plan (sessref003), which edit the same modules.
  - **Depends on**: plans/20261223-012913_sessref005_state-manager-unused-params.md | phase all | same state manager module
  - **Depends on**: plans/20261223-014640_sessref003_remove-unused-save-many.md | phase all | same repository module and tests

## Background
`message_schema` derives the ephemeral key set from `TRUSTED_SOURCES`. An archived decision keeps validation and the persistence filter as two separate enforcement points.

## Problem
The state manager repeats the key set; the repository tests truthiness of `_memory_injected` but presence of `_ephemeral`; the state manager tests presence; the undo service tests truthiness. Every production producer sets `True`, so the difference is latent.

## Reason for Change
A third ephemeral key, or a key with a false value, would be handled differently by persistence, turn cleanup, and undo.

## Implementation Intent
Publish one key-presence predicate next to the key set and use it at all three filter sites.

## Requirements
- `REQ-001`: `message_schema` exposes a public predicate that is true when a message carries any key of the trusted-source key set.
- `REQ-002`: The repository, state manager, and undo service use it; a message with a falsy flag value is treated as ephemeral.
- `REQ-003`: `_EPHEMERAL_KEYS` and `ephemeral_keys` are removed from the state manager, so the key names are listed in one place.
- `REQ-004`: Messages of existing producers are filtered as before, and both enforcement points remain.
- `REQ-005`: The generated reference and manifest list the new function.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/message_schema.py` | Add the public predicate next to `_ALL_EPHEMERAL_KEYS`. | No shared predicate exists. | `REQ-001` / `AC-1` | `scripts/agent/message_schema.py` `_ALL_EPHEMERAL_KEYS: frozenset[str] = frozenset().union(*TRUSTED_SOURCES.values())` (checked in Step 2) | `tests/agent/test_message_schema.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify the turn cleanup to use the predicate and delete the constant, class attribute, and property. | Duplicate definition with no external reader. | `REQ-002`, `REQ-003` / `AC-2`, `AC-3` | `scripts/agent/conversation_state_manager.py` `_EPHEMERAL_KEYS: frozenset[str] = frozenset({"_ephemeral", "_memory_injected"})`, `def ephemeral_keys(self)` (checked in Step 2) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify the `replace_messages` filter to use the predicate. | Mixed semantics. | `REQ-002` / `AC-2` | `scripts/agent/session_message_repo.py` `if not (msg.get("_memory_injected") or "_ephemeral" in msg)` (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/services/undo_service.py` | Modify both conditions of the tail match to use the predicate. | Truthiness semantics. | `REQ-002` / `AC-2` | `scripts/agent/services/undo_service.py` `if msg.get("_memory_injected") or msg.get("_ephemeral"):` (checked in Step 2) | `tests/agent/test_undo_db_memory_parity.py` | Verified |
| `tests/agent/test_message_schema.py` | Add predicate cases, including a falsy value. | New function. | `REQ-001` / `AC-1` | `tests/agent/test_message_schema.py` covers the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_message_repo.py` | Add a case that `replace_messages` drops a message with a falsy flag. | Semantics change for this key. | `REQ-002`, `REQ-004` / `AC-2`, `AC-4` | `tests/agent/test_session_message_repo.py` covers `replace_messages` (checked in Step 3) | itself | Verified |
| `tests/agent/test_undo_db_memory_parity.py` | Add a case that undo skips an artifact with a falsy flag. | Semantics change for this site. | `REQ-002` / `AC-2` | `tests/agent/test_undo_db_memory_parity.py` `class TestUndoArtifactTrim` (checked in Step 2) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | A public function is added. | `REQ-005` / `AC-5` | `registry/manifests/agent_api.yaml` `scripts/agent/message_schema.py` entries (checked in Step 3) | `N/A: generated` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify the generated block by regenerating it. | A public function is added. | `REQ-005` / `AC-5` | `docs/23_agent/agent_13_reference-api-generated.md` `ValidationResult` row for the module (checked in Step 3) | `N/A: generated` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Reads `_memory_injected` for another purpose; unchanged. | `REQ-004` |
| `tests/agent/test_ephemeral_filtering_security.py` | Pins the trusted-source enforcement. | `REQ-004` |
| `tests/agent/test_conversation_state_manager.py` | Covers turn cleanup; no case reads the removed property. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The predicate is true for any trusted key, including with a falsy value, and false otherwise.
- `AC-2` (`REQ-002`): All three filter sites call the predicate.
- `AC-3` (`REQ-003`): `rg -n "_EPHEMERAL_KEYS|ephemeral_keys\b" scripts/agent/conversation_state_manager.py` finds nothing.
- `AC-4` (`REQ-004`): Existing filtering, persistence, and security cases pass.
- `AC-5` (`REQ-005`): The reference check reports no drift.

## Tests
- `REQ-001`: Predicate cases.
- `REQ-002`: Falsy-value cases at persistence and undo.
- `REQ-003`: Search.
- `REQ-004`: Existing suites.
- `REQ-005`: Generator check.

## Documentation Impact
Regenerate `docs/23_agent/agent_13_reference-api-generated.md` and `registry/manifests/agent_api.yaml` (`REQ-005`); the prose state documents already name both keys.

## Assumptions
- No producer outside the repository relies on a falsy flag being persisted.
- Overlap judgment: sequencing dependency on the state-manager parameter and write-path removal Plans (recorded in Scope). The parity test case added by the clear-floor Plan is independent. The regenerated reference and manifest shared with other Plans are compatible because the generator rebuilds them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/message_schema.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session_message_repo.py` | Modify | Low | 4 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/services/undo_service.py` | Modify | Low | 2 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/test_message_schema.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_undo_db_memory_parity.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: new public function, more than three files.
- `is_ephemeral_message(msg)` returns whether any key of `_ALL_EPHEMERAL_KEYS` is present; presence matches the current cleanup and persistence behavior for `_ephemeral`.
- Behavior change only for a falsy value: `_memory_injected` in persistence, both keys in undo. No producer emits one.
- Consumer scan (`rg`): the property and class attribute have no reader outside the class.
- Predictable fallout check: module sizes stay under 32768 B; the generated reference needs regeneration.

## Implementation steps
1. **Phase 1: Predicate**
   - [ ] Add the function and its cases (`REQ-001`; `scripts/agent/message_schema.py`).
2. **Phase 2: Filter sites**
   - [ ] Change the three filter sites to the predicate and delete the duplicates (`REQ-002`, `REQ-003`, `REQ-004`; `scripts/agent/conversation_state_manager.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/services/undo_service.py`).
3. **Phase 3: Tests**
   - [ ] Add the cases (`REQ-001`, `REQ-002`; `tests/agent/test_message_schema.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_undo_db_memory_parity.py`).
4. **Phase 4: Generated reference**
   - [ ] Update the generated reference with `uv run python tools/generate_reference_table.py --type agent --manifests` (`REQ-005`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/message_schema.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/message_schema.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Schema, state manager, repository, undo, security tests | Unit | `uv run pytest tests/agent/test_message_schema.py tests/agent/test_conversation_state_manager.py tests/agent/test_session_message_repo.py tests/agent/test_undo_db_memory_parity.py tests/agent/test_ephemeral_filtering_security.py` | All pass | Pass (existing cases) |
| Generated reference | Checker | `uv run python tools/generate_reference_table.py --type agent --check` | No drift | No drift |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Undo's tail match skips more messages. → **Mitigation**: Only a message carrying a trusted key is skipped, which persistence already never stored.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the predicate | Completed | — | 20261223-115301 |  |
| 2 | Use it | Completed | — | 20261223-115301 |  |
| 3 | Add cases | Completed | — | 20261223-115301 |  |
| 4 | Regenerate | Completed | — | 20261223-115301 |  |
| 5 | Validate and hand off | Completed | — | 20261223-115301 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-114901_1_scripts_agent_message_schema.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-114901_2_scripts_agent_conversation_state_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114901_3_scripts_agent_session_message_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114901_4_scripts_agent_services_undo_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-114901_8_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-114901_9_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003103_sessref004_single-ephemeral-predicate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014711
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/message_schema.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/services/undo_service.py`, `tests/agent/test_message_schema.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_undo_db_memory_parity.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/agent/message_schema.py` | 1, 5 | AC-1 | `tests/agent/test_message_schema.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/conversation_state_manager.py` | 2 | AC-2, AC-3 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/conversation_state_manager.py` | 2 | AC-2, AC-3 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/session_message_repo.py` | 2 | AC-2 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/services/undo_service.py` | 2 | AC-2 | `tests/agent/test_undo_db_memory_parity.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent | `tests/agent/test_message_schema.py` | 3 | AC-1 | `tests/agent/test_message_schema.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/test_session_message_repo.py` | 3 | AC-2, AC-4 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `tests/agent/test_session_message_repo.py` | 3 | AC-2, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/test_undo_db_memory_parity.py` | 3 | AC-2 | `tests/agent/test_undo_db_memory_parity.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-5 | Generator check | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 4 | AC-5 | Generator check | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-114901 -->
