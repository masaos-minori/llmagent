# Register memory_embed_dim in CONFIG_FIELD_REGISTRY

## Goal

Make the key a registered configuration field with its validator and the not-hot-reloadable classification, which is
what `REQ-002` (a registry entry with its validator and classification) requires and what the reload path reads.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add the `validate_memory_embed_dim` import to the module's validator import block
  (`scripts/agent/services/config_field_registry.py:46-58`).
- Add the `ConfigFieldRegistry` entry for `memory_embed_dim` in the Memory group
  (`scripts/agent/services/config_field_registry.py:284-347`).

Out of scope: the validator function (Procedure 4), the dataclass field (Procedure 2), the builder read (Procedure
3), and the pins the widened enumeration breaks (Procedures 17-19, 21). See Out of Scope.

## Assumptions

- An entry is the five positional fields `name`, `section_path`, `hot_reloadable`, the validator callable, and the
  declared type rule, with keyword extras such as `allow_empty` (`scripts/agent/services/
  config_field_registry.py:77-100`, `:304-311`) (Explicit in code).
- `hot_reloadable=False` is what `REQ-002` and the Issue name, and it is the value the sibling dimension-like fields
  carry (`:284-296`), so a change reports the key as pending instead of applying it.
- The registry is the source `tools/generate_reference_table.py` uses for the configuration-ownership manifest
  (`tools/generate_reference_table.py:804-812`, `:1250-1276`), so the entry is what makes `registry/manifests/
  config_ownership.yaml` stale, which Procedure 22 regenerates.

## Design decisions

- Entry placement: after the `memory_embed_url` entry (`scripts/agent/services/config_field_registry.py:304-311`),
  keeping the three embedding entries adjacent. Registry order carries no gate meaning; the enumeration pins compare
  sets (`tests/agent/services/test_config_reload.py:1086-1104`).
- Import placement: `validate_memory_embed_dim` before `validate_memory_embed_enabled` (`:48`), the module's
  isort-ordered block, so `uv run isort --check-only` passes without a local override.

## Alternatives considered

- `hot_reloadable=True`, matching `memory_embed_url` (`scripts/agent/services/config_field_registry.py:304-311`):
  rejected. `REQ-002` names the not-hot-reloadable classification, and a live dimension change would desynchronise
  the already-built vector stores from the guard that compares them.
- No `rule` argument, if the registry tolerates a missing type rule: rejected. Every Memory entry names a rule
  (`scripts/agent/services/config_field_registry.py:284-347`), and the reload type-rejection pins compare the rule
  text on both paths (`scripts/agent/services/config_validators.py:11-14`).
- Adding the key to the hot-reloadable documentation list in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:60-63`:
  rejected. The list records `hot_reloadable=True` entries only, and this entry is not one.

## Implementation

### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure

1. Add the import line in the validator import block (`scripts/agent/services/config_field_registry.py:48`).
2. Add the entry after the `memory_embed_url` entry (`scripts/agent/services/config_field_registry.py:304-311`).
3. Run the validation sequence (`rules/toolchain.md`), then the enumeration pins of Procedures 17-19 and 21.

### Method

Two added statements: one import and one `ConfigFieldRegistry(...)` literal. No change to any existing entry.

### Details

Step 1 -- before (`scripts/agent/services/config_field_registry.py:48-50`):

```python
    validate_memory_embed_enabled,
    validate_memory_embed_url,
    validate_memory_episodic_retention_batch_size,
```

after:

```python
    validate_memory_embed_dim,
    validate_memory_embed_enabled,
    validate_memory_embed_url,
    validate_memory_episodic_retention_batch_size,
```

Step 2 -- before (`scripts/agent/services/config_field_registry.py:304-313`):

```python
    ConfigFieldRegistry(
        "memory_embed_url",
        "memory",
        True,
        validate_memory_embed_url,
        RULE_STR,
        allow_empty=True,
    ),
    ConfigFieldRegistry(
        "memory_episodic_retention_periods",
```

after:

```python
    ConfigFieldRegistry(
        "memory_embed_url",
        "memory",
        True,
        validate_memory_embed_url,
        RULE_STR,
        allow_empty=True,
    ),
    ConfigFieldRegistry(
        "memory_embed_dim",
        "memory",
        False,
        validate_memory_embed_dim,
        RULE_INT,
    ),
    ConfigFieldRegistry(
        "memory_episodic_retention_periods",
```

## Compatibility considerations

- Requires Procedure 4's function: the import resolves to a symbol that procedure creates, so the two land in one
  commit with Procedure 4 applied first.
- The entry widens three pins in the same commit: the Memory classification set
  (`tests/agent/services/test_config_reload.py:1091-1104`), the registry-coverage parity row group
  (`tests/agent/services/test_config_reload_parity.py:556-571`), and the snapshot inventory count
  (`tests/agent/test_config_effective_snapshot.py:155`). Those are Plan rows 18, 19 and 17; the reverted probe at
  `20261210-144500` recorded exactly these three failures.
- `registry/manifests/config_ownership.yaml` and `registry/manifests/agent_api.yaml` become stale against
  `tools/generate_reference_table.py --check` (Plan amendments at
  `plans/20261209-201423_test002_embedding-dimension-pins.md:57-58`); Procedures 22-23 regenerate them.
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` gains the key row in Procedure 11, which is what
  keeps the `configkey` docs check satisfied for the new key.

## Security considerations

The classification itself is the guard: a not-hot-reloadable field cannot be repointed by a `/reload` payload while
the vector stores are live, and the registered validator rejects a non-integer without echoing the value
(`scripts/agent/services/config_validators.py:11-14`).

## Rollback considerations

Revert with Procedure 4: the entry and the import are the only additions, and removing them returns the registry to
the recorded enumeration the three pins assert before Procedures 17-19 land.

## Validation plan

- Classification pins: `uv run pytest tests/agent/services/test_config_reload_classification.py -q` after Procedure
  21, and `uv run pytest tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py
  -q` after Procedures 18 and 19.
- Snapshot inventory: `uv run pytest tests/agent/test_config_effective_snapshot.py -q` after Procedure 17.
- Generated-record gate: `uv run python tools/generate_reference_table.py --manifests` then `uv run python
  tools/generate_reference_table.py --check` (Procedures 22-23).
- Lint/type: `uv run ruff check scripts/agent/services/config_field_registry.py`, `uv run black --check
  scripts/agent/services/config_field_registry.py`, `uv run isort --check-only
  scripts/agent/services/config_field_registry.py`, `uv run mypy --no-namespace-packages
  scripts/agent/services/config_field_registry.py`, `uv run pyright scripts/agent/services/config_field_registry.py`.
- Architecture: `uv run lint-imports` (no new cross-layer edge: this module already imports
  `agent.services.config_validators`).
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- `CONFIG_FIELD_REGISTRY["memory_embed_dim"]` exists with `section_path="memory"`, `hot_reloadable=False`, a
  validator callable, and `RULE_INT` (AC-002, AC-004).
- The three enumeration pins and the classification pin pass with the entry present.
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/services/config_validators.py`: Procedure 4 owns the validator.
- `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`,
  `tests/agent/services/test_config_reload_classification.py`: Procedures 18, 19 and 21 own their pins; they are
  Plan target rows, not companions.
- `config/documentation_canonical_sources.toml`: no row. The key's owner mapping is the manifest Procedure 22
  regenerates from this registry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the registry entry | Completed | 20261210-183000 | 20261210-183000 |  |
| 2 | Confirm Procedure 4's validator lands in the same commit, applied first | Completed | 20261210-183000 | 20261210-183000 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-183000 | 20261210-183000 |  |
| 4 | Re-run the generated-record gate after Procedures 16, 22 and 23 | Completed | 20261210-183000 | 20261210-183000 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `scripts/agent/services/config_field_registry.py`
