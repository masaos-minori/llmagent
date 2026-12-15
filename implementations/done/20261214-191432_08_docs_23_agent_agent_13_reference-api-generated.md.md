## Goal
`REQ-005`: regenerate the generated reference after the context change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The generator lists top-level classes and functions (`class AgentContext`), not methods, so the expected diff is empty: `create()` is a method (Plan Step 3 of this document's investigation: `registry/manifests/agent_api.yaml` holds `signature: class AgentContext`). The Plan's row is kept as a verification step, not an edit.
- Overlap judgment (Plan Assumptions): compatible overlap with the startuprev008 and startuprev009 Plans on this generated file; the last regeneration wins.
- Never hand-edit.

## Design decisions
- Run the generator and accept an empty diff as the expected outcome.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (free function in the factory, restrict_to at `__main__.py`, optional `cfg=None`).

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
Regenerate `docs/23_agent/agent_13_reference-api-generated.md` with the generator.

### Method
1. After procedures 01 and 02 are implemented, run `uv run python tools/generate_reference_table.py --manifests`.
2. Run `git diff docs/23_agent/agent_13_reference-api-generated.md registry/manifests/agent_api.yaml`; expect no change from this Plan. Any diff caused by other uncommitted work (for example the startuprev008 or startuprev009 changes) is reported, not attributed to this Plan.
3. Run `uv run python tools/generate_reference_table.py --check`; expect exit 0.

### Details
If the diff is empty, record `no change needed` in this document's Notes and mark the step Completed; do not touch `registry/manifests/agent_api.yaml` (it is not a row of this Plan, and would only change by other Plans' symbols).

## Compatibility considerations
Documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The generator run is clean and `--check` exits 0; the file is either unchanged or changed only by symbols this Plan owns (none expected).

## Out of Scope
Hand edits; the manifest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator and inspect the diff (Method 1-3) | Completed | 20261215-115651 | 20261215-115651 | REQ-005 no change needed: the generator run (tools/generate_reference_table.py --manifests) left docs/23_agent/agent_13_reference-api-generated.md and registry/manifests/agent_api.yaml unchanged, as the procedure expects, because the generator lists top-level classes and functions and create() is a method. Method 3: --check exits 0 with No drift found |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-115651 | 20261215-115651 | generator --check, docs gates generate_reference_table --check exits 0 and the fast docs gates pass on the changed ADR file; the file was not hand-edited. Plan step 3 of startuprev007 is completed by this procedure together with procedure 07 |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-092813_startuprev007_context-config-io-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175236_startuprev007_context-config-io-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191432
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
