## Goal
- Modify the generated block by regenerating it.

## Scope
**Release unit**: token-display-merge
- One file: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.

## Assumptions
- The two earlier Plans leave the `TokenDisplay` import and base list in place.
- Shared manifest and generated table edits with other Plans are compatible: regeneration is repeated.

## Design decisions
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge, keeping the class; (B) approve and inline the method into `_ContextMixin`; (C) reject.
- Choice: A.
- Reason: `TokenDisplay` renders one block of `/context` output, has no other consumer and no other mixin uses it, so it belongs with the context command. The merged file is about 11 KB, far below the 32768 B gate. Keeping the class preserves the earlier typing decision and the pinned mixin count, which counts only names ending in `Mixin`.
- Rejected: B changes structure beyond a move; C is reasonable only if another command needed the display, and none does.
- Consumer scan (`rg`, checked in Step 3): the importer and one test (target rows), manifest and generated rows (target rows), the dated ADR-019 text: not affected. Fallout check: no baseline row exists for the removed module; no inventory changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`
### Procedure
- Run `tools/generate_reference_table.py --manifests` for `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-002).
### Method
- It lists symbols under the removed path.
### Details
- It lists symbols under the removed path.
- `REQ-002`: The one test import is repointed, and the manifest and generated table are regenerated.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-2` (REQ-002): The refactor tests pass and `tools/generate_reference_table.py --check` reports no drift.

## Out of Scope
- Inlining the method into `_ContextMixin`, any change to the printed lines, other ADR-019 candidates, and editing the dated ADR-019 inventory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153540 | 20261223-153540 | Implemented; validation gates and tests passed |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-153540 | 20261223-153540 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003829_cmdref009_merge-token-display-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025415_cmdref009_merge-token-display-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151741
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
