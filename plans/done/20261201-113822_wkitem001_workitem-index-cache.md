## Goal
- Make `tools/view_workitem.py list` and `trace` fast on the whole `issues/`, `plans/`, and `implementations/` tree, including every `done/` directory, by caching each file's parsed `Item` keyed by relative path, modification time, and size, so that only new or changed files are parsed on a call, with output identical to an uncached run.

## Priority
Medium

## Scope
- **In-Scope**: a new helper module that loads and saves the cache atomically with a schema key; the use of that cache inside `collect()` of `tools/view_workitem.py`; a `--no-cache` option for `list` and `trace`; tests for the helper and for the viewer; the `tools/TOOL_DESCRIPTIONS.md` rows; recorded before and after timings and an equality check on the live tree.
- **Out-of-Scope**: new filters, new output fields, or merging commands (the viewer features landed with the closed issues "workitem-viewer-filters" and "retire-stage-list-show"); caching for any tool other than `view_workitem.py`; a persistent search index over body text; any change to how work item files are written or archived; speeding up `--grep`, which reads file text.
- **Dependencies**: N/A: none. The two sibling issues that touched the same read path (wkitem002 and wkitem003) are closed and landed first, so the `Item` fields the cache stores are final for now and the schema key (REQ-004) covers any later field.

## Background
`view_workitem.py list --dir all` is the supported way to search open and archived work items together (the sibling-issue check of `skills/issue-creator/workflow.md` and the duplicate-Plan check of `skills/issue-to-plan/workflow.md` use it). `collect()` reads and parses every work item file on every call, then the filters and `--grep` run on the result. `trace` also calls `collect()` over every directory to resolve one lineage.

Evidence (Operationally observed, measured 2026-12-01 on the current tree of 16239 files, of which about 16200 are in `done/`): `list --dir all --format json` takes about 6.0 s and writes about 10 MB; `trace` takes about 5.5 s; `list --dir open` takes about 0.14 s. A breakdown in one process: `stat` of every file 0.06 s, reading every file 1.0 s, `collect()` (read plus parse) 5.6 s, so parsing is about 4.6 s; serializing all items to JSON takes 0.13 s and loading them back and rebuilding `Item` objects 0.16 s, and the rebuilt items equal the parsed ones. So a warm run is expected to cost about 0.3 s instead of 6 s.

Corrected understanding from Step 2: the Issue was written before the viewer gained `release_unit`, `order`, and multi-section `show`; `Item` now has twelve fields including `release_unit`, and `collect()` is called only by `cmd_list` and `cmd_trace` inside `tools/view_workitem.py` (no other module and no test calls it directly). `view_workitem.py` is 22774 B against the 24576 B module size gate, so the cache logic cannot grow it much: the Issue's conditional "put the cache in a separate `tools/_workitem_*.py` helper" is now required, and the Issue's `.gitignore` row is not needed because `.gitignore` already ignores `.cache` (`git check-ignore` confirms `.cache/workitem_index.json` is ignored).

## Problem
Every search pays the full parse cost of the archive although almost none of it changed since the previous call. The cost recurs in each workflow step that runs the sibling check or a lineage lookup and grows with the archive.

## Reason for Change
The cost is paid on every issue, plan, and procedure workflow run and grows monotonically. It is not correctness-critical, so the priority stays Medium.

## Implementation Intent
- Keep the cache an internal optimization of the existing `collect()` path. No new command, no change to any output format or exit code.
- Put the cache storage in a new helper module (`tools/_workitem_index_cache.py`) that knows nothing about `Item`: it stores opaque JSON entries keyed by relative path with a stat key, under a schema string, and returns an empty cache when the file is missing, unreadable, corrupt, or from another schema. `collect()` owns turning an `Item` into an entry and back.
- Key each entry by relative path, `mtime_ns`, and size. Re-parse only files whose key differs; keep entries of directories the call did not scan; drop entries of files that no longer exist inside a directory the call did scan (archival moves a file from `<kind>/` to `<kind>/done/`).
- Store the cache outside git tracking at `<root>/.cache/workitem_index.json` (already ignored) and treat it as disposable. Write it atomically with `tools/_atomic_write.py`, and only when an entry changed.
- Derive the schema string from the `Item` field names and from the size and modification time of the parser modules, so a new field or an edit to a parser invalidates old caches without a manual version bump.
- Add `--no-cache` to `list` and `trace`: it neither reads nor writes the cache.

## Requirements
- `REQ-001`: A new helper module MUST load and save the cache: `load` returns the entries for a given schema string and returns an empty result, without raising, when the file is missing, unreadable, not valid JSON, not the expected shape, or written for another schema; `save` writes atomically through `tools/_atomic_write.py` and swallows an `OSError` (an unwritable location is not an error). The module MUST NOT import `Item`, `tools/view_workitem.py`, or any other tool.
- `REQ-002`: `collect()` MUST use the cache: an entry is reused only when path, `mtime_ns`, and size equal the file's; a missing or changed file is parsed; entries of directories not scanned by the call are kept; entries of vanished files in a scanned directory are dropped; the cache is written only when it changed; and the returned items MUST equal those of an uncached call.
- `REQ-003`: `list` and `trace` MUST accept `--no-cache`, which makes `collect()` neither read nor write the cache.
- `REQ-004`: The schema string MUST be derived from the `Item` field names and from the size and modification time of `tools/view_workitem.py`, `tools/_workitem_markdown.py`, `tools/_workitem_fields.py`, and `tools/_workitem_status_table.py`, so that adding a field or editing a parser rebuilds the cache.
- `REQ-005`: Tests MUST cover the helper (round trip, missing, corrupt, wrong shape, other schema, unwritable location) and the viewer (cold equals uncached; a modified file is re-parsed; an added file appears; a removed or archived file disappears; a call over one directory keeps the other directory's entries; a corrupt cache and a schema change rebuild silently; `--no-cache` ignores and does not write; the only file written is `<root>/.cache/workitem_index.json`).
- `REQ-006`: `tools/TOOL_DESCRIPTIONS.md` MUST describe the cache (location, key, schema, `--no-cache`) in the `view_workitem.py` rows and add a `Shared base` row for the helper module, and `tools/check_tool_descriptions_sync.py` MUST pass.
- `REQ-007`: Before and after timings of `list --dir all --format json` and of `trace` on the live tree MUST be recorded, and the outputs with and without the cache MUST be compared for `list --dir all --format json` and for `trace` of one issue, one plan, and one procedure.
- `REQ-008`: The text and JSON output and the exit codes of every existing viewer command MUST stay unchanged; the viewer MUST stay read-only with respect to work item files, with the cache file as its only write; and `tools/view_workitem.py` MUST stay under the 24576 B module size gate.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_index_cache.py` | create: the cache storage helper (load with schema check, atomic save, tolerant of every failure) | New file. The viewer is 22774 B against the 24576 B gate, so the storage logic cannot live in it, and keeping it free of `Item` keeps it testable alone. | REQ-001, REQ-004; AC-01, AC-04 | `tools/_atomic_write.py` provides `atomic_write_text`; `tools/view_workitem.py` is 22774 B (`wc -c`); `orjson` is the repository JSON library (`rules/coding.md`); the in-process measurement showed JSON dump 0.13 s and load plus rebuild 0.16 s for 16239 items (checked in Step 3) | `tests/tools/test_workitem_index_cache.py` | Verified |
| `tests/tools/test_workitem_index_cache.py` | create: unit tests of the helper | New file, companion test of the helper row. | REQ-001, REQ-005; AC-01, AC-05 | Existing tool tests build files under `tmp_path` (for example `tests/tools/test_workitem_plan_order.py`); no test of a cache exists (checked in Step 3) | `tests/tools/test_workitem_index_cache.py` | Verified |
| `tools/view_workitem.py` | modify: `collect()` reads and writes the cache; `--no-cache` on `list` and `trace`; the schema string; `Item` to and from an entry | The cache is applied where every item is parsed. | REQ-002, REQ-003, REQ-004, REQ-008; AC-02, AC-03, AC-04, AC-08 | `collect()` calls `read_item` for every file of every kind and directory and is called only by `cmd_list` and `cmd_trace`; `Item` is a frozen dataclass of twelve fields with a tuple `targets`; `read_item` is the parser; `tools/scan_change_consumers.py --seed collect` finds no consumer outside the module (checked in Step 3) | `tests/tools/test_view_workitem.py` | Verified |
| `tests/tools/test_view_workitem.py` | modify: tests of the cache behavior and `--no-cache`; the two read-only-tree tests ignore the cache file | The viewer now writes `<root>/.cache/workitem_index.json`, which `test_the_viewer_never_modifies_the_tree` and `test_the_new_commands_never_modify_the_tree` flag through `_snapshot`. | REQ-002, REQ-003, REQ-005, REQ-008; AC-02, AC-03, AC-05, AC-08 | `_snapshot` hashes every file under the tree root; both read-only tests call `list`, `show`, and `order` through `vw.main` with a `tmp_path` root; fixtures `repo` and `order_repo` exist (checked in Step 3) | `tests/tools/test_view_workitem.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | modify: the two `view_workitem.py` rows and a new `Shared base` row for the helper | Tool inventory must match `tools/` (`check_tool_descriptions_sync.py`). | REQ-006; AC-06 | The index row and the detail row of `view_workitem.py` and the `Shared base` rows of `_workitem_*.py` modules exist; the file is not covered by the skill size gate (checked in Step 3) | N/A: documentation; verified by `tools/check_tool_descriptions_sync.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_atomic_write.py` | Its `atomic_write_text` is the atomic write the helper uses | `tools/_workitem_index_cache.py`, REQ-001 |
| `tools/_workitem_markdown.py` | One of the parser modules whose size and modification time enter the schema string | `tools/view_workitem.py`, REQ-004 |
| `tools/_workitem_fields.py` | One of the parser modules whose size and modification time enter the schema string | `tools/view_workitem.py`, REQ-004 |
| `tools/_workitem_status_table.py` | One of the parser modules whose size and modification time enter the schema string | `tools/view_workitem.py`, REQ-004 |
| `tools/_workitem_trace.py` | Consumes `Item` objects through `build_lineage`; it must keep working with items rebuilt from the cache | `tools/view_workitem.py`, REQ-002 |
| `tools/check_tool_descriptions_sync.py` | The checker that fails when `tools/` and `tools/TOOL_DESCRIPTIONS.md` drift | `tools/TOOL_DESCRIPTIONS.md`, REQ-006 |

## Acceptance Criteria
- `AC-01` (REQ-001): The helper module imports no tool and no `Item`; its tests show an empty result for a missing, corrupt, wrong-shape, or other-schema file and no exception for an unwritable location.
- `AC-02` (REQ-002): On a fixture tree, an uncached call, a cold cached call, and a warm cached call return equal items; a modified file is re-parsed, an added file appears, a removed or archived file disappears, and a call over one directory keeps the other directory's entries; the cache file is written only when an entry changed.
- `AC-03` (REQ-003): With `--no-cache`, `list` and `trace` produce the same output and write no cache file, and an existing cache file is not read.
- `AC-04` (REQ-004): Changing an `Item` field set or the size or modification time of a parser module changes the schema string, and a cache written under the old string is rebuilt silently.
- `AC-05` (REQ-005): The tests listed under Tests exist and pass, and the two read-only-tree tests still assert that no work item file changed.
- `AC-06` (REQ-006): `uv run python tools/check_tool_descriptions_sync.py` passes and the three places describe the cache, its location, the key, the schema, and `--no-cache`.
- `AC-07` (REQ-007): On the live tree, the warm `list --dir all --format json` is at least three times faster than the cold run; the before and after times are recorded in the implementing change; and the output with the cache equals the output with `--no-cache` for `list --dir all --format json` and for `trace` of one issue, one plan, and one procedure.
- `AC-08` (REQ-008): The existing viewer tests pass unchanged except the two read-only-tree tests, which differ only by ignoring `.cache`; `git status` is clean after a run (the cache file is ignored); `tools/view_workitem.py` is under 24576 B; ruff, mypy, and bandit pass for the changed files.

## Tests
- Helper (`REQ-001`, `REQ-005`): round trip of entries; missing file; invalid JSON; valid JSON of the wrong shape; entries under another schema; an unwritable directory (a path whose parent is a file) gives no exception; the written file is the whole expected JSON (atomic).
- Viewer cache (`REQ-002`, `REQ-005`): cold equals uncached; warm equals cold and parses nothing (count `read_item` calls through monkeypatch); modify, add, remove, and archive a file; a call over `--dir open` keeps the `done/` entries; a corrupt cache file and a changed schema string rebuild silently.
- `--no-cache` (`REQ-003`): no read (a poisoned cache entry is ignored) and no write.
- Read-only guarantee (`REQ-008`): the only file written under the root is `.cache/workitem_index.json`; both read-only-tree tests ignore `.cache`.
- Live tree (`REQ-007`): the timings and equality checks of `AC-07`, run manually and recorded.

## Documentation Impact
N/A: no `docs/*.md` change is required. The tool documentation is `tools/TOOL_DESCRIPTIONS.md` (REQ-006).

## Assumptions
- Modification time plus size is an acceptable staleness key because `--no-cache` exists; a content hash is not required. A file edited without changing its size inside the filesystem's `mtime_ns` resolution could be missed, which `--no-cache` resolves.
- The schema string includes the size and modification time of the four parser modules, so an edit to a parser invalidates the cache; a `git checkout` that touches them causes one rebuild at most.
- The cache holds every kind and directory the calls have seen (about 10 MB of JSON for the current tree); loading it costs about 0.16 s, which is small against the 6 s saved.
- The cache is written under `<root>/.cache/`, so a `--root` tree in a test gets its own cache; the `.cache` directory is already ignored by `.gitignore` (confirmed with `git check-ignore`).
- Several sessions sharing one checkout may write the cache at the same time: each write is an atomic replace, so the file is always complete and the last writer wins; a lost update only means one later re-parse.
- `--no-cache` is added to `list` and `trace` only, because `collect()` is called only by those two commands; `order` and `show` do not use it.
- Overlap judgment (Step 8b, `uv run python tools/check_plan_target_overlaps.py` at HEAD `977674f92`): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the Frozen Plan adrr012 (its two `check_adr_preservation.py` rows). The designs are compatible: this Plan edits different rows (the two `view_workitem.py` rows and one new `Shared base` row), anchored by tool name and not by line number. No other target file of this Plan is shared with another Frozen Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/view_workitem.py` stays under the 24576 B module size gate after the cache wiring | The final size is known only after implementation (22774 B now; the wiring is estimated at under 1 KB) | Measure with `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; if it would pass the gate, move the `Item`-to-entry conversion into the helper or a further `tools/_workitem_*.py` module and amend the Plan with a Fallout row | False |
| UNK-02 | Whether a warm run reaches the expected speed-up on the live tree | The estimate (about 0.3 s against 6 s) comes from in-process timings, not from a cached run of the tool | `AC-07` measures it; if the warm run is not at least three times faster, report the measured numbers and stop before archiving rather than adjusting the criterion | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_index_cache.py` | Create | Low: imported only by `tools/view_workitem.py` | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_workitem_index_cache.py` | Create | Low: test only | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tools/view_workitem.py` | Modify | Medium: its text output is read by skill workflows (`skills/issue-creator/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`); no module imports `collect` | 5 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_view_workitem.py` | Modify | Low: test only | 4 | High (single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: read by `tools/find_tool.py` and `tools/check_tool_descriptions_sync.py` | 114 | High (single author) | not applicable (rsynced) |

## Design
- **Entry and key**: the cache file is one JSON object `{"schema": <string>, "entries": {<relative path>: {"mtime_ns": N, "size": N, "item": {...}}}}`. The `item` is the dictionary form of `Item` (the form `list --format json` already prints); `collect()` rebuilds `Item` with the `targets` list turned back into a tuple. The helper treats `item` as opaque JSON.
- **Collect flow**: load the cache for the schema string unless `--no-cache`; for each scanned folder list the files, take `stat`, reuse the entry on an equal key, else call `read_item`; keep the entries of folders not scanned; drop entries under scanned folders that no longer exist; save only when something was parsed or dropped; return the items sorted by path as before.
- **Schema string**: a short hash over the `Item` field names and the size and modification time of the four parser modules, computed once per call.
- **Failure behavior**: every cache failure degrades to a full parse: missing, unreadable, corrupt, wrong shape, wrong schema, unwritable. None is an error and none changes the output.
- **Read-only guarantee**: the only write is the cache file; tests of the "never modifies the tree" kind ignore the `.cache` directory.
- **Consumer scan** (`scan_change_consumers.py --seed collect`): the only callers are `cmd_list` and `cmd_trace` in `tools/view_workitem.py`; `Item` is consumed by `tools/_workitem_trace.py` through its `WorkItem` protocol, which a rebuilt `Item` satisfies. Other modules: `not affected`.
- **Predictable fallout check**: module size — `tools/view_workitem.py` 22774 B against the 24576 B gate (UNK-01), the new helper is small; pinned counts — no test pins the number of files under `tools/` or the viewer's flag set; tool inventory — the new `tools/_workitem_index_cache.py` needs its `tools/TOOL_DESCRIPTIONS.md` row (row 5); skill size and generated blocks — `not affected: no covered instruction file and no generated-reference domain changes`.
- **Path classification**: Path B (more than 3 target files and a new module). Architecture: `tools/` is outside the `scripts/` import-linter contracts. Dependency graph: see Affected areas. Operational dependencies: none (no network, DB, or port).
- **Validation quality baseline** (before any change): `radon cc` grades of `tools/view_workitem.py` — worst function `cmd_list` `C (17)`, then `_keep` and `read_item` `B`; `vulture scripts/` and `bandit -r scripts/` findings are pre-existing and unrelated (no row is under `scripts/`). `diff-cover` measures `scripts/` only, so changed-line coverage is vacuously met.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Create the cache helper and its tests**
   - [ ] Create the storage helper (REQ-001, REQ-004; `tools/_workitem_index_cache.py`)
   - [ ] Create its tests (REQ-001, REQ-005; `tests/tools/test_workitem_index_cache.py`)
2. **Phase 2: Use the cache in the viewer**
   - [ ] Wire the cache into `collect()`, add `--no-cache`, and derive the schema string (REQ-002, REQ-003, REQ-004, REQ-008; `tools/view_workitem.py`)
   - [ ] Add the cache and `--no-cache` tests and make the read-only-tree tests ignore `.cache` (REQ-002, REQ-003, REQ-005, REQ-008; `tests/tools/test_view_workitem.py`)
3. **Phase 3: Documentation and live-tree measurement**
   - [ ] Describe the cache and the helper (REQ-006; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Measure the cold and warm timings and compare the outputs with and without the cache on the live tree, and record them in the implementing change (REQ-007; `tools/view_workitem.py`)
   - [ ] No deploy step: no file under `scripts/` or `config/` changes, so `skills/deploy/SKILL.md` is not involved.

### Release units
**Unit**: cache-in-viewer | **Phases**: 2 | **Reason**: once `tools/view_workitem.py` writes `<root>/.cache/workitem_index.json`, the two existing read-only-tree tests in `tests/tools/test_view_workitem.py` fail until they ignore the `.cache` directory, so the viewer procedure and its test procedure cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_workitem_index_cache.py` | Unit | `uv run pytest tests/tools/test_workitem_index_cache.py -v` | all cases pass |
| `tools/view_workitem.py` | Unit and live smoke | `uv run pytest tests/tools/test_view_workitem.py -v`; time `list --dir all --format json` cold and warm; compare with `--no-cache` | pass; warm at least 3x faster; outputs equal |
| All changed `tools/*.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit tools/<file>.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | clean, under the gate |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| Whole change | Gates | `uv run python tools/run_validation_gates.py`; `git status --short` after a viewer run | no `Fail` or `Blocked`; the cache file is not listed |

## Risks
- **Risk**: A stale cache hides a changed file or a changed parser and the viewer reports old facts (likelihood: low) → **Mitigation**: the key includes `mtime_ns` and size, the schema string includes the parser modules' size and modification time and the `Item` fields, and `--no-cache` exists; `AC-07` compares cached and uncached output on the live tree.
- **Risk**: A corrupt or partial cache file breaks the viewer (likelihood: low) → **Mitigation**: writes are atomic replaces, and every read failure degrades to a full parse (REQ-001, tested).
- **Risk**: The cache write changes the viewer's read-only behavior (likelihood: certain, by design) → **Mitigation**: the write is limited to the ignored cache file, and the read-only-tree tests are updated to ignore only `.cache`; a work item file is never written.
- **Risk**: `tools/view_workitem.py` exceeds the 24576 B module size gate (likelihood: low; blast radius: one tool) → **Mitigation**: UNK-01; the storage logic is already in the helper, and the conversion can move too.
- **Risk**: The speed-up is smaller than estimated (likelihood: low) → **Mitigation**: UNK-02; stop and report measured numbers rather than archiving on a failed criterion.
- **Risk**: Several sessions write the cache at once (likelihood: medium) → **Mitigation**: atomic replace keeps the file complete; a lost update costs one re-parse.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/_workitem_index_cache.py` and its tests | Completed | — | 20261201-120104 |  |
| 2 | Wire the cache into `tools/view_workitem.py`, add `--no-cache`, and test it | Completed | — | 20261201-120104 |  |
| 3 | Update `tools/TOOL_DESCRIPTIONS.md` and measure the cold and warm timings on the live tree | Completed | — | 20261201-120104 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-114143_01_tools__workitem_index_cache.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-114143_02_tests_tools_test_workitem_index_cache.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-114143_03_tools_view_workitem.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261201-114143_04_tests_tools_test_view_workitem.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-114143_05_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-090708_wkitem001_workitem-index-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-113822
- **Evidence revision**: 977674f92e2008a862d47b64a3476c80b86c9ad8
- **Related target files**: `tools/_workitem_index_cache.py`, `tests/tools/test_workitem_index_cache.py`, `tools/view_workitem.py`, `tests/tools/test_view_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Implementation Intent | `tools/_workitem_index_cache.py` | Phase 1 | AC-01 | Tests: helper | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_workitem_index_cache.py` | Phase 1 | AC-01 | Tests: helper | Explicit in issue |
| REQ-002 | Implementation Intent; `collect()` parses every file | `tools/view_workitem.py` | Phase 2 | AC-02 | Tests: viewer cache | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/tools/test_view_workitem.py` | Phase 2 | AC-02 | Tests: viewer cache | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; Required Changes | `tools/view_workitem.py` | Phase 2 | AC-03 | Tests: `--no-cache` | Explicit in issue |
| REQ-003 | Required Changes | `tests/tools/test_view_workitem.py` | Phase 2 | AC-03 | Tests: `--no-cache` | Explicit in issue |
| REQ-004 | Implementation Intent (schema version); `Item` has twelve fields | `tools/_workitem_index_cache.py` | Phase 1 | AC-04 | Tests: helper | Derived from confirmed evidence |
| REQ-004 | Implementation Intent | `tools/view_workitem.py` | Phase 2 | AC-04 | Tests: viewer cache | Derived from confirmed evidence |
| REQ-005 | Testing Expectations | `tests/tools/test_workitem_index_cache.py` | Phase 1 | AC-05 | Tests: helper | Explicit in issue |
| REQ-005 | Testing Expectations; read-only-tree tests | `tests/tools/test_view_workitem.py` | Phase 2 | AC-05 | Tests: read-only guarantee | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | Phase 3 | AC-06 | Validation plan: consistency | Explicit in issue |
| REQ-007 | Acceptance Criteria; Testing Expectations | `tools/view_workitem.py` | Phase 3 | AC-07 | Tests: live tree | Explicit in issue |
| REQ-008 | Constraints | `tools/view_workitem.py` | Phase 2 | AC-08 | Validation plan: static and gates | Explicit in issue |
| REQ-008 | Constraints | `tests/tools/test_view_workitem.py` | Phase 2 | AC-08 | Tests: read-only guarantee | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-114143 -->
