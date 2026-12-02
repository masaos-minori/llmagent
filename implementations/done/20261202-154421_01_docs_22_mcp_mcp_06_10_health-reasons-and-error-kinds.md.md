# Implementation Procedure: docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md

## Goal
- Rebuild the file as one section per health contract, delegate audit-query guidance to the canonical runbook, correct the `health_reason` priority table, and move serialization statistics out (`REQ-001`: audit delegation; `REQ-002`: contract separation; `REQ-003`: priority correction; `REQ-004`: MDQ provenance; `REQ-005`: moved content). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md` on this file: sequencing dependency — the editorial pass runs after this Plan is implemented and may not reverse the wording recorded here.
- The Issue premise that operators are directed to a removed audit file is disconfirmed: the audit destination is still written in code (`scripts/agent/factory.py`, `_build_audit_logger()`); the rewrite does not present JSON Lines as legacy (user decision recorded in the issue cycle).
- No inbound heading anchors to this file exist (Step 2, re-verified 2026-12-02); re-check before renaming any heading (`REQ-007`).
- `UNK-01`/`UNK-03`: the pending `audit.sqlite` decision is recorded as a Needs Confirmation item, delegation by reference only, no query command; the pending canonical audit runbook assumption stays per the Plan.
- `UNK-02`: the three untested MDQ readiness rows are kept as current contract with implementation evidence and recorded as a verification gap.
- Adversarial verification 2026-12-02 (full pass, no Evidence revision recorded on the Plan): every Method claim matches current source — `extract_health_reason()` six priorities and the `None` result, `_readiness_condition()` and `READY_CONDITION_*`, `_build_audit_logger()` writing JSON-lines to `audit_log_file`, `tool_exec` `error_type`, constant ownership, `retry_after_seconds()`, the tool-versus-transport boundary, `ToolTransportInvoker` counters versus `AgentContext.stats.stat_tool_errors`, and every cited test node exists. No claim needed correction.
- Refinement recorded from the code read: `summarize_dependencies()` returns every entry whose status is not `ok`, not only required ones, and `summarize_details()` returns every detail entry rather than the first; the Plan's "first failed required dependency" and "first non-ok component" wording comes from the module docstring. The document states priorities 3 and 4 as assembled, truncated summaries.
- Scope conflict resolved by user decision (2026-12-02): `REQ-001` requires the pending `audit.sqlite` decision to be recorded as a Needs Confirmation item, which `rules/tool-gates.md` enforces as registration in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2, while `AC-005` states no documentation outside the two target files is changed. The user chose registration, so `NC-004` was added to the inventory and the inline marker in the target doc points to it; `AC-005` is read as excluding the governance registration.

## Design decisions
- The health document owns no audit query command; audit guidance is delegated by reference to `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and the audit/application-log boundary is stated as the code implements it (`REQ-001`).
- Capability state and reason code are stated as separate axes; the display reason is free text outside the closed vocabulary, and availability hints never gate, reroute, or retry (`REQ-002`).

## Alternatives considered
N/A: the per-contract section structure is fixed by the Plan's Implementation Intent; no alternative structure.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

### Procedure
- Reorganize into one section per contract, each stating producer and consumer responsibilities (step 1).
- Replace the `jq` example at `:117` with the delegation reference and the audit boundary, plus the Needs Confirmation record for the pending `audit.sqlite` decision (step 2).
- Move test provenance to a Verification section and record the three untested MDQ rows as a verification gap; move the statistics block out and leave a pointer (step 3).

### Method
- Priority table corrected to `scripts/agent/shared/health_models.py` (`extract_health_reason()`): six priorities (reason, message, dependencies summary, details summary, `operator_action_required`, `restart_recommended`), `None` when nothing matches, two-source `restart_recommended` semantics kept (re-verified 2026-12-02; pinned by `tests/agent/shared/test_mcp_health_interpretation.py`).
- MDQ readiness rows verified against `scripts/mcp_servers/mdq/health_check.py` (`_readiness_condition()`, `READY_CONDITION_*`): condition names are labels; `ready` is derived from the dependency result plus the posture's validated flag; the three untested rows are `rebuild_in_progress`, `degraded`, `inconsistent` (`test_degraded_body_names_the_capability_as_unavailable` pins display naming only, not the readiness decision).
- Audit boundary from `scripts/agent/factory.py` (`_build_audit_logger()`), `scripts/agent/tool_audit.py` (`tool_exec` events with `error_type`), `scripts/shared/logger.py`: audit records are JSON-lines events on the file named by `audit_log_file`; per-server application logs are not audit evidence.

### Details
- Keep the closed reason-code vocabulary and strict parser facts from `scripts/shared/mcp_health_contract.py`, capability states `ok`/`degraded`/`unavailable`, constant ownership outside the contract module, and circuit-derived hints from `scripts/shared/mcp_health.py` (`retry_after_seconds`).
- Write no command for an interface not found in source or an approved specification (per-step constraint); remove implementation-history and decision-number narration where governance does not require it.

## Compatibility considerations
- Keep the state/effect consistency with the routing-authority wording established by `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md` (that plan links to this document; availability-hint wording must stay consistent).
- The other `audit.log` docs listed in the Plan's Out-of-Scope were confirmed accurate; report the hits, do not modify them (`REQ-006`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass on the changed file (REQ-007, AC-007).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py` (`rules/tool-gates.md` docs rows).
- `rg -n 'audit\.log' docs/` before and after; every remaining hit is either the delegation target or a reported no-change hit (AC-006).
- Re-check inbound anchors after the heading restructure (step 4).

## Completion criteria
- No audit query command of its own; delegation by reference; no unapproved target state documented as current (AC-001).
- Contract axes unconfusable; producer and consumer responsibilities explicit per section (AC-002); the priority table matches the tested behavior (AC-003).
- Untested MDQ rows recorded as a gap in a Verification section (AC-004); scheduling and serialization content reduced to a pointer (AC-005); front matter, guard blocks, and anchors preserved (AC-006).

## Out of Scope
- The audit runbook itself and the other `audit.log` documents (report only, `REQ-006`).
- Routing and dedup documents; global Markdown cleanup (`editdocs004`).
- Any code change and any test addition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-170000 | 20261202-172000 | Rewrote as one section per contract with producer/consumer responsibilities; priority table corrected to the six priorities and the None result; audit jq example replaced by delegation to mcp_06_05 plus the audit/application-log boundary; MDQ provenance moved to a Verification section with the untested-row gap; statistics block moved out (pointer kept). NC-004 registered in governance_03 per user decision. |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | 20261202-172000 | 20261202-173000 | run_validation_gates.py pass; check_docs_structure.py, check_docs_quality.py, check_docs_consistency.py --domain mcp, check_docs_content_policy.py, check_needs_confirmation_inventory.py pass. audit.log before/after: target file now has no audit query command of its own; remaining hits are the delegation target and the reported no-change files. No inbound heading anchors. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation change |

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
- **Requirement ID**: `REQ-001` (audit delegation), `REQ-002` (contract separation), `REQ-003` (priority table), `REQ-004` (MDQ provenance), `REQ-005` (statistics moved out), `REQ-006` (report-only hits), `REQ-007` (preservation and gates)
- **Source issue**: `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-142205_healthdocs003_mcp-health-doc-rebuild.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-154421
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
