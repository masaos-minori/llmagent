## Goal
- Create `tests/rag/test_removed_rag_config_fields.py` as the maintained removal guard that pins this Plan's four durable claims: the three config declarations carry no embedding field, the ingester contract exclusion names both keys, the connection knobs have no rag-side default, and `scripts/` states no packaged sqlite-vec path (REQ-014).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `tests/rag/test_removed_rag_config_fields.py` does not exist (`glob implementations` and the repository tree both show no such module), so this is the plan's only created file and the row's `(new)` marker is correct.
- The repository's established removal-guard shapes are available: `tests/agent/test_rag_get_cfg.py:153-165` ("Removal guards" block: `test_rag_llm_module_does_not_exist` asserting `ModuleNotFoundError`, `test_pipeline_stage_result_not_in_rag_types` asserting `not hasattr(rag.types, "PipelineStageResult")`), and `tests/audit_store/test_removed_audit_names.py:1-40`, which is the name-scan shape: a `REMOVED_NAMES` tuple, `re.compile` of escaped names, `REPO_ROOT = Path(__file__).resolve().parents[2]`, a `ROOTS` tuple of scanned trees, and an `ALLOWED_SITES` allowlist of repository-relative POSIX paths so the scan stays working-directory independent. `tests/audit_store/test_removed_audit_names.py` has no `pytestmark`, while 144 test modules in `tests/` already use `pytest.mark.contract`.
- `pyproject.toml:154` registers the `contract` marker ("tests whose assertions are traceable to a requirement source and carry that citation"), and `tests/conftest.py:38-40` inserts both `scripts/` and `tools/` into `sys.path`, so the module imports `rag.*`, `shared.types`, `mcp_servers.*`, and `tools._contract_manifests` with no path handling; `tests/__init__.py` and `tools/__init__.py` exist, and `tests/tools/test_check_contract_drift.py:18` already imports `from tools._contract_manifests import ...` under that wiring (row Repository Evidence).
- Baselines recorded before any edit (REQ-001): `rg -n "vec0\.so" scripts tools` returns exactly 2 matches (`scripts/rag/config_resolution.py:92`, `scripts/rag/db_connection.py:25`); `rg -n "vec0" tools` returns 4 matches that are all the bare `vec0` extension-name form in `tools/check_db_separation.py` and never `vec0.so`; `RagDatabaseConnection.__init__`'s three knob defaults are currently `'/opt/llm/sqlite-vec/vec0.so'`, `5`, and `5000`; the ingester contract's `excluded_keys` (`tools/_contract_manifests.py:109-131`) contains 19 entries and neither embedding key.
- The scan is scoped so the guard module cannot match its own pattern: REQ-014's "Any name-pattern criterion must be scoped so that the guard module itself is the only permitted match under `tests/`" is satisfied by scanning only `scripts/` and never `tests/`, combined with `ROOTS`-scoped roots and no `vec0.so` literal in the module body (the pattern is built from separate string fragments), which the module's docstring states.

## Design decisions
- Six named cases, one per durable claim, rather than a parametrized sweep: each case pins a different mechanism (`__dataclass_fields__`, `__annotations__`, manifest data, `inspect.signature` defaults, and a filesystem name scan), and REQ-014 lists them as separate assertions (REQ-014).
- The scan uses `pathlib` and `re` only, copied from `tests/audit_store/test_removed_audit_names.py`, rather than shelling out to `rg`: a subprocess dependency would make the guard environment-dependent, and the Plan's own `rg` criterion is an acceptance check, not an implementation instruction (REQ-014, that module's docstring).
- The scan roots are `("scripts", "tools")`: REQ-014 requires `scripts/`, and adding `tools/` pins AC-1's scan exactly as AC-1 states it, which the baseline shows is safe because no `tools/` file carries the `vec0.so` form today - only the bare `vec0` extension name in `tools/check_db_separation.py` (REQ-014, AC-1).
- The knob-default case asserts `inspect.signature(...).parameters[name].default is None` for all three knobs, which is the assertion that fails loudly if a literal default is reinstated, and it is duplicated deliberately with seq 10's `test_no_rag_side_knob_defaults`: seq 10 lives in the module that owns the connection contract, this module is the cross-cutting removal guard, and the repository's precedent is that removal guards are independent of the feature's own suite (REQ-014, REQ-009).
- `pytestmark = pytest.mark.contract` at module level with the requirement citation in each docstring, because the marker's registered meaning is "assertions traceable to a requirement source", and every assertion here cites a REQ or AC id (REQ-014, `pyproject.toml:154`).

## Alternatives considered
- Extend `tests/agent/test_rag_get_cfg.py`'s existing removal-guard block instead of creating a module: rejected - REQ-014 names the new file, and that module is itself one of the fixture modules seq 21 edits for the embedding pair, so mixing a cross-layer guard into it couples a guard to a fixture edit (REQ-014, REQ-013).
- Make the name scan a new `tools/` checker: rejected - the Plan's Scope Out-of-Scope forbids new `tools/` checkers for this purpose, and the precedent module states the same reasoning ("a maintained test, not a new `tools/` checker") (Plan Scope Out-of-Scope, REQ-014).
- Assert the removal by scanning `tests/` for the embedding names too: rejected - the fixture modules and this Plan's procedures legitimately name the keys, so a `tests/` scan would need an allowlist larger than the value it protects; REQ-014 scopes name-pattern scanning to `scripts/` (REQ-014).
- Add a `test_no_rag_side_timeout_literals` (new) that greps `scripts/rag` for `5` and `5000`: rejected - numeric literals are not name patterns, an integer scan produces thousands of matches, and the durable form of that criterion is the signature-default case plus the constant-equality case in seq 11 (REQ-009, REQ-010, REQ-014).

## Implementation
### Target file
`tests/rag/test_removed_rag_config_fields.py` (new)

### Procedure
1. Write the module docstring in the repository's `tests/` style: name the module, state that it is the removal guard for `piprev009`, cite `REQ-007`, `REQ-008`, `REQ-014`, and `AC-1` and `AC-5`, and record the scan-scope decision (`scripts` and `tools` only, never `tests`) with its reason (REQ-014).
2. Set `pytestmark = pytest.mark.contract` immediately after the imports, and import `dataclasses`-free module-level names only as needed: `inspect`, `re`, `pathlib.Path`, `pytest`, plus `mcp_servers.rag_pipeline.rag_pipeline_models`, `rag.config_resolution` (imported only to prove the resolver is reachable), `rag.db_connection`, `rag.models_config`, `shared.types`, and `tools._contract_manifests` (REQ-014, `tests/conftest.py:38-40`).
3. Add `test_rag_config_impl_has_no_embedding_fields` (new): assert `"embed_retry" not in rag.models_config.RagConfigImpl.__dataclass_fields__` and the same for `embed_workers`, citing `REQ-007` and `AC-5` (REQ-014).
4. Add `test_rag_config_protocol_has_no_embedding_fields` (new): assert neither name appears in `shared.types.RagConfig.__annotations__`, citing `REQ-007` (REQ-014).
5. Add `test_rag_pipeline_config_has_no_embedding_fields` (new): assert neither name appears in `mcp_servers.rag_pipeline.rag_pipeline_models.RagPipelineConfig.__dataclass_fields__`, citing `REQ-007` (REQ-014).
6. Add `test_ingester_contract_excludes_both_embedding_keys` (new): select the `CONFIG_DTO_CONTRACTS` entry whose `config_file` is `"config/ingester.toml"`, and assert both names are members of its `excluded_keys`, citing `REQ-008` and `AC-5` (REQ-014).
7. Add `test_rag_database_connection_knobs_have_no_defaults` (new): for `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms`, assert `inspect.signature(rag.db_connection.RagDatabaseConnection.__init__).parameters[name].default is None`, citing `REQ-006` and `AC-1` (REQ-014).
8. Add `test_no_packaged_sqlite_vec_path_in_scripts_or_tools` (new): build the pattern from `VECT_EXTENSION_FRAGMENT = "vec0" + ".so"`-style composition, walk `REPO_ROOT / root` for `root in ROOTS = ("scripts", "tools")` over `*.py`, collect every line matching `re.compile(re.escape(...))` into a list, and assert the list is empty with the offending `path:lineno` entries in the assertion message, citing `REQ-002`, `REQ-006`, and `AC-1` (REQ-014, AC-1).
9. Run `uv run pytest tests/rag/test_removed_rag_config_fields.py -q`, then `uv run pytest tests/rag -q` with `-m contract` filtering to confirm the marker selects the module (Plan Phase 5, Validation plan).

### Method
- One new guard module in the repository's established removal-guard shape: three declaration-introspection cases, one manifest-data case, one signature case, and one `pathlib`/`re` filesystem scan.

### Details
- The module must import through the package names the tests already use (`rag.models_config`, `shared.types`, `mcp_servers.rag_pipeline.rag_pipeline_models`), because `scripts/` is on `sys.path` and the DTOs are reached exactly that way in `tests/rag/test_config_resolution.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` (row Repository Evidence).
- The scan must skip `__pycache__` and non-`.py` files, and must read files as text with `errors="replace"`, so the guard cannot be broken by a binary artifact under `scripts/` (row Repository Evidence, precedent module).
- The assertion messages must name the REQ/AC id they enforce, because the `contract` marker's registered meaning requires the citation to be present in the test (REQ-014, `pyproject.toml:154`).
- Keep the module under the 32768-byte module-size gate with room to spare; a six-case guard module lands far below it (`tools/check_module_size.py`) (AC-8).

## Compatibility considerations
- Blast radius is low and test-only: no runtime code imports this module, and the Plan's nine recorded cross-plan overlaps do not name it (Affected areas, Plan Assumptions).
- The module is the coupling detector for Commit 4 and Commit 3: it starts failing the moment any half of those commits is reverted, which is why REQ-014 asks for it instead of relying on `check_contract_drift.py` at deploy time (Plan Implementation Intent).
- Its cases pass only after the commits they guard land: cases 3 to 6 require Commit 4 (seq 04 and seq 06 to seq 09), case 7 requires Commit 3 (seq 05), and case 8 requires Commit 1 and Commit 2 (seq 01, seq 02, seq 04, seq 05) - so the module lands in Commit 4 with the last half, and Plan Phase 6's ordering records that Commit 5 follows it (Plan Phases, REQ-014).
- `tests/rag/test_removed_rag_config_fields.py` is a new file under `tests/`, so `git add -N` is needed before `tools/run_validation_gates.py` can see it (`rules/tool-gates.md`).

## Security considerations
- The guard makes the fail-fast contract permanent: a reinstated packaged path or a reinstated knob default would be caught by a named test rather than by an operator's manual scan, which is the durable form of AC-1 (AC-1, REQ-014).
- The name scan is scoped to code trees and never reads configuration values, databases, or network, so the guard adds no new access surface (REQ-014).

## Rollback considerations
- Deleting this module is the rollback: it depends on nothing the Plan leaves behind, and no other module imports it. Reverting Commit 4 while keeping it produces five named failures rather than a silent pass, which is the intended behavior of a removal guard (REQ-014, Plan Implementation Intent).

## Validation plan
- `uv run pytest tests/rag/test_removed_rag_config_fields.py -q` collects 6 and is green after Commit 4 and Commit 3 land (REQ-014, Validation plan).
- `uv run pytest tests/rag -q -m contract` selects this module, proving `pytestmark` is applied and the marker is registered (`pyproject.toml:154`).
- Deliberate negative check recorded in the commit message: temporarily reinstating `sqlite_timeout: int = 5` in `scripts/rag/db_connection.py` makes `test_rag_database_connection_knobs_have_no_defaults` (new) fail, and temporarily reinstating the packaged path makes `test_no_packaged_sqlite_vec_path_in_scripts_or_tools` (new) fail (AC-1, REQ-014).
- `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q` green, `uv run mypy scripts` green, and `uv run python tools/check_module_size.py` reports this module `ALL OK` (AC-8).

## Completion criteria
- The module exists at `tests/rag/test_removed_rag_config_fields.py` with `pytestmark = pytest.mark.contract`, six named cases covering the three declarations, the manifest exclusion, the knob defaults, and the `scripts`/`tools` name scan, all green, with each case citing the REQ or AC it enforces (REQ-014; AC-1, AC-5).

## Out of Scope
- The declarations and manifest data the guard asserts about (seq 04 to seq 09); the fixture edits that keep the DTO constructions compiling (seq 11, seq 14 to seq 21); the MCP parity case (seq 14); the rag-side timeout literal question for `scripts/rag/db_connection.py`, which the signature case asserts without restating values; new `tools/` checkers, which the Plan's Scope Out-of-Scope forbids (Plan Scope Out-of-Scope); `scripts/rag/ingestion/ingester.py:169-170` and `scripts/shared/config_validator.py:34-35`, which legitimately keep both names (AC-5).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the AC-1 scan baseline (2 matches) and the pre-change knob defaults before writing the module | Completed | 2026-12-16 | 2026-12-16 | REQ-001, AC-1 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Write the module: docstring, `pytestmark`, imports, and the six named cases | Completed | 2026-12-16 | 2026-12-16 | REQ-014, AC-1, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Run the module suite and the `-m contract` selection check in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-014, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 4 | Run the negative checks that prove the guard fails against a reinstated literal, then revert them | Completed | 2026-12-16 | 2026-12-16 | AC-1, REQ-014 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-014
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/rag/test_removed_rag_config_fields.py`
## Execution Result (2026-12-16)
- Verification: the target module does not exist at HEAD (no pre-existing guard to extend), and the six test functions of the procedure's steps 3-8 map one-to-one onto the durable claims of REQ-007, REQ-008, REQ-006/AC-1 and REQ-002/REQ-006/AC-1.
- Executed in Commit 4 (ecf433273): `tests/rag/test_removed_rag_config_fields.py` created with `pytestmark = pytest.mark.contract` (marker registered in `pyproject.toml`), collected 6. `uv run pytest tests/rag -m contract -q` selects 18 cases (12 pre-existing plus the 6 new). The module-level `import rag.config_resolution` carries a `# noqa: F401` reachability proof, matching the house style in `tools/run_validation_gates.py`.
- Scan-scope decision recorded in the module docstring: the vec-path scan covers `scripts` and `tools` only, never `tests`, because test fixtures legitimately carry test-owned pseudo-paths (`/test/vec0.so`) while production sources must state no packaged path; `rg "vec0\.so" scripts tools` is empty after Commit 3 and the scan asserts it stays empty (offender list `[]`).
