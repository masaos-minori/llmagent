## Goal
Regenerate the migration manifest from the corrected mapping with the generator.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the three `replacement:` values (lines 3, 5, 10 at plan time), changed only by `uv run python tools/generate_reference_table.py --manifests`. Out of scope: hand edits; every other manifest.

## Assumptions
- Decision (recommended default, resolved in the Plan): keep the removed-key hints and the generated table on the strength of the owner-approved 2026-12-06 ADR-015 amendment; an owner reversal is a Plan amendment before this procedure runs.
- Execution order: 2 (test first, then the source), 3 (regenerate), 4 (confirm the table, add the sentence), 5 (security row). The generator rewrites the manifest and the guarded block in one run; procedure 3 runs it and procedure 4 confirms and edits around the block.
- Plan Step 8b overlap judgment: no other Frozen Plan targets these files.

## Design decisions
- The file is generated (`generated_by: tools/generate_reference_table.py`); the pre-commit `manifest-check` rejects a stale or hand-edited manifest.

## Alternatives considered
N/A: the Plan fixes the approach (keep, correct at the single source, regenerate).

## Implementation
### Target file
`registry/manifests/agent_config_migration.yaml`

### Procedure
Run the generator once after procedure 2, check `git diff --name-only`, and run it a second time.

### Method
`uv run python tools/generate_reference_table.py --manifests`, then `git diff --name-only -- registry docs` and `uv run python tools/check_contract_drift.py`.

### Details
Expected changed files after the first run: this manifest and `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (the guarded block), nothing else. If another manifest or document differs, stop and report it (Plan Risk) instead of keeping the change. A second run must change nothing.

## Compatibility considerations
N/A: error-hint wording and documentation only; unknown-key rejection and its error prefix are unchanged.

## Security considerations
N/A: wording of an error hint and documentation only; no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `git diff --name-only` after the generator lists only the manifest and the loading document (plus the files of procedure 2).
- A second generator run produces no further diff.
- `uv run python tools/check_contract_drift.py` passes.

## Completion criteria
- The three `replacement:` values name the producer-declared field and the manifest was produced by the generator only.

## Out of Scope
- Hand edits to the manifest.
- Every other manifest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator and check which files changed | Completed | 20261219-220011 | 20261219-220011 | Edited in the 2026-12-19 batch run; generator run twice, second run changed nothing; check_contract_drift.py: No drift found. |
| 2 | Run the generator again and the contract drift check | Completed | 20261219-220011 | 20261219-220011 |  |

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
- **Source issue**: issues/done/20261219-092850_adrclean004_removed-key-migration-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212606_adrclean004_removed-key-migration-table.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-214118
- **Related target files**: `registry/manifests/agent_config_migration.yaml`
