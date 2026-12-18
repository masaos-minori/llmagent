## Goal
- Regenerate the manifest through the generator; never hand-edit (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the generated content only.

## Assumptions
- Owner decisions recorded on 2026-12-16 in the Plan and taken here: the port lives at the agent root next to the tag vocabulary; the single wide protocol is kept; no import-linter contract is added; no compatibility re-export. No other Plan must land first. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (create the new module), 02 to 11 (script importers), 12 to 16 (tests), 17 and 18 (delete the old modules, only after every importer is rewritten), 19 (docstring baseline), then 20, 21 and 22 last (regenerated files, shared with other Plans: regenerate after every other Plan has landed or re-run the generator at that point); one commit.
- Step 3a re-run at HEAD: the 14 importers (10 in scripts, 4 in tests) and the three wording mentions in the old module, the test-double docstring and the test docstring are as the Plan lists them; the session-title importer line is 17 (the Plan says 10, locate by content); the manifest rows moved by a few lines (generated, not hand-edited). Overlap judgments (Step 2): other flowrev Plans touch none of these modules; compatible. Owner-side constraint: printed strings stay byte-identical.


## Design decisions
- Generated files are shared with other Plans; regenerate last so one run covers every change.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
1. Run the generator for the agent manifests. 2. Add the subpackage type if the table still shows stale rows. 3. Run the check.

### Method
- `uv run python tools/generate_reference_table.py --manifests --type agent`, then `uv run python tools/generate_reference_table.py --check`; confirm the diff of this file shows only the moved and removed rows.

### Details
- The moved classes name the new module path and the deleted protocol row is gone.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The check reports no drift (`REQ-005`).

## Out of Scope
- Hand edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator and the check | Completed | 20261218-201610 | 20261218-201610 | Generator quirk recorded: --manifests --type agent writes the agent manifest and agent_13 but cannot write agent_14, because agent_subpackages has no contract manifests, so the generator was run without --type and then --check, as rules/toolchain.md notes. Diff shows only the two moved class rows and the deleted ExportOutputPort row. |
| 2 | Confirm the diff and run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | The moved OutputPort and CliOutputPort rows now name scripts/agent/output_port.py and the deleted protocol row is gone; --check reports no drift and check_contract_drift.py reports no drift. Full sequence run once for the run unit at batch end. |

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
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211934_flowrev020_move-port-below-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192842
- **Related target files**: `registry/manifests/agent_api.yaml`
