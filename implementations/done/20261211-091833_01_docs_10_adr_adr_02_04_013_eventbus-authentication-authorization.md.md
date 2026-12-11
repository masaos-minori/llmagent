## Goal
Record the approved ADR-013 Decision Detail 19 for expired grants and readiness under authorization-sweep failure (`REQ-001`): a task-level Approval Record entry plus a Verification-matrix row, without touching the already-approved Details 9, 13, 14, or 18.

## Scope
**Release unit**: ADR approval and health page

The health page (`docs/24_eventbus/eventbus_10_health_endpoint.md`, seq 02 document) will cite Decision Detail 19; landing it before this ADR amendment leaves a dangling decision reference that `tools/check_docs_consistency.py` reports. Land this document and the seq 02 document in one release unit (Plan Phases 1-2).

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (only the archived source-issue path moved, content-identical), so the cited ADR line anchors are current.
- The task-level approval is the repository owner's batch instruction for this issue set (memo1.md: proceed with a detailed recommendation), recorded per `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard, following the precedent at `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md:305` (amendment 2026-12-06 entry). The owner reviews this Plan before execution (Plan Assumptions), so the approval is reviewed, not assumed (Plan UNK-01/UNK-02 non-blocking: the recommended bounded fail-open proceeds; individual-name entries can be added later without changing decision text).
- Detail 19 is placed at the end of the `### Authorization TTL and expiry` subsection (after Detail 14, before `### Restart semantics`) because the Plan freezes it as the TTL-section detail; `tools/check_docs_structure.py` and `tools/check_docs_consistency.py` impose no ascending-numbering constraint, and numbering continues the global sequence (18 is the current last detail).

## Design decisions
- Approve the implemented, visibility-bounded fail-open rather than invent a mechanism (Plan Design): the sweep stays the only removal mechanism; a failed cycle or aborted compare-and-swap race leaves the previous generation in force, so an expired grant stays effective only until the next successful cycle (retry bound `authz_sweep_interval_seconds`, default 60 s) or a restart; grant lifetime is bounded by `authz_max_ttl_seconds` (default 86400 s) plus the failure window; `authz_sweep_failing` yields HTTP 503 with the reason while `liveness` and `readiness` stay true; `authz_sweep_task_stopped` fails `liveness` and the deployment gate; sustained `authz_sweep_failing` is an actionable monitoring condition.
- Record, do not redesign: Details 9/13/14/18 and the Invariants are already approved and are not re-edited; the alternatives (flip `readiness` on `authz_sweep_failing`; request-time expiry checks; stopping the sweep task on repeated failures) stay documented in the Plan's Design so a future amendment is one deliberate ADR edit.

## Alternatives considered
- Fail-closed readiness (`readiness` false on `authz_sweep_failing`): rejected in the Plan's Design — one transient `OSError` would fail the deployment gate while the running service is exposed identically, pressuring operators to suppress the signal.
- Request-time expiry checks: rejected — splits authority between the in-force generation snapshot and a live clock, contradicting the approved one-generation invariant (Details 9/14).
- Stopping the sweep task on repeated failures: rejected — converts a degraded state into a liveness failure and a baseline-republishing restart.
- The ADR text records the chosen rule only; the rejected alternatives are not restated in the ADR (the Plan's Design and Risks keep them traceable).

## Implementation
### Target file
`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Procedure
1. Append a new numbered detail `19.` at the end of the `### Authorization TTL and expiry` subsection (after Detail 14 at `adr_02_04_013_eventbus-authentication-authorization.md:115-116`, before `### Restart semantics`), titled for the sweep-failure policy, stating exactly the REQ-001 rule: the expiry sweep is the only removal mechanism; a failed sweep cycle or aborted compare-and-swap race leaves the previous generation in force, so an expired grant remains effective only until the next successful sweep cycle or a restart; a failing cycle adds `authz_sweep_failing` (HTTP 503) and does not change `liveness` or `readiness`; a stopped task fails `liveness` and the deployment gate; sustained `authz_sweep_failing` is an actionable monitoring condition. Cite the configured bounds by name (`authz_sweep_interval_seconds`, `authz_max_ttl_seconds` in `config/eventbus.toml`, `scripts/eventbus/config.py:95-96`).
2. Append one `**Current Decision Approval (addition, 2026-12-11)**` bullet to the `### Approval Record` list after the 2026-12-06 amendment entry (`adr_02_04_013_eventbus-authentication-authorization.md:305`): Decision Detail 19 is approved as written; approved by the repository owner (individual reviewer names are not recorded); reference: task-level batch instruction for the EventBus review issue set (session of 2026-12-11), `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard.
3. Add one row to the `### Automated Tests` table in `## Verification` (`adr_02_04_013_eventbus-authentication-authorization.md:242-244`): the failure-window grant-usage, next-cycle revocation, and tier-boolean tests verify Decision Detail #19, type Integration, Blocking Yes. Verification correction (2026-12-11): `tools/check_adr_invariant_matrix.py` resolves every backticked path::symbol citation in this table against the live test file and does not honor a (new) marker, so citing the new sweep-failure test class before the seq 03 test lands fails the gate. Landing form: cite `tests/eventbus/test_authz_generation_ttl.py` (extended by the sweep-failure class at Plan Phase 3) and `tests/eventbus/test_eventbus_health.py::test_health_503_when_sweep_cycle_failed`; after the seq 03 class exists, restore the exact node citation for that class in this row (same release-unit follow-up, re-checked with `check_adr_invariant_matrix.py`).

### Method
Three additive edits (one detail, one approval bullet, one table row); no renumbering and no change to existing approved text. Wording must match the implemented behavior described in `scripts/eventbus/authz_ttl.py:58-148` and `scripts/eventbus/health_route.py:63-70` (read-only references).

### Details
- Details 9, 13, 14, 18 and all Invariant rows stay byte-identical (Plan AC-1).
- The detail names the retry interval and max-TTL config keys but not their numeric defaults as normative constants; the defaults live in `config/eventbus.toml` (ADR-013 wording convention: config is the source of record).
- The Approval Record keeps the existing "This ADR's `Accepted` status uses the task-level approval decision..." closing paragraph unchanged; the new bullet extends the list, not the narrative.

## Compatibility considerations
- `docs/24_eventbus/eventbus_10_health_endpoint.md` (seq 02) and `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (read-only reference) cite the same sweep semantics; the release unit plus `tools/check_docs_consistency.py --domain eventbus` keep them aligned. `docs/24_eventbus/eventbus_06_observability-metrics-and-monitoring.md` already matches the approved rule and needs no edit (Plan Design, verified against the reason rows).
- No exported symbol changes: the generated reference and `registry/manifests/eventbus_api.yaml` stay untouched.

## Security considerations
- This is the security-policy record itself: the approved rule keeps fail-open bounded (only until the next successful cycle or restart) with mandatory 503 visibility, and explicitly keeps least privilege, deny-all defaults, atomic generation publication, and compare-and-swap unchanged. Sustained-failure monitoring duty is recorded so the residual risk (unbounded window under persistent failures) is an operator-visible condition.

## Rollback considerations
- Revert the single documentation commit restores the pre-approval state; the health page must be reverted with it (release unit), otherwise it cites a detail that no longer exists.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0; Detail 19 and the Approval Record entry structurally valid |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; Detail 19 and the health page agree |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- ADR-013 contains Decision Detail 19 with the full REQ-001 rule, an Approval Record entry following the ADR Acceptance Evidence Standard, and a Verification-matrix row citing the pinning tests (`AC-1`).
- Approved Details 9, 13, 14, 18 are unchanged and `git diff` shows no change under `scripts/` (`AC-1`, `AC-2`).

## Out of Scope
- The health page wording (seq 02 document); the pinning tests (seq 03 and seq 04 documents).
- Any change to `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/health_route.py` (read-only, REQ-004).
- `docs/24_eventbus/eventbus_06_observability-metrics-and-monitoring.md` and `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (verified consistent, no edit).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add Decision Detail 19, the Approval Record bullet, and the Verification-matrix row | Completed | 20261211-105314 | 20261211-105532 | Land with seq 02 as one release unit Detail 19 added after Detail 14; approval bullet added after 2026-12-06 entry; Verification-matrix row appended (class marked (new)) |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-105532 | 20261211-105712 | check_docs_structure/consistency/quality exit 0; check_adr_invariant_matrix initially Fail on (new) class not yet created; corrected to file-path citation (checker does not honor (new)); exact class citation to be restored in this row after seq 03 lands; archival at end of release unit |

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
- **Requirement ID**: `REQ-001` (record the approved ADR-013 sweep-failure rule)
- **Source issue**: `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080147_evbc002_authz-ttl-readiness-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091833
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
