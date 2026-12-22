# Reconcile stale AGENT-001 and SHARED-003 Known Issues with current code

## Priority
Medium

## Summary
Two active Known Issues in the governance ledger describe implementation gaps that the current code no longer has. Update the ledger (and the matching ADR Known Deviation and index entries) to the verified state, and narrow SHARED-004.

## Background
Source: `memo-issue.md` (OVR-GOV-04), re-verified on 2026-12-22 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
- AGENT-001 says no startup check reads an embedding dimension and that the two pins carry `@pytest.mark.skip`. Current `scripts/agent/startup_validation.py` defines `_check_embedding_dimensions` (records `embedding_dimensions`, compares `memory_embed_dim`), `config/agent.toml` has `memory_embed_dim`, and `tests/agent/test_startup_memory_failures.py` has no skip marker (8 tests passed locally).
- SHARED-003 says the `session` `vec0` enablement switch is unimplemented and that `scripts/db/helper.py` loads it unconditionally. Current code has `DbConfig.session_vector_enabled`, a branch in `scripts/db/helper.py` (around line 167), and a vector-mode schema builder in `scripts/db/schema_sql.py`; `tests/db/test_session_vector_mode.py` passed (9 tests).
- SHARED-004 depends on SHARED-003 for the memory-model scope of INV-21; the retention half is already implemented and tested.
- AGENT-001's Resolution Target also requires the check to be "deployed under /opt/llm/"; deployment state was not verified here.

## Problem
The ledger lists resolved implementation gaps as open, which misdirects work, while the Resolution Rules forbid closing an item without evidence for every resolution condition.

## Reason for Change
The tests that pin the check now pass, so the ledger is stale today; leaving it makes later audits start from false gaps. Not time-critical beyond that.

## Implementation Intent
Build one evidence table per item (approved intent, code, tests, unresolved scope). Remove an entry only when all its resolution conditions are evidenced; otherwise narrow Summary, Observed Implementation, and Resolution Target to the remaining gap (for example, deployment verification or the INV-21 memory-model scope). Synchronize ADR-008 Known Deviations and `docs/10_adr/adr_01_index.md`, and keep NC-013, NC-014, and AAL-044 untouched.

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- `docs/10_adr/adr_01_index.md`
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
- `scripts/agent/startup_validation.py`, `scripts/db/config.py`, `scripts/db/helper.py`, `scripts/db/schema_sql.py` (read-only evidence)

## Required Changes
- Verify the `embedding_dimensions` check and its tests, and confirm whether `plans/20261209-201423_test002_embedding-dimension-pins.md` (cited by AGENT-001) is archived or complete.
- Verify `session_vector_enabled` behavior with the vector-disabled schema tests.
- Update or remove AGENT-001 and SHARED-003 per the Resolution Rules; narrow SHARED-004 accordingly.
- Update ADR-008 Known Deviations and the ADR index so references agree.

## Constraints
- A documentation-only edit cannot close a design-versus-code conflict without implementation evidence (ledger Resolution Rules).
- Keep NC-013, NC-014, and AAL-044 open and unchanged.
- Docs are written in English.

## Acceptance Criteria
- [ ] No resolved implementation gap remains described as open, and no partially verified item is closed silently.
- [ ] Each remaining item names the exact unresolved scope.
- [ ] ADR Known Deviations, ADR index, and the operations document agree with the ledger.
- [ ] `tools/check_issue_inventory_conformance.py` and `tools/check_known_deviation_sync.py` report no new finding.

## Testing Expectations
Run `uv run pytest tests/agent/test_startup_memory_failures.py tests/db/test_session_vector_mode.py tests/tools/test_removed_memory_surface_scan.py -q` as evidence, plus the inventory conformance, Known Deviation sync, ADR structure, and invariant matrix checks via `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Yes. Known Issues (status, observed implementation, resolution target) and ADR Known Deviation and index entries.

## Out of Scope
- Changing production code or tests.
- Deciding NC-013 or NC-014, or approving AAL-044.
- Deploying anything to `/opt/llm/`.

## Dependencies
- Related: `issues/20261222-113436_overview001_store-recovery-contract-conflict.md` (both edit ADR-008; apply one at a time).

## Unresolved Questions
- Is the `embedding_dimensions` check deployed under `/opt/llm/`? Unknown; this decides whether AGENT-001 is removed or narrowed to deployment.
- Is the INV-21 memory-model scope (Episodic tables only in `session.sqlite`, recovery only from a verified backup) verified? Unknown; it decides whether SHARED-003 and SHARED-004 remain.

## AI Implementation Instruction
Edit the ledger and ADR entries only. Do not remove any entry without citing evidence for every resolution condition. If deployment cannot be verified from the repository, keep the entry narrowed rather than closed and report it.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-113437
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
