# Pin the new registry entry's validator and its startup-only classification

## Goal

Pin the two facts `REQ-002` asserts about the new registry entry: it carries its validator, and a change to it is
reported as a pending startup-only record rather than applied.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add `test_memory_embed_dim_entry_is_startup_only_with_a_validator` (new) and
  `test_classify_startup_only_memory_embed_dim_change_is_pending` (new) to the classification section of
  `tests/agent/services/test_config_reload_classification.py:32-52`.

Out of scope: the registry entry and its classification (Procedure 5), the validator function (Procedure 4), and the
parity row (Procedure 19). See Out of Scope.

## Assumptions

- `classify_startup_only_fields` walks the registry, skips hot-reloadable entries, and reports one
  `PendingChange(entry.name, "startup_only")` per changed startup-only field
  (`scripts/agent/services/config_outcome_classification.py:107-115`) (Explicit in code).
- The module's fixtures build a real `AgentConfig` on both sides (`tests/agent/services/test_config_reload_classification.py:18-26, 46-52`),
  so the comparison sees typed values rather than mocks.
- The fixture's Memory side resolves the new key to its code default, because no fixture payload names it
  (`tests/agent/_config_test_defaults.py:165-166` carries `memory_embed_enabled` and `memory_embed_url` only).

## Design decisions

- Two pins: one reads the registry entry itself (name, section, classification, validator identity, type rule), and one
  runs the classification function on a changed value. The first proves the entry is shaped as `REQ-002` states; the
  second proves the behavior that classification implies.
- Validator identity is compared with `is` against the imported function, not with `is not None`: a wrong validator
  attached to the entry is the failure mode this Plan's `REQ-002` exists to catch, and
  `tests/agent/services/test_config_reload.py:1212-1218` already covers the non-`None` case for every entry.

## Alternatives considered

- Extend the parity table only (Procedure 19): rejected. The parity row proves applied-versus-ignored behavior; it does
  not name the validator the entry carries.
- Add the assertion to `test_every_entry_declares_a_type_rule_and_a_validator`
  (`tests/agent/services/test_config_reload.py:1212-1218`): rejected. That pin is generic over all entries; naming the
  field is what makes a future reclassification visible in the diff.

## Implementation

### Target file
`tests/agent/services/test_config_reload_classification.py`

### Procedure

1. Add the two pins after `test_classify_startup_only_hot_reload_false_detected`
   (`tests/agent/services/test_config_reload_classification.py:46-52`).
2. Run the validation sequence (`rules/toolchain.md`).

### Method

Two added module-level test functions. No fixture or existing pin changes.

### Details

After (`tests/agent/services/test_config_reload_classification.py:52`):

```python
def test_memory_embed_dim_entry_is_startup_only_with_a_validator() -> None:
    """REQ-002: the entry declares the int rule, its validator, and startup-only handling."""
    from agent.services.config_field_registry import CONFIG_FIELD_REGISTRY
    from agent.services.config_validators import validate_memory_embed_dim

    entry = CONFIG_FIELD_REGISTRY["memory_embed_dim"]
    assert entry.section_path == "memory"
    assert entry.hot_reloadable is False
    assert entry.validator_fn is validate_memory_embed_dim
    assert entry.field_type.name == "int"


def test_classify_startup_only_memory_embed_dim_change_is_pending(ctx: MagicMock) -> None:
    """A changed dimension is a pending record; the live value stays what startup built."""
    live_before = ctx.cfg.memory.memory_embed_dim
    result = classify_startup_only_fields(
        ctx, reload_candidate(ctx, memory_embed_dim=1536)
    )
    assert [record.field_path for record in result] == ["memory_embed_dim"]
    assert result[0].reason == "startup_only"
    assert ctx.cfg.memory.memory_embed_dim == live_before
```

## Compatibility considerations

- Requires Procedures 4 and 5 in the same commit: the pin imports the validator Procedure 4 defines and reads the entry
  Procedure 5 registers.
- `test_classify_startup_only_no_change` (`tests/agent/services/test_config_reload_classification.py:32-34`) keeps
  passing without change: both sides resolve the new key to the same default, so no pending record appears.
- `tests/agent/_config_test_defaults.py` stays unchanged (Plan Assumption
  `plans/20261209-201423_test002_embedding-dimension-pins.md:162`); the override is supplied by the pin.

## Security considerations

N/A: the pins assert classification behavior.

## Rollback considerations

Revert this document alone; both pins are additive.

## Validation plan

- Command: `uv run pytest tests/agent/services/test_config_reload_classification.py -q` (AC-002).
- Pairing proof: with Procedure 5's validator slot left `None`, the first pin fails; with `hot_reloadable=True`, both
  pins fail. Restore before committing.
- Related modules: `uv run pytest tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py -q`
  after Procedures 18 and 19.
- Lint: `uv run ruff check tests/agent/services/test_config_reload_classification.py`, `uv run black --check
  tests/agent/services/test_config_reload_classification.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the two pins.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The registry pin reports the entry's section, classification, validator identity, and int rule, and the
  classification pin reports one pending record with `reason == "startup_only"` and an unchanged live value (AC-002).

## Out of Scope

- `scripts/agent/services/config_field_registry.py` and `scripts/agent/services/config_validators.py`: Procedures 5 and
  4 own the records these pins read.
- `tests/agent/services/test_config_reload.py` and `tests/agent/services/test_config_reload_parity.py`: Procedures 18
  and 19 own their inventories; they are Plan target rows, not companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the pins described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 4 and 5 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | Pairing proof is part of this step |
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
- **Related target files**: `tests/agent/services/test_config_reload_classification.py`
