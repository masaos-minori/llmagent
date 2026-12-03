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
- Correction on the mechanism: adding the keys to `_ALL_FIELDS` is not implementable as written, because `_apply_defaults` returns a mapping keyed by `_ALL_FIELDS` and `resolve_rag_config` ends with `RagConfigImpl(**filtered_cfg)` (`scripts/rag/config_resolution.py:191`). `RagConfigImpl` (`scripts/rag/models_config.py:13-40`) is a dataclass with no capacity fields and is not a Plan target file, so every existing case in `tests/rag/test_config_resolution.py` fails with `TypeError` once a capacity key enters `_ALL_FIELDS`. The keys are known fields with `None` defaults, and the DTO is constructed from the non-capacity subset.
- Correction on the new function: the procedure stated no function is added, but the resolver's return type is the DTO, so the resolved capacity values cannot reach a caller through it. One function is added that returns the capacity subset of the resolved mapping, so the owning process can pass it to `db.config.build_capacity_thresholds()` (that function takes the table the caller supplies and reads no file). The rejected alternative was a resolver with its own field set; this accessor reuses `_apply_defaults` and adds no second field definition.
- Correction on the schema-stage claim: the validator runs on the raw mapping, before `_apply_defaults` drops unknown keys (`scripts/rag/config_resolution.py:181-183`), so a capacity key already reaches the rule whether or not it is a known field. The equality half of that rule is not enforced at this call, because `validate()` is called without `owner_values` (Plan row 16 decision: equality is enforced by test only), so the Completion criterion "a copy that differs from the owner fails validation" is satisfied by Plan row 30's test, not by this call.
- The key set is the five paired metrics of the shared vocabulary: the names written by Plan rows 12, 13 and 14 in the three RAG configuration files. Integrity state has no threshold pair and backup age is report-only, so neither has a key here.

## Alternatives considered
- Adding a RAG-specific capacity resolver — rejected: it would duplicate the field set and break the parity between startup build and reload.
- Reading the owner file from another process — rejected: configuration isolation confines each process to its own file, so equality is enforced by validation and tests.

## Implementation
### Target file
`scripts/rag/config_resolution.py`
### Procedure
- Add the capacity keys to `_ALL_FIELDS` and their defaults to `_DEFAULTS_FOR_ALL`, with the unit named in the key.
- Build the DTO from the fields it declares, so the capacity block is not passed to `RagConfigImpl` (see the correction in Design decisions).
- Keep the existing validator call as the schema stage for the block.
### Method
- Field names carry the unit in the suffix, mb for sizes and disk, seconds for age, so the key states its unit, following the EventBus convention.
- No second field definition is added; the existing resolution returns the merged mapping as it does today, and the added function only reads the capacity subset out of that mapping.
### Details
- Complexity stays at the level the Plan recorded for this module, so no complexity exemption is needed.

## Compatibility considerations
- Correction on the importer count: the module has 1 production importer, `scripts/rag/pipeline.py:33`, plus 1 test module (`tools/scan_import_graph.py rag.config_resolution`), not 5. Adding fields is additive and no existing field changes type or default; the DTO construction is narrowed to the fields the DTO declares, so the existing importer keeps receiving the same object.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | CAPACITY_FIELDS (10 keys, five paired metrics) added to _ALL_FIELDS with None defaults; the DTO is built from the declared subset because RagConfigImpl has no capacity fields, and resolve_capacity_values() exposes the resolved block for build_capacity_thresholds(). |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-04 | 2026-12-04 | The capacity cases landed in Plan row 30 (tests/rag/test_config_resolution.py), which asserts the None default, the unit-suffixed key names, and drift through synthetic mappings. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/rag/test_config_resolution.py reports 21 passed unchanged (the additions come in Plan row 30, the next test member of this batch); ruff, mypy and the validation gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to scripts/rag/config_resolution.py, and tools/generate_reference_table.py --check passes. |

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
