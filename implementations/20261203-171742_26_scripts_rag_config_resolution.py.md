## Goal

Resolve the capacity keys for the RAG process from the mapping the owning process passes, with the RAG owner decision applied (REQ-002, REQ-003, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/rag/config_resolution.py`.

## Assumptions
- Values stay unconfirmed (UNK-01), so defaults are added only for metrics with an unambiguous meaning; an unconfirmed metric has no default and is marked in the governance inventory by Plan row 50.
- The owner decision is that `config/ingester.toml` is the RAG owner, and the crawler and read-side server carry copies that must equal it.

## Design decisions
- The existing field-and-default structure is extended, so resolution stays one mechanism: the new keys are added to `_ALL_FIELDS` and `_DEFAULTS_FOR_ALL` rather than read through a separate path.
- A metric with no default resolves to `None`, which means unconfigured and assigns no level, matching the unit contract.
- The schema stage already runs here through `RagConfigValidator`, so the capacity rule from Plan row 16 is applied by that call; no duplicate validation is added.

## Alternatives considered
- Adding a RAG-specific capacity resolver — rejected: it would duplicate the field set and break the parity between startup build and reload.
- Reading the owner file from another process — rejected: configuration isolation confines each process to its own file, so equality is enforced by validation and tests.

## Implementation
### Target file
`scripts/rag/config_resolution.py`
### Procedure
- Add the capacity keys to `_ALL_FIELDS` and their defaults to `_DEFAULTS_FOR_ALL`, with the unit named in the key.
- Keep the existing validator call as the schema stage for the block.
### Method
- Field names carry the unit in the suffix, mb for sizes and disk, seconds for age, so the key states its unit, following the EventBus convention.
- No new function is added; the existing resolution returns the merged mapping as it does today.
### Details
- Complexity stays at the level the Plan recorded for this module, so no complexity exemption is needed.

## Compatibility considerations
- The module has 5 importers; adding fields is additive and no existing field changes type or default.
- `tools/check_docs_consistency.py` derives the SQLite database count from `DbConfig`, not from this module, so the DB count claims are unaffected.

## Security considerations
- No new trust boundary: the mapping is already validated by the owning process before it reaches this resolver.

## Rollback considerations
- Revert the commit; the new fields have no consumer before the admission call site lands.

## Validation plan
- `uv run pytest tests/rag/test_config_resolution.py` (Plan row 30)
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- The RAG process resolves the capacity keys from its own configuration, and a copy that differs from the owner fails validation (AC-2).

## Out of Scope
- The configuration files, the validator rule, and write admission.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Values pending confirmation (UNK-01) |
| 2 | Add or update tests per Validation plan | Pending | — | — | Covered by Plan row 30 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `AC-2`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/rag/config_resolution.py`
