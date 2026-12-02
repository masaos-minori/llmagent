# Plan: Rebuild the MCP health document around the current health and audit contracts

## Goal
- Rebuild `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` as a set of separate, code-matched
  contracts (producer schema, parser, capability states, closed reason codes, availability hints,
  display-only reason, error taxonomy), delegate audit-query guidance to the canonical audit runbook,
  and move serialization statistics to the canonical serialization document. Documentation only.

## Priority
High

## Scope
- **In-Scope**:
  - Restructure `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` into one section per contract,
    each stating producer and consumer responsibilities.
  - Replace the duplicated `audit.log` `jq` example with a delegation reference to the canonical audit
    runbook `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and state the audit/application-log boundary as
    the current code implements it.
  - Correct the `health_reason` priority table against `scripts/agent/shared/health_models.py`
    (`extract_health_reason()`), which the document currently understates.
  - Verify each MDQ readiness row against `scripts/mcp_servers/mdq/health_check.py`, move test provenance
    to a Verification section, and record the untested rows as a verification gap.
  - Move the serialization statistics block to `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`,
    which already owns the serialization triggers and log format.
- **Out-of-Scope**:
  - Any health, audit, MDQ, or scheduling behavior change.
  - Documenting an `audit.sqlite` query command: the `audit.sqlite` domain is proposed and not approved
    (`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` states it is a future domain),
    so no SQLite query interface may be written.
  - Modifying the audit runbook itself beyond confirming the delegation target, and modifying the other
    documents that mention `audit.log` (`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`,
    `docs/23_agent/agent_09_03_data-layer-indexing-boundaries.md`, `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md`,
    `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`);
    Step 2 confirmed all of them match the current code, so they are reported, not changed.
  - Routing and dedup documents, and global Markdown cleanup (other issues).
- **Dependencies**: `routedocs001` adds a state/effect table that links to this document; that issue is
  archived and its Plan is `Frozen`, so no ordering is required and only the availability-hint wording must
  stay consistent. The audit dependency is open as a design dependency, not an implementation order: this Plan
  documents by reference only and writes no query command, so it can be implemented before the audit issues.
  This Plan blocks the final cleanup issue, id `editdocs004`.
  - **Depends on**: N/A: none

## Background
Step 2 verification against current source:

- The `jq 'select(.error_type == "tool")' <log_dir>/audit.log` instruction is present at
  `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:117`, as the Issue stated. The Issue's premise that
  operators are directed to a **removed** file is disconfirmed: the audit destination is still written in code.
  `scripts/agent/factory.py` (`_build_audit_logger()`) builds a JSON-lines `Logger` on
  `cfg.obs.audit_log_file`, `scripts/agent/tool_audit.py` (`audit_tool_exec`, `audit_approval`) writes the
  `tool_exec` events with `error_type`, and `scripts/shared/logger.py` documents the JSON-lines form.
  Corrected understanding, per the user decision recorded in this cycle: the plan documents the current audit
  destination and delegates query guidance to the runbook; it does not present JSON Lines as legacy.
- The canonical audit runbook exists: `docs/22_mcp/mcp_06_05_reading-audit-logs.md` is the audit-query
  reference and already carries the `audit.log` query examples. The Issue's open question about whether an
  audit runbook and a canonical Audit Event schema exist is answered by this read: the runbook exists; a
  separate Audit Event schema document does not, so the health document links by reference only.
- `audit.sqlite` is not implemented and not approved: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
  says its domain is only describable "once approved", and no `audit.sqlite` code path exists. The open audit
  issues named by the Issue (`auditsql001`, `auditsql005`) are still open, so this Plan documents delegation
  by reference and records the pending decision as a Needs Confirmation item.
- MDQ readiness rows: all five rows are implemented by `scripts/mcp_servers/mdq/health_check.py`
  (`_readiness_condition()`, `READY_CONDITION_*` constants) and the condition names are labels, not readiness
  decisions — `ready` is derived from the dependency result plus the posture's validated flag. The Issue's
  "unproven mapping" wording is disconfirmed for the current document content: `:74` already states the
  provenance limitation. The remaining change is structural, moving provenance to a Verification section and
  recording the three untested rows as a verification gap.
- Additional defect found during Step 2 (not in the Issue, code- and test-confirmed): the `health_reason`
  priority table at `:24-31` omits the dependencies summary and details summary priorities and states an
  empty-string result for all other cases. `scripts/agent/shared/health_models.py` (`extract_health_reason()`)
  implements six priorities (reason, message, dependencies summary, details summary,
  `operator_action_required`, `restart_recommended`) and returns `None` when nothing matches. Tests pin the
  omitted priorities: `tests/agent/shared/test_mcp_health_interpretation.py` (`test_priority_3_dependencies_when_no_reason_or_message`,
  `test_priority_4_details_when_deps_and_reason_absent`, `test_no_reason_when_everything_absent`).
- Serialization statistics: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` is the canonical
  serialization reference (triggers, `ROUND_SERIALIZATION` format, and the `/mcp` statistics mention at `:129`),
  so it is the receiving location for the moved block; the Issue's location Unknown is resolved.
- Confirmed as stated in the current document: the closed reason-code vocabulary and strict parser
  (`scripts/shared/mcp_health_contract.py`), capability states `ok`/`degraded`/`unavailable`, constant ownership
  outside the contract module, the circuit-derived availability hints (`scripts/shared/mcp_health.py`),
  `record_failure()`/`record_success()` semantics and the failure threshold, and the tool-versus-transport
  error boundary (the health registry is driven by transport errors only).

## Problem
- The health document restates an audit query that the canonical runbook already owns, and does not state that
  audit records and application logs are different evidence, so a reader can treat an application log as audit
  evidence.
- Several contracts are mixed in one narrative: producer schema, parser, capability state, closed reason codes,
  dynamic hints, display-only reason, and error taxonomy. A producer can place free text into a closed
  reason-code field, and a consumer can treat a display hint as a gating authority.
- The documented `health_reason` priority order is shorter than the implemented and tested one, and states the
  wrong no-match result.
- Untested MDQ mappings sit in the same table as test-proven ones with no Verification section separation.
- Serialization statistics are documented in a health document, which obscures the health contract.

## Reason for Change
The health document is the operator's reference for what a `/health` body means and what action a reason
authorizes. Mixing contracts and understating the tested priority order produces wrong operator actions. The
fix is one edit pass on one file plus the minimal receiving edit for moved content.

## Implementation Intent
Keep the document focused on health, readiness, lifecycle, error classification, and dynamic availability.
Delegate audit-query guidance to `docs/22_mcp/mcp_06_05_reading-audit-logs.md` by reference and state the audit
boundary as the code implements it: audit events are JSON-lines records written by the audit logger for the file
named by `audit_log_file`, application logs are per-server and are not audit evidence, and the pending
`audit.sqlite` decision is recorded as a Needs Confirmation item with no query command. Reorganize into separate
current contracts, one section each: the `/health` producer schema; the Agent parser contract; capability
states; closed degraded-reason codes; dynamic availability hints derived from circuit state; the display-only
reason; and the tool-versus-transport error classification. State that capability state and reason code are
separate axes, that the display reason is free text outside the closed vocabulary, and that hints never gate,
reroute, or retry. Correct the display-reason priority order to the implemented six priorities and the `None`
result. Move scheduling and serialization statistics to the canonical serialization document. For MDQ readiness,
keep every implemented row, move test provenance to a Verification section, and record implemented-but-untested
rows as a verification gap. Remove implementation-history and decision-number narration where governance does not
require it.

## Requirements
- `REQ-001`: In the audit subsection of `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, replace the
  duplicated `jq` command with a reference to `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, state that audit
  records are the structured events written by the audit logger (`scripts/agent/factory.py`,
  `scripts/agent/tool_audit.py`) to the file named by the `audit_log_file` configuration key, state that
  per-server application logs are not audit evidence, and record the pending `audit.sqlite` decision as a Needs
  Confirmation item that delegates by reference only. Do not describe the current audit destination as legacy or
  removed, and do not document a SQLite query command.
- `REQ-002`: Add one section per contract listed in the Implementation Intent, each stating producer and consumer
  responsibilities, and state that capability state and reason code are separate axes, that the display reason is
  free text outside the closed reason-code vocabulary, and that availability hints are circuit-derived and not
  stored server reasons.
- `REQ-003`: Correct the `health_reason` priority table to `extract_health_reason()` in
  `scripts/agent/shared/health_models.py`: six priorities including the dependencies and details summaries, the
  display strings for the flag priorities, and `None` when nothing matches; keep the two-source
  `restart_recommended` semantics.
- `REQ-004`: Verify each MDQ readiness row against `scripts/mcp_servers/mdq/health_check.py`
  (`_readiness_condition()`); keep all implemented rows, state that the condition names are labels and that
  `ready` is derived from the dependency result plus the posture's validated flag, move test provenance to a
  Verification section, and record the three untested rows as a verification gap.
- `REQ-005`: Move the serialization statistics block to `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
  and leave a pointer in the health document.
- `REQ-006`: Report the `audit.log` hits outside the target files to the user; do not modify them, since Step 2
  confirmed they match the current code.
- `REQ-007`: Preserve front matter, generated guard blocks, and cross-document anchors; run the documentation
  gates and the `audit.log` search before and after.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`, `tools/check_plan_target_overlaps.py --plan`; every row is `Verified`).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify (contract separation, audit delegation, priority-table correction, provenance move, statistics moved out) | Mixed contracts, duplicated audit query, understated priority order, unseparated MDQ provenance, misplaced statistics block | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007; AC-001 to AC-007 | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:24-31`, `:60-74`, `:78-89`, `:102-117`, `:121-139` (checked in Step 2) | `tests/agent/shared/test_mcp_health_interpretation.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify (minimal receiving edit for the moved serialization statistics block) | Already the canonical serialization reference; must receive the moved counters and interpretation guidance | REQ-005; AC-006 | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:129` (`Serialization of side effects`, `ROUND_SERIALIZATION`, `/mcp` statistics mention); `scripts/agent/tool_run_recorder.py` (`get_serialization_stats`) | `tests/agent/test_tool_run_recorder.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Canonical audit runbook and the delegation target; confirms the current audit destination and existing query examples | REQ-001 |
| `scripts/agent/factory.py` | `_build_audit_logger()` shows the current audit destination is the configured structured log | REQ-001 |
| `scripts/agent/tool_audit.py` | `tool_exec` event fields, including `error_type`, and the audit-logger requirement for side-effecting calls | REQ-001 |
| `scripts/shared/logger.py` | JSON-lines structured logging and the separation from per-server application log handlers | REQ-001 |
| `scripts/shared/mcp_health_contract.py` | Producer schema, strict parser, closed reason-code vocabulary, capability states, constant ownership | REQ-002 |
| `scripts/shared/mcp_health.py` | Circuit states, failure threshold, `record_failure()`/`record_success()`, availability-hint constants and `retry_after_seconds` | REQ-002 |
| `scripts/agent/shared/health_models.py` | `extract_health_reason()` six priorities and the `None` result; parser display fields | REQ-003 |
| `scripts/mcp_servers/mdq/health_check.py` | `_readiness_condition()` and the readiness mapping the document keeps | REQ-004 |
| `scripts/mcp_servers/mdq/mdq_models.py` | `StaleState` values behind the `inconsistent`/`degraded` rows | REQ-004 |
| `scripts/agent/tool_run_recorder.py` | Serialization counters behind the moved statistics block | REQ-005 |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | States that the `audit.sqlite` domain is not yet approved; bounds the Needs Confirmation wording | REQ-001 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Needs Confirmation and verification-gap conventions for the untested MDQ rows | REQ-004 |
| `docs/00_governance/governance_02_documentation-metadata.md` | Link and cross-reference rules for the delegation reference | REQ-002, REQ-007 |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Pins the six-priority order and the `None` result | REQ-003 |
| `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` | Pins the `healthy` and `failed` readiness rows | REQ-004 |
| `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Pins the posture flag and validated behavior for the readiness mapping | REQ-004 |

## Acceptance Criteria
- `AC-001` (REQ-001): the health document contains no audit query command of its own, delegates audit guidance
  to `docs/22_mcp/mcp_06_05_reading-audit-logs.md` by reference, does not present the current audit destination
  as legacy or removed, does not present application logs as audit evidence, and documents no speculative
  SQLite query; the pending `audit.sqlite` decision is recorded as a Needs Confirmation item.
- `AC-002` (REQ-002): free-text display reason and closed reason code cannot be confused; capability state and
  reason code are stated as separate axes; circuit-derived hints are not described as stored server reasons;
  producer and consumer responsibilities are explicit for every contract section.
- `AC-003` (REQ-003): the priority table matches `extract_health_reason()` and the pinning tests, including the
  dependencies and details summaries and the `None` result.
- `AC-004` (REQ-004): every normative MDQ readiness row has implementation evidence, untested rows are recorded
  as a verification gap rather than described as fully verified, no speculative row remains, and verification
  status is in the Verification section.
- `AC-005` (REQ-005, REQ-006): scheduling and serialization content no longer appears in the health document
  beyond a pointer, and no documentation outside the two target files is changed.
- `AC-006` (REQ-007): front matter, generated guard blocks, and cross-document anchors are preserved, and the
  pre/post `audit.log` search shows every remaining hit is either the delegation target or a reported no-change
  hit.
- `AC-007` (REQ-007): `tools/check_docs_consistency.py --domain mcp`, `tools/check_docs_content_policy.py`, and
  `tools/run_validation_gates.py` pass for the changed files.

## Tests
- No behavior tests (documentation only).
- Cite as evidence only: `tests/agent/shared/test_mcp_health_interpretation.py`
  (`test_priority_3_dependencies_when_no_reason_or_message`,
  `test_priority_4_details_when_deps_and_reason_absent`, `test_no_reason_when_everything_absent`),
  `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` (`test_details_names_the_readiness_condition`,
  `test_definition_refusal_names_the_failed_condition`,
  `test_degraded_body_names_the_capability_as_unavailable`), and
  `tests/mcp_servers/mdq/test_mdq_health_posture.py`
  (`test_empty_index_over_rows_is_not_validated_and_refuses_bind`). Add no tests in this plan.
- `rg -n 'audit\.log' docs/` before and after the edit; report every hit outside the target files.

## Documentation Impact
This Plan is itself the documentation change: the separated health contracts, the audit delegation reference,
the verification-gap record for the untested MDQ rows, and the moved serialization statistics. The audit
delegation target already exists (`docs/22_mcp/mcp_06_05_reading-audit-logs.md`), so `docs/00_index.md`'s
task-scope mapping does not require updating any other task's documentation.

## Assumptions
- The memo's component cross-references to "Issue 5" and "Issue 9" refer to the audit-delegation part and the
  MDQ-evidence part of this issue, per the Issue's stated assumption.
- The canonical audit runbook in the MCP area is `docs/22_mcp/mcp_06_05_reading-audit-logs.md`; if a separate
  audit runbook is later approved, the delegation reference points to it instead (Needs Confirmation).
- The receiving location for moved serialization content is `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`,
  resolved in Step 2 from `docs/00_index.md`'s MCP task mapping; the Issue had it as Unknown.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an approved canonical Audit Event schema and audit query interface exist | No audit runbook or Audit Event schema document beyond `docs/22_mcp/mcp_06_05_reading-audit-logs.md`; `audit.sqlite` is proposed in open issues `auditsql001`/`auditsql005` and not approved | Delegation by reference only, with the pending decision recorded as Needs Confirmation; the plan documents no query command | False |
| UNK-02 | Whether the three untested MDQ readiness rows are intended as current contract | Implemented in `scripts/mcp_servers/mdq/health_check.py` (`_readiness_condition()`) but not driven by tests | Keep as current contract with implementation evidence; record as a verification gap; confirm intent at implementation time | False |
| UNK-03 | Whether the audit destination migrates to `audit.sqlite` after the open audit issues | No approved decision in the repository | Re-run `rg -n 'audit\.log' docs/` after the audit issues close; the delegated reference then points to the approved schema | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Medium (inbound file links from `mcp_00_document-guide.md`, `mcp_02_02`, `mcp_04_04`, `mcp_06_07`, `mcp_08`, `agent_06_01`; no inbound heading-anchor links found in Step 2) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify (minimal receiving edit) | Low (documentation only; no inbound heading anchors found in Step 2) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
N/A: Path A; no architecture change. The only design constraint carried forward is the per-contract section
structure named in the Implementation Intent and the rule that the health document owns no audit query command.

## Implementation steps

Per-step constraints from the Issue: edit only the target documents; do not change code; write no command for an
interface not found in source or an approved specification; stop and report if audit documentation elsewhere
contradicts the delegation target; do not hand-edit generated sections; keep identifiers in code formatting.

1. **Phase 1: Contract separation and display-reason correction**
   - [ ] Reorganize `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` into one section per contract per
     REQ-002, and correct the priority table to `extract_health_reason()` per REQ-003.
2. **Phase 2: Audit boundary and delegation**
   - [ ] Replace the audit `jq` example with the delegation reference and the audit/application-log boundary per
     REQ-001, including the Needs Confirmation record for the pending `audit.sqlite` decision.
3. **Phase 3: MDQ provenance and moved content**
   - [ ] Verify each MDQ readiness row against `scripts/mcp_servers/mdq/health_check.py`, move test provenance
     to the Verification section, and record the verification gap per REQ-004.
   - [ ] Move the serialization statistics block to `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` and
     leave a pointer per REQ-005.
4. **Phase 4: Verification**
   - [ ] Run `uv run python tools/check_docs_consistency.py --domain mcp`,
     `uv run python tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py` on
     the changed files per REQ-007; re-run `rg -n 'audit\.log' docs/` and report the hits outside the target
     files per REQ-006; re-check inbound anchors after the heading restructure.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Documentation consistency check | `uv run python tools/check_docs_consistency.py --domain mcp` | Pass (REQ-007) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Docs content policy | `uv run python tools/check_docs_content_policy.py` | Pass (REQ-007) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Docs content policy and path-keyed gates | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` | Pass (REQ-007) |
| Priority table wording | Evidence read against code and tests | Read `scripts/agent/shared/health_models.py` (`extract_health_reason()`) and `tests/agent/shared/test_mcp_health_interpretation.py` | Six priorities and the `None` result match the tested behavior (REQ-003) |
| MDQ readiness wording | Evidence read against code | Read `scripts/mcp_servers/mdq/health_check.py` (`_readiness_condition()`) | Every kept row matches the implemented condition; untested rows recorded as a gap (REQ-004) |
| Audit boundary wording | Evidence read against code | Read `scripts/agent/factory.py` (`_build_audit_logger()`), `scripts/agent/tool_audit.py`, `scripts/shared/logger.py` | Audit destination stated as the configured structured log; application logs separated (REQ-001) |
| `audit.log` references | Before/after search | `rg -n 'audit\.log' docs/` | Target file has no audit query command of its own; every other hit is reported as no-change (REQ-006) |

## Risks
- **Risk**: the rewrite documents the unapproved `audit.sqlite` target state as current behavior →
  **Mitigation**: document only the code's current audit destination and record the pending decision as a Needs
  Confirmation item with reference-only delegation (REQ-001, AC-001).
- **Risk**: audit documentation elsewhere contradicts the delegation target → **Mitigation**: Step 2 read the
  runbook and the other `audit.log` hits and found them consistent with the code; re-read `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
  before writing the reference and stop and report if it conflicts (REQ-006).
- **Risk**: heading restructure breaks inbound anchors → **Mitigation**: Step 2 found no inbound heading-anchor
  links to the target files; re-check before renaming any heading (REQ-007).
- **Risk**: untested MDQ rows are read as verified contract → **Mitigation**: separate Verification section plus
  the recorded verification gap (REQ-004, AC-004).
- **Risk**: the moved statistics block duplicates content already in the canonical serialization document →
  **Mitigation**: add only the counters and interpretation guidance that `mcp_06_06` does not already state, and
  keep the health document's pointer (REQ-005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: contract separation and display-reason priority correction | In Progress | — | — | REQ-002, REQ-003 |
| 2 | Phase 2: audit boundary and delegation to the runbook | In Progress | — | — | REQ-001 |
| 3 | Phase 3: MDQ provenance move and serialization statistics move | In Progress | — | — | REQ-004, REQ-005 |
| 4 | Phase 4: documentation gates, `audit.log` re-search, anchor re-check | Pending | — | — | REQ-006, REQ-007 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-154421_01_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-154421_02_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-142205
- **Evidence revision**: {sha} — print with `uv run python tools/check_evidence_freshness.py record plans/20261202-142205_healthdocs003_mcp-health-doc-rebuild.md`
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 1; Implementation Intent bullet 1; `scripts/agent/factory.py` (`_build_audit_logger`), `scripts/agent/tool_audit.py`, `scripts/shared/logger.py`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 2 | AC-001 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet 2; Implementation Intent bullet 2; `scripts/shared/mcp_health_contract.py`, `scripts/shared/mcp_health.py` | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 1 | AC-002 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Step 2 additional finding (code- and test-confirmed); `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:24-31` vs `scripts/agent/shared/health_models.py` (`extract_health_reason`) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 1 | AC-003 | `tests/agent/shared/test_mcp_health_interpretation.py` (`test_priority_3_dependencies_when_no_reason_or_message`, `test_priority_4_details_when_deps_and_reason_absent`, `test_no_reason_when_everything_absent`) | Confirmed by repository evidence |
| REQ-004 | Required Changes bullet 4; `scripts/mcp_servers/mdq/health_check.py` (`_readiness_condition`) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 3 | AC-004 | `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`; Validation plan row 5 | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet 3; `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:121-139` | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 3 | AC-005 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet 3; receiving location resolved in Step 2 (`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:129`) | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3 | AC-005 | `tests/agent/test_tool_run_recorder.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes bullet 2 report-only clause; Step 2 `rg -n 'audit\.log' docs/` hits outside the target files | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 4 | AC-005 | Validation plan row 7 | Confirmed by repository evidence |
| REQ-007 | Constraints; Testing Expectations | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 4 | AC-006, AC-007 | Validation plan rows 1-2 | Explicit in issue |
| REQ-007 | Constraints; Testing Expectations | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 4 | AC-007 | Validation plan row 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-154421 -->
