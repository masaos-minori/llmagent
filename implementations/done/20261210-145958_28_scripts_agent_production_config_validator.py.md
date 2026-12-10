# Exclude the code-populated DB dimension from the accepted production keys

## Goal

Keep the accepted production-key set exactly the set of keys a reader consumes: the new `DbConfig` field is populated in
code, so `config/agent.toml` must not be allowed to name it, which is what `REQ-003` requires of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add `_DERIVED_DB_CONFIG_KEYS` (new) to `scripts/agent/production_config_validator.py` after
  `_REMOVED_KEY_REPLACEMENTS` (`:81-86`).
- Subtract it in `_get_valid_production_keys()` and record the exception in the derivation comment
  (`scripts/agent/production_config_validator.py:191-213`).

Out of scope: the field and its population (Procedure 6) and the startup comparison (Procedure 7). See Out of Scope.

## Assumptions

- The accepted key set is derived from dataclass fields, and `DbConfig` is one of the derived classes:
  `for f in dataclass_fields(DbConfig): valid_keys.add(f.name)`
  (`scripts/agent/production_config_validator.py:203-207`, comment at `:195-198`), and the set is cached in
  `_VALID_PRODUCTION_KEYS` (`:146-155`, `:213`).
- `build_db_config()` reads only the keys it names (`scripts/db/config.py:214-238`) and writes the store constant into
  the new field (Procedure 6), so no reader consumes a key of the field's name (Plan Design
  `plans/20261209-201423_test002_embedding-dimension-pins.md:225`).
- No pin asserts an exact size of the accepted key set: the pins that read `_get_valid_production_keys()` name specific
  keys (`tests/agent/test_production_config_validator.py:385-403`, `:429-440`; `tests/shared/test_config_loader.py:509-534`),
  and the Plan records both modules as passing unchanged under the probe
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:266-267`).

## Design decisions

- A named subtraction set next to `_REMOVED_PRODUCTION_KEYS`, not an inline literal at `:213`: the reason a key is
  excluded is the part that must survive the next `DbConfig` field, and a named set with a comment is where that reason
  lives.
- The subtraction is separate from `_REMOVED_PRODUCTION_KEYS`: that set records keys a deployed file may still carry and
  must be told to stop carrying, while this one records a name that was never a key. Keeping them apart preserves the
  error-message behavior each set drives.

## Alternatives considered

- Add `embedding_dims` to `_REMOVED_PRODUCTION_KEYS`: rejected. That set names removed keys with a replacement mapping in
  `_REMOVED_KEY_REPLACEMENTS` (`scripts/agent/production_config_validator.py:81-86`), which the migration generator
  parses from source (`tools/_agent_config_migration.py:26`); a key that never existed has no replacement to map to.
- Do nothing and rely on the absence of a pin: rejected. The derivation silently widens what the deployed
  `config/agent.toml` may name, so a dead key would pass validation and then be ignored by every reader.

## Implementation

### Target file
`scripts/agent/production_config_validator.py`

### Procedure

1. Insert the constant and its comment after `_REMOVED_KEY_REPLACEMENTS` (`scripts/agent/production_config_validator.py:86`).
2. Add the exception sentence to the derivation comment (`scripts/agent/production_config_validator.py:199-202`).
3. Subtract the set at `scripts/agent/production_config_validator.py:213`.
4. Run the validation sequence (`rules/toolchain.md`).

### Method

One module-level constant, one comment sentence, one subtraction. No signature or control-flow change.

### Details

Step 1 -- after (`scripts/agent/production_config_validator.py:87`, between the closing brace of
`_REMOVED_KEY_REPLACEMENTS` at `:86` and the git risk-floor comment at `:88`):

```python
# test002 REQ-003: `DbConfig.embedding_dims` is populated in code, not read from a configuration key:
# `build_db_config()` writes `db.store_protocols.get_embedding_dims()` into it and reads no key of that
# name (`scripts/db/config.py`). The `dataclass_fields(DbConfig)` derivation below would otherwise accept
# a `config/agent.toml` key that no reader consumes, so this set subtracts it. Add a `DbConfig` field here
# when it is derived from code rather than from the file.
_DERIVED_DB_CONFIG_KEYS: frozenset[str] = frozenset({"embedding_dims"})
```

Step 2 -- before (`scripts/agent/production_config_validator.py:199-202`):

```python
    # CapacityThresholds fields are the capacity keys the Agent file carries as top-level
    # keys (amem006), so they derive directly too. No table-name key is added for the
    # section: the capacity keys are one key per threshold, which is what lets a reload
    # payload name a single threshold.
```

after:

```python
    # CapacityThresholds fields are the capacity keys the Agent file carries as top-level
    # keys (amem006), so they derive directly too. No table-name key is added for the
    # section: the capacity keys are one key per threshold, which is what lets a reload
    # payload name a single threshold.
    # The one DbConfig field that code populates rather than the file supplies is the single
    # exception to the direct derivation, and _DERIVED_DB_CONFIG_KEYS subtracts it below.
```

Step 3 -- before (`scripts/agent/production_config_validator.py:213`):

```python
    _VALID_PRODUCTION_KEYS = frozenset(valid_keys - _REMOVED_PRODUCTION_KEYS)
```

after:

```python
    _VALID_PRODUCTION_KEYS = frozenset(
        valid_keys - _REMOVED_PRODUCTION_KEYS - _DERIVED_DB_CONFIG_KEYS
    )
```

## Compatibility considerations

- Requires Procedure 6 in the same commit: without the `DbConfig` field the subtraction names nothing and the accepted
  set is unchanged, so the constant would be a record of a key that was never derivable.
- `agent_config_payload()` (`scripts/agent/config_builders.py`) renders `cfg.db` dataclass fields as payload keys, so
  the new field would re-enter the accepted shape through the reload/round-trip path and fail the validator's
  unknown-key check (`tests/agent/test_config_builders.py::TestCandidateBuildEntry::test_renderer_roundtrip_rebuilds_the_same_config`).
  Discovered during implementation: the renderer skips `_DERIVED_DB_CONFIG_KEYS` names, matching its stated contract
  to render only keys the builders read.
- `memory_embed_dim` needs nothing here: `MemoryConfig` is in the derived class list
  (`scripts/agent/production_config_validator.py:171-184`), so the Memory-side key Procedure 1 writes is accepted
  through the normal derivation.
- `tools/_agent_config_migration.py` parses only `_REMOVED_KEY_REPLACEMENTS` (`tools/_agent_config_migration.py:26`), so
  the `agent_config_migration` manifest and its generated documentation block are unchanged by this constant.
- The cached set is built once per process (`scripts/agent/production_config_validator.py:153-155`); the change is in
  the derivation, so no caller needs to change.

## Security considerations

Rejecting the key is the fail-closed side of the design: a deployment that tries to express the vector width through a
key gets an unknown-key error naming it, instead of a key that the stores silently ignore while the startup check
compares a different record.

## Rollback considerations

Revert this document together with Procedure 6: the exclusion exists only because the field exists, and reverting one
without the other either leaves a dead accepted key or subtracts a name nothing derives.

## Validation plan

- Contract check: `uv run python -c "from agent.production_config_validator import _get_valid_production_keys as k; print('embedding_dims' in k(), 'memory_embed_dim' in k())"` must print `False True`.
- Behavior check: `uv run python -c "from agent.production_config_validator import ProductionConfigValidator as V; r=V().validate({'embedding_dims': 1024}); print([e for e in r.errors if 'embedding_dims' in e])"` must report an unknown-key error naming `embedding_dims` (AC-003).
- Commands: `uv run pytest tests/agent/test_production_config_validator.py tests/shared/test_config_loader.py -q`, which the
  Plan's validation row prescribes for this file
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:358`), and `uv run pytest tests/db/test_db_config.py -q`
  after Procedure 20.
- Mutation spot check: with the subtraction removed the behavior check reports no error naming the key; restore before
  committing.
- Lint: `uv run ruff check scripts/agent/production_config_validator.py`, `uv run black --check
  scripts/agent/production_config_validator.py`, `uv run bandit -q -r scripts/agent/production_config_validator.py`.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- `embedding_dims` is absent from `_get_valid_production_keys()` while `memory_embed_dim` is present, and a config
  naming the DB-side name is rejected as an unknown key with the name in the message (AC-003).
- Both named test modules pass unchanged, which is the recorded expectation (Plan Design
  `plans/20261209-201423_test002_embedding-dimension-pins.md:266-267`).

## Out of Scope

- `scripts/db/config.py`: Procedure 6 owns the field and its population that this exclusion describes.
- `tests/agent/test_production_config_validator.py`: not a Plan target row, so the two contract checks above are run as
  commands rather than added as pins. Making a permanent pin out of them needs a Plan amendment that adds the module as
  a target row; that is reported to the owner rather than done here.
- `tests/db/test_db_config.py`: Procedure 20 owns the pins over the builder.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedure 6 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | Contract and behavior checks are commands |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-183000 | 20261210-183000 |  |
| 4 | Run the cross-file gates named in Validation plan | Completed | 20261210-183000 | 20261210-183000 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `scripts/agent/production_config_validator.py`
