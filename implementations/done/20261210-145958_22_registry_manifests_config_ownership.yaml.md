# Regenerate the configuration-ownership manifest for the new registry entry

## Goal

Carry the new registry entry in the generated configuration-ownership manifest, so the manifest-versus-source drift
gate stays clean once the entry joins the field registry, which is what `REQ-007` requires of this file.

## Scope
**Release unit**: N/A: generated artifact, not part of a release unit

In scope:
- Regenerate `registry/manifests/config_ownership.yaml` from `scripts/agent/services/config_field_registry.py`, adding
  the `memory_embed_dim` entry.

Out of scope: the registry entry itself (Procedure 5) and the other manifests the same run rewrites unchanged. See Out
of Scope.

## Assumptions

- The manifest's only source is `scripts/agent/services/config_field_registry.py`
  (`tools/generate_reference_table.py:512-529` `_MANIFEST_SOURCES`), and its entries are sorted by field name
  (`tools/generate_reference_table.py:872`).
- `config_ownership` is an `UNBOUND_MANIFESTS` member: no guarded documentation table renders from it
  (`tools/generate_reference_table.py:548-552`), so this file changes and no document table changes with it.
- Entry shape is `field`, `hot_reloadable`, `section`, `validator`, as in the neighbouring Memory entries
  (`registry/manifests/config_ownership.yaml:126-133`).

## Design decisions

- Regenerate rather than hand-edit: the file is a generated artifact, and `tools/generate_reference_table.py --check`
  compares the committed file with the live registry, so a hand-written entry that does not match the generator's
  output fails the gate.
- No other manifest entry is expected to change: only the Memory section gains an entry in the field registry.

## Alternatives considered

N/A: the file is generator output; the only alternative to regenerating it is leaving it stale, which the drift gate
reports (Plan Design `plans/20261209-201423_test002_embedding-dimension-pins.md:255-258` records the probe run
reporting it stale).

## Implementation

### Target file
`registry/manifests/config_ownership.yaml`

### Procedure

1. Land Procedure 5 (the registry entry).
2. Run `uv run python tools/generate_reference_table.py --manifests`, which writes `registry/manifests/*.yaml`.
3. Confirm the diff touches only `config_ownership.yaml` and `agent_api.yaml` (Procedure 23).
4. Run the manifest drift gate (`tools/generate_reference_table.py --check`) and the documentation gates
   (`rules/tool-gates.md`).

### Method

One generator run. No hand editing of the generated file.

### Details

Expected new entry, inserted before `memory_embed_enabled` (`registry/manifests/config_ownership.yaml:126`), because
`memory_embed_dim` sorts before it:

```yaml
- field: memory_embed_dim
  hot_reloadable: false
  section: memory
  validator: validate_memory_embed_dim
```

Expected ordering around the insertion (`registry/manifests/config_ownership.yaml:124-133` stays as-is on both sides:
`tool.max_tool_turns` before, `memory_embed_url` after).

## Compatibility considerations

- Requires Procedure 5 in the same commit: the generator reads the registry, so without the entry the regenerated file
  is byte-identical to the committed one and this document has nothing to record.
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:196-213` (Procedure 11) is a hand-written table that
  does not render from this manifest; its row is authored, not generated.

## Security considerations

N/A: the manifest records configuration ownership metadata.

## Rollback considerations

N/A: revert the commit; the file is regenerated from the registry, which the same revert removes the entry from.

## Validation plan

- Commands: `uv run python tools/generate_reference_table.py --manifests`, then
  `uv run python tools/generate_reference_table.py --check` (AC-007).
- Diff reading: `git diff --stat registry/manifests/` lists `config_ownership.yaml` and `agent_api.yaml` only.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The manifest carries the `memory_embed_dim` entry with `hot_reloadable: false` and the new validator name, in field
  order, and `--check` reports no drift (AC-007).

## Out of Scope

- `scripts/agent/services/config_field_registry.py`: Procedure 5 owns the entry the manifest reflects.
- `registry/manifests/agent_api.yaml`: Procedure 23 owns the other regenerated manifest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest after Procedure 5 lands | Completed | 20261210-183000 | 20261210-183000 | Generated artifact |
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
- **Related target files**: `registry/manifests/config_ownership.yaml`
