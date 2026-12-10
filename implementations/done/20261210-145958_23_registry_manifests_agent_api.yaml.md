# Regenerate the agent API manifest for the new validator symbol

## Goal

Carry the new public validator into the generated agent API manifest, so the manifest-versus-source gate and the
generated documentation block that renders from it stay in step, which is what `REQ-007` requires of this file.

## Scope
**Release unit**: N/A: generated artifact, not part of a release unit

In scope:
- Regenerate `registry/manifests/agent_api.yaml` from `scripts/agent`, adding the `validate_memory_embed_dim` (new)
  symbol entry.

Out of scope: the function the entry describes (Procedure 4) and the documentation block that renders from this
manifest (Procedure 14). See Out of Scope.

## Assumptions

- The manifest's source is the `scripts/agent` tree, and its symbol entries follow file order then definition order
  (`tools/generate_reference_table.py:349-372` `_symbol_entries`, `"agent_api": ["scripts/agent"]` at `:529`).
- The entry shape is `file`, `kind`, `name`, `signature`, `summary`, as in the neighbouring validator entries
  (`registry/manifests/agent_api.yaml:1041-1045`).
- Procedure 4 defines the function between `validate_memory_rrf_k` and `validate_memory_recency_days`
  (`scripts/agent/services/config_validators.py:295-305`), so the entry lands between the two existing entries at
  `:1041-1045` and `:1046-1050`.

## Design decisions

- Regenerate rather than hand-edit: `tools/generate_reference_table.py --check` compares the committed manifest with
  the live source and exits 1 on drift (`tools/generate_reference_table.py:1223-1227`).
- The one `--manifests` run also re-renders the guarded doc blocks, so Procedure 14's documentation row is produced by
  the same command rather than a separate one.

## Alternatives considered

N/A: the file is generator output; the alternative is leaving it stale, which the Plan's probe already observed
(`plans/20261209-201423_test002_embedding-dimension-pins.md:255-258`).

## Implementation

### Target file
`registry/manifests/agent_api.yaml`

### Procedure

1. Land Procedure 4 (the validator function).
2. Run `uv run python tools/generate_reference_table.py --manifests`.
3. Confirm the diff adds only the new entry in this file, in the position described in Details.
4. Run the manifest and documentation gates (`rules/tool-gates.md`).

### Method

One generator run. No hand editing of the generated file.

### Details

Expected new entry, inserted after `validate_memory_rrf_k` (`registry/manifests/agent_api.yaml:1041-1045`) and before
`validate_memory_recency_days` (`:1046-1050`):

```yaml
- file: scripts/agent/services/config_validators.py
  kind: function
  name: validate_memory_embed_dim
  signature: def validate_memory_embed_dim(cfg) -> None
  summary: Validate that memory_embed_dim is at least 1.
```

The signature renders without the parameter annotation because the generator formats signatures from the AST with the
same rendering the existing entries show (`registry/manifests/agent_api.yaml:1040`, `:1044`).

## Compatibility considerations

- Requires Procedure 4 in the same commit; without the function the regenerated file is byte-identical to the committed
  one.
- `agent_api` is the manifest the `agent` and `agent_subpackages` guarded tables render from
  (`tools/generate_reference_table.py:535-542`, `:558-566`), so Procedure 14's documentation row and this manifest come
  from one run; the manifest is drift-checked once, under `agent`.
- Only `config_ownership.yaml` (Procedure 22) and this file change content; the other manifests re-emit unchanged.

## Security considerations

N/A: the manifest records public API signatures.

## Rollback considerations

N/A: revert the commit; the entry is generator output over the same source the revert removes.

## Validation plan

- Commands: `uv run python tools/generate_reference_table.py --manifests`, then
  `uv run python tools/generate_reference_table.py --check` (AC-007).
- Diff reading: `git diff registry/manifests/agent_api.yaml` shows one added five-line entry and no other hunk.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The manifest carries the `validate_memory_embed_dim` entry with the signature and summary Procedure 4 writes, in
  source order, and `--check` reports no drift (AC-007).

## Out of Scope

- `scripts/agent/services/config_validators.py`: Procedure 4 owns the function the entry describes.
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md`: Procedure 14 owns the documentation block that
  renders from this manifest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest after Procedure 4 lands | Completed | 20261210-183000 | 20261210-183000 | Also re-renders the guarded doc blocks |
| 2 | Run the cross-file gates named in Validation plan | Completed | 20261210-183000 | 20261210-183000 | Includes the manifest drift gate |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability

- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `registry/manifests/agent_api.yaml`
