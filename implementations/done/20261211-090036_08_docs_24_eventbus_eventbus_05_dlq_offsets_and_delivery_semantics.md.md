## Goal
State in the artifact-lifecycle bullet that reconciliation covers requeued source events (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only edit (Plan Phase 5), landing after the code change in `implementations/20261211-090036_01_scripts_eventbus_dlq.py.md`.

## Assumptions
- The bullet to extend is the artifact-lifecycle bullet at `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:195` ("Active DLQ files in `{deadletter_dir}` are derived artifacts that can be reconstructed from SQLite. A requeue does not move or archive them. Orphan, mismatched, and temporary files are reported by reconciliation and never deleted automatically."); evidence verified at the Plan's `Evidence revision` and unchanged since.

## Design decisions
- Extend the existing bullet with one clause instead of adding a section: this page owns delivery semantics, and the rebuild mechanics stay canonical on `eventbus_03_dlq_operations.md`.

## Alternatives considered
- N/A: single-clause coverage gap.

## Implementation
### Target file
`docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`

### Procedure
1. Extend the artifact-lifecycle bullet (`docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:195`): reconstruction covers every promoted event including a requeued source event — a `redelivered_from` child row does not remove the source event from the reconciliation selection.

### Method
Clause-level insertion into the existing bullet; keep the "A requeue does not move or archive them" sentence.

### Details
- No reference to `archive_dlq_record` or to a `requeued/` archive flow.

## Compatibility considerations
- Must stay consistent with the seq 06 and seq 07 wording on the DLQ operations and endpoint pages (`tools/check_docs_consistency.py --domain eventbus`).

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
- The artifact-lifecycle bullet names requeued source events as covered by reconciliation and the domain consistency check exits 0 (`AC-1`).

## Out of Scope
- Other sections of the page; the code change (seq 01) and the remaining pages (seq 06, 07, 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the artifact-lifecycle bullet per Procedure 1 | Completed | 20261211-104315 | 20261211-104315 | artifact-lifecycle bullet extended: requeued source events covered by reconciliation |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-104315 | 20261211-104334 | check_docs_* exit 0; gates Pass; archival at end of plan batch |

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
- **Requirement ID**: `REQ-001` (delivery-semantics page covers requeued source events in the reconciliation statement)
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`
