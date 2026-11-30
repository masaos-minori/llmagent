## Goal

Update the `check_db_separation.py` row of the `tools/TOOL_DESCRIPTIONS.md` index so its Purpose column states the
six-store scope and the table-name-overlap check procedure 01 adds (`REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 01, 03, 04, 05, 06, 07. The row describes what the checker enforces, so
it can only be written after procedure 01's extensions exist. One row, one line, no other row changes.

## Assumptions

- Re-verified 2026-11-30 at `eb8797995` after procedure 01 was applied: the row is at
  `tools/TOOL_DESCRIPTIONS.md:179` (not `:178`: sibling Plans added one row above it) and its Purpose cell is the
  "SQLite 4DB separation" text the Before block shows; neighbors are `check_chunks_fts_invariant.py` at `:178` and
  `check_db_config_call_sites.py` at `:180`. The file is 153963 B before the change and 154064 B after, and the
  only `4DB` occurrence in the file is this row. `tools/detect_stale_references.py` reported "Procedure is not
  stale — all referenced constructs found."
- Written wording deviates from the Method After block in two places, recorded here: the row keeps the word
  `SQLite` to match the docstring title procedure 01 wrote at `tools/check_db_separation.py:2` ("Verify the
  ADR-008 SQLite six-store separation boundaries"), and it says "distinct file paths named after each of the six
  stores" instead of "store-name matching for all six stores", which is the wording `check_db_paths()` actually
  enforces. The `SHARED_TABLE_NAMES` naming and the exit-code clause are as the Method block states.
- Claim-by-claim match against `run_checks()` (`tools/check_db_separation.py:440-449`): table ownership per store
  and cross-store `REFERENCES` -> `check_table_ownership(ddl)`; distinct file paths named after each store ->
  `check_db_paths()`; sqlite-vec scope -> `check_vec_loading()`; `ATTACH`/schema-qualified access in `scripts/` SQL
  strings -> `check_cross_db_access()`; shared table names against `SHARED_TABLE_NAMES` ->
  `check_table_name_overlaps(ddl)`.
- Line citations as generated: the row is
  `tools/TOOL_DESCRIPTIONS.md:178` in the `## Index` table (`:61`), whose header is
  `| File | Category | Purpose |` at `:63-64`. The neighbors are `check_chunks_fts_invariant.py` at `:177` and
  `check_db_config_call_sites.py` at `:179`; the row's File cell is
  the bare backticked name `` `check_db_separation.py` `` and its Category cell is `Consistency checker`.
- The current Purpose cell is: `Verify the ADR-008 SQLite 4DB separation: table ownership per database, cross-DB
  `REFERENCES`, distinct DB file paths, sqlite-vec scope, and `ATTACH`/schema-qualified access in `scripts/` SQL
  strings (exit code 1 on violation)`. The same wording also appears in `tools/check_db_separation.py:2`, which
  procedure 01 rewrites, and in five places outside this Plan's frozen target rows (searched 2026-11-30 at HEAD
  `4839a4bd2`): `.github/workflows/ci.yml:32`, `rules/tool-gates.md:20`,
  `skills/python-lint-typecheck/workflow.md:58` and `:288`, `skills/deploy/workflow.md:29`, and
  `skills/python-code-review/workflow.md:127`.
- The only machine gate on this file is `tools/check_tool_descriptions_sync.py`: `_BACKTICKED_PY_RE` (`:36`)
  collects the backticked bare `.py` names, `_documented_tool_files()` (`:67-69`) compares them against
  `_live_tool_files()` (`:63-64`), and `find_dangling_config_references()` (`:72-87`) checks that every
  `tools/<name>.py` reference in `_CONFIG_GLOBS` (`:40`, `.github/workflows/*.yml`, `.pre-commit-config.yaml`,
  `tox.ini`) has a documented row (`_CONFIG_TOOL_REF_RE` `:39`). The Purpose text is not parsed by any checker.
- The file is 135705 B at `db652d4d4`, 140919 B at HEAD `4839a4bd2`, 147241 B at HEAD `919a37684`, and 151299 B at HEAD `bc57bc48a`, and is not size-gated: it is not under `docs/`, so `tools/check_docs_structure.py` never
  collects it (`docs/**/*.md` glob default, `:442`), and it has no key in `tools/_docs_size_exceptions.py`.
- `check_db_separation.py` remains invoked by the CI `lint` job and the deploy pre-deploy check, and it still
  exits 1 on a violation, so the row's "(exit code 1 on violation)" clause stays accurate.

## Design decisions

- Rewrite only the Purpose cell and keep the File and Category cells byte-identical: the bare backticked name is
  what `_BACKTICKED_PY_RE` (`tools/check_tool_descriptions_sync.py:36`) matches, and `Consistency checker` is the
  category the sibling checker rows `:176-181` use.
- State the enforcement the checker actually performs after procedure 01, naming the six stores, the distinct-path
  and naming checks, and the shared-table-name allowlist, rather than keeping the four-database framing: the row
  is how a maintainer decides what a checker guarantees, and a stale scope claim here invites a reviewer to assume
  `mdq.sqlite` is unguarded.
- Name the allowlist by its constant (`SHARED_TABLE_NAMES`) so the row points at the code a reviewer must read to
  judge a new shared table, matching procedure 01's `SHARED_TABLE_NAMES` and `check_table_name_overlaps()`.
- Keep one row on one line and keep the sentence shape the neighbouring rows use (a verb phrase, a colon, a comma
  list, then the exit-code clause).

## Alternatives considered

- Leave the row unchanged: rejected, `REQ-008` names this row explicitly, and the "4DB" scope becomes false the
  moment procedure 01 registers `mdq` (`AC-8`).
- Add a second row for the new overlap check: rejected, one tool is one row in this index, and the sync checker
  maps rows to live tool files, so a second row would name a file that does not exist.
- Document the invocation sites (CI `lint` job, pre-deploy check) in this row: rejected, `docs/10_adr/
  adr_02_05_008_db-six-sqlite-store-separation.md` already records them, and procedure 03 keeps that record
  current.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. Replace the Purpose cell of the single physical line at `:178` with the After text in the Method block.
2. Leave the File cell (`` `check_db_separation.py` ``) and the Category cell (`Consistency checker`) byte-
   identical.
3. Leave every other row of the `## Index` table byte-identical, including the neighbouring checker rows at
   `:177` and `:179`.

### Method

```text
# Row :178. Before:
| `check_db_separation.py` | Consistency checker | Verify the ADR-008 SQLite 4DB separation: table ownership
  per database, cross-DB `REFERENCES`, distinct DB file paths, sqlite-vec scope, and `ATTACH`/schema-qualified
  access in `scripts/` SQL strings (exit code 1 on violation) |
# After (one physical line in the file):
| `check_db_separation.py` | Consistency checker | Verify the ADR-008 six-store separation: table ownership per
  store, cross-store `REFERENCES`, distinct file paths and store-name matching for all six stores, shared table
  names against the `SHARED_TABLE_NAMES` allowlist, sqlite-vec scope, and `ATTACH`/schema-qualified access in
  `scripts/` SQL strings (exit code 1 on violation) |
```

### Details

- Keep the File cell's bare name: `tools/check_tool_descriptions_sync.py:36` matches `` `name.py` `` and compares
  it against live tool files, so adding a `tools/` prefix would break the symmetry check.
- Do not add pipe characters outside the row's three cell separators: the table is a GitHub-flavoured Markdown
  table, and an unescaped pipe would split the row into four cells.
- The `Consistency checker` category is a label only; no checker reads it, but the neighbouring rows (`:176-181`)
  use the same label for the same kind of tool, so changing it here would be an unexplained inconsistency.

## Compatibility considerations

- Procedure 01 must land in the same commit: this row describes the six-store behaviour and the allowlist that
  procedure 01 adds. Writing this row without procedure 01 would document enforcement that does not exist.
- `tools/check_db_separation.py` is cited in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` and
  `docs/10_adr/adr_01_index.md`; those rows are procedures 03 and 04. `tools/TOOL_DESCRIPTIONS.md` is not a
  `docs/` file, so the docs-size ceilings and the ADR preservation gates do not apply to it.
- If procedure 01 renames the allowlist constant, this row's wording must follow the code, not the other way
  round.

## Security considerations

`N/A: descriptive index row. Its value is accurate scope: a checker described as covering four databases when it
covers six invites the opposite mistake, and INV-19's enforcement boundary is what a reviewer needs to see here.`

## Rollback considerations

`N/A: revert the commit`, which restores the "4DB" description together with the checker extensions that made it
inaccurate.

## Validation plan

1. `uv run python tools/check_tool_descriptions_sync.py` -> exit 0: the row's bare name still maps to the live
   tool file and no configuration reference becomes dangling (`AC-8`).
2. `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q` -> exit 0.
3. `git diff -- tools/TOOL_DESCRIPTIONS.md` review: only `:178` changed.
4. Read the rewritten row against procedure 01's `run_checks()` (`tools/check_db_separation.py:383-390`) and
   confirm every claim in the Purpose cell corresponds to a check that runs.

## Completion criteria

- The row's Purpose cell states the six-store scope, the store-path naming check, and the
  `SHARED_TABLE_NAMES` allowlist, and no longer says "4DB".
- The File and Category cells are unchanged, and the file's other rows are byte-identical.
- `tools/check_tool_descriptions_sync.py` exits 0.

## Out of Scope

- The checker implementation and its fixtures (procedures 01 and 02).
- The ADR body row, the matrix row, the manifest entry, the CI pin, and the size ceilings (procedures 03, 04, 07,
  06, 05).
- Any other row of the `## Index` table, and any change to `tools/check_tool_descriptions_sync.py`.
- The `SQLite 4DB separation` wording in `.github/workflows/ci.yml`, `rules/tool-gates.md`, and the
  `skills/**/workflow.md` gate rows: outside this Plan's frozen target rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Purpose cell of the row at `:178` | Completed | 2026-11-30 | 2026-11-30 | REQ-008; rewrote the Purpose cell of the row at `:179` |
| 2 | Verify the File and Category cells are unchanged | Completed | 2026-11-30 | 2026-11-30 | `git diff` shows 1 insertion / 1 deletion on one line; File cell `` `check_db_separation.py` `` and Category cell `Consistency checker` byte-identical, neighbors `:178` and `:180` untouched |
| 3 | Run the tool-description sync gate | Completed | 2026-11-30 | 2026-11-30 | AC-8; `check_tool_descriptions_sync.py` "No issues found" exit 0, `tests/tools/test_check_tool_descriptions_sync.py` 8 passed. Claims verified against `run_checks()` (`:440-449`). Changed files: `tools/TOOL_DESCRIPTIONS.md` |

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
- **Requirement ID**: `REQ-008` (existing gates continue to pass after the extension)
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
