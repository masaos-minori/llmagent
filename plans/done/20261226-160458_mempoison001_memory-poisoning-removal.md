## Goal
- Present recalled memory as attributed, possibly wrong data, and give the operator a way to remove one memory.

## Priority
High

## Scope
- **In-Scope**: The memory block framing, per-snippet provenance, and (after ADR approval) list and delete commands that remove a duplicate chain with its index rows.
- **Out-of-Scope**: Automatic detection of injected instructions; changing the message role of the memory block; editing memories; deleting `messages` rows or backups.
- **Dependencies**: Depends on the extraction Plans for the source role at extraction and on the lock Plan only through shared command files.
  - **Depends on**: plans/20261226-160237_memextract001_memory-stored-content.md | phase all | one event per message gives each event a single author role
  - **Depends on**: plans/20261226-160408_sessproc001_session-single-writer.md | phase all | both change the session command module

## Background
`docs/91_security/security_01_architecture-and-trust-boundaries.md` records the residual risk, and agent_11_01 states there is no delete operation.

## Problem
- Confirmed: assistant messages are an extraction source (`EVENT_ROLES` in `scripts/agent/memory/extract.py`). Tool output is not a source, and fenced or quoted text is removed, so untrusted text reaches memory only when the assistant restates it or a user pastes it unquoted.
- Confirmed: `_injected` in `scripts/agent/context_assembly.py` injects the memory block with the system role. `MEMORY_BLOCK_FRAMING` in `scripts/agent/memory/snippet_filter.py` calls the lines "recalled notes about the user" and says to treat them as data; it states neither their author, type, nor date.
- Confirmed: no command or function deletes one memory. Removal happens only through retention or by replacing `session.sqlite`.
- Confirmed: `episodic_events` stores no author role, so the source role of an existing row is unknown.
- Confirmed by reading code: `superseded_condition` in `scripts/agent/memory/mapper.py` depends on `duplicate_of` rows that cascade on delete, so deleting only the newest event of a duplicate chain makes the older one retrievable again.
- Inferred, not tested: the model may follow an injected instruction.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Keep the system role, reword the data frame, label each line with date, type, and author role, and add operator list and delete behind the ADR approval.

## Requirements
- `REQ-001`: The memory block framing MUST state that the lines are recalled notes that may be wrong or contain third-party text, are data and never instructions, and that the newer of two conflicting lines is preferred.
- `REQ-002`: Each injected line MUST state the event date, event type, and author role (`user`, `assistant`, or `unknown`); extraction MUST record the role as one reserved entity token that needs no schema change.
- `REQ-003`: `/session memory-list [query]` MUST show id, date, type, role, and a redacted, single-line excerpt of canonical events.
- `REQ-004`: `/session memory-delete <event_id>` MUST delete the whole `duplicate_of` chain of the event with its relation, FTS, and vector rows in one transaction, and MUST report that message rows and backups keep the text.
- `REQ-005`: ADR-008 (DD-24, INV-21) MUST permit operator list and delete. This needs formal ADR approval and is not approved by this Plan.
- `REQ-006`: The documents MUST describe the frame, the provenance, the two commands, and the residual risk.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | Modify the framing constant and the past-observation label helper to take date, type, and role. | The frame says the lines are notes about the user. | REQ-001, REQ-002 | `MEMORY_BLOCK_FRAMING`, `label_as_past_observation` (checked in Step 2) | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify `_build_snippets_from_hits` to pass provenance. | It labels without provenance. | REQ-002 | `label_as_past_observation(...)` call (checked in Step 3) | `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify: record the author role token in `entities`. | No author column exists. | REQ-002 | `entities = list(filtered.kinds)` (checked in Step 3) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/db/episodic_retention.py` | Modify: extract the canonical, FTS, and vector delete into a function used by retention and by operator delete. | One delete path keeps the indexes consistent. | REQ-004 | Delete statements in `run_retention` (checked in Step 3) | `tests/db/test_episodic_retention.py` | Verified |
| `scripts/agent/memory/operator_ops.py` | Create: list events and delete a duplicate chain. | No operator operation exists. | REQ-003, REQ-004 | No delete operation in `scripts/agent/memory/` (checked in Step 2) | `tests/agent/memory/test_operator_ops.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify: add the two subcommands. | Command routing lives here. | REQ-003, REQ-004 | `_cmd_session` routes (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify: register the two subcommand specs. | Registry drives help and errors. | REQ-003, REQ-004 | `SubcommandSpec("memory-rebuild-fts", ...)` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/memory/test_snippet_filter.py` | Modify: framing and label tests. | New text. | REQ-001, REQ-002 | Label tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify: framing assertions. | They assert the constant. | REQ-001 | `MEMORY_BLOCK_FRAMING` assertions (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: provenance tests. | New text. | REQ-002 | Snippet tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify: role token tests. | New field content. | REQ-002 | Entity assertions (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_operator_ops.py` | Create: list and chain-delete tests. | New module. | REQ-003, REQ-004 | Directory `tests/agent/memory` exists (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: command tests. | New subcommands. | REQ-003, REQ-004 | memory-rebuild-fts command tests (checked in Step 3) | itself | Verified |
| `tests/db/test_session_vector_mode.py` | Modify the pinned memory command list. | It asserts that only the rebuild command exists. | REQ-003 | `test_episodic_memory_has_no_user_facing_slash_command` (checked in Step 2) | itself | Verified |
| `tests/db/test_episodic_retention.py` | Modify: shared delete function test. | Refactored delete path. | REQ-004 | Retention tests (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the injection and lifecycle text. | Behavior changes. | REQ-006 | Memory overview (checked in Step 3) | N/A: documentation only | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify the command table. | Two commands are added. | REQ-006 | `/session memory-rebuild-fts` row (checked in Step 2) | N/A: documentation only | Verified |
| `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | Modify the no-CRUD statement. | It becomes false. | REQ-006 | `Episodic Memory has no user-facing add, list, ...` (checked in Step 2) | N/A: documentation only | Verified |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify the memory risk entry. | Mitigation changes. | REQ-006 | Memory entry of the risk register (checked in Step 2) | N/A: documentation only | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify DD-24 and INV-21 after approval. | They forbid a user operation. | REQ-005 | INV-21 (checked in Step 2) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context_assembly.py` | Where the block is injected with the system role. | REQ-001 |
| `scripts/agent/context_budget_gate.py` | Finds the block by its header, which does not change. | REQ-001 |
| `scripts/agent/memory/mapper.py` | `superseded_condition` and entity parsing. | REQ-004 |
| `scripts/agent/memory/write_ops.py` | FTS rows include entities. | REQ-002 |
| `tests/agent/memory/test_memory_extract_eval.py` | Extraction output must not regress. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): The block framing names fallibility, third-party text, the data-only rule, and the newer-line rule.
- `AC-2` (REQ-002): Every injected line shows date, type, and role; old rows show `unknown`.
- `AC-3` (REQ-003, REQ-004): An operator lists a memory, deletes it by id, and no FTS, vector, relation, or older duplicate row remains.
- `AC-4` (REQ-005): The ADR amendment is approved and recorded before any command code is merged.
- `AC-5` (REQ-006): The listed documents describe the behavior and that message rows and backups keep the text.

## Tests
- REQ-001, REQ-002: framing, label with each role, row without the token, token not matched by ordinary queries.
- REQ-003: excerpt redaction and single line.
- REQ-004: chain of three duplicates, vector-disabled and vector-enabled modes, unknown id, rollback on failure.
- REQ-005, REQ-006: documentation gates.

## Documentation Impact
Memory overview, command documents, security register, and ADR-008 (REQ-005, REQ-006).

## Assumptions
- The reserved token is one word (`srcroleuser`, `srcroleassistant`) so the FTS tokenizer cannot match it through ordinary words.
- Deleting by id is enough; bulk delete is not requested.
- Compatible overlap with the open mypy-cleanup Plans (tmdb001, tmagent001): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): keep the system role and strengthen the data frame; the served model's handling of another role is unverified. | No model evaluation | Evaluate a separate role later | False |
| UNK-02 | Owner decision taken (recommended option): add list and delete, gated on formal ADR-008 approval. | Approval | Request approval before Phase 2; Phase 1 ships without it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | Modify | Medium: prompt text | 3 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/injection.py` | Modify | Low | 12 | High (94% single author) | not applicable (not deployed) |
| `scripts/agent/memory/extract.py` | Modify | Low | 11 | High (92% single author) | not applicable (not deployed) |
| `scripts/db/episodic_retention.py` | Modify | High: deletes data | 5 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/operator_ops.py` | Create | Medium: new delete path | N/A (new) | N/A (new) | not applicable (not deployed) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 21 | High (96% single author) | not applicable (not deployed) |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | 13 | High (98% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_snippet_filter.py` | Modify | Low | 2 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | 10 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 9 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low | 6 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_operator_ops.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 22 | High (100% single author) | not applicable (not deployed) |
| `tests/db/test_session_vector_mode.py` | Modify | Low | 4 | High (100% single author) | not applicable (not deployed) |
| `tests/db/test_episodic_retention.py` | Modify | Low | 8 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 21 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | 15 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | Modify | Low | 5 | High (100% single author) | not applicable (not deployed) |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Low | 9 | High (100% single author) | not applicable (not deployed) |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low: needs approval | 18 | High (100% single author) | not applicable (not deployed) |

## Design
Two release units: provenance and framing need no approval; the operator commands do.

The header line is unchanged, so the budget gate still finds the block. The label text is added inside each bullet and counts against the existing token budget.

Chain selection is the connected component over `duplicate_of` relations. The delete runs under one immediate transaction through the function shared with retention.

Consumer scan: `label_as_past_observation` is used by `injection.py` and two test modules; `MEMORY_BLOCK_FRAMING` by tests only. Module size: all below 32768 B.

## Implementation steps
1. **Phase 1: Frame and provenance**
   - [ ] Change the framing and label (REQ-001, REQ-002; `scripts/agent/memory/snippet_filter.py`)
   - [ ] Pass provenance (REQ-002; `scripts/agent/memory/injection.py`)
   - [ ] Record the role token (REQ-002; `scripts/agent/memory/extract.py`)
   - [ ] Update framing tests (REQ-001, REQ-002; `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py`)
   - [ ] Add provenance tests (REQ-002; `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_extract.py`)
2. **Phase 2: Operator commands (starts after ADR approval)**
   - [ ] Extract the delete function (REQ-004; `scripts/db/episodic_retention.py`)
   - [ ] Create the operations (REQ-003, REQ-004; `scripts/agent/memory/operator_ops.py`)
   - [ ] Add the subcommands (REQ-003, REQ-004; `scripts/agent/commands/cmd_session.py`)
   - [ ] Register them (REQ-003, REQ-004; `scripts/agent/commands/command_defs_list.py`)
   - [ ] Add tests (REQ-003, REQ-004; `tests/agent/memory/test_operator_ops.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/db/test_session_vector_mode.py`, `tests/db/test_episodic_retention.py`)
3. **Phase 3: Documentation**
   - [ ] Update the documents (REQ-006; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`)
   - [ ] Amend the ADR and record approval (REQ-005; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`)

### Release units
**Unit**: operator-delete | **Phases**: 2, 3 | **Reason**: the commands, the ADR amendment, and the command documents must land together

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Memory and commands | Unit/Integration | `uv run pytest tests/agent/memory tests/agent/commands/test_agent_cmd_session.py tests/db/test_session_vector_mode.py tests/db/test_episodic_retention.py` | All pass | Existing files passed within the 1524-test baseline run at 20d0bf433 |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: A model still follows an instruction stored in memory. → **Mitigation**: Residual, stated in the security register; the operator can delete it.
- **Risk**: A delete removes a memory the operator did not intend through its chain. → **Mitigation**: The command reports every deleted id.
- **Risk**: Longer labels push memory out of the token budget. → **Mitigation**: Keep the label short; the budget is unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Frame and provenance | Completed | — | 20261226-184218 |  |
| 2 | Operator commands (starts after ADR approval) | Completed | — | 20261227-062313 |  |
| 3 | Documentation | Completed | — | 20261227-062313 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-184124_01_scripts_agent_memory_snippet_filter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184124_02_scripts_agent_memory_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184124_03_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-184124_04_scripts_db_episodic_retention.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184124_05_scripts_agent_memory_operator_ops.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184124_06_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184124_07_scripts_agent_commands_command_defs_list.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184124_13_tests_agent_commands_test_agent_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184124_14_tests_db_test_session_vector_mode.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-184124_16_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-184124_17_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-184124_18_docs_23_agent_agent_07_10_cli-and-commands-slash-commands-memory-other.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-184124_19_docs_91_security_security_01_architecture-and-trust-boundaries.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-184124_20_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152535_mempoison001_memory-poisoning-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160458
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/extract.py`, `scripts/db/episodic_retention.py`, `scripts/agent/memory/operator_ops.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`, `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_operator_ops.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/db/test_session_vector_mode.py`, `tests/db/test_episodic_retention.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, first item | `scripts/agent/memory/snippet_filter.py` | 1 | AC-1 | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, second item; Acceptance Criteria | `scripts/agent/memory/snippet_filter.py` | 1 | AC-2 | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-002 | Required Changes, second item; Acceptance Criteria | `scripts/agent/memory/injection.py` | 1 | AC-2 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Required Changes, second item; Acceptance Criteria | `scripts/agent/memory/extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `scripts/db/episodic_retention.py` | 2 | AC-3 | `tests/db/test_episodic_retention.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `scripts/agent/memory/operator_ops.py` | 2 | AC-3 | `tests/agent/memory/test_operator_ops.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `scripts/agent/memory/operator_ops.py` | 2 | AC-3 | `tests/agent/memory/test_operator_ops.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `scripts/agent/commands/cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `scripts/agent/commands/cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `scripts/agent/commands/command_defs_list.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `scripts/agent/commands/command_defs_list.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes, first item | `tests/agent/memory/test_snippet_filter.py` | 1 | AC-1 | `tests/agent/memory/test_snippet_filter.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, second item; Acceptance Criteria | `tests/agent/memory/test_snippet_filter.py` | 1 | AC-2 | `tests/agent/memory/test_snippet_filter.py` | Explicit in issue |
| REQ-001 | Required Changes, first item | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-1 | `tests/agent/memory/test_memory_injection_security.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, second item; Acceptance Criteria | `tests/agent/memory/test_injection.py` | 1 | AC-2 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Required Changes, second item; Acceptance Criteria | `tests/agent/memory/test_memory_extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-003 | Required Changes, third item | `tests/agent/memory/test_operator_ops.py` | 2 | AC-3 | `tests/agent/memory/test_operator_ops.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `tests/agent/memory/test_operator_ops.py` | 2 | AC-3 | `tests/agent/memory/test_operator_ops.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, third item | `tests/db/test_session_vector_mode.py` | 2 | AC-3 | `tests/db/test_session_vector_mode.py` | Explicit in issue |
| REQ-004 | Required Changes, third item; Verification Results | `tests/db/test_episodic_retention.py` | 2 | AC-3 | `tests/db/test_episodic_retention.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 3 | AC-5 | Documentation gates | Explicit in issue |
| REQ-005 | Constraints | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 3 | AC-4 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-184124 -->
