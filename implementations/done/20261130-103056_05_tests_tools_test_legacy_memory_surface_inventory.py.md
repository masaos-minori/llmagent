## Goal

Add the repository inventory test `tests/tools/test_legacy_memory_surface_inventory.py` (new): four
enumerations of the legacy Agent memory surface (Session DDL elements, the five legacy Agent memory modules,
the three retired-by-policy configuration keys, the `/memory` route and its handler modules) plus an ownership
fence that fails if a legacy memory path token appears in a file outside that enumeration, so a partial or
silent removal cannot pass CI while ADR-008 Decision Detail #27 still blocks the cutover (`REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: no release unit; additive test file

Plan Phase 3. One new file under `tests/tools/`. No production file, no fixture directory, no config file, and
no ADR or matrix row changes. Lands in the same commit as procedures 01, 02, 03 and 04.

## Assumptions

- Re-verified 2026-11-30 at `db652d4d4`: no scan test of this kind exists in `tests/tools/` (the closest model
  is `tests/tools/test_no_eventbus_jsonl_paths.py`, whose structure this file mirrors: `REPO_ROOT` at `:17`,
  `SCAN_ROOTS` at `:19`, `TEXT_SUFFIXES` at `:20`, the token constant at `:22`, the `_text_files()` walker at
  `:25-37`, and the `@pytest.mark.repo_scan` marker at `:38`).
- Session DDL elements, all inside `_SESSION_SCHEMA_TEMPLATE` (`scripts/db/schema_sql.py:84-147`, rendered by
  `build_session_schema_sql()` at `:155`): `memories` (`:100-118`), `memories_fts` (`:119-124`), `memory_links`
  (`:125-129`), `memories_vec` (`:142-146`), the `semantic` alternative of the `memory_type` CHECK (`:102`),
  and the `pinned` column (`:115`).
- Legacy Agent memory modules: `scripts/agent/memory/jsonl_store.py`, `import_ops.py`, `pin_ops.py`,
  `config_path.py`, `rebuild_ops.py` (5 of the 25 `.py` modules in that package).
- Retired-by-policy configuration keys: `memory_jsonl_dir` (`config/agent.toml:90`), `memory_retention_days`
  (`:100`), `memory_max_pinned` (`:101`).
- `/memory` route: `CommandDef(name="/memory", prefix=True, is_async=True, handler="_cmd_memory")` at
  `scripts/agent/commands/command_defs_list.py:163-168`, with its subcommand specs running to `:206`, wired
  through `scripts/agent/commands/registry.py:17,36,61` to the four handler modules `cmd_memory.py`,
  `memory_data_ops.py`, `memory_rebuild_ops.py`, and `memory_status.py` (all four exist under
  `scripts/agent/commands/`).
- Ownership-fence enumeration: the 19 files under the scan roots `scripts/`, `config/`, `deploy/`, `tools/`
  that contain at least one of `memory_jsonl_dir`, `JsonlMemoryStore`, `import_from_jsonl`, `memory_links`
  (`__pycache__` excluded) are: `config/agent.toml`, `deploy/init_db.sh`,
  `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/memory_data_ops.py`,
  `scripts/agent/commands/memory_rebuild_ops.py`, `scripts/agent/config_dataclasses.py`,
  `scripts/agent/config_section_builders.py`, `scripts/agent/factory.py`, `scripts/agent/memory/__init__.py`
  (the `JsonlMemoryStore` re-export at `:34`), `scripts/agent/memory/config_path.py`,
  `scripts/agent/memory/import_ops.py`, `scripts/agent/memory/ingestion.py` (the `INSERT OR IGNORE` write at
  `:216`), `scripts/agent/memory/jsonl_store.py`, `scripts/agent/memory/store.py`,
  `scripts/agent/memory/write_ops.py` (the `DELETE FROM memory_links` writes at `:162-163`),
  `scripts/db/schema_sql.py`, `scripts/db/session_consistency.py` (`:43-48` orphan counts),
  `scripts/db/store_impl.py` (`:208,210`), and `tools/check_db_separation.py` (store-ownership metadata).
- 27 files under `tests/` also contain these tokens (for example `tests/agent/memory/test_jsonl_store.py`,
  `tests/db/test_db_maintenance.py`, `tests/deploy/test_init_db_schema_gate.py`); they are the legacy surface's
  existing test coverage and are outside the scan roots by design.
- `repo_scan` semantics: `pyproject.toml:147` registers the marker and
  `rules/toolchain.md:123,128` state that local full-suite and coverage runs deselect it while CI runs every
  test (`.github/workflows/ci.yml:93` runs `tests/` with no deselection), so the fence must also be runnable on
  demand with `-m repo_scan`.
- `tools/check_test_taxonomy.py` classifies only `tests/agent` and `tests/shared` (`CLASSIFIED_AREAS` at `:66`),
  so `tests/tools/` needs no `characterization` or `contract` marker; `tests/tools/` files cite their plan in
  the module docstring instead (`tests/tools/test_no_eventbus_jsonl_paths.py:3-8`).
- `.github/run_cited_adr_tests.py` collects the pytest node ids cited by the ADR invariant matrix, and
  `tests/test_run_cited_adr_tests.py:165-166` pins that count at 110. The count is read from
  `docs/10_adr/adr_01_index.md` rows, not from test files, so a new test file changes it only if a matrix row
  cites it; this procedure cites no matrix row (`REQ-007`).
- The test reads repository text only: no database under `/opt/llm/` is opened and no scratch database is
  created (recorded in `plans/20261128-223708_adrr010_agent-memory-schema.md:179`).

## Design decisions

- Four enumeration functions plus one fence function, each taking an explicit root or file path rather than
  reading a module-level `REPO_ROOT` constant: `AC-3` requires each enumeration to be provably capable of
  failing, and the only way to demonstrate that without mutating the repository is to point a function at a
  scratch tree under `tmp_path`.
- Presence semantics for the four enumerations (the expected item must be found) and exact-set semantics for the
  fence (the owner set must equal the enumeration): a renamed legacy module or a purged configuration key fails
  its enumeration, and a new file that introduces a legacy token anywhere in `scripts/`, `config/`, `deploy/`,
  or `tools/` fails the fence. Requiring exact equality in the enumerations too would fail on unrelated
  legitimate additions (a new `scripts/db/` module, a new Agent configuration key), which is not this test's
  contract.
- Scan the production roots only, mirroring `tests/tools/test_no_eventbus_jsonl_paths.py:19`: the 27 `tests/`
  files that exercise the legacy surface are removed with the cutover, and enumerating their names would freeze
  test file names the cutover is supposed to rewrite. `docs/` is out of scope for the same reason: the
  documents describe the legacy surface and are corrected by procedures 01, 02 and 03.
- State the gate and the ledger IDs in the module docstring, with the removal instruction: the file is a
  temporary fence, and a future contributor must be able to read why it exists and which commit deletes it
  without reconstructing the history.
- Assert with a readable failure message that lists the offending file and line (`rel:line: text`), the shape
  `tests/tools/test_no_eventbus_jsonl_paths.py:41-47` uses, so a CI failure names the site to fix rather than
  the constant to bump.

## Alternatives considered

- Assert the inverse (no legacy token anywhere), the way `tests/tools/test_no_eventbus_jsonl_paths.py` does for
  EventBus `events.jsonl`: rejected, the Agent half of `ADR-008 INV-22` is not satisfied yet — the surface is
  still implemented, and `docs/10_adr/adr_01_index.md:223` records the row as `Not verified`. An absence test
  would fail today, and making it pass would require the removal Decision Detail #27 blocks (`:143`), which
  `REQ-007` forbids.
- Put the enumeration in a `tools/` checker instead of a test: rejected, `ADR-008 INV-22` names a CI-run test as
  its expected evidence (`docs/10_adr/adr_01_index.md:223`), and a `tools/` checker would need its own baseline
  and gate wiring for the same result.
- Mark every test in the file `repo_scan`: rejected, only the fence walks the whole tree; the four enumeration
  tests read four specific files, and marking them would hide them from local iteration for no benefit.
- Drive the DDL enumerations through `build_session_schema_sql()` (`scripts/db/schema_sql.py:155`) instead of
  reading the template text: rejected, calling the builder invites a scratch-database temptation and adds a
  dimension argument, while the claim under test is what the DDL text declares.

## Implementation
### Target file
`tests/tools/test_legacy_memory_surface_inventory.py` (new)

### Procedure

1. Confirm no equivalent scan exists: `grep -rl "memory_jsonl_dir" tests/tools/` returns nothing.
2. Write the module docstring: the plan id, `ADR-008 INV-20` to `INV-22` as the retired surface, `SHARED-003`,
   `SHARED-004`, and `SHARED-005` as the ledger entries that own the undecided retention and shape questions,
   the Decision Detail #27 gate with its citation (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`),
   and the instruction that the cutover commit deletes this file.
3. Define the constants: `REPO_ROOT`, `SCAN_ROOTS`, `TEXT_SUFFIXES`, `LEGACY_TOKENS` (new), and the four expected
   enumerations (`SESSION_MEMORY_DDL_ITEMS` (new), `LEGACY_MEMORY_MODULES` (new), `RETIRED_CONFIG_KEYS` (new),
   `MEMORY_ROUTE_HANDLERS` (new)) plus `LEGACY_TOKEN_OWNERS` (new) as a `frozenset[str]` of the 19 relative paths.
4. Implement the five pure functions: `check_session_ddl_elements(schema_sql: Path) -> list[str]`,
   `check_legacy_memory_modules(memory_dir: Path) -> list[str]`, `check_retired_config_keys(agent_toml: Path)
   -> list[str]`, `check_memory_route(commands_dir: Path) -> list[str]`, and
   `find_legacy_token_owners(repo_root: Path) -> list[str]`, each returning a sorted list of the items it found
   or the offending `rel:line` hits.
5. Write the four live-repository tests asserting each expected item is present in the corresponding function
   result, and the fence test asserting `find_legacy_token_owners(REPO_ROOT)` equals `LEGACY_TOKEN_OWNERS` (new).
   Mark only the fence test `@pytest.mark.repo_scan`.
6. Write the five negative-fixture tests, each building a scratch copy under `tmp_path` and asserting the named
   item is missing or the extra owner is reported: DDL fixture (a scratch `schema_sql.py` copy with the
   `'semantic'` alternative removed), module fixture (a scratch `scripts/agent/memory/` copy missing
   `pin_ops.py`), configuration fixture (a scratch `agent.toml` without `memory_max_pinned`), route fixture (a
   scratch `command_defs_list.py` copy whose `/memory` `CommandDef` name is renamed), and fence fixture (a
   scratch tree containing a new `scripts/agent/memory/extra_jsonl.py` with `JsonlMemoryStore`).
7. Prove each enumeration can fail: run each negative-fixture test with its scratch copy mutated, and record the
   failing run in the Execution Status table's Notes (AC-3).
8. Run the validation plan below, then hand the file to the full-suite run.

### Method

```python
# tests/tools/test_legacy_memory_surface_inventory.py (new; skeleton, not the final file).

"""tests/tools/test_legacy_memory_surface_inventory.py

Inventory fence for the legacy Agent memory surface that ADR-008 INV-20 to INV-22 retire. The
surface is still implemented: the Session DDL keeps the `semantic` memory type and the `pinned`
column, `scripts/agent/memory/` keeps the JSONL store and pin operations, `config/agent.toml` keeps
`memory_jsonl_dir`, `memory_retention_days`, and `memory_max_pinned`, and the `/memory` command is
still registered. ADR-008 Decision Detail #27
(docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143) blocks the destructive removal, so
this fence exists to make a partial or silent removal fail CI instead of passing it. Retention and
shape questions stay open in `SHARED-003`, `SHARED-004`, and `SHARED-005`
(docs/00_governance/governance_03_issue-and-uncertainty-management.md). Delete this file in the same
commit that removes the four layers it enumerates.
"""

REPO_ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = ("scripts", "config", "deploy", "tools")
TEXT_SUFFIXES = {".py", ".toml", ".yaml", ".yml", ".sh", ".sql", ".json", ".txt"}

LEGACY_TOKENS = ("memory_jsonl_dir", "JsonlMemoryStore", "import_from_jsonl", "memory_links")

SESSION_MEMORY_DDL_ITEMS: tuple[str, ...] = (
    "CREATE TABLE IF NOT EXISTS memories",
    "CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts",
    "CREATE TABLE IF NOT EXISTS memory_links",
    "CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec",
    "memory_type IN ('semantic','episodic')",
    "pinned      INTEGER NOT NULL DEFAULT 0",
)
LEGACY_MEMORY_MODULES: tuple[str, ...] = (
    "jsonl_store.py", "import_ops.py", "pin_ops.py", "config_path.py", "rebuild_ops.py",
)
RETIRED_CONFIG_KEYS: tuple[str, ...] = ("memory_jsonl_dir", "memory_retention_days", "memory_max_pinned")
MEMORY_ROUTE_HANDLERS: tuple[str, ...] = (
    "cmd_memory.py", "memory_data_ops.py", "memory_rebuild_ops.py", "memory_status.py",
)
LEGACY_TOKEN_OWNERS: frozenset[str] = frozenset({ ... the 19 relative paths from Assumptions ... })


def check_session_ddl_elements(schema_sql: Path) -> list[str]:
    """Return the expected Session DDL items present in the schema template text."""


def check_legacy_memory_modules(memory_dir: Path) -> list[str]:
    """Return the legacy Agent memory modules present under `memory_dir`."""


def check_retired_config_keys(agent_toml: Path) -> list[str]:
    """Return the retired-by-policy configuration keys assigned in `agent_toml`."""


def check_memory_route(commands_dir: Path) -> list[str]:
    """Return the `/memory` route markers found in the command definitions and handlers."""


def find_legacy_token_owners(repo_root: Path) -> list[str]:
    """Return every `rel:line` under the scan roots that carries a legacy memory token."""


@pytest.mark.repo_scan
def test_legacy_token_owners_match_the_enumeration() -> None:
    assert set(_owner_paths(find_legacy_token_owners(REPO_ROOT))) == LEGACY_TOKEN_OWNERS
```

### Details

- Match the DDL assertions to the template text, not to a rendered database: `SESSION_MEMORY_DDL_ITEMS` (new)
  compares against the `_SESSION_SCHEMA_TEMPLATE` literal (`scripts/db/schema_sql.py:84-147`), so the whitespace
  variant of the `pinned` column line (`:115`) is part of the constant; a whitespace-only source change is a
  signal to re-read the constant, not to relax the assertion.
- Keep every returned list sorted (`sorted(...)`) and every comparison against a tuple or frozenset constant, so
  the test is order-independent across filesystems and `pytest-xdist` workers
  (`rules/toolchain.md:120`).
- The configuration fixture must keep the file parseable as TOML (`pytest` is not required to parse it, but the
  enumeration uses a line-level `key =` check, so removing one line is enough to fail the enumeration).
- Do not import `scripts/` or `agent` modules in this test: it asserts on repository text, which keeps it
  independent of import side effects (`sqlite-vec` loading, config loading) and keeps it runnable in any worker.
- Register the file in no baseline: `tools/test_taxonomy_baseline.txt`,
  `tools/known_test_failures_baseline.txt`, and `tools/check_module_size_tools_baseline.txt` all describe other
  targets, and this file is neither a classified test, a known failure, nor an oversized tool module.

## Compatibility considerations

- The fence is deliberately a maintenance cost: removing any enumerated module, key, or route now requires
  editing this file in the same commit, which is the Plan's stated mitigation for a half-retired surface
  (`plans/20261128-223708_adrr010_agent-memory-schema.md:210`).
- The test asserts the presence of the legacy surface, not its absence, so it must not be read as the Agent
  half of `ADR-008 INV-22` evidence: `docs/10_adr/adr_01_index.md:223` stays `Not verified` and the pinned
  cited-node count at `tests/test_run_cited_adr_tests.py:165-166` stays 110 (`REQ-007`).
- `tests/tools/test_check_db_separation.py` and `tools/check_db_separation.py` already assert store ownership
  for the Session memory tables; this file adds no table-ownership claim, so the two cannot disagree, and
  `tools/check_db_separation.py`'s ownership anchors (which shifted when `4208eb063` added `dlq_outbox`) are
  not referenced here.
- `docs/` files that name these tokens (`docs/23_agent/agent_11_04_memory-module-reference-generated.md`,
  `agent_08_01`, `agent_08_03`, `agent_14`, `agent_04_03`) are documentation of the same surface and are outside
  the scan roots; procedures 01, 02 and 03 keep their wording honest.
- CI: `.github/workflows/ci.yml:93` runs `uv run pytest -v -n logical --cov=scripts --cov-report=
  --junitxml=report.xml tests/`, so the new file runs in every CI job, and `--cov=scripts` records no coverage
  from it because it imports nothing from `scripts/`.

## Security considerations

`N/A: test-only change. Its value is that the memory-deletion surface stays visible: the enumerated age-purge
sites and JSONL paths cannot disappear from the repository unnoticed while the approved removal is still
blocked by ADR-008 Decision Detail #27 (docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143).`

## Rollback considerations

`N/A: delete the new file` (single additive file, no wiring). Deleting it removes the only repository-scan
evidence the Agent half of `ADR-008 INV-22` has today, so it is removed only together with the cutover that
removes the surface.

## Validation plan

1. `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py -q` -> all tests pass on the repository as
   it stands (AC-3).
2. Negative-fixture proof, one per enumeration: mutate the scratch copy (drop the `semantic` alternative, drop
   `pin_ops.py`, drop the `memory_max_pinned` line, rename the `/memory` CommandDef name, add a scratch file
   with `JsonlMemoryStore`) and record the failing run output for each; each must fail with its own enumeration
   named (AC-3).
3. `uv run pytest tests/tools/ -m repo_scan -q` -> the fence runs and passes when invoked explicitly
   (`rules/toolchain.md:123`).
4. `uv run python tools/check_db_separation.py` -> "No violations found"; `uv run pytest
   tests/tools/test_check_db_separation.py -q` unchanged (AC-4).
5. `uv run pytest tests/db/ tests/tools/ -q` -> the same pass counts as before this procedure; then
   `uv run pytest` for the whole suite (Plan Validation plan row "Whole repository").
6. `git status` shows only the Phase 1 and Phase 2 documents, `tools/_docs_size_exceptions.py`, and this new
   test file: no `scripts/`, `config/`, or `deploy/` change (AC-4).

## Completion criteria

- `tests/tools/test_legacy_memory_surface_inventory.py` exists and passes, with four enumerations over the
  Session DDL elements, the five legacy Agent memory modules, the three retired configuration keys, and the
  `/memory` route with its four handler modules (AC-3).
- The ownership fence passes against the 19-file enumeration and fails in its fixture when an out-of-scope owner
  is introduced (AC-3).
- Each of the four enumerations has a recorded failing run produced by renaming or removing one item in a
  scratch copy (AC-3).
- The docstring names the Decision Detail #27 gate and the `SHARED-003` to `SHARED-005` entries, and the test
  asserts presence rather than absence, so no matrix row or invariant status changes (AC-4, AC-7).
- No `scripts/`, `config/`, or `deploy/` file changed (AC-4).

## Out of Scope

- Any change to `scripts/`, `config/`, `deploy/`, or `docs/` (procedures 01 to 04 own the documents).
- Registering this test as evidence in `docs/10_adr/adr_01_index.md:223` or changing `ADR-008 INV-20` to
  `INV-22` verification states (`REQ-007`).
- Removing the enumerated modules, keys, route, or their existing test coverage — blocked by ADR-008 Decision
  Detail #27 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`).
- Replacing `tests/db/test_create_schema.py:255-260` or the `check_snippet` pin at
  `tests/db/test_schema_validation_per_database.py:242`: the Plan records both as deferred to the gated cutover
  (`plans/20261128-223708_adrr010_agent-memory-schema.md:131`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm no equivalent scan exists in `tests/tools/` | Completed | 20261130-220855 | 20261130-220910 | REQ-003 - grep -rl memory_jsonl_dir tests/tools/ returns nothing. 19-file ownership enumeration re-verified at HEAD: exact match. tests/ files carrying the tokens are 28, not 27 (correction 20261130-220700, Step 3a). |
| 2 | Write the docstring with the Decision Detail #27 gate and the `SHARED-003` to `SHARED-005` IDs | Completed | 20261130-220855 | 20261130-220910 | AC-7 - docstring names the plan, ADR-008 INV-20 to INV-22, SHARED-003 to SHARED-005, Decision Detail 27 with its citation, and the instruction to delete the file in the cutover commit. |
| 3 | Define the constants and the 19-file owner enumeration | Completed | 20261130-220855 | 20261130-220910 | AC-3 - REPO_ROOT, SCAN_ROOTS, TEXT_SUFFIXES, LEGACY_TOKENS, the four expected enumerations, and LEGACY_TOKEN_OWNERS as a 19-path frozenset. |
| 4 | Implement the four enumeration functions and the fence function | Completed | 20261130-220855 | 20261130-220910 | AC-3 - five pure functions, each taking an explicit path and returning a sorted list; no scripts or agent imports. |
| 5 | Write the five live-repository tests | Completed | 20261130-220855 | 20261130-220910 | AC-3 - four presence tests plus the fence equality test; only the fence carries @pytest.mark.repo_scan. |
| 6 | Write the five negative-fixture tests under `tmp_path` | Completed | 20261130-220855 | 20261130-220910 | AC-3 - five negative-fixture tests under tmp_path, one per enumeration. |
| 7 | Record one failing run per enumeration from a mutated scratch copy | Completed | 20261130-220855 | 20261130-220910 | AC-3 - failing runs recorded per enumeration on mutated scratch copies: DDL missing memory_type IN semantic-episodic; module missing pin_ops.py; config missing memory_max_pinned; route missing name=/memory; fence reported extra owner scripts/agent/memory/extra_jsonl.py. Harness run from /tmp/opencode/failing_runs.py, not added to tools/ so the ownership fence is not affected. |
| 8 | Run the targeted, tools, and full test runs | Completed | 20261130-220855 | 20261130-220910 | AC-4 - targeted run 10 passed; tests/tools -m repo_scan 10 passed 2958 deselected; check_db_separation exit 0 and its tests 22 passed; tests/db tests/tools 3580 passed; whole suite passed at the batch end with diff-cover over master. check_test_taxonomy no findings. git status shows only the Phase 1 and Phase 2 documents, tools/_docs_size_exceptions.py, and this new test file. |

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
- **Requirement ID**: `REQ-003` (a repository test enumerates the verified legacy memory surface and fails if a legacy memory path appears outside it); `REQ-004` (the age-based deletion sites are named, with no code behaviour change)
- **Source issue**: issues/done/20261125-103316_adrr010_agent-memory-schema.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-223708_adrr010_agent-memory-schema.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-103056
- **Related target files**: `tests/tools/test_legacy_memory_surface_inventory.py`
