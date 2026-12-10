# Record the new key in the effective-configuration snapshot inventory

## Goal

Move the recorded inventory counts so the registry-versus-`config/agent.toml` comparison stays exact once the new key
is registered and present in the file, which `REQ-002` and `REQ-006` require of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Raise `RECORDED_EQUAL_COUNT` from 27 to 28 (`tests/agent/test_config_effective_snapshot.py:45`).
- Record the re-measurement in the module docstring's inventory paragraphs
  (`tests/agent/test_config_effective_snapshot.py:3-18`).

Out of scope: the registry entry (Procedure 5), the configuration file (Procedure 1), and the reload-path inventories
(Procedures 18-19, 21). See Out of Scope.

## Assumptions

- `_classify` sorts every registry entry into equal, differing, or absent against the real `config/agent.toml`
  (`tests/agent/test_config_effective_snapshot.py:123-141`), and the pins assert the three recorded groups at
  `:155-158` (Explicit in code).
- Procedure 1 writes the key with the value 1024 and Procedure 2 sets the dataclass default to the same value, so the
  new entry lands in the equal group rather than the differing or absent group (Plan row `REQ-001`).
- A reverted probe at `20261210-144500` recorded the failure mode: applying rows 1-5 alone made `:155` assert 28
  against the recorded 27 (Plan Design `plans/20261209-201423_test002_embedding-dimension-pins.md:259-265`).

## Design decisions

- The differing and absent sets stay unchanged and only the equal count moves: the key is explicit in the file and
  equal to its code default, which is the recorded rule for keeping such a value in the file
  (`tests/agent/test_config_effective_snapshot.py:11-13`).
- The docstring records the re-measurement as a new sentence instead of rewriting the amem008 history paragraph, so
  each recorded count keeps the revision that measured it.

## Alternatives considered

- Add `memory.memory_embed_dim` to `RECORDED_DIFFERING_FIELDS` with a value other than 1024: rejected. Procedure 1
  writes the shipped default, and a differing value would make the deployment record disagree with the store constant,
  which is the condition the startup check aborts on (Procedure 7).
- Drop the key from `config/agent.toml` so the entry joins the absent group and the equal count stays 27: rejected.
  The absent group is documented as the set of keys with no approved value
  (`tests/agent/test_config_effective_snapshot.py:20-22`), and a dimension with an approved value belongs in the file.

## Implementation

### Target file
`tests/agent/test_config_effective_snapshot.py`

### Procedure

1. Raise `RECORDED_EQUAL_COUNT` (`tests/agent/test_config_effective_snapshot.py:45`).
2. Update the docstring's current-inventory sentence (`tests/agent/test_config_effective_snapshot.py:4`).
3. Append the re-measurement sentence to the recorded-count paragraph
   (`tests/agent/test_config_effective_snapshot.py:15-18`).
4. Run the validation sequence (`rules/toolchain.md`).

### Method

One constant, two docstring sentences. No assertion shape changes and no new test.

### Details

Step 1 -- before (`tests/agent/test_config_effective_snapshot.py:45`):

```python
RECORDED_EQUAL_COUNT = 27
```

after:

```python
RECORDED_EQUAL_COUNT = 28
```

Step 2 -- before (`tests/agent/test_config_effective_snapshot.py:4-5`):

```
inventory measured at HEAD is 27 explicit values equal to their code
defaults, 15 differing, and 15 registered fields absent from the file
```

after:

```
inventory measured at HEAD is 28 explicit values equal to their code
defaults, 15 differing, and 15 registered fields absent from the file
```

Step 3 -- after (`tests/agent/test_config_effective_snapshot.py:18`, appended to the same paragraph):

```
The equal count is 28 after test002 registers ``memory_embed_dim``: the key is explicit in the file with the value its
code default carries, so it joins the equal group, and the differing and absent groups are unchanged. The count here is
a re-measurement, not an inference.
```

## Compatibility considerations

- Requires Procedures 1 and 5 in the same commit: with the registry entry but not the file key the pin fails in the
  absent group, and with the file key but not the entry the count stays 27 while the registry grows.
- The historical statements at `tests/agent/test_config_effective_snapshot.py:15-18` and `:25-27` name the amem008 HEAD
  measurements and stay as written; only the "measured at HEAD" sentence and the constant describe the current state.
- `RECORDED_DIFFERING_COUNT` (`:46`) and `RECORDED_ABSENT_FIELDS` (`:66-84`) stay unchanged, which the third probe
  confirmed: it recorded only `:155` failing in this module.

## Security considerations

N/A: the module asserts inventory counts.

## Rollback considerations

Revert this document together with Procedures 1 and 5: the constant is a measurement of those two records.

## Validation plan

- Command: `uv run pytest tests/agent/test_config_effective_snapshot.py -q` (AC-002, AC-006).
- Integration selection: the pins carry `@pytest.mark.integration`, so run them with
  `uv run pytest tests/agent/test_config_effective_snapshot.py -q -m integration` as well.
- Mutation spot check: with Procedure 1's value changed to 768 the equal-count pin fails and the differing set assertion
  fails; restore before committing.
- Lint: `uv run ruff check tests/agent/test_config_effective_snapshot.py`, `uv run black --check
  tests/agent/test_config_effective_snapshot.py`.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The inventory pin reports 28 equal, 15 differing, and 15 absent fields against the shipped file (AC-002, AC-006).
- The docstring's recorded counts match the constants.

## Out of Scope

- `config/agent.toml` and `scripts/agent/services/config_field_registry.py`: Procedures 1 and 5 own the two records the
  inventory measures.
- `tests/agent/services/test_config_reload.py` and `tests/agent/services/test_config_reload_parity.py`: Procedures 18
  and 19 own their enumeration sets; they are Plan target rows, not companions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 1 and 5 |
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
- **Requirement ID**: `REQ-002`, `REQ-006`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/test_config_effective_snapshot.py`
