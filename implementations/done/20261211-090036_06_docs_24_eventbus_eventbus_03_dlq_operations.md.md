## Goal
State on the DLQ operations page that the missing-file rebuild covers every promoted event, including requeued source events (`REQ-001`: reconcile selection wording aligned with the code change).

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only edit (Plan Phase 5). It lands after the `scripts/eventbus/dlq.py` selection change described in `implementations/20261211-090036_01_scripts_eventbus_dlq.py.md` so the page describes implemented behavior.

## Assumptions
- The page already describes the rebuild from SQLite correctly for the general case (`docs/24_eventbus/eventbus_03_dlq_operations.md:147-149` and the artifact-lifecycle paragraph at `:163`); only the requeued-source coverage is missing.
- Evidence verified at the Plan's `Evidence revision`; the file was reported unchanged since then.

## Design decisions
- One added clause in the "Missing Files" section naming `dlq_at IS NOT NULL` as the implemented selection boundary; no restructure of the section, consistent with the page's existing authority wording.

## Alternatives considered
- N/A: the wording gap is a single sentence; no alternative page structure is needed.

## Implementation
### Target file
`docs/24_eventbus/eventbus_03_dlq_operations.md`

### Procedure
1. In the "Missing Files" subsection (`docs/24_eventbus/eventbus_03_dlq_operations.md:147-149`), extend the rebuild description: the selection is every event with `dlq_at IS NOT NULL`, and a source event that was requeued (a `redelivered_from` child exists) stays in scope — if its `{event_id}.json` is lost after the requeue, reconciliation rebuilds it from the SQLite row.
2. Confirm the "Artifact lifecycle" paragraph (`:163`) "a requeue leaves the original file in place" remains consistent; no change there unless the checkers report a wording conflict.

### Method
Sentence-level addition; keep existing terminology ("derived artifact", "reconciliation", "requeue") unchanged.

### Details
- Do not name `archive_dlq_record` anywhere on the page (a surviving backticked reference is a `tools/check_compat_shims.py --check-doc-symbols` finding); the page already avoids it.

## Compatibility considerations
- Cross-check partner pages already state the requeue-leaves-file behavior (`docs/24_eventbus/eventbus_04_dlq_endpoint.md`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`); this edit must not contradict their final wording (seq 07 and seq 08 documents).

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_structure.py` | Exit 0 |
| `uv run python tools/check_docs_content_policy.py` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; wording matches the implemented selection |
| `uv run python tools/run_validation_gates.py` | Applicable gates Pass |

## Completion criteria
- The "Missing Files" subsection names requeued source events as in-scope for the rebuild, `tools/check_docs_consistency.py --domain eventbus` exits 0, and no `archive_dlq_record` reference exists on the page (`AC-1`).

## Out of Scope
- Any other section of the page; the code change (seq 01) and the other three documentation pages (seq 07-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the "Missing Files" wording per Procedure 1-2 | Completed | 20261211-104053 | 20261211-104107 | Missing Files clause added; Artifact lifecycle :163 wording confirmed consistent (no change) |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-104107 | 20261211-104215 | check_docs_quality/structure/content_policy/consistency exit 0; run_validation_gates fast mode Pass; archival at end of plan batch |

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
- **Requirement ID**: `REQ-001` (reconcile selection covers requeued source events)
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `docs/24_eventbus/eventbus_03_dlq_operations.md`
