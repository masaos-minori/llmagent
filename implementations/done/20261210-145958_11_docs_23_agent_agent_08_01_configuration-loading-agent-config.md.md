# Record the Memory key in the configuration key table

## Goal

Add the `memory_embed_dim` row to the Memory key table with its reload class, which is what `REQ-007` requires of this
document.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add one table row after `memory_embed_timeout_sec` (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:207`).

Out of scope: the registry entry that sets the reload class (Procedure 5) and the other documents `REQ-007` names. See
Out of Scope.

## Assumptions

- The Memory table's columns are Key name, Reading component, Value type, Unit, Code default, Reload class
  (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:198-199`) (Explicit in document).
- The reload class column takes `[OK]`, `[RESTART]`, `[STARTUP-ONLY]`, `[SKIP]` or `[LIVE]`
  (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:80`), and `[STARTUP-ONLY]` is what a registry
  entry with `hot_reloadable=False` reports (Procedure 5).

## Design decisions

- The row is inserted after `memory_embed_timeout_sec` (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:207`),
  keeping the four `memory_embed_*` keys adjacent.
- The Reading component cell names the startup validation check, because that is the only production reader after
  Procedure 7; naming a component that does not read the key would register the key as an unused feature under
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md` "Unused Features".

## Alternatives considered

N/A: the row's content is fixed by the shipped key, the registry entry, and the table's existing columns.

## Implementation

### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure

1. Add the row after `memory_embed_timeout_sec` (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:207`).
2. Run the documentation checkers (`rules/tool-gates.md`).

### Method

One table row. No existing row changes.

### Details

After (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:207`):

```
| `memory_embed_dim` | startup validation (`agent/startup_validation.py`) | integer | dimensions | `1024` | [STARTUP-ONLY] |
```

## Compatibility considerations

- Requires Procedures 1-5: the key must exist in `config/agent.toml` and carry a registry entry before the row is
  truthful.
- The "Startup-only: the entries `startup_only_for` returns" list
  (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:68-71`) names 7 entries while the registry
  returns 11 non-hot-reloadable entries today (`llm_context_window_tokens`, `llm_response_reserve_tokens`,
  `llm_safety_margin_tokens`, `memory_max_events_per_session` are not listed). The list is therefore illustrative;
  this procedure does not extend it, and the incompleteness is reported to the owner as out of scope here.

## Security considerations

N/A: a dimension count row carries no secret and no permission.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Commands: `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/detect_stale_references.py implementations/20261210-145958_11_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md`.
- Registry agreement: `uv run python tools/generate_reference_table.py --check` reports no drift after Procedure 22
  regenerates the configuration-ownership manifest.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The Memory table carries the key with value type integer, unit dimensions, code default 1024, and reload class
  `[STARTUP-ONLY]` (AC-007).
- The documentation checkers report no finding for the added row.

## Out of Scope

- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:68-71`: the illustrative startup-only enumeration
  is not extended here; its incompleteness is an owner follow-up recorded above.
- `scripts/agent/services/config_field_registry.py`: Procedure 5 owns the registry entry the reload class comes from.
- `registry/manifests/config_ownership.yaml`: Procedure 22 owns the regeneration.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Memory key-table row | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 1-5 |
| 2 | Run the documentation checkers named in Validation plan | Completed | 20261210-183000 | 20261210-183000 |  |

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
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
