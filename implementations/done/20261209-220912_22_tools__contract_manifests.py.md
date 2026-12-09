## Goal

Extend `tools/_contract_manifests.py` with the deterministic domain mapping that `tools/check_contract_drift.py`
(row 23) reads: config-file keys versus DTO fields, artifact writer key sets versus reader key sets, and the
tool catalog versus each domain's tool registry (REQ-007 single mapping source, reused rather than duplicated).

## Scope
**Release unit**: N/A: not part of a release unit

- `tools/_contract_manifests.py`: add module-level mapping constants and one small frozen dataclass per
  comparison kind, plus a lookup helper each sub-check uses. No new committed manifest name, and no change to
  `schemas/contract_manifest.json` (not a frozen row of this Plan).
- Existing functions (`envelope()` `:31-46`, `validate_manifest()` `:59-68`, `load_manifest()` `:89-95`,
  `render_symbol_table()` `:104-119`) stay unchanged: the checker reuses `load_manifest()` to read committed
  manifests as a cross-check anchor.

## Assumptions
- The manifest-name enum in `schemas/contract_manifest.json:11-24` is closed and the schema sets
  `additionalProperties: false` (`:7`), so the new mapping must live as Python constants in this module rather
  than as a new `registry/manifests/<name>.yaml`: adding a manifest name would require editing a schema file
  that this Plan does not target, and `validate_manifest()` would reject it.
- `tools/_contract_manifests.py` is already the shared infrastructure module for contract mapping
  (its docstring `:2-9`), and `tools/generate_reference_table.py` is its existing importer, so a second tools/
  importer follows the established pattern.
- `config/tool_catalog.toml` declares `[server.<key>]` tables with `owned_tools` lists (for example
  `[server.rag_pipeline]` at `:59-65`), and the live tool registries are the `TOOL_LIST` module constants in
  `scripts/mcp_servers/**/*_tools.py`.
- The config-to-DTO pairs the Plan records are `config/rag_pipeline_mcp_server.toml` versus
  `RagPipelineConfig` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:38`), `config/ingester.toml`
  versus `RagConfigImpl` (`scripts/rag/models_config.py:13`), and `config/chunk_splitter.toml` versus
  `ChunkSettings` (`scripts/rag/models_data.py:82`). `rag_pipeline_mcp_server.toml` has `[dedup]` (`:113`) and
  `[control]` (`:123`) sections with no DTO counterpart, and `rag_src_dir` is consumed directly rather than
  through the DTO in both `config/ingester.toml:3` and `config/chunk_splitter.toml:3`.
- `config/rag_pipeline.toml` does not exist; the live file is `config/rag_pipeline_mcp_server.toml`. The Plan
  records this correction in its Risks and in row 33's procedure.
- Frozen row 22 cites "existing manifest structure" only, so no stale line citation is inherited.

## Design decisions
- Express the mapping as module-level constants, not a new committed manifest: a manifest would have to pass a
  closed enum and a byte-stability contract designed for generated YAML, while the checker needs a source it
  can read at import time without YAML round-tripping.
- Model each pair as a frozen dataclass with explicit `excluded_keys` (new) and `sections` fields rather than a flat
  dict of paths: AC-007 requires the checker to report the mismatched key and both source files, and a typed
  record is what carries both file names plus the documented exceptions in one place.
- Keep the mapping data-only: no file reading, no `tomllib`, and no `ast` parsing in this module. The reader
  and comparator logic is row 23's responsibility, so `tools/_contract_manifests.py` stays importable by both
  `tools/generate_reference_table.py` and the new checker without gaining a second job.
- Name the constants `TOOL_REGISTRY_SOURCES` (new), `CONFIG_DTO_CONTRACTS` (new), and `ARTIFACT_CONTRACT_PAIRS` (new) (each a
  tuple or dict keyed by its natural key) so a sub-check iterates one container per comparison, matching how
  `MANIFESTS_BY_DOMAIN` in `tools/generate_reference_table.py:535-546` keys domains to manifest names.

## Alternatives considered
- Add a `rag_contract_drift.yaml` manifest under `registry/manifests/` — rejected: the manifest-name enum in
  `schemas/contract_manifest.json` is closed, the schema is not a frozen row, and generated manifests are
  produced only by `tools/generate_reference_table.py` (`generated_by` is a `const` at `:32-35`).
- Put the mapping inside `tools/check_contract_drift.py` — rejected: the frozen table names this module as the
  mapping target precisely so a second consumer can reuse it, and inlining it would duplicate the pairing the
  moment another checker needs it.
- Derive the config-to-DTO mapping by scanning `config/*.toml` and every DTO automatically — rejected: the
  Plan's evidence is that some keys are legitimately outside the DTO (`rag_src_dir`, `[dedup]`, `[control]`),
  and an automatic scan would report those documented exceptions as drift.

## Implementation
### Target file
`tools/_contract_manifests.py`
### Procedure
- Add three frozen dataclasses near the top of the module, after `GENERATED_BY` (`:24`): a tool-registry record
  (`server`, `catalog`, `tool_list_file` (new)), a config-DTO record (`config_file`, `dto_class` (new), `dto_file` (new),
  `excluded_keys: frozenset[str]`, `sections: frozenset[str]`), and an artifact-pair record (`writer_file` (new),
  `writer_symbol` (new), `reader_file` (new), `reader_symbol` (new), `artifact_type`).
- Add `TOOL_REGISTRY_SOURCES: dict[str, str]` mapping each `config/tool_catalog.toml` server key to the repo-relative
  `TOOL_LIST` file that owns its tools; add `CONFIG_DTO_CONTRACTS: tuple[ConfigDtoContract, ...]` for the three
  config files above with their documented exclusions; add `ARTIFACT_CONTRACT_PAIRS: tuple[ArtifactContractPair, ...]`
  pairing `scripts/rag/ingestion/crawl_persister.py` (`save()`, `save_http()`) and
  `scripts/rag/ingestion/chunk_splitter.py` (its chunk payload builder) with the readers
  `read_crawl_json` and `read_chunk_json` in `scripts/rag/ingestion/pipeline_utils.py`.
- Add one lookup helper per container that raises a module-level `MappingError` (new) (a new `RuntimeError` subclass
  beside `ManifestError` at `:27`) when a server key or config file is missing from the mapping, so the checker
  can fail closed instead of silently skipping a domain.
### Method
Additive constants, three small frozen dataclasses, one exception class, and three lookup helpers; existing
functions and their signatures are untouched.
### Details
- Type annotations only from `typing` (`frozenset`, `dict`, `tuple`) and `dataclasses.dataclass(frozen=True)`;
  the module already imports `json`, `pathlib.Path`, `typing.Any`, `jsonschema`, and `yaml` (`:13-18`), and the
  new code needs `dataclasses` added to that block.
- Every path in the constants is a repo-relative string, matching `sources` in the manifest envelope model
  (`:36-45`) and keeping the mapping diffable in a code review.
- The `artifact_type` field of an artifact pair records which canonical envelope type the pair pins
  (`"crawl"`, `"chunk"`), so the checker can cross-check it against `CREATED_BY_BY_TYPE` in
  `scripts/rag/ingestion/pipeline_utils.py:30-33` without hard-coding the value again.

## Compatibility considerations
- Additive change to a private tools/ module; `tools/generate_reference_table.py`'s imports
  (`envelope`, `validate_manifest`, `dump_manifest`, `write_manifest`, `load_manifest`, `render_symbol_table`)
  are unaffected.
- `schemas/contract_manifest.json` and every `registry/manifests/*.yaml` stay byte-identical, so the CI step
  `uv run python tools/generate_reference_table.py --manifests` followed by `git diff --exit-code registry/manifests/`
  keeps passing.
- tools/ is type-checked by the CI `Type check` step (`.github/workflows/ci.yml:24` runs mypy over `tools`), so
  the new constants and dataclasses must be fully annotated.

## Security considerations
N/A: no new I/O, subprocess, or network handling is added; the module gains static data only.

## Rollback considerations
N/A: revert the commit together with row 23's checker, which consumes the mapping.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Import and shape | `uv run python -c "import tools._contract_manifests as m; print(len(m.TOOL_REGISTRY_SOURCES), len(m.CONFIG_DTO_CONTRACTS), len(m.ARTIFACT_CONTRACT_PAIRS))"` | prints the mapping sizes, no exception |
| Existing generator unaffected | `uv run python tools/generate_reference_table.py --manifests`; `git diff --exit-code registry/manifests/` | clean exit, no manifest diff |
| Type check | `uv run mypy --no-namespace-packages tools/_contract_manifests.py` | clean |
| Lint | `uv run ruff check tools/_contract_manifests.py`; `uv run ruff format --check tools/_contract_manifests.py` | clean |
| Mapping completeness | `uv run pytest tests/tools/test_check_contract_drift.py -k mapping` | the mapping test row 24 adds passes |

## Completion criteria
- The three comparison kinds each have one mapping container in this module, and `tools/check_contract_drift.py`
  reads only these containers (AC-007).
- Every `config/tool_catalog.toml` server key appears in `TOOL_REGISTRY_SOURCES` (new), and a missing entry raises
  rather than being skipped.
- The documented config exceptions (`[dedup]`, `[control]`, `rag_src_dir`) are recorded in the mapping data,
  not hard-coded in the checker.
- `registry/manifests/` and `schemas/contract_manifest.json` are unchanged.

## Out of Scope
- `tools/check_contract_drift.py` (row 23) and `tests/tools/test_check_contract_drift.py` (row 24).
- `schemas/contract_manifest.json` and `registry/manifests/*.yaml` (see Assumptions and Alternatives considered).
- `tools/generate_reference_table.py` — read-only reference for `MANIFESTS_BY_DOMAIN`.
- `config/tool_catalog.toml` and the `config/*.toml` files: inputs the mapping names, never modified by this row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three frozen dataclasses and `MappingError` (new) | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 2 | Add the three mapping constants with the documented exceptions | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 3 | Add the three lookup helpers | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |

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
- **Requirement ID**: REQ-007 (deterministic drift checks built on one domain mapping source)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tools/_contract_manifests.py`
