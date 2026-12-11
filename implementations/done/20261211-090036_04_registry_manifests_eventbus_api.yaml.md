## Goal
Regenerate the API manifest so the `archive_dlq_record` entry disappears (`REQ-007`: regeneration of the generated API surface, not hand-editing).

## Scope
**Release unit**: Legacy API removal with generated surface

This document must be executed in the same release unit as `implementations/20261211-090036_01_scripts_eventbus_dlq.py.md` (deletion) and `implementations/20261211-090036_05_docs_24_eventbus_eventbus_08_reference_api.md` (reference regeneration): the manifest still lists `archive_dlq_record` (`registry/manifests/eventbus_api.yaml:319-321`) while the code still defines it, and any half-state fails `tools/generate_reference_table.py --check`.

## Assumptions
- The manifest is generated output owned by `tools/generate_reference_table.py --manifests`; the generator input is the `scripts/eventbus` source itself, so the regeneration must run only after the seq 01 deletion has landed (Plan UNK-03 and Design are satisfied by this ordering).
- No test pins the eventbus manifest entry count (Plan Design), so removal needs no test adjustment.

## Design decisions
- Regenerate only: the manifest is derived from source declarations; hand-editing it would diverge from the generator and fail the drift gate (ADR-015 INV-01).

## Alternatives considered
- N/A: hand-editing the generated YAML is prohibited by the Plan (REQ-007 "never hand-edit the generated block").

## Implementation
### Target file
`registry/manifests/eventbus_api.yaml`

### Procedure
1. After the seq 01 deletion of `archive_dlq_record` from `scripts/eventbus/dlq.py` has landed, run `uv run python tools/generate_reference_table.py --manifests` so the entry at `registry/manifests/eventbus_api.yaml:319-321` is removed by the generator.
2. Run `uv run python tools/generate_reference_table.py --manifests --check` to confirm zero drift.

### Method
Generator invocation only; inspect the resulting diff to confirm the only manifest change is the removal of the `archive_dlq_record` entry.

### Details
- Commit the regenerated manifest in the same commit as the seq 01 deletion and the seq 05 regeneration (release unit), so the CI gate never sees a code/manifest mismatch.

## Compatibility considerations
- N/A: generated output; the `tools/generate_reference_table.py --check` CI gate (lint job) is the compatibility check itself.

## Security considerations
- N/A: no manual content change; generated derived artifact.

## Rollback considerations
- N/A: revert the commit, or re-run the generator against the restored source.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/generate_reference_table.py --manifests` then `uv run python tools/generate_reference_table.py --manifests --check` | Exit 0; the manifest no longer contains `archive_dlq_record` |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Reference-drift and compat gates Pass |

## Completion criteria
- `rg archive_dlq_record registry/manifests/eventbus_api.yaml` returns nothing and `tools/generate_reference_table.py --manifests --check` exits 0 (`AC-5`).

## Out of Scope
- Any other manifest entry or generator behavior; the code deletion itself (seq 01 document); the generated reference page (seq 05 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the manifest regeneration after the seq 01 deletion landed | Completed | 20261211-103056 | 20261211-103153 | Release unit with seq 01 and seq 05 generator removed the entry at :319-321; manifest diff is 5 deletions only |
| 2 | Run the validation commands in the Validation plan | Completed | 20261211-103839 | 20261211-103839 | generate_reference_table --manifests --check exit 0; run_validation_gates fast mode Pass |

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
- **Requirement ID**: `REQ-007` (regenerate the generated API surface after the legacy removal)
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `registry/manifests/eventbus_api.yaml`
