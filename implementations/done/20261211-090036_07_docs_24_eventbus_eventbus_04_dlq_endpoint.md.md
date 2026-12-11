## Goal
Extend the requeue "Files" bullet on the DLQ endpoint page so a source file lost after requeue is documented as rebuilt by reconciliation from SQLite (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only edit (Plan Phase 5), landing after the code change in `implementations/20261211-090036_01_scripts_eventbus_dlq.py.md`.

## Assumptions
- The bullet to extend is at `docs/24_eventbus/eventbus_04_dlq_endpoint.md:54` ("Files: the original DLQ JSON file is left in place. No requeue path moves or archives it, so `{deadletter_dir}/requeued/` is never written by the service."); evidence verified at the Plan's `Evidence revision` and unchanged since.
- The page's lineage wording at `:54` (Database bullet) already matches `redeliver_event`; only the lost-file recovery sentence is missing.

## Design decisions
- One added sentence in the Files bullet pointing at the canonical rebuild description on `eventbus_03_dlq_operations.md`, keeping this page the requeue-effects owner and `eventbus_03` the reconciliation owner.

## Alternatives considered
- N/A: single-sentence coverage gap; no alternative structure needed.

## Implementation
### Target file
`docs/24_eventbus/eventbus_04_dlq_endpoint.md`

### Procedure
1. Append to the "Files" bullet in "Requeue effects" (`docs/24_eventbus/eventbus_04_dlq_endpoint.md:54`): if the original `{event_id}.json` is later lost, background reconciliation rebuilds it from the SQLite row like any other promoted event (see `eventbus_03_dlq_operations.md`).

### Method
Sentence-level addition inside the existing bullet; no heading or table changes.

### Details
- Keep the existing "requeued/ is never written by the service" statement; do not introduce `archive_dlq_record` or any `requeued/` archive narrative.

## Compatibility considerations
- Must stay consistent with the seq 06 (`eventbus_03`) and seq 08 (`eventbus_05`) wording; the cross-page check is `tools/check_docs_consistency.py --domain eventbus`.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0 |
| `uv run python tools/run_validation_gates.py` | Applicable gates Pass |

## Completion criteria
- The Files bullet documents post-requeue rebuild from SQLite, the domain consistency check exits 0, and no legacy archive narrative appears (`AC-1`).

## Out of Scope
- Other sections of the page; the code change (seq 01) and the remaining pages (seq 06, 08, 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the rebuild sentence to the Files bullet | Completed | 20261211-104239 | 20261211-104239 | Files bullet extended with post-requeue rebuild sentence |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-104239 | 20261211-104258 | check_docs_* exit 0; gates Pass; archival at end of plan batch |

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
- **Requirement ID**: `REQ-001` (post-requeue rebuild documented on the endpoint page)
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `docs/24_eventbus/eventbus_04_dlq_endpoint.md`
