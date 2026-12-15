## Goal
`REQ-001`, `REQ-003`: bring the agent API manifest, the source of the generated reference, in line with the factory change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Added to the Plan by a fallout amendment (additional target file discovery): `registry/manifests/agent_api.yaml:381-387` lists `HistoryManagerResult` and `init_tracer(ctx) -> object`, and the generator renders the reference from it.
- The manifest is written by the same generator run as procedure 03; this document exists because it is a separate Plan row.

## Design decisions
- Regenerate; never hand-edit.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives for the URL item (consume `ctx.conv.llm_url`, move the assignment, a derived property).

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
Regenerate `registry/manifests/agent_api.yaml` with the generator (the same run as procedure 03).

### Method
1. After seq 01 is implemented, run `uv run python tools/generate_reference_table.py --manifests` (skip if procedure 03 already ran it).
2. Confirm the diff of the manifest removes the `HistoryManagerResult` entry and changes the `init_tracer` signature to `def init_tracer(ctx) -> TracerProtocol`.
3. Run `uv run python tools/generate_reference_table.py --check`; expect exit 0.

### Details
Unrelated manifest drift found in the diff is reported, not committed.

## Compatibility considerations
No runtime effect; a generated registry file.

## Security considerations
N/A: no input, credential or permission handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py` (contract manifest gate).

## Completion criteria
- The manifest has no `HistoryManagerResult` entry and shows the new `init_tracer` signature; `--check` exits 0.

## Out of Scope
Hand edits; other manifests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate and inspect the diff (Method 1-3) | Completed | 20261215-095821 | 20261215-095821 | REQ-001, REQ-003 the same generator run as procedure 03, performed in the seq 01 cycle; the committed manifest diff removes the HistoryManagerResult entry and changes the signature to def init_tracer(ctx) -> TracerProtocol, and --check exits 0, so Method 3 found no unrelated drift; the assumption range registry/manifests/agent_api.yaml:381-387 describes the pre-change state and does not hold after regeneration, the init_tracer entry is now 381-383, recorded as drift rather than as a defect |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-095821 | 20261215-095821 | generator --check, gates generate_reference_table.py --check exits 0 with No drift found; run_validation_gates passes including the contract manifest gate; completion criteria verified against current source: rg "HistoryManagerResult" registry/manifests/agent_api.yaml matches nothing and signature line 382 shows -> TracerProtocol |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (amended into the Plan as a fallout row, Step 3c)
- **Source issue**: issues/20261214-092814_startuprev008_tighten-factory-builder-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175114_startuprev008_tighten-factory-builder-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191227
- **Related target files**: `registry/manifests/agent_api.yaml`
