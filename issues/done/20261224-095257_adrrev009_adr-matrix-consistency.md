# Fix ADR matrix, index, and checker consistency findings from the ADR review

## Priority
Medium

## Summary
The ADR review left several consistency defects, some verified and some reported only by review agents. Verify each, then fix the confirmed ones.

## Background
Verified in this session:
- `tools/check_db_separation.py` `_QUALIFIED_RE` matches only the aliases rag, session, workflow, eventbus, mdq; it does not cover `mcp_dedup.` or `audit.` (command: `sed -n 225,227p tools/check_db_separation.py`).
- ADR-018 Constraints say "no Unix domain socket server or client" (verified 2026-12-02) while `scripts/audit_store/` contains writer code.
- Adversarial verification result (narrows the first draft):
  - REFUTED as defects: the two ADR-004 matrix rows for INV-07 and INV-10 describe distinct behaviors (startup aborts for safety and integrity classes: Partial; server posture FAILED: Confirmed), and the index carries two matching rows (`adr_01_index.md` lines 207 and 208) whose scopes differ, so the Partial status in the Pipeline Mapping Summary is consistent. ADR-013 INV-04 and INV-06 index citations point to existing tests (`test_load_config_rejects_unknown_key`, `test_load_config_rejects_wrong_type`, `test_non_loopback_host_raises_value_error` exist in `tests/eventbus/test_eventbus_config.py`) and their Partial wording names the unverified scope precisely.
  - CONFIRMED and safe to fix: the `_QUALIFIED_RE` extension (`rg -n -i "\b(FROM|JOIN)\s+(mcp_dedup|audit)\.\w+" scripts tools` finds no existing use, so no legitimate code is flagged); the stale ADR-018 constraint (`scripts/audit_store/socket_writer.py`, `client.py`, and `ipc_protocol.py` exist); and the Pipeline Mapping Summary omission: the index row for ADR-008 INV-21 says Partial, but the "CI (pull request), Partial" summary line lists only ADR-008 INV-19, INV-20 and INV-22.
Agent-reported, not verified (Needs confirmation): ADR-009 query/index token drift; a missing authority target for failure classification; cross-store restore order (ADR-008); ADR-004 Group 7 / INV-09 has no applicable component; ADR-017 threat model does not state the same-UID limit or token strength; MCP failure_category and registry authority (MCP-003/004).

## Problem
Stale or inconsistent references reduce trust in the verification matrix and the checker coverage.

## Reason for Change
Non-blocking consistency; fix while the review is fresh.

## Implementation Intent
Step 1: confirm each item with a command and record the result. Step 2: fix the confirmed ones, using the pending form where decision text changes. Split any item that grows into its own issue.

## Target Files or Areas
- `tools/check_db_separation.py` and its tests
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_01_index.md`
- ADR-004, ADR-008, ADR-009, ADR-013, ADR-017 only as read targets for the remaining agent-reported items

## Required Changes
- Extend `_QUALIFIED_RE` to the `mcp_dedup` and `audit` aliases with a test, after checking that no legitimate use would be flagged.
- Update the ADR-018 Constraints sentence to the current state (wording of a verified fact).
- Add ADR-008 INV-21 to the Partial line of the Pipeline Mapping Summary in `docs/10_adr/adr_01_index.md`.
- Verify the remaining agent-reported items one by one; confirmed ones are filed as separate issues, not fixed here.

## Constraints
- Decision-changing edits need an owner approval record.

## Acceptance Criteria
- Each listed item is recorded as fixed, refuted, or split into a new issue.
- `uv run pytest tests/ -k db_separation -q`, ADR checkers, and validation gates pass.

## Testing Expectations
Unit test for the regex extension (positive and negative cases); documentation checks.

## Documentation Impact
ADR-018 (Constraints) and the ADR index Pipeline Mapping Summary; other documents only if confirmed and filed separately.

## Out of Scope
- New ADR decisions; unverified items stay unchanged unless confirmed.

## Dependencies
- Coordinate with issues/20261224-095254_adrrev006_adr008-remove-store-count.md for ADR-008 edits.

## Unresolved Questions
- Each agent-reported item above: 不明 until verified.

## AI Implementation Instruction
Verify before editing. Do not fix an item you could not confirm; report it instead.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095257
- **Related target files**: `tools/check_db_separation.py`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
