## Goal

Register `mdq.sqlite` as the sixth store in `tools/check_db_separation.py`: add the `mdq` entry to
`TABLE_OWNERSHIP` and to `_schema_ddl()`, read the MDQ path explicitly in `check_db_paths()`, add the
`mdq` store alias to `_QUALIFIED_RE`, add a shared-table-name allowlist with a new overlap check, and
state the six-store scope in the module docstring, so ADR-008 INV-19's four prohibitions are enforced
against all six stores (`REQ-001` to `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 1. Procedures 01 and 02 land together: the fixtures procedure 02 writes drive the extensions
this document adds, and the matrix row procedure 04 cites those fixtures, so 01 cannot land without 02
before Phase 2 starts.

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4` and again at `eb8797995` before
  implementation: every citation above resolves unchanged; `tools/detect_stale_references.py`
  reported "Procedure is not stale — all referenced constructs found."
- Verification findings applied during implementation (2026-11-30, `eb8797995`): the docstring's
  check-5 alias parenthetical (`:23-24`) also gained `mdq.` — leaving it out would desync it from the
  `_QUALIFIED_RE` change in step 4 of the Procedure. Confirmed with `rg`: no `FROM mdq.` / `JOIN mdq.`
  string in `scripts/` today, so the new alias creates no existing hit; `config/mdq_mcp_server.toml`
  top-level `db_path` is at `:16` and the `[dedup]` value at `:80`, matching the `_flatten()` masking
  claim; the existing tmp-config tests use `any(...)` assertions only, so the new not-configured MDQ
  finding cannot break them (all 14 pass); the reverse-owner `next(...)` lookups resolve shared names
  to `rag` (dict order puts `rag` first), keeping `test_detects_cross_db_foreign_key` green.
- Line citations re-verified 2026-11-30 at `db652d4d4`: `TABLE_OWNERSHIP` `:61-98` has five entries
  (`rag` `:62`, `session` `:63-73`, `workflow` `:74-82`, `eventbus` `:83-92`, `mcp_dedup` `:97`) and no
  `mdq` key; `VEC_TABLES` `:101-104`; `_CREATE_RE` `:109-113`; `_REFERENCES_RE` `:114`; `_ATTACH_RE`
  `:115`; `_QUALIFIED_RE` `:116-118` (the four aliases sit in the pattern at `:117`); `_DB_PATH_KEY_RE`
  `:124`; `DB_PATH_REGISTRATIONS` `:128-142` with `("mdq_mcp_server.toml", "db_path") → "mcp_dedup"` at
  `:138`; `_schema_ddl()` `:145-158` (return dict `:150-158`, `mcp_dedup: _CANONICAL_DDL` `:157`,
  function-level import shape `:148`); `check_table_ownership()` `:166-206`; `check_db_paths()`
  `:213-308`; `_flatten()` `:311-319`; `check_cross_db_access()` `:357-380`; `run_checks()` `:383-390`.
- The MDQ DDL source is `scripts/shared/mdq_schema.py`: `MDQ_CREATE_STATEMENTS` `:105-111` and
  `MDQ_CANONICAL_DDL` `:113`. `scripts/mcp_servers/mdq/db_schema.py` holds no DDL literal; it re-exports
  the shared statements as `_CREATE_STATEMENTS` (`:33`), so the checker imports the shared module.
  `SCRIPTS_DIR` is already on `sys.path` (`:56-57`), so `from shared.mdq_schema import MDQ_CANONICAL_DDL`
  resolves inside `_schema_ddl()` exactly as `from shared.mcp_dedup import _CANONICAL_DDL` does at `:148`.
- The MDQ tables are `documents` (`scripts/shared/mdq_schema.py:25`), `chunks` (`:36-58`), `chunks_fts`
  (`:61`), and `index_state` (`:97`). The three `CREATE TRIGGER` statements in
  `_FTS_SYNC_TRIGGERS_DDL` (`:72-94`) do not match `_CREATE_RE` (`:109-113`, `TABLE` keyword required),
  and `chunks_fts` parses as a `VIRTUAL TABLE … fts5`, so it stays out of the `vec0` rule (`:176-182`).
- The MDQ path is masked, not merely unregistered: `_flatten()` keeps only the last `db_path` in a file
  that legitimately holds two (`config/mdq_mcp_server.toml:16` top level, `:80` inside `[dedup]`), and the
  generic per-config scan (`:292-307`) therefore evaluates only the `[dedup]` value against
  `DB_PATH_REGISTRATIONS` `:138`. Registering the top-level key there instead would compare the
  `mcp_dedup.sqlite` value against the `mdq.sqlite` name and report a false violation, so the read must
  bypass `_flatten()`.
- `rag.sqlite` and `mdq.sqlite` legitimately create the same three table names
  (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:449` and `:454`). No name overlap exists
  between the five stores registered today (measured 2026-11-30 against `TABLE_OWNERSHIP`), so the
  overlap check only becomes load-bearing together with the `mdq` entry.
- The file is 16413 B against the 24576 B `DEFAULT_LIMIT` (`tools/check_module_size.py:38`); the additions
  here are far inside that headroom and `tools/check_module_size_tools_baseline.txt` holds no entry for
  this file, so no baseline change is needed (`REQ-008`, Plan Assumption).

## Design decisions

- Import `MDQ_CANONICAL_DDL` inside `_schema_ddl()` rather than at module import time, matching the
  `mcp_dedup` precedent at `:148` and keeping the `# noqa: PLC0415` convention the file already uses.
- Read the MDQ path in a dedicated block shaped like the `eventbus` block (`:226-238`), because
  `config/mdq_mcp_server.toml` is not an `agent.toml` key and its top-level `db_path` is invisible to the
  flattened scans. The block reads the parsed TOML's own key (`mdq_data.get("db_path")`), so the nested
  `[dedup]` value can never be selected.
- Add a named allowlist constant plus a new check function instead of folding the overlap rule into
  `check_table_ownership()`: the ownership loop's reverse-owner lookups (`:186`, `:198`) keep their
  first-match behaviour for a name registered in two stores, and keeping the overlap rule separate means
  the legitimate `rag`/`mdq` pair is recorded as data rather than hidden in a message string.
- Add only the `mdq` alias to `_QUALIFIED_RE`. Adding `mcp_dedup` in the same edit is the maintainer
  decision recorded as Plan UNK-01 and is out of scope here.

## Alternatives considered

- Register `("mdq_mcp_server.toml", "db_path") → "mdq"` in `DB_PATH_REGISTRATIONS` (`:128-142`):
  rejected, the flattened leaf it would evaluate is the `[dedup]` value (`config/mdq_mcp_server.toml:80`,
  `mcp_dedup.sqlite`), so the naming rule at `:292-307` would report a false violation against the
  existing `mcp_dedup` registration.
- Report the shared names as `[table-ownership]` findings by listing them only under `rag`: rejected, the
  MDQ inventory must equal exactly what `scripts/shared/mdq_schema.py` creates, because
  `check_table_ownership()` reports both directions of a mismatch (`:185-194`).
- Refuse the name overlap in the checker and rename the MDQ tables: rejected, `INV-19`
  (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:283`) prohibits shared physical paths and
  cross-store access, not shared names, and renaming the MDQ schema is Plan Out-of-Scope.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure

1. Replace the docstring's scope sentence (`:2` "SQLite 4DB separation boundaries" and `:4-5` "the four
   core logical databases (rag, session, workflow, eventbus) plus the disposable mcp_dedup store") with
   the six-store wording, and extend the numbered check list with the table-name-overlap rule.
2. Add the `mdq` entry to `TABLE_OWNERSHIP` after the `mcp_dedup` entry at `:97`, with a comment naming
   the shared-name exception below it.
3. Add the `SHARED_TABLE_NAMES` (new) allowlist constant next to `VEC_TABLES` (`:101-104`).
4. Add the `mdq` store alias to the `_QUALIFIED_RE` pattern at `:117`.
5. Add `from shared.mdq_schema import MDQ_CANONICAL_DDL  # noqa: PLC0415` to `_schema_ddl()` and the
   `"mdq": MDQ_CANONICAL_DDL` entry to its return dict after `:157`.
6. In `check_db_paths()`: add the `"mdq": ""` entry to the paths dict (`:219-225`), insert the MDQ read
   block after the `[dedup]` block (ends `:266`), and extend the not-configured label builder (`:277-282`)
   with the MDQ branch.
7. Add `check_table_name_overlaps()` after `check_cross_db_access()` (ends `:380`) and add its result to
   `run_checks()` (`:383-390`) using one shared `ddl` value.
8. Run the checker and the Phase 1 proof-of-failure pass with procedure 02's fixtures
   (`AC-1` to `AC-5`).

### Method

```python
# 2. TABLE_OWNERSHIP, after the mcp_dedup entry (:97):
    # ADR-008 derived store (adrr009): the Markdown-derived document mirror. documents,
    # chunks, and chunks_fts are shared with rag.sqlite under SHARED_TABLE_NAMES below;
    # index_state is mdq-only.
    "mdq": frozenset({"documents", "chunks", "chunks_fts", "index_state"}),

# 3. After VEC_TABLES (:101-104):
# Table names two stores legitimately create, and the only pair allowed to share each
# one (ADR-008 lists the same three names for rag.sqlite and mdq.sqlite, :449 and :454).
# INV-19 prohibits shared paths and cross-store access, not shared names.
SHARED_TABLE_NAMES: dict[str, frozenset[str]] = {
    "documents": frozenset({"rag", "mdq"}),
    "chunks": frozenset({"rag", "mdq"}),
    "chunks_fts": frozenset({"rag", "mdq"}),
}

# 4. _QUALIFIED_RE (:116-118):
_QUALIFIED_RE = re.compile(
    r"\b(?:FROM|JOIN)\s+(?:rag|session|workflow|eventbus|mdq)\.\w+", re.IGNORECASE
)

# 5. _schema_ddl() (:145-158):
    from shared.mdq_schema import MDQ_CANONICAL_DDL (new)  # noqa: PLC0415
        "mcp_dedup": _CANONICAL_DDL,
        "mdq": MDQ_CANONICAL_DDL,

# 6. check_db_paths(): paths dict entry, then the read block after the [dedup] block (:239-266):
        "mcp_dedup": "",
        "mdq": "",

    # mdq.sqlite belongs to the Markdown-derived MDQ store: its path is the top-level
    # db_path of config/mdq_mcp_server.toml, read here rather than through _flatten(),
    # which keeps only the last db_path in a file that legitimately holds two of them.
    mdq_toml = CONFIG_DIR / "mdq_mcp_server.toml"
    if mdq_toml.is_file():
        mdq_data = tomllib.loads(mdq_toml.read_text(encoding="utf-8"))
        configured_mdq = mdq_data.get("db_path")
        if isinstance(configured_mdq, str):
            paths["mdq"] = configured_mdq
            if Path(configured_mdq).name != "mdq.sqlite":
                problems.append(
                    f"[db-path] config/mdq_mcp_server.toml: db_path = "
                    f"{configured_mdq!r} is not named mdq.sqlite"
                )

    # and in the not-configured label builder (:277-282):
            if db_name == "mdq":
                source = "config/mdq_mcp_server.toml db_path"
            else:
                source = ( … existing expression … )

# 7. New check, placed after check_cross_db_access() (:357-380):
def check_table_name_overlaps(ddl: dict[str, str]) -> list[str]:
    """Check 6: one table name created by two stores outside SHARED_TABLE_NAMES."""
    problems: list[str] = []
    creators: dict[str, list[str]] = {}
    for db_name, sql in ddl.items():
        for m in _CREATE_RE.finditer(_strip_sql_comments(sql)):
            creators.setdefault(m.group("name"), []).append(db_name)
    for name, dbs in sorted(creators.items()):
        if len(dbs) < 2:
            continue
        allowed = SHARED_TABLE_NAMES.get(name)
        if allowed is not None and frozenset(dbs) == allowed:
            continue
        problems.append(
            f"[table-name-overlap] {name!r} is created in "
            + ", ".join(f"{d}.sqlite" for d in sorted(dbs))
        )
    return problems

# run_checks() (:383-390) becomes:
    ddl = _schema_ddl()
    return (
        check_table_ownership(ddl)
        + check_db_paths()
        + check_vec_loading()
        + check_cross_db_access()
        + check_table_name_overlaps(ddl)
    )
```

### Details

- `mdq_data.get("db_path")` reads the parsed table's own key, so the nested `[dedup].db_path`
  (`config/mdq_mcp_server.toml:80`) can never satisfy the MDQ read; a missing or non-string value leaves
  `paths["mdq"]` empty and the fallback loop (`:275-283`) reports it.
- A configured MDQ path participates in the existing distinctness comparison (`:284-291`) with the other
  five paths, and the existing generic naming scan (`:292-307`) keeps evaluating the flattened `[dedup]`
  leaf against the `mcp_dedup` registration unchanged.
- `frozenset(dbs) == allowed` means three stores sharing one name is a finding, and a pair that is not the
  allowlisted pair for that name is a finding.
- The `mcp_dedup` docstring wording ("disposable mcp_dedup store") stays; only the store count and the
  check list change. `main()`'s argparse description reads the docstring's first block (`:395`), so the
  CLI `--help` text changes with it; procedure 08 keeps `tools/TOOL_DESCRIPTIONS.md` aligned.
- `check_table_ownership()`'s reverse-owner lookups (`:186`, `:198`) keep `next(...)` first-match
  behaviour now that `documents`, `chunks`, and `chunks_fts` appear in two inventories; the overlap check
  is the rule that names both stores, and the existing `tests/tools/test_check_db_separation.py:22-26`
  message expectation (`belongs to workflow.sqlite`) is unaffected.

## Compatibility considerations

- Procedure 02 adds the fixtures that drive these extensions; the five names procedure 04 cites in the
  matrix row must match the names 02 creates exactly, or `tools/check_adr_invariant_matrix.py:243-278`
  reports a non-resolving citation.
- Procedure 08 rewrites the `tools/TOOL_DESCRIPTIONS.md:178` row, which today says "ADR-008 SQLite 4DB
  separation". `tools/check_tool_descriptions_sync.py:138-142` only verifies that the tool and its row
  exist in both directions, so the wording change is a documentation-consistency requirement (`AC-10`),
  not a gate dependency.
- The existing five-store behaviour must not change (`Plan Out-of-Scope`): `test_live_repository_has_no_violations`
  (`tests/tools/test_check_db_separation.py:18-19`) pins `run_checks() == []` and must stay green, and
  `tests/tools/test_check_db_separation.py:157` pins `len(problems) == 2` for the four platform aliases.
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:454` names `scripts/mcp_servers/mdq/db_schema.py`
  as the MDQ schema module. That line is inside `## Implementation References`, where a changed list item
  is an `ERROR` (`tools/check_adr_preservation.py:147-153`); this Plan does not edit it (Plan UNK-04 is the
  maintainer decision).

## Security considerations

The change widens a static security gate: after it lands, a `FROM mdq.chunks` SQL string or an
`ATTACH DATABASE '<mdq path>' AS …` in `scripts/` fails the CI `lint` job instead of passing silently, and
a store reusing another store's table name outside the recorded allowlist is reported.

## Rollback considerations

`N/A: revert the commit`, which removes the `mdq` registration, the alias, the allowlist, and the overlap
check together with the fixtures (procedure 02) and the evidence rows (procedures 03, 04, 07, 08).

## Validation plan

1. `uv run python tools/check_db_separation.py` -> exit 0, "No violations found", with `mdq` registered
   (AC-1).
2. `uv run pytest tests/tools/test_check_db_separation.py -q` -> all pass, including procedure 02's eight
   new fixtures (AC-2 to AC-5, AC-6).
3. Prove each new assertion can fail: remove one extension at a time (the `mdq` inventory entry, the MDQ
   path block, the `mdq` alias, the overlap check), record the failing pytest run, restore the file, and
   record the removal used (AC-6, Plan Phase 1).
4. `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
   -> exit 0 (AC-8).
5. `uv run pytest tests/ -q` -> no regression in the five existing store findings (AC-2).

## Completion criteria

- `TABLE_OWNERSHIP["mdq"]` equals `{documents, chunks, chunks_fts, index_state}` and `_schema_ddl()`
  returns the `mdq` key sourced from `scripts/shared/mdq_schema.py:113` (AC-1).
- A duplicated, misnamed, or absent MDQ `db_path`, a `FROM mdq.` SQL string, an `ATTACH` of the MDQ file,
  and a cross-store foreign key into `index_state` each produce a finding of the intended category
  (AC-2, AC-3, AC-4).
- The live repository produces no `[table-name-overlap]` finding, and a name shared outside
  `SHARED_TABLE_NAMES` (new) does (AC-5).
- `run_checks()` still returns `[]` on the repository as it stands.

## Out of Scope

- The fixtures themselves (procedure 02) and the evidence rows in the ADR, index, manifest, and
  tool-description file (procedures 03, 04, 07, 08).
- Adding the `mcp_dedup.` alias to `_QUALIFIED_RE` and the `Partial` to `Confirmed` promotion decision
  (Plan UNK-01); any Gate value change (Plan UNK-02); the ADR store-table Verification cells (Plan UNK-03).
- Any change to `scripts/` production code, the MDQ schema, or the MDQ database location.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `mdq` inventory and DDL entries, the alias, the path block, the allowlist, and the overlap check | Completed | 2026-11-30 | 2026-11-30 | REQ-001 to REQ-005 |
| 2 | Prove each new fixture fails when its extension is removed, with procedure 02 | Completed | 2026-11-30 | 2026-11-30 | AC-6; executed in the procedure 02 cycle. Removal matrix recorded in that document's Assumptions: each of the six extensions produced a failing fixture (or fixtures) and the module was restored to 22 green after each removal |
| 3 | Run the checker, targeted pytest, and the `tools/` module-size gate | Completed | 2026-11-30 | 2026-11-30 | Changed files: `tools/check_db_separation.py`. Checker exit 0, 14 existing tests green, size gate OK. End-of-batch run 2026-11-30: 17101 passed, 6 skipped, 17 failed; the 17 failing node ids reproduce identically at base `eb8797995` in a pristine worktree and none names a module this procedure touched, so they are recorded as pre-existing (AC-2) |
| 4 | Confirm the six-store docstring wording handed to procedure 08 | Completed | 2026-11-30 | 2026-11-30 | Title now "SQLite six-store separation boundaries"; scope sentence names the six stores |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| UNK-04 maintainer reading of the `cmd_session.py` RAG-maintenance ownership boundary | 1 | Follow-up task | Open | Maintainer | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` (MDQ inventory and DDL source, MDQ path verification, `ATTACH` and schema-qualified access, cross-store foreign keys, shared-name allowlist)
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `tools/check_db_separation.py`
