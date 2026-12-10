## Goal
- Make `scripts/shared/mcp_dedup.py` state one consumer-based public surface: remove the eight `__all__` entries a complete consumer search proves unused together with the import lines that carry them, restate the docstring's surface sentence, correct the stale module-size-gate value, and delete the configuration sentence that contradicts the module's own inject-only contract, without touching any fail-closed safety behavior.

## Scope
**Release unit**: facade surface and its pins

- The eight no-consumer entries and their imports (`REQ-002`, `REQ-006`), the names kept because a consumer reads them (`REQ-003`), the classification that authorizes each action (`REQ-001`), the docstring corrections (`REQ-007`), the identifier sweep (`REQ-008`) and the module-size gate (`REQ-011`).

## Assumptions
- The per-name classification in the Plan's `Design` is current: the Step 3a note re-verified at HEAD `21ba64110` that each of the eight names appears only in the facade's import block and its listing, with no use in the facade body and no consumer anywhere under `scripts/` outside the family, `tests/`, `tools/` or `deploy/`.
- The full test suite is the backstop for a name reached through a mock, a config key, a dynamic attribute or a string, which a text search cannot see (Plan Assumptions).
- Removing a listing entry does not remove the definition: every one of the eight names stays defined in the family module that owns it, where that module's own code uses it.

## Design decisions
- The removal unit is one listing entry plus the one import line that carries it: eight entries at `scripts/shared/mcp_dedup.py:99`, `:100`, `:106`, `:117`, `:118`, `:119`, `:120` and `:122`, and the import lines at `:58`, `:70`, `:75`, `:77`, `:88`, `:90`, `:91` and `:92`. Every other name in those three import blocks stays, so no import becomes partially used and `ruff` keeps `F401` clean.
- The vocabularies are not removed: `ACQUISITION_STATES`, `START_STATES` and `TERMINAL_STATES` stay defined in `scripts/shared/mcp_dedup_schema.py`, the named owner, and the contract test imports them from there directly rather than through the facade (`REQ-004`). After this row the facade no longer carries them, which is exactly the state the pins assert.
- The surface sentence becomes consumer-based: the docstring states that the module re-exports the names a consumer imports and that the state vocabularies live in the owning module. No symbol list is added, because a listing in prose duplicates `__all__` and drifts (Plan Design).
- The identifier cleanup runs through `tools/sweep_history_comments.py` rather than by hand, so the sweep's rules stay the single authority over provenance tokens; the tool reports 12 removed content lines in this file, and the two `mcpdl` occurrences it does not cover are recorded as a handoff to the tool's owner (`UNK-01`).

## Alternatives considered
- Keep the eight entries "for completeness": rejected because a name no consumer imports is not part of the public surface, and the listing is what misleads a reader about what the facade offers (`REQ-006`).
- Delete the vocabularies as dead code: rejected because they are the definitions the store's contract names, and deletion would weaken the contract the refusals enforce (Plan Risk, `REQ-004`).
- Drop the private imports that have no consumer outside the family: rejected because `_ATTEMPT_HISTORY_SCHEMA`, `_STORE_META_SCHEMA`, `_SCHEMA_FINGERPRINT`, `_LEASE_SECONDS_RANGE` and `_MAX_ATTEMPTS_RANGE` are used inside the facade body, and `_CANONICAL_DDL`, `_USER_VERSION`, `_INDEXES`, `_INSTALL_MARKER_NAME` and `_config_fingerprint` are read by a tool, a test or the shell entry point (`REQ-003`, `UNK-03`).
- Hand-edit the `REQ-` tokens: rejected because the repository's sweep tool is the declared mechanism, its `--dry-run` output is reviewable before applying, and a hand edit would fork that rule (`UNK-01`).

## Implementation
### Target file
`scripts/shared/mcp_dedup.py`

### Procedure
- Delete the eight `__all__` entries for `ACQUISITION_STATES`, `AcquisitionResult`, `DEFAULT_PENDING_TIMEOUT_MINUTES`, `RESULT_PREVIEW_CHARS`, `START_STATES`, `StoredResult`, `TERMINAL_STATES` and `classify_result`; the remaining 21 entries keep their existing order and spelling (`AC-02`).
- Delete the import lines that carry them: `DEFAULT_PENDING_TIMEOUT_MINUTES` in the config import block, `AcquisitionResult`, `StoredResult` and `classify_result` in the rows import block, and `ACQUISITION_STATES`, `RESULT_PREVIEW_CHARS`, `START_STATES` and `TERMINAL_STATES` in the schema import block. Keep `RESULT_MAX_CHARS`, `CallStateView`, `classify_interrupted`, `DedupLeaseConflict`, `DedupRow`, `DedupStoreError` and every private name in those blocks.
- Restate the public-surface sentence in the module family paragraph: this module re-exports the names consumers import, and the state vocabularies are defined by the schema module, which is where a contract test reads them.
- Replace the stale gate value in the same paragraph with the current default the size-gate tool uses, named as that tool's default rather than as a historical number (`REQ-007`).
- Delete the sentence in the opening paragraph that says the config file is located through `resolve_config_dir` and parsed once per process. The inject-only contract already in the same docstring states that the store opens only through an injected `DedupStoreConfig`, that the module performs no config discovery and keeps no cache (`REQ-007`).
- Apply `uv run python tools/sweep_history_comments.py scripts/shared/mcp_dedup.py` after reviewing its `--dry-run` output; confirm the protected docstring header line is untouched and that the sweep changes comments and docstring provenance tokens only.
- Leave the store behavior byte-for-byte unchanged: `_classify_or_create`, `_first_initialization`, `_classify_existing`, the fingerprint reopen gate, `start_state`, `try_acquire_execution`, `resolve_store` and the `DedupLedger` base stay exactly as they are (`REQ-005`).

### Method
- Deletions and docstring statements only: 16 removed lines plus the sweep's comment edits. No signature, no control flow, no constant value and no import-target change.

### Details
- Consumer evidence behind each removal (`AC-01`): each of the eight names has zero consumers in `scripts/` outside the family, `tests/`, `tools/` and `deploy/`; `DEFAULT_PENDING_TIMEOUT_MINUTES`' only near-match outside the family is a distinct module-private constant in `scripts/agent/workflow/workflow_engine.py`, not a consumer of this module.
- Where each definition stays and who uses it: `DEFAULT_PENDING_TIMEOUT_MINUTES` in its own defaults table in `scripts/shared/mcp_dedup_config.py`; `RESULT_PREVIEW_CHARS` and `classify_result` through `_cap_result` in `scripts/shared/mcp_dedup_rows.py`; `AcquisitionResult` and `StoredResult` in the claim and finalize paths; the three vocabularies in `scripts/shared/mcp_dedup_schema.py` as the definitions the contract names.
- Names that stay and why (`AC-03`): the 19 current-API entries each have a named consumer; `DEFAULT_LEASE_SECONDS` and `DEFAULT_MAX_ATTEMPTS` are used by the facade's own default handling; the private names are read by `tools/check_db_separation.py`, `tests/db/test_schema_validation_per_database.py` and `deploy/init_db.sh`.
- Size: the file is 21035 B before the change and shrinks, so the size gate stays satisfied with no baseline entry (`REQ-011`).

## Compatibility considerations
- Consumers read the facade through names, not through the entry count: `tests/shared/test_mcp_dedup.py` imports `_USER_VERSION` and the current API, `tests/shared/test_mcp_dedup_metrics.py` pins two metrics names in `__all__`, `tests/mcp_servers/test_config_isolation_import.py` pins that the former loader names are not exported, `tools/check_db_separation.py` imports `_CANONICAL_DDL` from the facade, and `deploy/init_db.sh` imports `DedupStoreError` and `open_dedup_store` from it — none of those names is removed.
- No test asserts the number of `__all__` entries, so no existing pin changes; the new pins in the two test rows are what record the removal.
- The family modules this row does not own are unchanged: `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py` and `scripts/shared/mcp_dedup_metrics.py` keep their imports and definitions.
- Import layer: no new edge; `shared` stays a leaf layer and the recorded import cycle through `scripts/shared/mcp_dedup_ledger.py` is untouched.

## Security considerations
- The fail-closed boundary is the store's refusal states, not its listing: removing a name no consumer imports changes no refusal, no lease rule and no immutability guarantee (`REQ-005`).
- No secret, subprocess or dynamic-execution surface is touched; the file keeps its single recorded low bandit finding (`assert` in the store body) and adds none.

## Rollback considerations
- Restore the eight entries, the eight import lines and the two docstring sentences, then re-run the sweep in reverse is not needed: the sweep result is regenerable from the tool. The removal pairs with the pins in the two test rows, which assert absence, so a rollback also reverts those pins; no data, schema or configuration migration is involved.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_config_isolation_import.py` — passes; the metrics pins and the not-exported pin keep passing, and the new pins in the test rows show the eight names are gone.
- `uv run pytest tests/db/test_schema_validation_per_database.py tests/deploy/test_init_db_schema_gate.py tests/tools/test_check_db_separation.py` — passes; the private names read through the facade still resolve.
- `uv run pytest` — full suite passes with no regression beyond the new pins (`AC-04`).
- `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` — clean; `F401` stays clean after the import removal, 10 contracts kept with `shared-is-leaf` KEPT.
- `uv run bandit -r scripts/ -c pyproject.toml` — stays at the recorded ceiling; no new finding in this file.
- `uv run python tools/check_module_size.py` — no finding for this file at the tool's default limit (`AC-09`).
- `uv run python tools/check_db_separation.py` and `uv run python tools/generate_reference_table.py --check` — no finding (`AC-11`).
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the removed lines add no uncovered branch; the new test lines are covered.

## Completion criteria
- AC-01: each of the eight removals, each kept entry and each kept private import has its recorded consumer evidence from the Plan's classification, re-confirmed at HEAD.
- AC-02: exactly the eight named entries and their import lines are removed; every other entry is unchanged.
- AC-03: the imports read by the tool, the per-database schema test and the shell entry point still resolve, and `RESULT_MAX_CHARS`, `DEFAULT_LEASE_SECONDS` and `DEFAULT_MAX_ATTEMPTS` stay.
- AC-04: no current caller, tool, test or shell entry point breaks; the full suite passes.
- AC-06: the docstring states the tool's current gate value and no longer contains a config-discovery statement that contradicts the inject-only contract.
- AC-09: the module-size check reports no finding at the default limit, with no baseline entry.
- AC-11: the validation commands above are run and reported with exact results.

## Out of Scope
- The definitions the removals leave behind in `scripts/shared/mcp_dedup_schema.py`, `scripts/shared/mcp_dedup_config.py` and `scripts/shared/mcp_dedup_rows.py` (read-only rows).
- The pins that record the removal (`tests/shared/test_mcp_dedup.py` and `tests/shared/test_mcp_dedup_identity.py`, their own rows).
- The same stale gate claim in read-only files: `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py` and `scripts/mcp_servers/mdq/mdq_models_audit.py` — recorded as handoffs (`REQ-010`).
- The `mcpdl` identifier the sweep tool does not remove (`UNK-01`) and the config-layer value-validation ownership question (`REQ-010` of the shared003 plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-035508 | 20261211-035508 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-035508 | 20261211-035508 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-035508 | 20261211-035508 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-035508 | 20261211-035508 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`, `REQ-007`, `REQ-008`, `REQ-011`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `scripts/shared/mcp_dedup.py`
