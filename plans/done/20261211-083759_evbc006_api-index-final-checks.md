# Final API-index terminology fix, redundant-catalog verification, and the closing documentation checks

## Goal
- Close the EventBus review with one minimal navigation-accuracy fix in the API index (the only content defect the re-verification found), report the review's index-presentation claims as refuted against the production route declarations, register the owner-page catalog-redundancy requests by repository-relative path instead of editing pages owned by other issues, and run the final Markdown, link, ADR, and generated-reference drift gates.

## Priority
Low

## Scope
- **In-Scope**: fix the Endpoint Groups row for `eventbus_03_dlq_operations.md` in `docs/24_eventbus/eventbus_02_api-reference-index.md` so its description names the linked document's full canonical scope (publishing, SSE delivery, and DLQ promotion), matching the terminology of `docs/24_eventbus/eventbus_00_document-guide.md`; re-verify every endpoint path, the authorization block, and terminology across the index and the endpoint docs against the route declarations (completed in Step 2; recorded as already correct); register the EVB-L03 owner-page follow-ups in this Plan; run the closing gates and report each command and result.
- **Out-of-Scope**: editing pages owned by other EventBus issues (`docs/24_eventbus/eventbus_04_dlq_endpoint.md`, `eventbus_05_dlq_offsets_and_delivery_semantics.md`, `eventbus_06_persistence_schema_and_replay.md`, `eventbus_07_configuration-and-operations.md`, `eventbus_08_reference_api.md`); any API behavior change; any hand-edit of generated output; and removing content from owner pages — redundancy requests are registered here, not executed.
- **Dependencies**: Depends on `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md` | phase all | its ADR-006, README, and `eventbus_07` edits are the document state this final index and terminology verification reads, and its Pending decisions section is where the earlier reconciliation registrations live. Depends on `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md` | phase all | the generated-reference drift check reaches its final clean state only after that Plan's manifest and reference regeneration lands (its rows own `docs/24_eventbus/eventbus_08_reference_api.md` and `registry/manifests/eventbus_api.yaml`). Depends on `plans/20261211-081924_evbc004_retention-archive-wal-health.md` | phase all | the canonical replay-floor and archive-recovery wording it writes into `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` and `docs/24_eventbus/eventbus_11_replay_endpoint.md` is what the index's 410 rows and the terminology check must agree with. All four implementation Plans remain unimplemented at filing time; where a gate depends on a landed implementation, the Phase carries an explicit precondition (see Implementation steps).

## Background
- Index re-verification (EVB-L01) completed this cycle. Every endpoint path in `docs/24_eventbus/eventbus_02_api-reference-index.md:24-30` matches the production route declarations one-for-one: `GET /health` (`scripts/eventbus/health_route.py:133`), `GET /replay` (`scripts/eventbus/replay_route.py:31`), `POST /publish` (`scripts/eventbus/publish_route.py:35`), `GET /subscribe` (`scripts/eventbus/subscribe_route.py:60`), `GET /dlq` and `POST /dlq/{event_id}/requeue` (`scripts/eventbus/dlq_route.py:25,50`), `POST /events/{event_id}/ack` and `POST /nack` (`scripts/eventbus/ack_route.py:122,137`), `POST /admin/topics/authorization` and `POST /admin/consumers/{consumer_id}/decommission` (`scripts/eventbus/admin_route.py:99,302`). The malformed templates the review reported (`/dlq//requeue`, `/events//ack`) and concatenated authorization-header text do not exist anywhere in `docs/24_eventbus/` (repo-wide search this cycle, exit 0): the Issue's own refutation stands, and that part of EVB-L01 closes as already correct.
- The index's other checked claims also match the code and canonical pages: `GET /health` really requires the MONITORING role (`scripts/eventbus/health_route.py:136`, `docs/24_eventbus/eventbus_10_health_endpoint.md:20`), the decommission row's semantics (404 unknown, 422 invalid body, 200 `changed: false` on repeat) match `scripts/eventbus/admin_route.py:302-360` and `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:50`, and the pagination pattern matches `scripts/eventbus/dlq_route.py:28-29` and `scripts/eventbus/replay_route.py`.
- The one real defect found: the Endpoint Groups row at `docs/24_eventbus/eventbus_02_api-reference-index.md:26` labels `eventbus_03_dlq_operations.md` (title: "EventBus: Operations (Publish, Subscribe, DLQ Promotion)") as only "POST /publish + GET /subscribe — publishing and SSE delivery". The DLQ promotion behavior that document canonically owns (`docs/24_eventbus/eventbus_03_dlq_operations.md` "POST /publish" / "GET /subscribe" / DLQ promotion sections; guide row `docs/24_eventbus/eventbus_00_document-guide.md:36,51` routes "Publish, subscribe and DLQ promotion" there) is absent from the index, so no index row routes a DLQ-promotion question to its canonical page. EVB-L01's "check terminology across the index and endpoint docs" covers exactly this class of fix.
- EVB-L03 redundancy verification for the two Issue-owned pages: `docs/24_eventbus/eventbus_02_api-reference-index.md` and `docs/24_eventbus/eventbus_00_document-guide.md` contain no function-signature catalogs, no SQL shapes, and no configuration-value defaults (search this cycle; the only fenced block is the `Authorization: Bearer ${ROLE_TOKEN}` header contract, which is a shared-authentication statement, not an implementation inventory). The review's claim is disproven for the pages this Issue owns.
- The redundancy the review actually observed sits in pages other issues own: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:31-52` lists table and column shapes that code already owns (`scripts/eventbus/schema.py`, verified through the canonical-schema fingerprint gate), and `docs/24_eventbus/eventbus_07_configuration-and-operations.md:50-103` enumerates configuration keys and their behavior. The config section is behavior-first rather than a pure value catalog (validation and failure semantics, not defaults), so the review's claim is partially disproven there. Editing either page here would violate this Issue's Constraints and Out-of-Scope ("request changes from the owner"); they are registered as follow-up decisions in Pending decisions below, where the governance Move-to-canonical-source and no-lost-constraint rules (`docs/00_governance/governance_01_documentation-policy.md`, Classifying ADR Content / Move class) must be applied by their owners.
- `docs/24_eventbus/eventbus_00_document-guide.md` was verified current: its Reading Order, AI Query Routing, and Canonical Sources rows match the current page set and the post-evbc004 canonical assignments (replay floor to `eventbus_11`, delivery semantics to `eventbus_05`); it needs no modification and becomes a Reference File.
- Documentation gates on the current tree already pass (`tools/check_docs_quality.py` and `tools/check_docs_content_policy.py` report no issues at this cycle's HEAD), so this Issue's remaining gate value is the final confirmation after the fix and after the other issues' landing.

## Problem
One index row under-routes its linked document's canonical scope (DLQ promotion), and the review's catalog-redundancy and malformed-template claims need a final evidence-based verdict across pages this Issue may not edit.

## Reason for Change
This is the closing editorial and validation pass of the EventBus review: leaving the index misroute and the unadjudicated redundancy claims unresolved would hand AI implementers an incomplete navigation map and a second, unapproved canonical-source question.

## Implementation Intent
Fix only what verification proves wrong in the two owned pages, close refuted claims with recorded evidence, and route the owner-page redundancy questions to their owners as registered decisions rather than editing them here.

## Requirements
- `REQ-001`: In `docs/24_eventbus/eventbus_02_api-reference-index.md`, extend the Endpoint Groups row at line 26 so its Description reads "POST /publish + GET /subscribe — publishing, SSE delivery, and DLQ promotion; a below-floor resume returns HTTP 410 `replay_position_expired`". No other row, the authentication model, the roles table, the Common Patterns, the front matter, or any other line of the index changes; the endpoint paths were re-verified against `scripts/eventbus/ack_route.py:122,137`, `scripts/eventbus/dlq_route.py:25,50`, `scripts/eventbus/admin_route.py:99,302`, `scripts/eventbus/publish_route.py:35`, `scripts/eventbus/subscribe_route.py:60`, `scripts/eventbus/replay_route.py:31`, and `scripts/eventbus/health_route.py:133` and are recorded as already correct (EVB-L01's "fix only what is actually wrong").
- `REQ-002`: Run the final validation pass after the fix and report each command with its exit code: `uv run python tools/run_validation_gates.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_structure.py` (front matter, headings, and Markdown structure), `uv run python tools/check_adr_invariant_matrix.py`, and `uv run python tools/generate_reference_table.py --check`. The link-resolution checks run inside `tools/check_docs_quality.py`; a failing generated-reference drift check attributable to a not-yet-landed evbc001 implementation is reported as a precondition gap, not patched around.
- `REQ-003`: Record the EVB-L03 verdict with evidence in the implementation report: no redundant SQL, signature, or configuration-value catalog exists in the two owned pages (search evidence above); the registered owner-page follow-ups are `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:31-52` (schema-shape inventory duplicating `scripts/eventbus/schema.py`; owner `plans/20261211-081924_evbc004_retention-archive-wal-health.md`) and `docs/24_eventbus/eventbus_07_configuration-and-operations.md:50-103` (configuration section; claim partially disproven — behavior-first text; owner `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md`); neither is edited by this Plan, and any removal by their owners must first pass the governance transfer rule ("confirm that no requirement, constraint, Invariant, rationale, or verification rule is lost").

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/24_eventbus/eventbus_02_api-reference-index.md` | Index navigation-accuracy fix | Extend the line 26 row description to name the linked document's canonical scope including DLQ promotion | REQ-001 / AC-1 | row at line 26 omits DLQ promotion vs `docs/24_eventbus/eventbus_00_document-guide.md:36,51` canonical routing (checked in Step 2) | `tools/check_docs_quality.py`, `tools/check_docs_content_policy.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/24_eventbus/eventbus_00_document-guide.md` | Issue-listed but verified current; its Reading Order and AI Query Routing rows define the terminology the index fix must match | REQ-001 |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | The linked document whose canonical title and scope ("Publish, Subscribe, DLQ Promotion") the index row must describe | REQ-001 |
| `scripts/eventbus/ack_route.py` | Route declarations the index paths are re-verified against (`:122`, `:137`) | REQ-001 |
| `scripts/eventbus/dlq_route.py` | Route declarations (`:25`, `:50`) and the pagination pattern (`:28-29`) | REQ-001 |
| `scripts/eventbus/admin_route.py` | Route declarations (`:99`, `:302`) and the decommission status semantics the index row states | REQ-001 |
| `scripts/eventbus/publish_route.py` | Route declaration (`:35`) | REQ-001 |
| `scripts/eventbus/subscribe_route.py` | Route declaration (`:60`) | REQ-001 |
| `scripts/eventbus/replay_route.py` | Route declaration (`:31`) | REQ-001 |
| `scripts/eventbus/health_route.py` | Route declaration (`:133`) and the MONITORING role requirement (`:136`) | REQ-001 |
| `docs/24_eventbus/eventbus_04_dlq_endpoint.md` | Terminology cross-check partner for the DLQ rows; owned by `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`, read-only here | REQ-001 |
| `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md` | Terminology cross-check partner for the ACK/NACK rows (its `POST /nack` wording already matches `scripts/eventbus/ack_route.py:137`) | REQ-001 |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Terminology cross-check partner for the health row (`:20`) | REQ-001 |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Terminology cross-check partner for the replay/410 rows and the canonical floor wording the index summary must not contradict | REQ-001 |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Registered follow-up location of the schema-shape redundancy (`:31-52`); read-only here (owner: the evbc004 Plan) | REQ-003 |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Registered follow-up location of the configuration-section redundancy claim (`:50-103`), verified partially disproven; read-only here (owner: the evbc005 Plan) | REQ-003 |
| `docs/00_governance/governance_01_documentation-policy.md` | The transfer and Move rules the owners must apply before removing any redundancy | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): Every Endpoint Groups row describes the full canonical scope of its linked document, every path matches its route declaration, and internal links resolve; `tools/check_docs_quality.py` and `tools/check_docs_content_policy.py` exit 0.
- `AC-2` (REQ-002): Each closing command is recorded with its exit code; all exit 0, or a non-zero drift check is reported with its attributable precondition (an unlanded evbc001 implementation), never worked around by hand.
- `AC-3` (REQ-003): The EVB-L03 verdict is recorded with the disproven-claim evidence for the owned pages, and both owner-page follow-ups are registered by repository-relative path with their owner Plans; neither page was edited by this Plan.
- All Requirements have evidence-backed outcomes; no approved ADR invariant or safety guarantee was changed, and no owned page was edited outside its owner's scope.

## Tests
- Documentation-only Plan: no runtime tests. Validation is the gate set:
- `uv run python tools/check_docs_quality.py` — core Markdown/link/front-matter checks plus domain rules (proves AC-1).
- `uv run python tools/check_docs_content_policy.py` — content policy gate.
- `uv run python tools/check_docs_structure.py` — headings/front-matter structure.
- `uv run python tools/check_adr_invariant_matrix.py` — invariant matrix unchanged.
- `uv run python tools/generate_reference_table.py --check` — generated-reference drift (precondition: the evbc001 implementation landed).
- `uv run python tools/run_validation_gates.py` after `git add -N` of the changed file.

## Documentation Impact
The `docs/00_index.md` task mapping for EventBus documentation work points at the eventbus domain; only `docs/24_eventbus/eventbus_02_api-reference-index.md` is edited. `docs/24_eventbus/eventbus_00_document-guide.md` is verified current and untouched (scope narrowing recorded in Assumptions). The generated reference and manifest stay untouched here (owned by `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`); the four follow-up registrations and two owner-page requests are recorded in this Plan and in the implementation report.

## Pending decisions (registered, not implemented)
- Schema-shape inventory removal in `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:31-52` (duplicates `scripts/eventbus/schema.py` and the canonical schema fingerprint gate): owner `plans/20261211-081924_evbc004_retention-archive-wal-health.md`; any removal must first apply the governance transfer rule (`docs/00_governance/governance_01_documentation-policy.md`) — the section also states constraints (PRIMARY KEY, per-consumer state shape) that must be preserved or cited before deletion. Approval needed from: repository owner (via the owner Plan's follow-up issue).
- Configuration-section reduction request for `docs/24_eventbus/eventbus_07_configuration-and-operations.md:50-103`: verified behavior-first (validation semantics, not a defaults catalog), so the review's claim is partially disproven; no reduction is proposed. If the owner still wants key/default removal, the single source is `scripts/eventbus/config.py` and its manifest. Approval needed from: repository owner (via the owner Plan's follow-up issue).
- Stale EventBus test-comment cleanup (carried from `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md`, Pending decisions): `tests/eventbus/test_eventbus_dlq_index.py:145` and `tests/eventbus/test_eventbus_config.py:878` remain registered follow-ups; unchanged by this Plan.

## Assumptions
- `docs/24_eventbus/eventbus_00_document-guide.md` moves from the Issue's Target Files to Reference Files: verification this cycle found no stale routing row, no redundant catalog, and no malformed link in it, so editing it would violate the Issue's own "fix only what is actually wrong".
- EVB-L01's malformed-template and concatenated-header claims are closed as refuted (recorded in Background with the search evidence and the route-by-route verification), per the Issue's Unresolved Questions ("if none exist, this part of EVB-L01 is closed as already correct").
- The recommended line 26 wording ("publishing, SSE delivery, and DLQ promotion") reuses the guide's canonical routing label (`docs/24_eventbus/eventbus_00_document-guide.md:36`) so the index and the guide cannot drift again; the existing 410 clause is kept because `docs/24_eventbus/eventbus_11_replay_endpoint.md` is the canonical 410 definition and the index summary stays consistent with it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owners will approve the two registered redundancy follow-ups and reduce the owner-page inventories | Approved decision | Registered in Pending decisions with repository-relative paths and owner Plans; this Plan implements neither | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/24_eventbus/eventbus_02_api-reference-index.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- **Single-line index fix (REQ-001)**: the fix stays inside one table cell, so the guide/index terminology pair (`docs/24_eventbus/eventbus_00_document-guide.md:36,51` and the fixed row) becomes the only routing statement for publish/subscribe/DLQ promotion; `check_docs_content_policy.py`'s navigation-section rules (`docs/00_governance/governance_02_documentation-metadata.md`) keep the table link-only.
- **Refuted-claim closure (REQ-001)**: recorded as evidence in the implementation report rather than a diff — the Issue itself defines closure-as-correct for that part of EVB-L01.
- **Owner-request boundary (REQ-003)**: the Issue's Constraints make owner pages read-only; the plan converts the review's "Needs confirmation" redundancy claims into two path-addressed decisions with their governance precondition (transfer rule), keeping the canonical-source question with its owner instead of inventing an unapproved reduction.
- **Predictable fallout**: no code, manifest, or reference change; the only gate that can fail is the generated-reference drift check if the evbc001 implementation has not landed — reported as a precondition gap (REQ-002). No suite impact (documentation-only).
- **Validation baseline**: this cycle's recorded baseline (full suite 19106 passed / 1 skipped; diff-cover clean; docs gates passing at HEAD) applies; this Plan adds one documentation edit.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Index navigation fix**
   - [ ] Extend the Endpoint Groups row description at line 26 of `docs/24_eventbus/eventbus_02_api-reference-index.md` to name publishing, SSE delivery, and DLQ promotion (REQ-001)
2. **Phase 2: Closing verification and report**
   - [ ] Run `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `git add -N` the changed file, and `uv run python tools/run_validation_gates.py` (REQ-002)
   - [ ] Run `uv run python tools/generate_reference_table.py --check`; if it fails only because the evbc001 Plan's implementation has not landed, report the precondition gap and stop (REQ-002)
   - [ ] Record the refuted-claim evidence (route-by-route verification table, malformed-pattern search result), the EVB-L03 owned-page verdict, and the two owner follow-up registrations in the implementation report (REQ-001, REQ-003)

### Release units
N/A: every phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/24_eventbus/eventbus_02_api-reference-index.md` | Documentation consistency and content policy | `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/check_docs_structure.py` | Exit 0; every Endpoint Groups row names its document's canonical scope; links resolve |
| whole diff | Repository gates | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_invariant_matrix.py` | All applicable checkers exit 0 |
| Generated surface (Reference Files: `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md`) | Generated-reference drift | `uv run python tools/generate_reference_table.py --check` | Exit 0 once the evbc001 implementation has landed; otherwise report the precondition gap |

## Risks
- **Risk**: the single-cell fix could diverge from the guide wording again → **Mitigation**: the wording is copied from the guide's canonical routing label, and `check_docs_content_policy.py`'s navigation rules are part of the gate set.
- **Risk**: the drift check fails while the evbc001 implementation is pending, tempting a hand-edit of generated output → **Mitigation**: REQ-002 forbids working around it; the plan reports the precondition gap and stops, keeping regeneration owned by the evbc001 Plan.
- **Risk**: closing the review while owner-page redundancy stays open could read as dismissal → **Mitigation**: AC-3 registers both follow-ups by repository-relative path with their owner Plans and the governance precondition, so the decisions remain explicit.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Index navigation fix | Completed | — | 20261211-121524 |  |
| 2 | Phase 2: Closing verification and report | Completed | 20261211-121541 | 20261211-121541 | Drift-check precondition: evbc001 implementation landed 2026-12-11 cycle: docs checkers + check_adr_invariant_matrix + run_validation_gates exit 0; generate_reference_table.py --check exit 0 (No drift; evbc001 precondition satisfied); refuted-claim evidence and owner follow-up registrations recorded in the batch close-out note; batch-end full suite 19216 passed / 1 skipped; diff-cover 100%. Registered pending decisions (owner-page redundancy, stale test comments, archive limits) stay pending by design. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-094848_01_docs_24_eventbus_eventbus_02_api-reference-index.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-110033_evbc006_api-index-final-checks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-083759
- **Evidence revision**: e0993f03d6b0dd8488dc510afa5ba502f96147c3
- **Related target files**: docs/24_eventbus/eventbus_02_api-reference-index.md

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes EVB-L01; route-by-route verification against `scripts/eventbus/*.py` declarations (this cycle); defect at `docs/24_eventbus/eventbus_02_api-reference-index.md:26` vs `docs/24_eventbus/eventbus_00_document-guide.md:36,51` | `docs/24_eventbus/eventbus_02_api-reference-index.md` | 1 | AC-1 | `tools/check_docs_quality.py`, `tools/check_docs_content_policy.py` | Confirmed by repository evidence |
| REQ-002 | Testing Expectations | `docs/24_eventbus/eventbus_02_api-reference-index.md` | 2 | AC-2 | `tools/run_validation_gates.py`, `tools/check_adr_invariant_matrix.py`, `tools/generate_reference_table.py --check` | Explicit in issue |
| REQ-003 | Required Changes EVB-L03; Constraints (owner pages read-only); search evidence that owned pages carry no catalogs | `docs/24_eventbus/eventbus_02_api-reference-index.md` | 2 | AC-3 | Implementation-report review of the registered follow-ups (`docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:31-52`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md:50-103`) | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-094848 -->
