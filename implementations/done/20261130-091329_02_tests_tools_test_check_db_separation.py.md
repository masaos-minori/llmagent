## Goal

Add the MDQ fixtures to `tests/tools/test_check_db_separation.py` so each extended rule procedure 01 adds
to `tools/check_db_separation.py` has an automated test that fails when the rule is removed, while the
existing five-store fixtures and the live-repository pin stay green (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 1, same commit as procedure 01: the fixtures assert behaviour only 01 implements. Procedure 04
then cites five of them in the `ADR-008 INV-19` matrix row, so 02 must land before Phase 2.

## Assumptions

- Line citations re-verified 2026-11-30 at `eb8797995` before implementation;
  `tools/detect_stale_references.py` reported "Procedure is not stale — all referenced
  constructs found." One off-by-one each: `tests/conftest.py` `_guard_production_db_files` is at
  `:444` (not `:443`) and the `check_test_taxonomy.py` classification list is at `:67-68` (not `:66`);
  no behavioral impact.
- AC-6 proof results (2026-11-30, procedure 01 applied, each removal restored to 22 green):
  removing the `mdq` inventory entry -> 9 fixtures fail (`KeyError` in `check_table_ownership`);
  the `mdq` DDL entry -> `test_mdq_store_registered_in_ownership_inventory`; the MDQ path block ->
  `test_detects_mdq_path_not_named_after_store`, `test_detects_mdq_shared_physical_path`, and the
  live-repository pin; the not-configured label branch -> `test_detects_mdq_path_key_absent`; the
  `mdq` alias -> `test_detects_qualified_mdq_table_access`; `check_table_name_overlaps()` ->
  `test_table_name_overlap_outside_allowlist_reported` and the live-repository pin.
  Observation: removing only the `run_checks()` call line (keeping the function) leaves the suite
  green — the overlap rule is tested through the direct function call, and the `run_checks()` wiring
  is pinned only by `test_live_repository_has_no_violations`, matching how the existing five
  categories are wired.

- Line citations re-verified 2026-11-30 at `db652d4d4`: `_ddl()` `:14-15` copies `mod._schema_ddl()`;
  `test_live_repository_has_no_violations` `:18-19` pins `mod.run_checks() == []`; the wrong-database,
  unregistered-table, and cross-database-foreign-key fixtures are `:22-26`, `:29-33`, `:36-42`; the
  `mcp_dedup` inventory-and-DDL pin is `:45-55` (expected set `:47-48`); the ledger-name fixture is
  `:58-64`; the naming fixture with a tmp config tree is `:67-90` (`CONFIG_DIR` / `REPO_ROOT` monkeypatch
  at `:84-85`, message assertion `:88`); the shared-path-with-core-db fixture is `:93-113`; the `vec0`
  fixture is `:116-122`; the shared-path fixture is `:125-138`; the `ATTACH`/qualified fixture is
  `:141-157` (`SCRIPTS_DIR` monkeypatch `:152-153`, `len(problems) == 2` pin `:157`); `_HELPER_RAG_SESSION`
  `:160-164` and `_fake_scripts()` `:167-174`. The file is 6977 B and test files are not size-gated
  (`tools/check_module_size.py:45-52` collects the scripts directory only).
- Every fixture path stays under `tmp_path`: `tests/conftest.py:443` (`_guard_production_db_files`) and
  `:479-515` (`_forbid_production_paths`) fail any test that touches a guarded `/opt/llm/db/` path.
- The module carries no taxonomy marker, and `tools/check_test_taxonomy.py:66` classifies only
  `tests/agent` and `tests/shared`, so `tests/tools/` needs no taxonomy or baseline work.
- Fixture names are fixed by the Plan's Tests section because procedure 04 cites five of them:
  `test_detects_mdq_shared_physical_path` (new), `test_detects_qualified_mdq_table_access` (new),
  `test_detects_attach_of_mdq_store` (new), `test_detects_cross_store_foreign_key_into_mdq` (new), and
  `test_table_name_overlap_outside_allowlist_reported` (new). Renaming one breaks
  `tools/check_adr_invariant_matrix.py:243-278` and the CI cited-test runner.

## Design decisions

- Eight fixtures, one rule each, matching the module's existing per-category shape rather than one wide
  MDQ fixture: a wrong-path finding, a naming finding, an absent-key finding, a qualified-access finding,
  an `ATTACH` finding, a cross-store foreign-key finding, an overlap finding, and the inventory pin.
- The inventory pin copies `:45-55` exactly: expected set, `TABLE_OWNERSHIP["mdq"]`, the parsed `_CREATE_RE`
  names from the DDL copy, and `check_table_ownership(ddl) == []` on the live DDL.
- The path fixtures copy the `:67-90` / `:125-138` config-tree shape (tmp `config/` directory plus
  `CONFIG_DIR` and `REPO_ROOT` monkeypatch) and write `mdq_mcp_server.toml`'s top-level `db_path` directly,
  because procedure 01 reads that key without flattening.
- The overlap fixture appends `CREATE TABLE documents` to the workflow DDL copy: `documents` is allowlisted
  only for the `rag`/`mdq` pair, so workflow joining the pair is a finding, and the same fixture asserts the
  unmodified live DDL yields no overlap finding (`AC-5`).
- The qualified-access and `ATTACH` fixtures write their own fake module under a tmp `scripts/` directory
  with `SCRIPTS_DIR` and `REPO_ROOT` monkeypatched, the shape `:141-157` uses, and keep the existing
  four-alias fixture (`:141-157`) byte-identical so its `len(problems) == 2` pin still proves the platform
  aliases.

## Alternatives considered

- Extend the existing `:141-157` fixture with MDQ strings and raise its pinned count to 4: rejected, that
  pin is the regression proof for the four platform aliases (`AC-3` requires those findings to fire
  identically), and folding MDQ into it would hide a change in either category.
- Drive the path fixtures through the real `config/` tree with only the changed value: rejected, it would
  read guarded production paths and make the fixtures depend on the current `config/` contents.
- Assert only `len(problems) == 1` per fixture: rejected, the checker emits neighbouring findings (for
  example a config tree without a `[dedup]` table also reports `carries no [dedup] db_path table`), so each
  fixture asserts its own finding category, as the existing fixtures do.

## Implementation
### Target file
`tests/tools/test_check_db_separation.py`

### Procedure

1. Add `test_mdq_store_registered_in_ownership_inventory` (new) after the `mcp_dedup` pin (ends `:55`).
2. Add `test_table_name_overlap_outside_allowlist_reported` (new) after it, driven by
   `mod.check_table_name_overlaps()`.
3. Add `test_detects_mdq_shared_physical_path` (new), `test_detects_mdq_path_not_named_after_store` (new), and
   `test_detects_mdq_path_key_absent` (new) after the shared-path fixture (ends `:138`), each building its own
   tmp `config/` tree.
4. Add `test_detects_qualified_mdq_table_access` (new) and `test_detects_attach_of_mdq_store` (new) after the
   `ATTACH`/qualified fixture (ends `:157`).
5. Add `test_detects_cross_store_foreign_key_into_mdq` (new) after the cross-database-foreign-key fixture
   (ends `:42`), and change no existing test body.
6. Run the Phase 1 proof-of-failure pass with procedure 01 (AC-6) and record each temporary removal.

### Method

```python
# 1. Inventory pin (copies the :45-55 shape):
def test_mdq_store_registered_in_ownership_inventory() -> None:
    """mdq owns exactly the tables its canonical DDL creates (ADR-008 :454)."""
    expected = frozenset({"documents", "chunks", "chunks_fts", "index_state"})
    assert mod.TABLE_OWNERSHIP["mdq"] == expected
    ddl = _ddl()
    created = {
        m.group("name")
        for m in mod._CREATE_RE.finditer(mod._strip_sql_comments(ddl["mdq"]))
    }
    assert created == expected
    assert mod.check_table_ownership(ddl) == []

# 2. Overlap fixture:
def test_table_name_overlap_outside_allowlist_reported() -> None:
    """documents is allowlisted for the rag/mdq pair only; a third store is a finding."""
    assert mod.check_table_name_overlaps(_ddl()) == []
    ddl = _ddl()
    ddl["workflow"] += "\nCREATE TABLE IF NOT EXISTS documents (doc_id TEXT);"
    problems = mod.check_table_name_overlaps(ddl)
    assert any(
        "[table-name-overlap]" in p
        and "documents" in p
        and "workflow.sqlite" in p
        and "rag.sqlite" in p
        for p in problems
    )

# 3. Path fixtures (config-tree shape of :67-90 and :125-138):
def _mdq_config(cfg: Path) -> None:
    (cfg / "agent.toml").write_text(
        'rag_db_path = "/d/rag.sqlite"\n'
        'session_db_path = "/d/session.sqlite"\n'
        'workflow_db_path = "/d/workflow.sqlite"\n',
        encoding="utf-8",
    )
    (cfg / "eventbus.toml").write_text('db_path = "/d/eventbus.sqlite"\n', encoding="utf-8")

def test_detects_mdq_shared_physical_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = tmp_path / "config"; cfg.mkdir(); _mdq_config(cfg)
    (cfg / "mdq_mcp_server.toml").write_text('db_path = "/d/rag.sqlite"\n', encoding="utf-8")
    monkeypatch.setattr(mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_db_paths()
    assert any("point to the same file" in p and "mdq" in p for p in problems)

def test_detects_mdq_path_not_named_after_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    … same tree, mdq_mcp_server.toml: db_path = "/d/mdq.db" …
    assert any("config/mdq_mcp_server.toml" in p and "not named mdq.sqlite" in p for p in problems)

def test_detects_mdq_path_key_absent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    … same tree, mdq_mcp_server.toml holds only a [dedup] table, no top-level db_path …
    assert any("config/mdq_mcp_server.toml db_path is not configured" in p for p in problems)

# 4. Cross-DB access fixtures (shape of :141-157):
def test_detects_qualified_mdq_table_access(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    scripts = tmp_path / "scripts"; scripts.mkdir()
    (scripts / "mdq_query.py").write_text('A = "SELECT id FROM mdq.chunks"\n', encoding="utf-8")
    monkeypatch.setattr(mod, "SCRIPTS_DIR", scripts)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    problems = mod.check_cross_db_access()
    assert any("schema-qualified table access" in p for p in problems)

def test_detects_attach_of_mdq_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    … one SQL string: ATTACH DATABASE 'mdq.sqlite' AS mdqdb …
    assert any("ATTACH statement" in p for p in problems)

# 5. Foreign-key fixture:
def test_detects_cross_store_foreign_key_into_mdq() -> None:
    ddl = _ddl()
    ddl["session"] += "\nCREATE TABLE IF NOT EXISTS x (m INTEGER REFERENCES index_state(k));"
    problems = mod.check_table_ownership(ddl)
    assert any(
        "[cross-db-fk]" in p and "index_state" in p and "mdq.sqlite" in p for p in problems
    )
    assert not any("[cross-db-fk]" in p and "mdq.sqlite REFERENCES" in p for p in problems)
```

### Details

- The last assertion in the foreign-key fixture is the MDQ-internal case: `chunks` references `documents`
  inside `MDQ_CANONICAL_DDL`, and `check_table_ownership()`'s `target not in tables and target not in
  expected` condition (`tools/check_db_separation.py:197`) treats it as internal, so no finding is expected
  (`AC-4`).
- `test_mdq_store_registered_in_ownership_inventory` (new) asserts `check_table_ownership(ddl) == []` on the live
  DDL, which is what proves the `mdq` inventory matches `scripts/shared/mdq_schema.py` in both directions
  (`AC-1`); the three `CREATE TRIGGER` statements must stay unparsed by `_CREATE_RE`.
- The overlap fixture's first assertion (`== []` on the live DDL) is the `rag`/`mdq` allowlist proof; the
  appended statement is the outside-allowlist proof (`AC-5`).
- `_mdq_config()` is a new module-level helper: keep it next to `_ddl()` (`:14-15`) so the config-tree
  helpers stay together, and do not reuse `_fake_scripts()` (`:167-174`), which writes `scripts/db/helper.py`
  for the vec-scope tests only.
- Fixture code must not contain a real `ATTACH` or `FROM mdq.` string outside the SQL literal it asserts on:
  `check_cross_db_access()` scans `SCRIPTS_DIR`, not `tests/`, but the checker's live-repository pin must
  stay green.

## Compatibility considerations

- The five names procedure 04 cites must appear in this file exactly as spelled in the Method block;
  `tools/check_adr_invariant_matrix.py:243-278` parses each citation and rejects a node that is not a
  defined function or a node carrying a skip-family marker (`:107`), and `.github/run_cited_adr_tests.py`
  executes them in CI.
- `tests/tools/test_check_db_separation.py:18-19` and `:157` are the regression pins for the five existing
  stores and the four platform aliases; they stay byte-identical.
- Procedure 01's `run_checks()` restructure (one shared `ddl` value) does not change what `:18-19` asserts.

## Security considerations

These fixtures are the automated proof that the six-store prohibitions are enforced: without them the
matrix row would cite no test for a shared MDQ path, an `ATTACH` of the MDQ file, or a cross-store foreign
key into `index_state`.

## Rollback considerations

`N/A: revert the commit`, which removes the eight fixtures together with the checker extensions in
procedure 01 and the citations in procedures 04 and 07.

## Validation plan

1. `uv run pytest tests/tools/test_check_db_separation.py -q` -> all pass with procedure 01 applied
   (AC-2 to AC-5).
2. Proof of failure per AC-6: with procedure 01 applied, remove one extension at a time (the `mdq`
   inventory entry, the `mdq` DDL entry, the MDQ path block, the not-configured label branch, the `mdq`
   alias, `check_table_name_overlaps()`), record each failing run and the restoration, and confirm the
   neighbouring fixtures still pass.
3. `uv run python tools/check_db_separation.py` -> exit 0 while these fixtures run (AC-1).
4. `uv run pytest tests/ -q` -> no regression (AC-2).

## Completion criteria

- Eight new fixtures exist with the names in the Method block, each asserting one finding category, and all
  pass (AC-6).
- Five of them resolve as citable pytest nodes for `tools/check_adr_invariant_matrix.py` and the CI runner
  (AC-7).
- `test_live_repository_has_no_violations` and the four-alias `len(problems) == 2` pin are unchanged and
  pass (AC-2, AC-3).

## Out of Scope

- The checker extensions themselves (procedure 01) and the evidence rows in the ADR, index, manifest, and
  tool-description file (procedures 03, 04, 07, 08).
- The `mcp_dedup.` alias test (Plan UNK-01) and any change to the existing fixtures' assertions.
- Runtime MDQ behaviour tests: `tests/mcp_servers/mdq/test_mdq_rag_boundary.py:29-37` and `:55-85` already
  cover the runtime boundary and are not replaced or edited by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the eight MDQ fixtures in the positions listed in Procedure | Completed | 2026-11-30 | 2026-11-30 | REQ-006; all 8 names exactly as in the Method block |
| 2 | Prove each new assertion fails when its checker extension is removed | Completed | 2026-11-30 | 2026-11-30 | AC-6; removal matrix recorded in Assumptions; suite restored to 22 green after each removal |
| 3 | Run the targeted module, the checker, and the full suite | Completed | 2026-11-30 | 2026-11-30 | Changed files: `tests/tools/test_check_db_separation.py`. Targeted: 22 passed; checker exit 0. End-of-batch run 2026-11-30: 17101 passed, 6 skipped, 17 failed; the same 17 node ids fail identically at base `eb8797995` with no change applied, and none is in `tests/tools/test_check_db_separation.py` or imports this procedure's checker, so they are recorded as pre-existing (AC-2) |
| 4 | Confirm the five cited names match procedure 04's citations | Completed | 2026-11-30 | 2026-11-30 | AC-7; verified in the procedure 04 cycle: `check_adr_invariant_matrix.py` exit 0 and the CI extractor reports exactly the six `tests/tools/test_check_db_separation.py` node ids the row cites (the five new ones plus `test_live_repository_has_no_violations`), all reported PASS by `.github/run_cited_adr_tests.py` |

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
- **Requirement ID**: `REQ-006` (fixtures with intentional MDQ violations that fail), cited by `REQ-001` to `REQ-005`
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `tests/tools/test_check_db_separation.py`
