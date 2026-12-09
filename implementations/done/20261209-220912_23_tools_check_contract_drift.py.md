## Goal

Create `tools/check_contract_drift.py`: a deterministic static checker with three sub-checks — tool-catalog
`owned_tools` versus each domain's tool registry, documented configuration keys versus DTO fields, and artifact
writer key sets versus reader key sets — that names the mismatched key and both source files and exits 1 on
drift (REQ-007, REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

- New file `tools/check_contract_drift.py` (does not exist at HEAD `70d4833ce`).
- Reads the mapping containers added by row 22 (`TOOL_REGISTRY_SOURCES`, `CONFIG_DTO_CONTRACTS`,
  `ARTIFACT_CONTRACT_PAIRS` in `tools/_contract_manifests.py`) and nothing else for pairing decisions.
- Reports findings as `Issue` records carrying the mismatched key and both source paths; exit 1 when any
  finding exists.

## Assumptions
- Row 22 lands first; this file consumes its mapping and fails closed (via `MappingError`) when a domain is not
  mapped, rather than skipping it.
- The existing precedent for static tool-name extraction is a regex scan of `scripts/mcp_servers/**/*.py`
  (`tools/check_docs_consistency.py:558-570` `_extract_live_tool_names`, `_TOOL_LIST_NAME_RE` at `:556`), and
  `tools/generate_reference_table.py:79` uses the same regex. This checker reuses the regex approach but scopes
  it per server, because the comparison is per-domain rather than repository-wide.
- `tools/check_docs_consistency.py:551-599` already compares doc tool names against live tool names, but at
  `WARNING` severity and not in CI. The new checker is the blocking, source-to-source counterpart; the two
  remain separate because their inputs differ (docs versus the catalog).
- Config TOML is read with the stdlib `tomllib` reader (Python 3.13 per `AGENTS.md` Environment), and DTO fields
  are read with `ast` parsing of the class body, matching `tools/generate_reference_table.py:325-340` and
  `_assigned_value()` at `:574`, which parse source instead of importing it. REQ-007's "no runtime imports" rule
  is honored: no module under `scripts/` is imported by the checker.
- The checker must be green against the repository state after rows 1-21 land; the Plan's evidence records the
  catalog-versus-`TOOL_LIST` pair as currently consistent, and the documented config exceptions
  (`[dedup]` and `[control]` in `config/rag_pipeline_mcp_server.toml:113`, `:123`, and `rag_src_dir` in
  `config/ingester.toml:3` and `config/chunk_splitter.toml:3`) come from the row 22 mapping.
- Frozen row 23 cites `tools/check_docs_consistency.py:551-599` and `:609`; at HEAD `70d4833ce` the tool-name
  drift check is `:551-599` and the crawler-claim check begins at `:601-612`. Frozen rows are not rewritten
  (Plan Freeze); the symbols are re-verified by name here.

## Design decisions
- One `Issue` dataclass (`file`, `other_file` (new), `key`, `sub_check` (new), `message`) instead of the `(file, line_no)`
  shape other checkers use: AC-007 requires "the mismatched key and both source files", and a line number is
  not meaningful for a set difference between a TOML table and a dataclass body.
- Three sub-check functions, one per comparison, each returning `list[Issue]`, so a unit test can exercise one
  sub-check against one fixture tree without triggering the other two (row 24).
- `--root <dir>` and `--sub-check <name>` flags: `--root` makes the checker pointable at a fixture tree, which
  is how the repository's other checkers are tested (for example `tools/check_auto_check_inventory.py:202-212`),
  and `--sub-check` lets a failure be triaged without reading the other two reports.
- Exit 1 on any finding, exit 0 on none, and a separate exit path for a mapping problem: `MappingError` is
  reported as a configuration error with its own message so "not mapped" never reads as "no drift".
- Deterministic ordering: findings are sorted by `(sub_check, key, file)` and every input set is iterated from
  a sorted container, so a run's output is stable across machines and Python hash ordering.

## Alternatives considered
- Extend `tools/check_docs_consistency.py` with a new `--domain contract` — rejected: that tool is
  docs-versus-source and warning-level by design, and the Plan's acceptance point is a blocking source-to-source
  comparison with its own gate row (rows 25-29, 34).
- Import the DTOs and read `dataclasses.fields()` at runtime — rejected: REQ-007 states "no runtime imports",
  and importing `scripts/` modules from a checker couples CI to runtime configuration and side effects.
- Compare the catalog against `registry/manifests/tool_ownership.yaml` instead of the live `TOOL_LIST` —
  rejected: the manifest is itself generated from the same `TOOL_LIST` scan, so comparing the catalog with the
  manifest would prove only that the generator ran, not that the catalog matches the registry.

## Implementation
### Target file
`tools/check_contract_drift.py` (new)
### Procedure
- Start with the repository's checker skeleton: `#!/usr/bin/env python3`, a
  `"""tools/check_contract_drift.py ..."""` docstring naming the three sub-checks and the requirement,
  `from __future__ import annotations`, `ROOT_DIR = Path(__file__).resolve().parent.parent`, an `Issue`
  dataclass, and `main(argv: list[str] | None = None) -> int` with `sys.exit(main())` under
  `if __name__ == "__main__":`.
- Implement `_tool_registry_drift(root)`: read `config/tool_catalog.toml` with `tomllib`, and for every mapped
  server key extract the `name` values from the mapped `TOOL_LIST` file, then report each name present in one
  source and absent from the other.
- Implement `_config_dto_drift(root)`: for each `CONFIG_DTO_CONTRACTS` entry, collect the TOML table keys
  (excluding the record's `sections` and `excluded_keys`) and the DTO class's dataclass field names via `ast`,
  then report each config key with no DTO field and each DTO field with no documented config key.
- Implement `_artifact_key_drift(root)`: for each `ARTIFACT_CONTRACT_PAIRS` entry, extract the payload dict keys
  the writer symbol builds (an `ast` walk of the function body for the dict literal) and the key names the
  reader symbol requires (the `required_keys` set literal plus `ENVELOPE_KEYS` read from the module's
  assignment), then report keys written but not read and keys read but never written.
- Add `main()` with the standard report block, sorted findings, and `return 1` when findings exist; catch
  `MappingError` and `InputError`-style problems (a missing config file, an unreadable source) and return 1 with
  a distinct message.
### Method
New module: three sub-check functions, three small static-extraction helpers, one `Issue` dataclass, one `main()`;
no imports from `scripts/`.
### Details
- `tomllib` is the only new stdlib dependency beyond `argparse`, `ast`, `dataclasses`, `pathlib`, `re`, `sys`,
  and `tomllib`; `tomllib` is read-only, which matches how `scripts/agent/services/mcp_tool_discovery.py` reads
  `config/tool_catalog.toml` (per that file's header comment).
- The tool-registry extraction reuses the `_TOOL_LIST_NAME_RE` pattern text; copying the pattern into this
  module (rather than importing a private helper from `tools/check_docs_consistency.py`) keeps the two checkers
  independently runnable, which `tools/_validation_gate_defs.py` requires because each gate runs one command.
- Payload-dict extraction must handle both a single dict literal and a `payload: XPayload = {...}` annotated
  assignment: match `ast.Assign` and `ast.AnnAssign` whose value is an `ast.Dict` with string keys.
- Every finding message uses the fixed shape
  `"<sub-check>: '<key>' present in <file A>, absent from <file B>"`, which is the string row 24's drifting
  fixtures assert on.

## Compatibility considerations
- New tools/ file; no production code or runtime behavior changes.
- Once registered (rows 25-29, 34) the checker runs in CI and in `tools/run_validation_gates.py`, so it must be
  green against the repository at that point; landing it after rows 1-21 (Plan Phase order) is what makes the
  artifact and config comparisons pass.
- tools/ is inside the CI mypy scope (`.github/workflows/ci.yml:24`), so every helper needs full annotations.

## Security considerations
- Read-only static analysis over repository files: no subprocess, no network, and no evaluation of parsed
  source (`ast.parse` only, never `eval` or `exec`).
- Running `bandit` over `tools/` is not part of the CI security step (`.github/workflows/ci.yml:26` scans
  `scripts/`), but the checker adds no B-* pattern surface: no `subprocess`, no dynamic import, no file writes.

## Rollback considerations
N/A: delete the file (it is created by this Plan) and revert the registration rows (25-29, 34) together, so the
tool tables never advertise a checker that is absent — the condition `tools/check_auto_check_inventory.py` flags.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Live run | `uv run python tools/check_contract_drift.py` | `No drift found.` and exit 0 |
| Sub-check isolation | `uv run python tools/check_contract_drift.py --sub-check tool_registry` (and the other two names) | each prints its own section and exits 0 |
| Drifting fixture | `uv run pytest tests/tools/test_check_contract_drift.py` | the passing and drifting fixtures per sub-check pass, and the drifting fixture yields exit 1 with the mismatched key named (row 24) |
| Determinism | run the checker twice and compare output | byte-identical output |
| Type check | `uv run mypy --no-namespace-packages tools/check_contract_drift.py` | clean |
| Lint | `uv run ruff check tools/check_contract_drift.py`; `uv run ruff format --check tools/check_contract_drift.py` | clean |
| Security scan | `uv run bandit -r tools/check_contract_drift.py -c pyproject.toml` | no new findings |

## Completion criteria
- Each of the three sub-checks reports the mismatched key and both source file paths, and any drift exits 1
  (AC-007).
- The checker imports nothing from `scripts/` and reads only the row 22 mapping for pairing decisions (AC-007).
- Output ordering is deterministic across runs.
- The tool is not yet registered anywhere; registration is rows 25-29 and 34.

## Out of Scope
- `tools/_contract_manifests.py` (row 22) — the mapping source.
- `tests/tools/test_check_contract_drift.py` (row 24).
- `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, `docs/00_governance/governance_04_documentation-checks.md`,
  `routing.md`, `.github/workflows/ci.yml`, `tools/_validation_gate_defs.py` (rows 25-29, 34).
- `tools/check_docs_consistency.py` — read-only precedent; its WARNING-level doc check stays as it is.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module skeleton with `Issue` and `main()` | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 2 | Implement the tool-registry sub-check | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 3 | Implement the config-DTO sub-check | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 4 | Implement the artifact writer/reader sub-check | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 5 | Confirm the live run is green and deterministic | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 6 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |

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
- **Requirement ID**: REQ-007 (three deterministic drift sub-checks reporting the mismatched key and both source
  files), REQ-008 (the checker is the unit under test and the registered gate)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tools/check_contract_drift.py`
