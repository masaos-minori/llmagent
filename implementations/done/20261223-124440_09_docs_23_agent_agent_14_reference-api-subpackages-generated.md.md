## Goal
- Modify the generated block by regenerating it.

## Scope
**Release unit**: routing-drift-merge
- One file: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.

## Assumptions
- Dated inventory records keep the old path as history.
- Shared manifest, table and baseline edits with other Plans are compatible.

## Design decisions
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge; (B) reject it and keep the module under `services/`.
- Choice: A, approve.
- Reason: the function is one startup check used only by the pipeline, which already keeps its sibling check helper for component mandatoriness in the same file. It reads the live registry and returns messages; the severity decision is already in the pipeline, so the split separates nothing. The merged module is about 16 KB of 32768 B.
- Rejected option B: it would be preferable if another caller, such as a reload path, used the check; none does.
- Import graph (checked in Step 3): fan-in 1, no cycle; the moved function's imports (`agent.context`, a lazy `shared` import) are already allowed in the target. Consumer scan (`rg`, checked in Step 3): one production importer, two test importers (target rows), patch targets that name the function in the pipeline module (reference row), manifest, generated tables, docstring, baseline and one document (target rows). The logger of the removed module has no use and no patch: not moved. Fallout check: no inventory or pinned count changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`
### Procedure
- Run `tools/generate_reference_table.py --manifests` for `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-003).
### Method
- The services row for the function disappears.
### Details
- The services row for the function disappears.
- `REQ-003`: The documents, docstrings, baseline row, manifest and generated tables no longer cite the removed path, except dated records.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (REQ-003): `tools/generate_reference_table.py --check` reports no drift and `tools/run_validation_gates.py` passes.

## Out of Scope
- Any change to the check's findings or severity, the stage extraction of the startref014 Issue, other ADR-019 candidates, the dated logging inventory in the shared runtime document, and the dated ADR-019 inventory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261223-002433_startref013_routing-drift-module-merge.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025605_startref013_routing-drift-module-merge.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124440
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
