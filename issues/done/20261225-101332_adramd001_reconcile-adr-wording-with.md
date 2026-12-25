# Reconcile ADR wording with implementation and verification evidence

## Priority
Medium

## Summary
A cross-ADR consistency review (memo-issue.md work items 01 to 06, 2026-12-25) found no contradiction between ADR decisions and no authority-model defect, but eight places where ADR wording or verification evidence no longer matches the implementation or the owner-approved decisions. File them as one change set: wording and evidence fixes that need no new approval, and decision-text changes that go in only as ADR Pending Amendments awaiting the repository owner.

## Background
- `uv run python tools/check_adr_authority.py`, `tools/generate_adr_authority.py --check`, `tools/check_adr_reference.py`, `tools/check_adr_structure.py` and `tools/check_adr_invariant_matrix.py` all pass; the authority model itself needs no change.
- The review found three kinds of finding: stale evidence (ADR-008, ADR-018), implementation behavior that the ADR text does not describe (ADR-003, ADR-014, ADR-013), and an uncategorized path in a manual audit (ADR-004).
- Already done and out of this issue: the `_run_approval_gate` docstring, the `mcp_05_04` wording and the INV-21 memory-model tests (commits `1c15d8db9`, `c0fee9eb4`), and the three stale `test_tool_runner.py` tests.

## Problem
Each item below was verified against current source (commands in parentheses).

Wording or evidence only (no decision changes):
- **E1 ADR-008 INV-08 row** (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, Automated Tests table): says the `session` enablement condition "is Not verified", but `tests/db/test_sqlite_helper.py::TestSessionVectorMode::test_session_default_skips_vec_when_disabled` and `::test_session_default_loads_vec_when_enabled` assert it (`rg -n "class TestSessionVectorMode" tests/db/test_sqlite_helper.py`).
- **E2 ADR-008 INV-21 / INV-22 rows and `docs/10_adr/adr_01_index.md` INV-21 row**: say the memory-model scope is Not verified (SHARED-003), but `tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership` and `::TestEpisodicMemoryModel` now assert that Episodic tables exist only in `session.sqlite`, that no store declares another long-term memory table, and that no memory or episodic slash command exists (`rg -n "class TestEpisodic" tests/db/test_session_vector_mode.py`). The verified-backup recovery half is covered by `tests/db/test_db_recovery.py` and `tests/db/test_recovery_drill.py`; whether that is sufficient is the owner's call.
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
Follow the ADR Change Protocol (`docs/00_governance/governance_01_documentation-policy.md`):
- E1 to E3 are wording or evidence edits made directly; they do not reopen approval.
- D1, D3, D4, D5, U1 and U4 change or extend decision text, so each is written into the ADR together with a `Current Decision Approval (pending)` bullet and an ADR Approval Ledger entry (`AAL-NNN`) in `governance_03`. The implementer does not write approval text or approver or date values.
- For U4 the owner chooses between documenting connect-time evaluation (default proposed here) and a code change that re-checks the grant in the live loop; only the documentation option is in this issue, and the code option is a separate issue if chosen.
- After the owner approves, a follow-up closes the pending bullets, and the owner decides whether SHARED-003 can be closed (INV-20 to INV-22 verification).

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- `docs/10_adr/adr_01_index.md` (INV-21 row; generated sections are not touched)
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
- `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
- `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (Part 5 ledger entries only)
- `config/adr_authority.toml` only if a front matter `related` or edge change becomes necessary (not expected)

## Required Changes
- E1: replace the "Not verified" clause of the ADR-008 INV-08 row with the two `TestSessionVectorMode` tests as evidence.
- E2: update the ADR-008 INV-21 and INV-22 rows and the `adr_01_index.md` INV-21 row to cite `TestEpisodicTableOwnership`, `TestEpisodicMemoryModel` and the recovery tests; keep SHARED-003 open and name its remaining owner step.
- E3: sync ADR-018 Decision Detail 7 and INV-04 wording to the 2026-12-24 approved text, and list `tests/agent/test_lifecycle_audit_best_effort.py` and the best-effort `round_exec` coverage in `tests/agent/test_tool_runner.py` under Automated Tests.
- D1: add to ADR-014 Decision Detail 1 that `WorkflowEngineAdapter` is the Engine-side wiring; it may create the Task and write a status only for an exit the Engine did not record, and never decides stage transitions or retries. Pending bullet plus AAL entry.
- D3: reword ADR-003 Decision Detail 13 to the implemented order: the approval decision is made per call from the call's arguments and the Registry classification, before the route is resolved, and does not depend on Routing. Pending bullet plus AAL entry.
- D4: add the snapshot restore of `RuntimeToolRegistry` to ADR-003 Decision Detail 9 as the only other mutation, limited to reattaching a mapping captured before `apply_policy()`. Pending bullet plus AAL entry.
- D5: add configuration tool-name validation (`disabled_tools` and similar) to ADR-003 Decision Detail 15 and INV-04 as a permitted use that makes no Routing decision. Pending bullet plus AAL entry.
- U1: add the MDQ-to-RAG hint downgrade to the ADR-004 Group 10 manual audit classification as "not a Destination substitution: a pre-call hint choice". Pending bullet plus AAL entry.
- U4: add to ADR-013 that grants are evaluated when a Subscribe is opened and an established stream continues until it closes; revocation takes effect on the next connect. Pending bullet plus AAL entry. If the owner instead chooses live re-checking, withdraw this item per "Withdrawal of pending text" and file the code issue.
- Add one AAL entry per ADR (ADR-003, ADR-004, ADR-013, ADR-014) to `governance_03` Part 5 using the next free `AAL-NNN`, with Approver and Date `Not recorded`.

## Constraints
- An Accepted ADR keeps `## Status` `Accepted`; pending text is not an implementation instruction (governance_01 "Reading an Accepted ADR with Pending Amendments").
- No code change; do not alter approved Decision text other than E3's sync of text that already has an approval bullet.
- ADR and docs content is written in English.
- `docs/10_adr/adr_01_index.md` generated sections stay untouched (ADR-016 INV-03).

## Acceptance Criteria
- Every E and pending item above is reflected as specified, and each decision-text change has a pending bullet that cites an existing `AAL-NNN` entry.
- `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, `generate_adr_authority.py --check` and `check_known_deviation_sync.py` pass.
- `uv run python tools/run_validation_gates.py` reports no failing gate.
- No Approval Record bullet, approver or date is written for any pending item.

## Testing Expectations
Documentation-only: the checkers listed in Acceptance Criteria. No pytest change is required; the tests cited as evidence already pass (`uv run pytest tests/db/test_sqlite_helper.py tests/db/test_session_vector_mode.py tests/agent/test_lifecycle_audit_best_effort.py tests/agent/test_tool_runner.py -q`).

## Documentation Impact
The seven ADRs and the governance_03 ledger listed under Target Files or Areas. No Guide or Reference document changes; the pending items describe behavior the documents already describe.

## Out of Scope
- Changing any implementation, including the grant re-check in the SSE live loop and moving approval after Routing.
- ADR-016 authority model, `config/adr_authority.toml` ownership, and generated index sections.
- D2 (docstring, already fixed), D6, the EventBus token comparison and the MCP 401 header.
- Closing SHARED-003 or approving any pending bullet (owner actions).

## Dependencies
N/A: none

## Unresolved Questions
- U4: documentation of connect-time evaluation, or a code change that re-checks the grant in the live loop? Needs the repository owner; this issue assumes documentation.
- Whether the recovery tests (`tests/db/test_db_recovery.py`, `tests/db/test_recovery_drill.py`) satisfy the "recovered only from a verified SQLite backup" half of ADR-008 INV-21 is not confirmed; E2 states only what the cited tests assert.

## AI Implementation Instruction
Edit only the files under Target Files or Areas. Quote current ADR text before editing and keep each edit minimal. Do not write approval text, approver names or dates. Run the checkers and the validation gates before finishing, and do not commit unless asked.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-101332
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
