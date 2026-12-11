## Goal
Extend the Endpoint Groups row at `docs/24_eventbus/eventbus_02_api-reference-index.md:26` so its Description names the linked document's full canonical scope — publishing, SSE delivery, and DLQ promotion (`REQ-001`) — closing the one navigation defect the Plan's re-verification found; the remaining Plan work (closing gates, refuted-claim evidence, owner-page follow-up registrations) is reporting, not editing.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 1, the Plan's only file edit. Plan Phase 2 (closing verification and report, including the `tools/generate_reference_table.py --check` drift check whose precondition is a landed evbc001 implementation) is a verification step, not a procedure document, and stays on the Plan's Execution Status.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (the `changed` findings are all adjudicated as this workflow's own archival renames and bookkeeping, content-identical at the revision).
- The row today (`docs/24_eventbus/eventbus_02_api-reference-index.md:26`): "| [Publish and Subscribe](eventbus_03_dlq_operations.md) | POST /publish + GET /subscribe — publishing and SSE delivery; a below-floor resume returns HTTP 410 `replay_position_expired` |" — the Description omits the DLQ promotion scope that `docs/24_eventbus/eventbus_03_dlq_operations.md` (title "EventBus: Operations (Publish, Subscribe, DLQ Promotion)") canonically owns.
- Canonical label source: `docs/24_eventbus/eventbus_00_document-guide.md:36` "| Publish, subscribe and DLQ promotion | `eventbus_03_dlq_operations.md` |" and `:51` (AI Query Routing row) — the fix copies this routing label so index and guide cannot drift again (Plan Assumptions).
- Route-by-route path verification (Plan Background): every endpoint path in the index (`:24-30`) matches its production route declaration (`health_route.py:133`, `replay_route.py:31`, `publish_route.py:35`, `subscribe_route.py:60`, `dlq_route.py:25,50`, `ack_route.py:122,137`, `admin_route.py:99,302`), and the malformed templates the review reported (`/dlq//requeue`, `/events//ack`) do not exist in `docs/24_eventbus/` — recorded as already correct, no edit.
- The existing 410 clause in the row stays: `docs/24_eventbus/eventbus_11_replay_endpoint.md` is the canonical 410 definition and the index summary stays consistent with it (Plan Assumptions).

## Design decisions
- Edit only the Description cell of line 26 (Plan REQ-001 freeze): link label `[Publish and Subscribe]`, every other row, the authentication model, the roles table, the Common Patterns, and the front matter stay byte-identical — "fix only what is actually wrong".
- Wording is copied from the guide's canonical routing label (`docs/24_eventbus/eventbus_00_document-guide.md:36`) rather than newly coined: the guide/index pair becomes the single routing statement for publish/subscribe/DLQ promotion (Plan Design).
- The EVB-L03 redundancy claims and the owner-page follow-ups are registered decisions reported in the implementation report (Plan REQ-003 / Pending decisions), not edits made by this document: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:31-52` (owner: the evbc004 Plan) and `docs/24_eventbus/eventbus_07_configuration-and-operations.md:50-103` (claim partially disproven — behavior-first text; owner: the evbc005 Plan) stay read-only here.

## Alternatives considered
- Also rename the link label to "Publish, Subscribe and DLQ Promotion": rejected — REQ-001 freezes the change to the Description cell; the label is not wrong, only incomplete-navigation is fixed by the description, and the guide row already carries the full label.
- Move the whole row description to `eventbus_00_document-guide.md` and leave the index bare: rejected — the index's Endpoint Groups table is the navigation surface; the content-policy navigation rules keep it link-plus-summary, not empty.

## Implementation
### Target file
`docs/24_eventbus/eventbus_02_api-reference-index.md`

### Procedure
1. In `docs/24_eventbus/eventbus_02_api-reference-index.md:26`, replace the Description cell "POST /publish + GET /subscribe — publishing and SSE delivery; a below-floor resume returns HTTP 410 `replay_position_expired`" with "POST /publish + GET /subscribe — publishing, SSE delivery, and DLQ promotion; a below-floor resume returns HTTP 410 `replay_position_expired`", keeping the link cell "[Publish and Subscribe](eventbus_03_dlq_operations.md)" and every other line of the index byte-identical.

### Method
Single table-cell text change inside one row; no heading, table-shape, link-target, or front matter changes.

### Details
- Keep the row's existing 410 clause verbatim; only the scope list before it gains ", and DLQ promotion" (and the comma series "publishing, SSE delivery, and DLQ promotion").
- The table stays link-only per `check_docs_content_policy.py`'s navigation-section rules (`docs/00_governance/governance_02_documentation-metadata.md`): no new paths, lists, or inventories are added to the index.
- Do not touch the `Consumer Authorization` row (`:28`, links to `eventbus_07_configuration-and-operations.md`) or the `Retention participants` row (`:30`): their wording was verified current (Plan Background), and `eventbus_07` is owned by the evbc003/evbc005 Plans.

## Compatibility considerations
- Terminology partners verified current and read-only: `docs/24_eventbus/eventbus_00_document-guide.md` (`:36`, `:51`), `docs/24_eventbus/eventbus_03_dlq_operations.md` (title and scope sections), `docs/24_eventbus/eventbus_04_dlq_endpoint.md`, `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md`, `docs/24_eventbus/eventbus_10_health_endpoint.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md`.
- Plan close-out (Plan Phase 2 / AC-2, not this document's gate): `tools/generate_reference_table.py --check` may fail only because the evbc001 implementation has not landed; per REQ-002 that is reported as a precondition gap and never patched around — regeneration stays owned by the evbc001 Plan's manifest and reference rows.
- Documentation-only change: no exported symbols; manifest and generated reference untouched by this document.

## Security considerations
- N/A: navigation accuracy only; the fix ensures a DLQ-promotion question routes to its canonical page instead of being orphaned in the index.

## Rollback considerations
- Single-commit revert restores the old Description cell; nothing else in the Plan depends on the wording.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_quality.py` | Exit 0; links resolve; no structure findings |
| `uv run python tools/check_docs_content_policy.py` | Exit 0; navigation section stays link-only |
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0 |
| `uv run python tools/check_adr_invariant_matrix.py` | Exit 0; invariant matrix unchanged |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1`: every Endpoint Groups row describes the full canonical scope of its linked document, every path matches its route declaration (re-verified, no edit needed), internal links resolve, and the documentation gates exit 0.

## Out of Scope
- Any edit to `docs/24_eventbus/eventbus_04_dlq_endpoint.md`, `eventbus_05_dlq_offsets_and_delivery_semantics.md`, `eventbus_06_persistence_schema_and_replay.md`, `eventbus_07_configuration-and-operations.md`, `eventbus_08_reference_api.md`, or `registry/manifests/eventbus_api.yaml` (owned by other Plans; read-only).
- The schema-shape and configuration-catalog redundancy removals (Plan Pending decisions; owners apply the governance transfer rule).
- The stale test comments `tests/eventbus/test_eventbus_dlq_index.py:145` and `tests/eventbus/test_eventbus_config.py:878` (registered follow-ups).
- The Plan Phase 2 closing gate runs and the implementation report (Plan-level steps).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the line-26 Description fix (Procedure 1) | Completed | 20261211-120915 | 20261211-120915 | Description cell gained ', and DLQ promotion' per Procedure 1; git diff = one changed line; link cell and every other row byte-identical; guide label (:36) and eventbus_03 title re-verified this cycle |
| 2 | Run the documentation gates in the Validation plan | Completed | 20261211-120915 | 20261211-120915 | check_docs_quality / content_policy / structure / adr_invariant_matrix / consistency(--domain eventbus) exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-001` (index navigation-accuracy fix); `REQ-002` and `REQ-003` are Plan-level verification/reporting steps mapped to Plan Phase 2
- **Source issue**: `issues/20261209-110033_evbc006_api-index-final-checks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-083759_evbc006_api-index-final-checks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-094848
- **Related target files**: `docs/24_eventbus/eventbus_02_api-reference-index.md`
