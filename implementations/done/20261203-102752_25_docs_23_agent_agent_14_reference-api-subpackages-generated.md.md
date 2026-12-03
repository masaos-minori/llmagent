## Goal

Regenerate the guarded block in the agent subpackages reference doc for the new symbols (REQ-011, REQ-014; AC-09).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The block is generated; the file is not hand-edited between the guard comments (`<!-- AUTO-GENERATED: generate_reference_table.py agent-subpackages-class-function-reference -->` at `docs/23_agent/agent_14_reference-api-subpackages-generated.md:36`, closing guard at `:311`).
- The block renders from the `agent_api` manifest, so Plan row 24 must be regenerated first; the same run refreshes this block.

## Design decisions

- Regeneration only; no prose is added to this file, because its content is the generated symbol table, which `skills/DESIGN.md` Docs content policy treats as generator output rather than design prose.

## Alternatives considered

N/A: generated block; a hand edit would be reported as drift by the `--check` mode.

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` (unrestricted, so the `agent_subpackages` block is not skipped) after Plan rows 9, 10, and the Plan row 24 manifest regeneration.
- Run `uv run python tools/generate_reference_table.py --check` to confirm the block matches the committed manifest.

### Method

- Generator output only; the guard comments and the surrounding prose stay as they are.

### Details

- The new rows land in the generated table at `docs/23_agent/agent_14_reference-api-subpackages-generated.md:134`, which is inside the guarded block, so the entry shape is the generator's, not a hand-written one.
- The generator's target path for this doc is fixed by `tools/generate_reference_table.py:112`, and the domain note at `:477` states that the subpackage symbols live in this file while the top-level symbols live in `agent_13_reference-api-generated.md`; the plan does not change either file's scope.
- The file is at its recorded size ceiling, 40860 B, in `tools/_docs_size_exceptions.py:270`, and the ceiling equals the current size, so adding rows for the new symbols fails `tools/check_docs_structure.py` until the ceiling is re-accepted with a dated comment. `tools/_docs_size_exceptions.py` is not a Plan target row, so this is a `Needs confirmation` item for the maintainer.

## Compatibility considerations

- Existing rows are unchanged; the run adds rows for the new symbols only.

## Security considerations

N/A: generated reference data.

## Rollback considerations

N/A: revert the regenerated block.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Guarded block drift | `uv run python tools/generate_reference_table.py --check` | Pass |
| Docs gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

The generated block lists the new symbols with the same entry shape as the rest of the table, and the drift check reports no difference between the block and the committed manifest.

## Out of Scope

- The source symbols (Plan rows 9, 10) and the manifest itself (Plan row 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the guarded block from the regenerated `agent_api` manifest | Completed | — | 20261203-132155 | Same run as Plan row 24 Step 1 executed in the same generator run as Plan row 24. Generator output only, guard comments and surrounding prose unchanged. The block gained the five retention validator rows, the RetentionRunResult row, and the DbSessionOps summary line change. The Needs confirmation item this row records was resolved by the maintainer decision of 2026-12-03 authorizing ceiling re-acceptance for this procedure, so tools/_docs_size_exceptions.py records the ceiling at 41972 with the dated comment for the growth 40860 -> 41972. |
| 2 | Run the drift check and the docs gates | Completed | — | 20261203-132155 | `generate_reference_table.py --check` Step 2 executed: generate_reference_table.py --check reports No drift found, check_docs_structure.py reports All checks passed, run_validation_gates.py Pass. The pre-existing warning at line 49 of this file, which names the /db command group as not a registered command, is unrelated to this row and is not changed here. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker for the row's own content | — | — |
| 1 | The file is at its recorded size ceiling (40860 B, `tools/_docs_size_exceptions.py:270`), so the new rows make `tools/check_docs_structure.py` fail until the ceiling is re-accepted; that file is not a Plan target row | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-011`, `REQ-014` (the generated reference block for the new symbols)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
