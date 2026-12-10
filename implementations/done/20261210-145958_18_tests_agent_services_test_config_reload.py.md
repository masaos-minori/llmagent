# Add the new key to the reload classification inventories

## Goal

Keep the two registry enumerations in this module exact once the new entry exists, which `REQ-002` requires and which
a reverted probe showed failing without the change.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add `memory_embed_dim` to the Memory section name set
  (`tests/agent/services/test_config_reload.py:1091-1103`).
- Add it to the named startup-only set (`tests/agent/services/test_config_reload.py:1248-1262`).

Out of scope: the registry entry (Procedure 5), the applied-ignored behavior pin (Procedure 19), and the
registry-shape pin (Procedure 21). See Out of Scope.

## Assumptions

- `test_memory_section_fields_are_classified_correctly` asserts the Memory section's registry names as an exact set
  (`tests/agent/services/test_config_reload.py:1083-1104`), and `test_the_startup_only_set_is_the_named_fields` asserts
  the pending names as an exact set (`:1239-1262`) (Explicit in code).
- A third probe (`20261210-153000`, Plan Design
  `plans/20261209-201423_test002_embedding-dimension-pins.md:278-279`) recorded exactly these two pins failing in this
  module once rows 1-7 and the fixture fixes were applied: the extra `memory_embed_dim` in each set.
- The applied-versus-ignored behavior of a startup-only key is covered by the parity table's parametrized row
  (`tests/agent/services/test_config_reload_parity.py:543-554`), which Procedure 19 extends, so this module needs no
  new applied/ignored test pair.

## Design decisions

- Both sets are extended rather than loosened: an exact set is what detects a registry entry landing in the wrong
  classification, which is the failure the Plan's `REQ-002` classification requirement exists to catch.
- `memory_embed_dim` is added next to `memory_embed_enabled` in the Memory set
  (`tests/agent/services/test_config_reload.py:1095`), keeping the embedding names adjacent in both lists.

## Alternatives considered

- Compare the sets with a superset assertion so future entries need no edit: rejected. The exactness is the pin's
  purpose, and the Plan records these modules as target rows precisely because they are exact.
- Rely on `test_the_two_accessors_partition_every_section` (`tests/agent/services/test_config_reload.py:1220-1237`),
  which already passes for any new entry: rejected. It proves the partition is consistent, not that the new entry is
  startup-only.

## Implementation

### Target file
`tests/agent/services/test_config_reload.py`

### Procedure

1. Add the name to the Memory expected set (`tests/agent/services/test_config_reload.py:1095`).
2. Add the name to the startup-only expected set (`tests/agent/services/test_config_reload.py:1255`).
3. Run the validation sequence (`rules/toolchain.md`).

### Method

Two list entries. No new test and no assertion changes.

### Details

Step 1 -- before (`tests/agent/services/test_config_reload.py:1094-1096`):

```python
            "use_memory_layer",
            "memory_embed_enabled",
            "memory_embed_url",
```

after:

```python
            "use_memory_layer",
            "memory_embed_enabled",
            "memory_embed_dim",
            "memory_embed_url",
```

Step 2 -- before (`tests/agent/services/test_config_reload.py:1254-1256`):

```python
            "use_memory_layer",
            "memory_embed_enabled",
            "memory_max_events_per_session",
```

after:

```python
            "use_memory_layer",
            "memory_embed_enabled",
            "memory_embed_dim",
            "memory_max_events_per_session",
```

## Compatibility considerations

- Requires Procedure 5 in the same commit: the entry's `hot_reloadable=False` is what puts the name in the pending set,
  so a mismatch between the two edits shows up as a failure in exactly one of these pins.
- The reload-path pins in this module that build real configs (`:604-631`) need no change: the new field defaults to
  the same value on both sides, so `test_classify_startup_only_no_change`
  (`tests/agent/services/test_config_reload_classification.py:32-34`, Procedure 21) keeps reporting no pending record.
- `tests/agent/_config_test_defaults.py` stays unchanged: no pin compares its memory mirror key-by-key against the
  registry (Plan Assumption `plans/20261209-201423_test002_embedding-dimension-pins.md:162`).

## Security considerations

N/A: the pins assert classification sets.

## Rollback considerations

Revert this document together with Procedure 5: the two sets are measurements of the registry.

## Validation plan

- Commands: `uv run pytest tests/agent/services/test_config_reload.py -q` and
  `uv run pytest tests/agent/services/test_config_reload_parity.py tests/agent/services/test_config_reload_classification.py -q`
  after Procedures 19 and 21 (AC-002).
- Mutation spot check: with Procedure 5's `hot_reloadable` set to `True`, the startup-only set pin fails while the
  Memory section pin still passes; restore before committing.
- Lint: `uv run ruff check tests/agent/services/test_config_reload.py`, `uv run black --check
  tests/agent/services/test_config_reload.py`.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- Both exact-set pins pass with `memory_embed_dim` present, and the classification pin pair for the new entry lands via
  Procedure 21 (AC-002).

## Out of Scope

- `scripts/agent/services/config_field_registry.py`: Procedure 5 owns the entry these sets enumerate.
- `tests/agent/services/test_config_reload_parity.py`: Procedure 19 owns the applied-ignored row; it is a Plan target
  row, not a companion.
- `tests/agent/services/test_config_reload_classification.py`: Procedure 21 owns the new classification pin.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedure 5 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | Mutation spot check is part of this step |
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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/services/test_config_reload.py`
