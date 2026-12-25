## Goal
- Bring seven ADRs and the ADR approval ledger in line with the implementation and the verification evidence found by the 2026-12-25 cross-ADR review (E1 to E3 edited directly; D1, D3, D4, D5, U1 and U4 entered only as ADR Pending Amendments awaiting the repository owner).

## Priority
Medium

## Scope
- **In-Scope**: wording and evidence edits E1 to E3 in `adr_02_05_008`, `adr_01_index` and `adr_02_01_018`; Pending Amendment text plus a `Current Decision Approval (pending)` bullet in `adr_02_02_014`, `adr_02_02_003`, `adr_02_01_004` and `adr_02_04_013`; four ADR Approval Ledger entries in `governance_03` Part 5.
- **Out-of-Scope**: any code or test change; the grant re-check in the SSE live loop (a separate issue if the owner chooses it); moving approval after Routing; ADR-016 ownership, `config/adr_authority.toml` and generated index sections; approving or removing any pending bullet; closing SHARED-003; D2, D6, the EventBus token comparison and the MCP 401 header.
- **Dependencies**: N/A: none

## Background
- `uv run python tools/check_adr_authority.py`, `tools/generate_adr_authority.py --check`, `tools/check_adr_reference.py`, `tools/check_adr_structure.py` and `tools/check_adr_invariant_matrix.py` all pass; the authority model itself needs no change.
- The review found three kinds of finding: stale evidence (ADR-008, ADR-018), implementation behavior that the ADR text does not describe (ADR-003, ADR-014, ADR-013), and an uncategorized path in a manual audit (ADR-004).
- Already done and out of this issue: the `_run_approval_gate` docstring, the `mcp_05_04` wording and the INV-21 memory-model tests (commits `1c15d8db9`, `c0fee9eb4`), and the three stale `test_tool_runner.py` tests.

## Problem
Each item below was verified against current source (commands in parentheses).

Wording or evidence only (no decision changes):
- **E1 ADR-008 INV-08 row** (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, Automated Tests table): says the `session` enablement condition "is Not verified", but `tests/db/test_sqlite_helper.py::TestSessionVectorMode::test_session_default_skips_vec_when_disabled` and `::test_session_default_loads_vec_when_enabled` assert it (`rg -n "class TestSessionVectorMode" tests/db/test_sqlite_helper.py`).
- **E2 ADR-008 INV-21 / INV-22 rows and `docs/10_adr/adr_01_index.md` INV-21 row**: say the memory-model scope is Not verified (SHARED-003), but `tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership` and `::TestEpisodicMemoryModel` now assert that Episodic tables exist only in `session.sqlite`, that no store declares another long-term memory table, and that no memory or episodic slash command exists (`rg -n "class TestEpisodic" tests/db/test_session_vector_mode.py`). The verified-backup recovery half is covered by `tests/integration/test_session_recovery.py` (e06, e07); whether that is sufficient is the owner's call.
- **E3 ADR-018**: the 2026-12-24 approval bullet makes lifecycle and telemetry records best-effort, but Decision Detail 7 and the Automated Tests list still describe only the 2026-12-04 read-only case, and `tests/agent/test_lifecycle_audit_best_effort.py` is not listed (`rg -n "lifecycle_audit_best_effort" docs/` returns nothing).

Decision-text changes (need owner approval, so Pending Amendment form):
- **D1 ADR-014 Decision Detail 1**: assigns Task, Attempt and task status to the Workflow Engine. `WorkflowEngineAdapter` (`scripts/agent/workflow_engine_adapter.py`) creates the Task (`_init_workflow_task`) and writes `halted` when the engine was never reached (turn-entry failure, cancellation: `_status_for_exit`). ADR-001 and ADR-014 do not place the adapter relative to the Engine (`rg -n "WorkflowEngineAdapter" docs/10_adr/`).
- **D3 ADR-003 Decision Detail 13**: says Approval is applied "after Routing is resolved". `run_approval_checks` (`scripts/agent/tool_approval.py`) runs before `ToolExecutor._raw_execute` resolves the route (`rg -n "resolve(" scripts/shared/tool_executor.py`).
- **D4 ADR-003 Decision Detail 9**: limits Registry updates to `apply_policy()`. `RuntimeToolRegistry.restore_policy()` (`scripts/shared/runtime_tool_registry.py`) reattaches a captured mapping for rollback from `scripts/agent/services/config_service_sync.py`.
- **D5 ADR-003 Decision Detail 15 and INV-04**: limit the static `ToolRegistry` to tests, documentation generation and startup drift validation. Three configuration validators also read it to check tool names: `scripts/agent/production_config_validator.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/config_builders.py` (`rg -n "get_registry()" scripts/agent`). They run before MCP discovery, so `RuntimeToolRegistry` is not available to them.
- **U1 ADR-004 manual audit** (Group 10 audit, "Classification of known paths"): does not classify the MDQ-to-RAG hint downgrade in `scripts/agent/mode_classification.py::classify_and_inject_mode`. It selects a pre-call prompt hint and replaces no failed execution path.
- **U4 ADR-013**: states that a grant expiring in the sweep is removed from the in-force generation, but not what happens to an already established SSE stream. `scripts/eventbus/subscribe_route.py` checks the grant when the stream is opened and does not re-check it inside the live loop (`rg -n "is_granted|effective_topics|current_generation" scripts/eventbus/subscribe_route.py`).

Not in scope because no action is needed: ADR-003 INV-02 names `ValueError` while `ToolRoutingError` (a `ValueError` subclass) is raised (D6); EventBus token comparison is not constant-time and ADR-013 does not require it; MCP 401 responses carry no `X-Request-Id`.

## Reason for Change
ADR bodies are the normative source and the checkers and reviewers read them literally. Stale "Not verified" labels hide existing evidence, and unstated implementation behavior (adapter status writes, approval ordering, registry rollback, config-name validation, stream lifetime) invites a later reviewer to report a false violation or to "fix" the code against the ADR.

## Implementation Intent
Follow the ADR Change Protocol (`docs/00_governance/governance_01_documentation-policy.md`): an edit that does not change a decision (E1 to E3) is made directly; an edit that changes or extends decision text goes in with a pending bullet citing an existing `AAL-NNN` entry, and the implementer writes no approver, date, or approval text. The ledger entries are written first so that `tools/check_adr_structure.py` finds each cited entry. Approval is a separate owner action recorded outside this Plan (sign-off channel: a comment on this `plans/` entry; the record must be a maintainer statement per approved item).

## Requirements
- `REQ-001`: Replace the stale "Not verified" clause of the ADR-008 INV-08 row with the two `TestSessionVectorMode` tests as evidence.
- `REQ-002`: Update the ADR-008 INV-21 and INV-22 rows and the `adr_01_index.md` INV-21 row to cite `TestEpisodicTableOwnership`, `TestEpisodicMemoryModel` and the recovery tests, keeping SHARED-003 open and stating that the owner's verification remains.
- `REQ-003`: Sync ADR-018 Decision Detail 7 and INV-04 to the text already approved on 2026-12-24 and list `tests/agent/test_lifecycle_audit_best_effort.py` and the best-effort `round_exec` tests under Automated Tests.
- `REQ-004`: Add the `WorkflowEngineAdapter` position to ADR-014 Decision Detail 1 as a pending amendment.
- `REQ-005`: Add pending amendments to ADR-003 Decision Detail 9 (snapshot restore), Decision Detail 13 (approval order) and Decision Detail 15 with INV-04 (configuration tool-name validation).
- `REQ-006`: Add the MDQ-to-RAG hint downgrade to the ADR-004 Group 10 manual audit classification as a pending amendment.
- `REQ-007`: Add the established-stream rule to ADR-013 as a pending amendment (new Decision Detail 20).
- `REQ-008`: Add ledger entries AAL-055 (ADR-014), AAL-056 (ADR-003), AAL-057 (ADR-004), AAL-058 (ADR-013) to `governance_03` Part 5 with Approver and Date `Not recorded`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Add AAL-055 to AAL-058 under Part 5 Active Items (six fields each, Approver and Date `Not recorded`). | A pending bullet must cite an existing ledger entry. | `REQ-008` / `AC-6` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md:389` Active Items holds only `AAL-054` at `:391`; no `AAL-055` or higher exists in the repository or in git history (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Edit the INV-08 row (`:280`), the INV-22 row (`:281`) and the INV-21 row (`:282`) of Automated Tests. | The INV-08 row says the `session` condition is Not verified although `test_session_default_skips_vec_when_disabled` asserts it; the INV-21 memory-model tests now exist. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `tests/db/test_sqlite_helper.py:822` `class TestSessionVectorMode` with `test_session_default_loads_vec_when_enabled` and `test_session_default_skips_vec_when_disabled`; `tests/db/test_session_vector_mode.py` `TestEpisodicTableOwnership` and `TestEpisodicMemoryModel` (checked in Step 3) | `tests/db/test_sqlite_helper.py`, `tests/db/test_session_vector_mode.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Edit the ADR-008 INV-21 row (`:231`) evidence list; no generated section is touched. | The row still lists only the retention half as verified. | `REQ-002` / `AC-2` | `docs/10_adr/adr_01_index.md:231` INV-21 row, `:232` INV-22 row says SHARED-003 stays open (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Sync Decision Detail 7 (`:100`) and INV-04 (`:236`); add the best-effort tests to Automated Tests (`:272`). | The 2026-12-24 approval bullet (`:336`) is not reflected in the decision text or the test list. | `REQ-003` / `AC-3` | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:336` approval bullet; `rg -n "lifecycle_audit_best_effort" docs/` returns nothing (checked in Step 3) | `tests/agent/test_lifecycle_audit_best_effort.py`, `tests/agent/test_tool_runner.py` | Verified |
| `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | Append the adapter sentence to the Workflow Engine bullet of Decision Detail 1 (`:59`); add the pending bullet under Approval Record. | The adapter creates the Task and writes `halted` for an exit the Engine never recorded; the ADR places it nowhere. | `REQ-004` / `AC-4` | `scripts/agent/workflow_engine_adapter.py:67` `_status_for_exit`, `:285` `update_task_status(..., "halted")`, `:381` `store.create_task` (checked in Step 3) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Edit Decision Detail 9 (`:104`), 13 (`:122`), 15 (`:132`) and INV-04 (`:312`); add the pending bullet. | `restore_policy()`, the approval order and the configuration tool-name validation are not described. | `REQ-005` / `AC-5` | `scripts/shared/runtime_tool_registry.py:324` `restore_policy`; `scripts/agent/services/config_service_sync.py:113` caller; `scripts/agent/production_config_validator.py:50`, `scripts/agent/services/config_validators.py:297`, `scripts/agent/config_builders.py:149` `get_registry()`; `scripts/agent/tool_runner.py:574` approval gate precedes `ToolExecutor` routing (checked in Step 3) | `tests/shared/test_route_resolver.py`, `tests/agent/test_tool_runner.py` | Verified |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Add one bullet under "Classification of known paths" (`:292`); add the pending bullet. | The manual audit lists the known paths but not the MDQ-to-RAG hint downgrade. | `REQ-006` / `AC-5` | `scripts/agent/mode_classification.py:105` downgrade on a missing `search_docs`; `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md:100` states it is a hint choice (checked in Step 3) | `tests/agent/test_mode_classification.py` | Verified |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Add Decision Detail 20 after `:119`; add the pending bullet. | Decision Detail 19 covers the expiry window but not an established SSE stream. | `REQ-007` / `AC-5` | `scripts/eventbus/subscribe_route.py:320` `effective_topics` at open; no grant check in the live loop (checked in Step 3) | `tests/eventbus/test_eventbus_consumer_authorization.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Change Protocol, Pending Amendment Form, Acceptance Evidence Standard. | `REQ-004` to `REQ-008` |
| `tests/db/test_sqlite_helper.py` | Evidence for the INV-08 row. | `REQ-001` |
| `tests/db/test_session_vector_mode.py` | Evidence for INV-21. | `REQ-002` |
| `tests/integration/test_session_recovery.py` | Recovery half of INV-21: `test_e06_vector_disabled_session_is_restored_from_a_verified_backup` and `test_e07_invalid_backup_is_rejected_and_the_live_database_is_untouched`, already cited by the `adr_01_index.md` INV-21 row (sufficiency is the owner's call). | `REQ-002` |
| `scripts/agent/workflow_engine_adapter.py` | Behavior described by the ADR-014 sentence. | `REQ-004` |
| `scripts/agent/mode_classification.py` | Behavior classified in ADR-004. | `REQ-006` |
| `scripts/eventbus/subscribe_route.py` | Behavior described by ADR-013 Decision Detail 20. | `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the ADR-008 INV-08 row cites the two `TestSessionVectorMode` tests and no longer says the `session` condition is Not verified.
- `AC-2` (`REQ-002`): the ADR-008 INV-21 and INV-22 rows and the `adr_01_index.md` INV-21 row cite the new tests; SHARED-003 remains open.
- `AC-3` (`REQ-003`): ADR-018 Decision Detail 7 and INV-04 state the lifecycle best-effort rule using the approved 2026-12-24 wording, and Automated Tests lists the two test files.
- `AC-4` (`REQ-004`): ADR-014 Decision Detail 1 carries the adapter sentence and a pending bullet citing AAL-055.
- `AC-5` (`REQ-005`, `REQ-006`, `REQ-007`): ADR-003 (AAL-056), ADR-004 (AAL-057) and ADR-013 (AAL-058) carry the amended text and a pending bullet each; `## Status` stays `Accepted`.
- `AC-6` (`REQ-008`): AAL-055 to AAL-058 exist in `governance_03` with Approver and Date `Not recorded`.
- `AC-7` (`REQ-001` to `REQ-008`): `check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, `generate_adr_authority.py --check`, `check_known_deviation_sync.py` and `run_validation_gates.py` pass, and no approver name, date or approval text was written for a pending item.

## Tests
No test is added: the cited tests already pass (`uv run pytest tests/db/test_sqlite_helper.py tests/db/test_session_vector_mode.py tests/agent/test_lifecycle_audit_best_effort.py tests/agent/test_tool_runner.py -q`, `REQ-001` to `REQ-003`). Each branch of this change is a documentation edit verified by the checkers in `AC-7`.

## Documentation Impact
The seven ADRs and the governance_03 ledger are the change itself (`REQ-001` to `REQ-008`). No Guide, Reference or Operations document needs an edit: the pending items describe behavior those documents already describe (`docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` was corrected in commit `c0fee9eb4`).

## Assumptions
- The next free ledger numbers are AAL-055 to AAL-058 (highest present `AAL-054`; `git log --all -S"AAL-055"` finds none).
- The owner has not yet decided U4; this Plan assumes the documentation option and withdraws `REQ-007` if the owner picks live re-checking.
- The overlap on `governance_03` with the Plans ctxasm001, cmdrm001 and sqlres001 is compatible: they edit the `AGENT-014` entry and a Part 2 record, while this Plan only appends entries under Part 5 Active Items (checked in Step 8b).
- Evidence revision `c0fee9eb4` was written by hand because `check_evidence_freshness.py record` refuses while `governance_03` carries another session's uncommitted NC-013/NC-014 line-number edit; that diff does not move any line this Plan cites.
- Approval of pending items happens after this Plan and is recorded by the owner; it is not part of any Phase here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | U4: document connect-time grant evaluation, or re-check the grant in the SSE live loop. | The owner's choice; ADR-013 is silent on established streams. | Owner statement on this Plan entry; if live re-check, withdraw `REQ-007` and file a code issue. Resolved 2026-12-25: the user chose the documentation option, so `REQ-007` stands and no code issue is filed. This records the choice only; approval of the pending ADR-013 bullet (AAL-058) is not recorded. | False |
| UNK-02 | Whether `tests/integration/test_session_recovery.py` (e06, e07) satisfies the "recovered only from a verified SQLite backup" half of ADR-008 INV-21. | No owner review of those tests against INV-21 wording (the index row already cites them). | Phase 1 states only what the cited tests assert; the owner decides closure of SHARED-003. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: four ledger entries appended; checked by `check_adr_structure.py` | 67 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low: three table rows, evidence text only | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low: one table row outside the generated sections | 39 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Medium: Decision text sync on an approved decision | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | Modify | Medium: pending decision text | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Medium: three pending decision texts and one invariant | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Modify | Low: one audit bullet, pending | 16 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify | Low: one new Decision Detail, pending | 15 | High (100% single author) | not applicable (rsynced) |

## Design
- **Classification** (from the 2026-12-25 review): E1 to E3 correct evidence or sync text that already has an approval bullet, so they need no new approval; D1, D3, D4, D5, U1 and U4 add or change decision text, so they use the Pending Amendment Form.
- **Proposed wording** (final text is fixed at implementation after re-reading the target paragraph):
  - D1, appended to the Workflow Engine bullet of ADR-014 Decision Detail 1: "`WorkflowEngineAdapter` (`scripts/agent/workflow_engine_adapter.py`) is the Engine-side wiring of a turn: it creates the Task through `StateStore` and writes a task status only for an exit the Workflow Engine did not record (a turn-entry failure before the Engine runs, or a cancellation). It never decides stage transitions or retries and never overwrites a status the Engine wrote."
  - D3, ADR-003 Decision Detail 13: replace "applied after Routing is resolved (risk can vary with arguments)" with "applied once per call before dispatch (`agent/tool_approval.py`), from the call arguments and the `RuntimeToolRegistry` classification of the Tool (risk can vary with arguments); it is independent of Routing resolution, which `ToolExecutor` performs later".
  - D4, appended to ADR-003 Decision Detail 9: "`RuntimeToolRegistry.restore_policy()` is the only other mutation: it reattaches, in one assignment, the mapping captured by the paired snapshot before `apply_policy()` ran, so a failed configuration reload leaves the previous mapping in force. It applies no policy and creates no entry."
  - D5, appended to ADR-003 Decision Detail 15 and INV-04: "It may also be read to check that configured Tool names (for example `disabled_tools`) are registered, in `agent/production_config_validator.py`, `agent/services/config_validators.py` and `agent/config_builders.py`, which run before Discovery; this makes no Routing decision."
  - U1, new bullet under ADR-004 "Classification of known paths": "**MDQ-to-RAG hint downgrade** (`mode_classification.py`): not a Destination substitution. It chooses which routing hint is injected into the prompt when `search_docs` is absent from `RuntimeToolRegistry`; no failed execution path is replaced, and a RAG tool failure still surfaces as an error."
  - U4, new ADR-013 Decision Detail 20: "**Established streams.** A grant is evaluated when a Subscribe is opened. Removal or expiry of the grant does not close an established SSE stream; it takes effect at the next Subscribe, so the exposure is bounded by the stream's lifetime in addition to the window in Decision Detail 19."
  - E3, appended to ADR-018 Decision Detail 7: "The lifecycle and telemetry records (`turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec`) and the approval record of a read-only or denied call are likewise best-effort, counted and reported (owner approval of 2026-12-24)."
- **Ordering**: ledger entries first (Phase 1), then the ADRs, so each pending bullet cites an existing entry. Persisted schema check: not applicable (no DDL).
- **Rejected**: moving approval after Routing (changes behavior), moving task-status writes into the Engine (large refactor, no benefit), a static check forcing `RuntimeToolRegistry` for config validation (it does not exist before Discovery).

## Implementation steps
1. **Phase 1: Ledger entries**
   - [ ] Add AAL-055 to AAL-058 (`REQ-008`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
2. **Phase 2: Evidence and wording edits (no new approval)**
   - [ ] Edit the ADR-008 INV-08, INV-22 and INV-21 rows (`REQ-001`, `REQ-002`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`)
   - [ ] Edit the `adr_01_index.md` INV-21 row (`REQ-002`; `docs/10_adr/adr_01_index.md`)
   - [ ] Sync ADR-018 Decision Detail 7, INV-04 and Automated Tests (`REQ-003`; `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`)
3. **Phase 3: Pending amendments**
   - [ ] ADR-014 Decision Detail 1 and pending bullet citing AAL-055 (`REQ-004`; `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`)
   - [ ] ADR-003 Decision Details 9, 13, 15, INV-04 and pending bullet citing AAL-056 (`REQ-005`; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
   - [ ] ADR-004 audit classification and pending bullet citing AAL-057 (`REQ-006`; `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`)
   - [ ] ADR-013 Decision Detail 20 and pending bullet citing AAL-058 (`REQ-007`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`)
4. **Phase 4: Verification (documentation only; no `scripts/` or `config/` change, so no deploy step)**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py` (`REQ-001` to `REQ-008`; all target files)

### Release units
**Unit**: pending-amendment ledger | **Phases**: 1, 3 | **Reason**: a pending bullet in Phase 3 fails `tools/check_adr_structure.py` until its ledger entry from Phase 1 exists, so the two phases are committed together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/10_adr/` | Static | `uv run python tools/check_adr_structure.py && uv run python tools/check_adr_reference.py && uv run python tools/check_adr_invariant_matrix.py && uv run python tools/check_adr_authority.py && uv run python tools/generate_adr_authority.py --check && uv run python tools/check_known_deviation_sync.py` | No finding | All pass on 2026-12-25 before any change (adr_structure, adr_reference, adr_invariant_matrix, adr_authority, generate --check) |
| Cited tests | Unit | `uv run pytest tests/db/test_sqlite_helper.py tests/db/test_session_vector_mode.py tests/agent/test_lifecycle_audit_best_effort.py tests/agent/test_tool_runner.py -q` | Pass | Pass on 2026-12-25 (136 passed for the two changed files after rebase; the other two pass in the 5811-test `tests/agent` run) |
| changed lines | Coverage | `N/A: no scripts/ Python target` | N/A | N/A |
| documentation | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run: no change yet |

## Risks
- **Risk**: A pending bullet is read as approved text and implemented. → **Mitigation**: `## Status` stays `Accepted`, each bullet cites a ledger entry with Approver `Not recorded`, and governance_01 "Reading an Accepted ADR with Pending Amendments" forbids implementing from it.
- **Risk**: The owner rejects an item (for example U4 chooses live re-checking). → **Mitigation**: withdrawal per governance_01 reverts the ADR text through version control and removes the bullet and ledger entry together; each item is independent of the others.
- **Risk**: The INV-21 evidence is read as closing SHARED-003. → **Mitigation**: the edited rows keep SHARED-003 open and name the owner verification as the remaining step.
- **Risk**: ADR text edited while another session also edits the same ADR. → **Mitigation**: re-read each target paragraph immediately before editing and check `git status --short -- <path>` first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Ledger entries AAL-055 to AAL-058 | Completed | — | 20261225-103621 |  |
| 2 | Evidence and wording edits (ADR-008, index, ADR-018) | Completed | — | 20261225-103621 |  |
| 3 | Pending amendments (ADR-014, ADR-003, ADR-004, ADR-013) | Completed | — | 20261225-103621 |  |
| 4 | Checkers and validation gates | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-101926_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-101926_02_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-101926_03_docs_10_adr_adr_01_index.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-101926_04_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-101926_05_docs_10_adr_adr_02_02_014_agent-control-plane-responsibility-boundaries.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-101926_06_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-101926_07_docs_10_adr_adr_02_01_004_platform-environment-failure-handling-policy.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-101926_08_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-101436
- **Evidence revision**: c0fee9eb4c5c1bde27dc0af8ec83303ff17239af
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-008 | Implementation Intent; Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-001 | Problem E1; Required Changes | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 2 | AC-1, AC-2 | `tests/db/test_sqlite_helper.py`, `tests/db/test_session_vector_mode.py` | Confirmed by repository evidence |
| REQ-002 | Problem E2; Required Changes | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 2 | AC-1, AC-2 | `tests/db/test_sqlite_helper.py`, `tests/db/test_session_vector_mode.py` | Confirmed by repository evidence |
| REQ-002 | Problem E2; Required Changes | `docs/10_adr/adr_01_index.md` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-003 | Problem E3; Required Changes | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 2 | AC-3 | `tests/agent/test_lifecycle_audit_best_effort.py`, `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-004 | Problem D1; Required Changes | `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | 3 | AC-4 | `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-005 | Problem D3, D4, D5; Required Changes | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 3 | AC-5 | `tests/shared/test_route_resolver.py`, `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-006 | Problem U1; Required Changes | `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | 3 | AC-5 | `tests/agent/test_mode_classification.py` | Derived from confirmed evidence |
| REQ-007 | Problem U4; Unresolved Questions | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 3 | AC-5 | `tests/eventbus/test_eventbus_consumer_authorization.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-101926 -->
