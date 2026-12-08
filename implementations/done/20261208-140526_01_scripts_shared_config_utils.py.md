## Goal

Add a strict boolean accessor to the shared config helpers so a boolean key rejects strings, integers and null with the key name (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

One new function and its companion tests. `get_typed` and every other helper keep their behavior (16 importers).

## Assumptions

- `get_typed(d, key, bool, ...)` already accepts a bool but returns the default for `None` and `isinstance(1, bool)` is false, so strings and integers are already rejected there; the gap is `None` and the absence of a boolean-specific helper with the field-specific message (verified by reading `get_typed`).
- Absent key returns the default; a present key whose value is not exactly `bool` (including `None`, `0`, `1`, `"false"`) raises `ValueError` naming the key.
- The module is in the leaf `shared` layer and imports nothing new.
- Overlap judgment (sequencing, recorded through the Plans' `Depends on` bullets): the RAG startup-posture, pipeline-outcomes and contract-drift Plans (ragrem002, ragrem004, ragrem010) also target files of this Plan and wait for this Plan's DTO, so the edits are sequential, not competing.

## Design decisions

- `get_strict_bool(d, key, default)` (new) is a separate helper; `get_typed` semantics are unchanged to protect its 16 importers.
- Message: `'{key}' must be a boolean, got {type name}: {value!r}`.

## Alternatives considered

N/A: the Plan's Design section records the alternatives.

## Implementation
### Target file
`scripts/shared/config_utils.py`

### Procedure
- Add `get_strict_bool` (new) after `get_typed` with a docstring that states absent returns the default and every non-`bool` value, `None` included, raises.
- Do not edit `get_typed` or `get_non_negative_number`.

### Method
- Use `d.get` with a sentinel (`key not in d`) so an explicit `None` is distinguished from an absent key.

### Details
- Typing: `Mapping[str, Any]` first parameter like `get_typed`; return `bool`.

### Companion test files
- `tests/shared/test_config_utils.py`
  - Procedure: Add `TestGetStrictBool` (new): absent returns the default; `True` and `False` pass; `"false"`, `"true"`, `1`, `0`, `None`, `1.0` raise `ValueError` matching the key name.
  - Validation: `uv run pytest tests/shared/test_config_utils.py` passes; the existing `get_typed` cases stay green.

## Compatibility considerations

Additive; no existing caller changes.

## Security considerations

N/A: pure validation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/shared/test_config_utils.py`.

## Completion criteria

- `get_strict_bool` (new) rejects every non-boolean value with the key in the message.
- Existing `get_typed` tests pass unchanged.

## Out of Scope

- Using the helper (models row).
- Changing `get_typed`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-142500 | 20261208-142500 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-142500 | 20261208-142500 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-142500 | 20261208-142500 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (strict boolean validation)
- **Source issue**: issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-140526
- **Related target files**: `scripts/shared/config_utils.py`, `tests/shared/test_config_utils.py`
