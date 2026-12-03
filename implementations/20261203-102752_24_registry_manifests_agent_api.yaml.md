## Goal

Regenerate the `agent_api` fact manifest for the new public symbol in `scripts/agent/services/models.py` and the new service method module entries (REQ-011, REQ-014; AC-09).

## Scope
**Release unit**: evidence and governance

## Assumptions

- This file is a generated manifest; it is not hand-edited. The generator reads `scripts/agent` (`tools/generate_reference_table.py:525`, `_MANIFEST_SOURCES`), so the manifest changes only after the source symbols exist (Plan rows 9, 10).
- The `agent` domain is the one that drift-checks this manifest (`tools/generate_reference_table.py:549`, `MANIFESTS_BY_DOMAIN`); `agent_subpackages` renders its guarded block from the same manifest, so Plan row 25 is regenerated in the same run.

## Design decisions

- Regenerate with `uv run python tools/generate_reference_table.py --manifests` (no `--type`), then confirm with `--check`: the unrestricted run writes every manifest and re-renders every guarded block, so Plan row 25's `agent_subpackages` block is refreshed in the same run. With `--type agent` the run re-renders only the `agent` block (`tools/generate_reference_table.py:1243-1245`).
- No manual entry is added for the test module: the manifest records source symbols, not tests.

## Alternatives considered

N/A: generated file; the only alternative to regenerating is a hand edit, which the guard statement in the rendering note forbids.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` (unrestricted) after Plan rows 9 and 10 land.
- Run `uv run python tools/generate_reference_table.py --check` to confirm the committed manifest matches the live source.

### Method

- Generator output only; no hand-edited entry.

### Details

- The manifest entries gain `RetentionRunResult` and the service module entry for the new method, in the same entry shape the file already uses.
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (Plan row 25) must be regenerated from this manifest in the same run, so the two artifacts do not diverge.

## Compatibility considerations

- Existing manifest entries are unchanged; the run only adds entries, so other docs blocks rendered from this manifest stay identical.

## Security considerations

N/A: generated reference data.

## Rollback considerations

N/A: revert the regenerated file.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Manifest drift | `uv run python tools/generate_reference_table.py --check` | Pass |
| Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

The committed manifest contains the new symbols, and `--check` reports no drift between the manifest and the source.

## Out of Scope

- The symbols themselves (Plan rows 9, 10) and the guarded doc block (Plan row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the `agent_api` manifest after Plan rows 9, 10 land | Pending | — | — | One run regenerates Plan row 25's block from the same manifest |
| 2 | Run the drift check and the docs gates | Pending | — | — | `generate_reference_table.py --check` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-011`, `REQ-014` (the generated reference for the new symbols)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `registry/manifests/agent_api.yaml`
