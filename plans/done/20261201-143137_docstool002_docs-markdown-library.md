## Goal
- Give the docs tools one `DocFile` record and one discovery function in `tools/_docs_markdown.py` by deleting the three local copies and switching every importer in the same change, and move the Front Matter parse of `tools/check_metadata_field_policy.py` onto the shared `split_front_matter`, with no change to the output or exit code of any tool.

## Priority
Medium

## Scope
- **In-Scope**: the shared `DocFile` and `discover_md_files` (`tools/_docs_markdown.py`); deleting the copies in `tools/_docs_consistency_lib.py`, `tools/_docs_content_policy_helpers.py`, and `tools/check_docs_quality.py`; switching the 10 tools and 9 test modules that import them; the Front Matter parse of `tools/check_metadata_field_policy.py` and its tests; the module size baseline where a tool grew; the `tools/TOOL_DESCRIPTIONS.md` rows.
- **Out-of-Scope**: merging checkers, changing any checker's rules, flags, exit codes, gate ids, or hook ids; `tools/check_adr_preservation.py` (its text-level Front Matter split and H2-only section map serve a normalized text comparison and fit neither shared function; the Plan adrr012 that last edited it has landed); `tools/check_docs_structure.py`, `tools/rename_doc.py`, `tools/manage_frontmatter.py`, and the two section parsers, which stay in place for the reasons under Design; `tools/_front_matter_schema.py`; any change to `docs/*.md` content; a compatibility re-export of the moved names.
- **Dependencies**: The shared module this Plan extends landed with the issue "docs-viewer-tool" (docstool001), which is closed, so nothing blocks this Plan. The Plan adrr012 edited `tools/check_adr_preservation.py` and has landed, so it no longer constrains this Plan; that file stays out of scope for the fit reasons above.

## Background
The docs tools each carry their own copy of the same basic reading steps (Explicit in code, checked in Step 3). `DocFile` is defined three times as the same frozen dataclass (`tools/_docs_consistency_lib.py`, with an unused line-count property; `tools/_docs_content_policy_helpers.py`; `tools/check_docs_quality.py`), and each module has its own recursive discovery function that differs only in the glob prefix. A shared module, `tools/_docs_markdown.py`, exists since docstool001 and already provides `split_front_matter`.

Corrected understanding from Step 2 (the Issue's claims verified against the tree):
- The Issue says three modules define the copies and does not count their importers. Ten tools (`tools/_known_deviation_identifiers.py`, `tools/_adr_decision_identifier_rules.py`, `tools/check_issue_inventory_conformance.py`, `tools/check_dependency_graph_cycles.py`, `tools/check_adr_structure.py`, `tools/check_known_deviation_sync.py`, `tools/check_needs_confirmation_inventory.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_consistency.py`, `tools/check_compat_shims.py`) and nine test modules import `DocFile` or the discovery function, so the switch touches about 30 files. Three of the test modules read the name through a tool module (an implicit re-export); one tool, `tools/check_issue_inventory_conformance.py`, imports with a bare `_docs_consistency_lib` path.
- A one-at-a-time migration is not possible for `DocFile`: a function typed with one `DocFile` class cannot be fed the other, so while two definitions coexist the importers do not type-check against each other. All importers must switch in one release unit, and no re-export may stay (`rules/coding.md`, `tools/check_compat_shims.py`).
- The Issue's order lists Front Matter splitters and section parsers after discovery. The evidence for them differs by tool, and only one Front Matter parser fits the shared function (see Design).
- Before any edit the live tree gives these results (exit code, output size): `tools/check_docs_quality.py` 0, 250 B; `tools/check_docs_consistency.py` for the eight domains 0, with one domain printing 201 B and the others 17 B; `tools/check_docs_content_policy.py` 0, 150 B, and exit 1 under `--strict`; `tools/check_issue_inventory_conformance.py` exits 1 with 200 B; `tools/check_metadata_field_policy.py` 0, 734 B; the remaining checkers print one 17 B line. Two tools already exit 1, so the characterization compares the exit code and the output, not "passes".
- All three discovery functions read each file as strict UTF-8, while the viewer's `read_doc` uses a replacing decode, so the shared `discover_md_files` keeps the strict read.

## Problem
A change to a document rule has to be made in several parsers that can drift apart, and the new shared module still sits next to three older copies of the reading steps.

## Reason for Change
The duplication raises the cost of every docs rule change and of every new docs tool. The checkers are fast and correct, so this is maintainability work, not a defect: Medium priority.

## Implementation Intent
- Add the one `DocFile` and `discover_md_files` to `tools/_docs_markdown.py`; delete the three copies; switch every importer in the same release unit, one file per procedure, with no alias and no re-export.
- Record the exit code and the output hash of every affected tool on the live tree before the first edit, and require the same values after each phase; the existing tests stay unchanged except import lines and the four removed tests.
- Migrate the Front Matter parse of `tools/check_metadata_field_policy.py` to `split_front_matter` in its own phase.
- Leave the other parsers in place and record why: they do not fit the shared functions without a behavior change.

## Requirements
- `REQ-001`: `tools/_docs_markdown.py` MUST define a frozen `DocFile` (fields `path`, `rel_path` relative to `docs/`, and `lines` as a list) and `discover_md_files(docs_dir, *, prefix="")` that returns the `*.md` files under `docs_dir` whose names start with `prefix`, recursively and sorted by path, each read as strict UTF-8 and split with `splitlines`, with the behavior of the three copies it replaces.
- `REQ-002`: `tools/_docs_consistency_lib.py`, `tools/_docs_content_policy_helpers.py`, and `tools/check_docs_quality.py` MUST NOT define `DocFile` or a discovery function after the change; the library imports the shared names for its own checks, the helpers module keeps the guard-comment predicates, and `discover_all_md_files` is gone.
- `REQ-003`: Every importer (10 tools and 9 test modules) MUST import `DocFile` and `discover_md_files` from `tools._docs_markdown` (the bare `_docs_markdown` form in `tools/check_issue_inventory_conformance.py`, matching its existing import), MUST NOT read them through the library or through another tool module, and MUST call `discover_md_files(docs_dir)` where it called `discover_all_md_files(docs_dir)`; no alias and no re-export remains.
- `REQ-004`: `tools/check_metadata_field_policy.py` MUST parse Front Matter with `split_front_matter` and MUST NOT keep `_extract_front_matter` or the `yaml` import; its findings MUST be identical for every input; the four tests of the removed private function MUST be deleted.
- `REQ-005`: Before the first edit the exit code and output hash of each affected tool on the live tree MUST be recorded; after each phase they MUST be equal; and the existing tests of the migrated tools MUST pass with only their import lines changed.
- `REQ-006`: `tools/TOOL_DESCRIPTIONS.md` MUST describe the shared `DocFile` and `discover_md_files` in the `_docs_markdown.py` row, and the rows and the sentence that name them in the library and helpers rows MUST be corrected; `tools/check_tool_descriptions_sync.py` MUST pass.
- `REQ-007`: A search of `tools/` and `tests/` MUST find exactly one definition of `DocFile` and one of `discover_md_files` and none of `discover_all_md_files`; `tools/check_module_size_tools_baseline.txt` MUST be updated where a baselined tool grew, so `tools/check_module_size.py` passes; and the implementing change MUST list each unmigrated parser with its reason.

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
| `tools/_docs_markdown.py` | modify: add the frozen `DocFile` record (path, rel_path relative to `docs/`, lines) and `discover_md_files(docs_dir, *, prefix="")` | The one home of the light document record and the recursive discovery that three modules define separately today. | REQ-001; AC-01 | `DocFile` is defined three times as the same frozen dataclass (`tools/_docs_consistency_lib.py` also has an unused line-count property); the three discovery functions differ only in the glob prefix and all read each file as strict UTF-8 (checked in Step 3) | `tests/tools/test_docs_markdown.py` | Verified |
| `tests/tools/test_docs_markdown.py` | modify: add tests of `DocFile` and `discover_md_files` | Pins the behavior the three copies share before they are removed. | REQ-001; AC-01 | The module holds the tests of the parsing functions created with the viewer; `discover_md_files` has none because it is new here (checked in Step 3) | `tests/tools/test_docs_markdown.py` | Verified |
| `tools/_docs_consistency_lib.py` | modify: delete `DocFile` and `discover_md_files`; import them from the shared module for its own checks | Remove one of the three copies; every consumer imports the names from the shared module instead. | REQ-002; AC-02 | `DocFile` and `discover_md_files` are defined here; the file's checks take `list[DocFile]` and call `discover_md_files(docs_dir, prefix="")` for the full listing; 9 tool modules and 5 test modules import the two names from here (checked in Step 3) | `tests/tools/test_check_agent_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_consistency_port.py` | Verified |
| `tools/_docs_content_policy_helpers.py` | modify: delete `DocFile` and `discover_all_md_files`; keep the guard-comment predicates | Remove the second copy. | REQ-002; AC-02 | The file is 1772 B: `DocFile`, `discover_all_md_files` (the same recursive scan without a prefix), and the guard predicates `_is_guard_start` and `_is_guard_end` that `tools/check_docs_content_policy.py` imports (checked in Step 3) | `tests/tools/test_check_docs_content_policy.py` | Verified |
| `tools/check_docs_quality.py` | modify: delete its local `DocFile` and `discover_md_files`; import them from the shared module | Remove the third copy. | REQ-002; AC-02 | `DocFile` and the prefix-less `discover_md_files` are defined here and used by 17 references in this file; the file is baselined at 34685 B in `tools/check_module_size_tools_baseline.txt` (checked in Step 3) | `tests/tools/test_check_docs_quality.py` | Verified |
| `tools/_known_deviation_identifiers.py` | modify: import `DocFile` from the shared module instead of `tools/_docs_consistency_lib.py` (`Issue` stays) | Importer of a moved name; no re-export is kept. | REQ-003; AC-03 | `from tools._docs_consistency_lib import DocFile, Issue` with 3 uses of `DocFile` (checked in Step 3) | `tests/tools/test_check_known_deviation_sync.py` | Verified |
| `tools/_adr_decision_identifier_rules.py` | modify: import `DocFile` from the shared module (`Issue` stays) | Importer of a moved name. | REQ-003; AC-03 | `from tools._docs_consistency_lib import DocFile, Issue` with 3 uses of `DocFile` (checked in Step 3) | `tests/tools/test_check_adr_structure.py` | Verified |
| `tools/check_issue_inventory_conformance.py` | modify: import `DocFile` from the shared module in the style of its existing bare import (`Issue` and `report_and_exit` stay) | Importer of a moved name. | REQ-003; AC-03 | `from _docs_consistency_lib import DocFile, Issue, report_and_exit` (a bare import, not `tools.`-prefixed) with 9 uses of `DocFile`; the tool exits 1 on the live tree today (checked in Step 3) | `tests/tools/test_check_issue_inventory_conformance.py` | Verified |
| `tools/check_dependency_graph_cycles.py` | modify: import `DocFile` and `discover_md_files` from the shared module | Importer of moved names. | REQ-003; AC-03 | `from tools._docs_consistency_lib import DocFile, discover_md_files` with 4 and 2 uses (checked in Step 3) | `tests/tools/test_check_dependency_graph_cycles.py` | Verified |
| `tools/check_adr_structure.py` | modify: import `DocFile` and `discover_md_files` from the shared module (`Issue` and `report_and_exit` stay) | Importer of moved names. | REQ-003; AC-03 | One import line from `tools/_docs_consistency_lib.py` with 7 uses of `DocFile` and 2 of `discover_md_files` (checked in Step 3) | `tests/tools/test_check_adr_structure.py` | Verified |
| `tools/check_known_deviation_sync.py` | modify: import `DocFile` and `discover_md_files` from the shared module (`Issue` and `report_and_exit` stay) | Importer of moved names. | REQ-003; AC-03 | One import line from `tools/_docs_consistency_lib.py` with 14 uses of `DocFile` and 4 of `discover_md_files`; the file is 24106 B (checked in Step 3) | `tests/tools/test_check_known_deviation_sync.py` | Verified |
| `tools/check_needs_confirmation_inventory.py` | modify: import `DocFile` and `discover_md_files` from the shared module (`Issue` and `report_and_exit` stay) | Importer of moved names. | REQ-003; AC-03 | One import line from `tools/_docs_consistency_lib.py` with 8 uses of `DocFile` and 2 of `discover_md_files` (checked in Step 3) | `tests/tools/test_check_needs_confirmation_inventory.py` | Verified |
| `tools/check_docs_content_policy.py` | modify: import `DocFile` from the shared module and replace `discover_all_md_files(docs_dir)` by `discover_md_files(docs_dir)` (the guard predicates stay imported from the helpers module) | Importer of moved names; the prefix-less scan is the shared function's default. | REQ-003; AC-03 | `from tools._docs_content_policy_helpers import DocFile, _is_guard_end, _is_guard_start, discover_all_md_files` with 17 uses of `DocFile` and 3 of `discover_all_md_files`; baselined at 32102 B; exits 1 under `--strict` on the live tree today (checked in Step 3) | `tests/tools/test_check_docs_content_policy.py` | Verified |
| `tools/check_docs_consistency.py` | modify: import `DocFile` and `discover_md_files` from the shared module (the checks and `Issue` stay imported from the library) | Importer of moved names. | REQ-003; AC-03 | One long import line from `tools/_docs_consistency_lib.py` with 12 uses of `DocFile` and 7 of `discover_md_files`; baselined at 40577 B (checked in Step 3) | `tests/tools/test_check_agent_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_consistency_port.py` | Verified |
| `tools/check_compat_shims.py` | modify: import `discover_md_files` from the shared module inside its function (`check_function_references` stays imported from the library) | Importer of a moved name found by the consumer scan; the Issue named three modules and did not list it. | REQ-003; AC-03 | A function-local `from tools._docs_consistency_lib import (check_function_references, discover_md_files)` and one call `discover_md_files(docs_dir, prefix="")`; baselined at 35828 B; one run takes about 24 s (checked in Step 3) | `tests/tools/test_check_compat_shims.py` | Verified |
| `tests/tools/test_check_adr_structure.py` | modify: import `DocFile` and `discover_md_files` from the shared module | Importer of moved names. | REQ-003, REQ-005; AC-03, AC-05 | `from tools._docs_consistency_lib import DocFile, discover_md_files` with 11 and 2 uses (checked in Step 3) | `tests/tools/test_check_adr_structure.py` | Verified |
| `tests/tools/test_check_agent_docs_consistency.py` | modify: import `DocFile` and `discover_md_files` from the shared module (the checks stay imported from the library) | Importer of moved names. | REQ-003, REQ-005; AC-03, AC-05 | One import from `tools/_docs_consistency_lib.py` with 3 uses of `DocFile` and 5 of `discover_md_files` (checked in Step 3) | `tests/tools/test_check_agent_docs_consistency.py` | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | modify: import `DocFile` from the shared module instead of `tools/check_docs_consistency.py` | The test reads the name through the tool module, an implicit re-export. | REQ-003, REQ-005; AC-03, AC-05 | `from tools.check_docs_consistency import DocFile, check_config_key_presence, check_tool_name_drift` with 3 uses of `DocFile` (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `tests/tools/test_check_docs_consistency_port.py` | modify: import `DocFile` from the shared module instead of `tools/check_docs_consistency.py` | Same implicit re-export. | REQ-003, REQ-005; AC-03, AC-05 | `from tools.check_docs_consistency import REPO_ROOT, DocFile, ...` with 3 uses of `DocFile` (checked in Step 3) | `tests/tools/test_check_docs_consistency_port.py` | Verified |
| `tests/tools/test_check_docs_content_policy.py` | modify: import `DocFile` from the shared module instead of `tools/check_docs_content_policy.py`; the one `discover_all_md_files` use becomes `discover_md_files` | Same implicit re-export plus a renamed function. | REQ-003, REQ-005; AC-03, AC-05 | `from tools.check_docs_content_policy import DocFile, ...` with 3 uses of `DocFile` and 1 of `discover_all_md_files` (checked in Step 3) | `tests/tools/test_check_docs_content_policy.py` | Verified |
| `tests/tools/test_check_docs_quality.py` | modify: use `DocFile` from the shared module instead of `cdq.DocFile` | The test reads the name through the tool module. | REQ-003, REQ-005; AC-03, AC-05 | `from tools import check_docs_quality as cdq` and 6 uses of `cdq.DocFile` (checked in Step 3) | `tests/tools/test_check_docs_quality.py` | Verified |
| `tests/tools/test_check_issue_inventory_conformance.py` | modify: import `DocFile` from the shared module | Importer of a moved name. | REQ-003, REQ-005; AC-03, AC-05 | `from tools._docs_consistency_lib import DocFile` with 8 uses (checked in Step 3) | `tests/tools/test_check_issue_inventory_conformance.py` | Verified |
| `tests/tools/test_check_known_deviation_sync.py` | modify: import `DocFile` and `discover_md_files` from the shared module | Importer of moved names. | REQ-003, REQ-005; AC-03, AC-05 | `from tools._docs_consistency_lib import DocFile, discover_md_files` with 3 and 2 uses (checked in Step 3) | `tests/tools/test_check_known_deviation_sync.py` | Verified |
| `tests/tools/test_check_needs_confirmation_inventory.py` | modify: import `discover_md_files` from the shared module | Importer of a moved name. | REQ-003, REQ-005; AC-03, AC-05 | `from tools._docs_consistency_lib import discover_md_files` with 5 uses (checked in Step 3) | `tests/tools/test_check_needs_confirmation_inventory.py` | Verified |
| `tools/check_metadata_field_policy.py` | modify: parse Front Matter with `split_front_matter` and delete `_extract_front_matter` and the `yaml` import | The one Front Matter parser that the shared function reproduces exactly. | REQ-004, REQ-005; AC-04, AC-05 | `_scan_front_matter` returns no finding unless the status is `ok` and the value is a mapping; for every input `split_front_matter` gives `ok` with a mapping exactly when `_extract_front_matter` gave `ok` with a mapping (an empty block is `ok` with `{}` and no keys in both), so the findings are identical; `yaml` is imported only for this function (checked in Step 3) | `tests/tools/test_check_metadata_field_policy.py` | Verified |
| `tests/tools/test_check_metadata_field_policy.py` | modify: delete the four tests of the removed private `_extract_front_matter` and its import | The behavior is covered by the shared module's tests. | REQ-004, REQ-005; AC-04, AC-05 | Four tests (`test_extract_front_matter_none_when_absent`, `..._ok_when_valid`, `..._error_when_unclosed`, `..._error_when_malformed`) call the private function; the `_scan_front_matter` tests stay and cover the checker's behavior (checked in Step 3) | `tests/tools/test_check_metadata_field_policy.py` | Verified |
| `tools/check_module_size_tools_baseline.txt` | modify: record the new sizes of the baselined tools this Plan touches, only where one grew | Replacing an import with one on a new line can add a few bytes to a baselined file, and a size above its record fails the gate. | REQ-007; AC-07 | The baseline records `tools/check_compat_shims.py`, `tools/check_docs_consistency.py`, `tools/check_docs_content_policy.py`, and `tools/check_docs_quality.py`; all stay far above the 24576 B gate, so no entry becomes stale (checked in Step 3) | N/A: data file; verified by `tools/check_module_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | modify: the `_docs_markdown.py`, `_docs_consistency_lib.py`, and `_docs_content_policy_helpers.py` rows and the sentence that says the checkers share `DocFile` and `discover_md_files` from the library | Tool inventory must match `tools/` (`check_tool_descriptions_sync.py`). | REQ-006; AC-06 | Rows for the three modules exist in the index and the shared-base table, and one sentence says the domain checkers share `DocFile`, `Issue`, and `discover_md_files` from the library (checked in Step 3) | N/A: documentation; verified by `tools/check_tool_descriptions_sync.py` | Verified |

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
| `tools/check_docs_structure.py` | Holds `check_front_matter`, which prints the YAML error text and cases the shared function does not return; it stays in place | `tools/check_metadata_field_policy.py`, REQ-004 |
| `tools/rename_doc.py` | Rewrites `related:` entries by offset in the text; it stays in place | `tools/_docs_markdown.py`, REQ-007 |
| `tools/manage_frontmatter.py` | Rewrites Front Matter in place; it stays in place | `tools/_docs_markdown.py`, REQ-007 |
| `tools/check_adr_preservation.py` | `split_front_matter(text)` returns the block and the body as text and `sections(body)` maps H2 headings, for a normalized comparison against `HEAD`; it stays in place | `tools/_docs_markdown.py`, REQ-007 |
| `tools/view_docs.py` | The viewer that already uses the shared module; it must keep working | `tools/_docs_markdown.py`, REQ-001 |
| `tools/check_module_size.py` | Defines the baseline rule (a size above the record fails, an entry under the gate is stale) | `tools/check_module_size_tools_baseline.txt`, REQ-007 |
| `tools/check_tool_descriptions_sync.py` | The checker that fails when `tools/` and `tools/TOOL_DESCRIPTIONS.md` drift | `tools/TOOL_DESCRIPTIONS.md`, REQ-006 |

## Acceptance Criteria
- `AC-01` (REQ-001): The new tests show the strict UTF-8 read, the sorted recursive discovery, the `prefix` filter, the `rel_path` relative to `docs/`, and `lines` from `splitlines`; the three former copies' outputs are reproduced on the live `docs/` tree (the same files, the same `rel_path` values, the same line counts).
- `AC-02` (REQ-002): `rg -n "class DocFile|def discover_md_files|def discover_all_md_files" tools tests` finds one definition of each of the first two, in `tools/_docs_markdown.py`, and none of the third.
- `AC-03` (REQ-003): `rg -n "_docs_consistency_lib import.*(DocFile|discover_md_files)|_docs_content_policy_helpers import.*(DocFile|discover_all)|check_docs_(consistency|content_policy|quality)( import|\.)DocFile" tools tests` finds nothing; every importer imports from `tools._docs_markdown`; `uv run python tools/check_compat_shims.py` and mypy report no leftover.
- `AC-04` (REQ-004): `tools/check_metadata_field_policy.py` has no `_extract_front_matter` and no `yaml` import, its remaining tests pass, and its output on the live tree is byte-identical before and after.
- `AC-05` (REQ-005): For every tool in the recorded list the exit code and output hash after each phase equal those before the first edit; the existing tests of the migrated tools pass with only import lines changed (plus the four deleted tests).
- `AC-06` (REQ-006): `uv run python tools/check_tool_descriptions_sync.py` passes and the three module rows and the sentence name the moved names correctly.
- `AC-07` (REQ-007): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` passes; the implementing change lists `tools/check_docs_structure.py`, `tools/rename_doc.py`, `tools/manage_frontmatter.py`, `tools/check_adr_preservation.py`, and the two section parsers as unmigrated, each with its reason.

## Tests
- Shared module (`REQ-001`): `DocFile` is frozen and holds a list; `discover_md_files` returns the sorted recursive `*.md` files, filters by prefix, gives `rel_path` relative to the given directory, reads strict UTF-8 (an invalid byte raises `UnicodeDecodeError`), and returns an empty list for a directory without matches.
- Regression (`REQ-002`, `REQ-003`, `REQ-005`): the existing tests of every migrated tool, unchanged except import lines: `tests/tools/test_check_docs_quality.py`, `tests/tools/test_check_agent_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_consistency_port.py`, `tests/tools/test_check_docs_content_policy.py`, `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_known_deviation_sync.py`, `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/tools/test_check_issue_inventory_conformance.py`, `tests/tools/test_check_dependency_graph_cycles.py`, and `tests/tools/test_check_compat_shims.py`.
- Front Matter checker (`REQ-004`): the `_scan_front_matter` tests of `tests/tools/test_check_metadata_field_policy.py` stay and pass; the removed private function's four cases are covered by `tests/tools/test_docs_markdown.py`.
- Characterization (`REQ-005`): the before and after exit code and output hash of the 18 invocations recorded in Background plus any added by the implementing change.

## Documentation Impact
N/A: no `docs/*.md` change is required; the checkers' behavior does not change, so `docs/00_governance/governance_04_documentation-checks.md` stays accurate (to be confirmed when the change lands). The tool documentation is `tools/TOOL_DESCRIPTIONS.md` (REQ-006).

## Assumptions
- The shared `DocFile` has no line-count property: the property in the library's copy is unused (`rg` finds no reader), so deleting it changes no behavior.
- Replacing `_extract_front_matter` by `split_front_matter` leaves `tools/check_metadata_field_policy.py` findings identical: the checker acts only on an `ok` status with a mapping, and the shared function returns exactly that pair for the same inputs; the live output and the `_scan_front_matter` tests confirm it.
- A tool that imports the shared names inside a function (`tools/check_compat_shims.py`) keeps the function-local import, now from the shared module.
- Every importer of a moved name is in the list found by `rg` for `DocFile`, `discover_md_files`, and `discover_all_md_files` over `tools/`, `tests/`, `docs/`, `rules/`, and `skills/` (checked in Step 3); `docs/`, `rules/`, and `skills/` name none of them.
- Overlap judgment (Step 8b, `uv run python tools/check_plan_target_overlaps.py` at HEAD `ea0c947b8`): no file of this Plan is targeted by another Frozen Plan. The Plan adrr012 landed and edited `tools/check_adr_preservation.py` and `tests/tools/test_check_adr_preservation.py`, neither of which is a row here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `mypy` accepts the bare `from _docs_markdown import DocFile` in `tools/check_issue_inventory_conformance.py` next to the package-style imports elsewhere (the tool imports `_docs_consistency_lib` the same way today) | The check has not been run with the new import | Run `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` after that row; if it reports a duplicate module, switch the import to the package form used by the other tools (a Fallout change of that row) | False |
| UNK-02 | Which baselined tools grow after the import move, and by how much | The new sizes are known only after the edits | Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` after Phase 3; record each grown size in the baseline row, never raising a record by more than the import lines add | False |
| UNK-03 | Whether any tool outside the 19 files reads `DocFile` through another module in a way `rg` does not show (for example a re-export by attribute access) | The scan matched names, not attribute paths | The consumer scan with `uv run python tools/scan_change_consumers.py --seed DocFile` and `--seed discover_md_files` before Phase 2, and mypy after it | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_docs_markdown.py` | Modify | Low: imported by the new viewer and, after the switch, by the docs tools | 1 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_docs_markdown.py` | Modify | Low: test only | 1 | High (single author) | not applicable (rsynced) |
| `tools/_docs_consistency_lib.py` | Modify | High: imported by 9 tools and 5 tests | 0 | High (single author) | not applicable (rsynced) |
| `tools/_docs_content_policy_helpers.py` | Modify | Low: imported only by `tools/check_docs_content_policy.py` | 2 | High (single author) | not applicable (rsynced) |
| `tools/check_docs_quality.py` | Modify | Medium: a gate and a pre-commit hook run this tool | 2 | High (single author) | not applicable (rsynced) |
| `tools/_known_deviation_identifiers.py` | Modify | Low: imported by `tools/check_known_deviation_sync.py` | 2 | High (single author) | not applicable (rsynced) |
| `tools/_adr_decision_identifier_rules.py` | Modify | Low: imported by `tools/check_adr_structure.py` | 1 | High (single author) | not applicable (rsynced) |
| `tools/check_issue_inventory_conformance.py` | Modify | Low: a standalone checker | 1 | High (single author) | not applicable (rsynced) |
| `tools/check_dependency_graph_cycles.py` | Modify | Low: a standalone checker | 1 | High (single author) | not applicable (rsynced) |
| `tools/check_adr_structure.py` | Modify | Low: a gate and a hook run this tool | 3 | High (single author) | not applicable (rsynced) |
| `tools/check_known_deviation_sync.py` | Modify | Low: a gate and a hook run this tool | 2 | High (single author) | not applicable (rsynced) |
| `tools/check_needs_confirmation_inventory.py` | Modify | Low: a gate and a hook run this tool | 1 | High (single author) | not applicable (rsynced) |
| `tools/check_docs_content_policy.py` | Modify | Medium: a gate and a hook run this tool (CI runs `--strict`) | 1 | High (single author) | not applicable (rsynced) |
| `tools/check_docs_consistency.py` | Modify | Medium: eight domain gates run this tool | 0 | High (single author) | not applicable (rsynced) |
| `tools/check_compat_shims.py` | Modify | Medium: the tool guards the no-shims rule and is slow to run | 8 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_adr_structure.py` | Modify | Low: test only | 3 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_agent_docs_consistency.py` | Modify | Low: test only | 0 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low: test only | 0 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_docs_consistency_port.py` | Modify | Low: test only | 0 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_docs_content_policy.py` | Modify | Low: test only | 1 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_docs_quality.py` | Modify | Low: test only | 5 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_issue_inventory_conformance.py` | Modify | Low: test only | 1 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_known_deviation_sync.py` | Modify | Low: test only | 3 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_needs_confirmation_inventory.py` | Modify | Low: test only | 0 | High (single author) | not applicable (rsynced) |
| `tools/check_metadata_field_policy.py` | Modify | Low: a warning-only checker, a hook runs it | 0 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_check_metadata_field_policy.py` | Modify | Low: test only | 0 | High (single author) | not applicable (rsynced) |
| `tools/check_module_size_tools_baseline.txt` | Modify | Low: read only by `tools/check_module_size.py` | 48 | High (single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: read by `tools/find_tool.py` and `tools/check_tool_descriptions_sync.py` | 115 | High (single author) | not applicable (rsynced) |

## Design
- **One release unit for the switch**: Phases 2 and 3 change the definers, the tool importers, and the test importers. The tools do not type-check against each other while two `DocFile` classes exist, and the tests of a tool fail until its import changes, so the two phases cannot be validated alone. Phase 1 only adds names and is valid alone; Phase 4 and Phase 5 are independent of the switch.
- **Why `DocFile` and `discover_md_files` move to `tools/_docs_markdown.py`**: the shared module already exists for the viewer, and a record with `rel_path` relative to `docs/` and a mutable `lines` list is the shape the checkers use; the viewer's richer `Doc` stays as it is. The switch follows `rules/coding.md` (no shims, aliases, or dead re-exports): every caller changes in the same change.
- **Strict read kept**: `discover_md_files` decodes each file strictly, as the three copies do, so a file with an invalid byte still fails the checkers loudly; the viewer's replacing decode stays in `read_doc`.
- **Parsers left in place, with reasons** (to be listed in the implementing change):
  - `tools/check_docs_structure.py` (`check_front_matter`): its messages carry the YAML error text and distinguish a missing block, an unclosed block, and invalid YAML, which the shared function reports only as a status.
  - `tools/rename_doc.py` and `tools/manage_frontmatter.py`: they rewrite documents and need text offsets, which a parse into a mapping does not give.
  - `tools/check_adr_preservation.py`: it splits Front Matter as text (`split_front_matter(text)` returns the block and the body as strings) and maps H2 sections for a normalized comparison against `HEAD`, which the shared function (a parsed mapping and a body start) and `section_range` (one named section) do not give. Corrected in Step 3a: the Plan first excluded it because the procedure of the closed Plan adrr012 was open; that Plan has landed, and the fit reason remains.
  - `tools/check_docs_quality.py` `_extract_sections` and `tools/check_known_deviation_sync.py` `_section_body`: they differ from the shared heading scan and from each other in fence handling, in the heading pattern (`\s+` against one space), in matching a heading by exact line text against by title, and in what they return (a list of dictionaries with a body text, against `(line number, line)` pairs).
- **Characterization**: the exit code and an output hash of each affected tool, recorded before the first edit; two tools exit 1 today (`tools/check_docs_content_policy.py --strict` and `tools/check_issue_inventory_conformance.py`), so equality, not success, is the criterion.
- **Consumer scan** (`scan_change_consumers.py --seed DocFile` and `--seed discover_md_files`): the importers are the 10 tools and 9 test modules in the rows; `docs/`, `rules/`, and `skills/` name none of them. Predictable fallout check: module size — four baselined tools can grow by an import line (UNK-02, row 27); skill size and generated blocks — `not affected: no covered instruction file and no generated-reference domain changes`; pinned counts — no test pins the number of importers; tool inventory — no tool is added or removed, only descriptions change (row 28).
- **Path classification**: Path B (more than 3 target files and a public helper contract moved). Architecture: `tools/` is outside the `scripts/` import-linter contracts. Dependency graph: see Affected areas. Operational dependencies: none (no network, DB, or port).
- **Validation quality baseline** (before any change): `radon cc` finds functions graded `C` or worse in `tools/check_docs_quality.py` (6), `tools/check_docs_consistency.py` (4), `tools/check_docs_content_policy.py` (7), and `tools/_docs_consistency_lib.py` (1), none of which this change touches, and none in `tools/check_metadata_field_policy.py`; `vulture scripts/` and `bandit -r scripts/` findings are pre-existing and unrelated (no row is under `scripts/`). `diff-cover` measures `scripts/` only, so changed-line coverage is vacuously met.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Add the shared `DocFile` and `discover_md_files`**
   - [ ] Add the record and the discovery function (REQ-001; `tools/_docs_markdown.py`)
   - [ ] Add their tests (REQ-001; `tests/tools/test_docs_markdown.py`)
2. **Phase 2: Switch the definers and the tools to the shared names**
   - [ ] Delete the library's copies and import the shared names for its own checks (REQ-002; `tools/_docs_consistency_lib.py`)
   - [ ] Delete the helpers module's copies (REQ-002; `tools/_docs_content_policy_helpers.py`)
   - [ ] Delete the quality checker's copies (REQ-002; `tools/check_docs_quality.py`)
   - [ ] Switch the importers `tools/_known_deviation_identifiers.py`, `tools/_adr_decision_identifier_rules.py`, `tools/check_issue_inventory_conformance.py`, `tools/check_dependency_graph_cycles.py`, `tools/check_adr_structure.py`, `tools/check_known_deviation_sync.py`, `tools/check_needs_confirmation_inventory.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_consistency.py`, and `tools/check_compat_shims.py`, one per row (REQ-003)
3. **Phase 3: Switch the tests to the shared names**
   - [ ] Switch the nine importing test modules `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_agent_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_consistency_port.py`, `tests/tools/test_check_docs_content_policy.py`, `tests/tools/test_check_docs_quality.py`, `tests/tools/test_check_issue_inventory_conformance.py`, `tests/tools/test_check_known_deviation_sync.py`, and `tests/tools/test_check_needs_confirmation_inventory.py`, one per row (REQ-003, REQ-005)
4. **Phase 4: Migrate the Front Matter parse of the metadata policy checker**
   - [ ] Use `split_front_matter` and delete the local parser (REQ-004; `tools/check_metadata_field_policy.py`)
   - [ ] Delete the four tests of the removed private function (REQ-004; `tests/tools/test_check_metadata_field_policy.py`)
5. **Phase 5: Baseline, documentation, and the unmigrated-parser record**
   - [ ] Record the new sizes of the baselined tools that grew (REQ-007; `tools/check_module_size_tools_baseline.txt`)
   - [ ] Update the three module rows and the shared-symbols sentence (REQ-006; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run the before and after characterization of every migrated tool, the `rg` check for one `DocFile` and one discovery function, and list the unmigrated parsers with their reasons in the implementing change (REQ-005, REQ-007; `tools/_docs_markdown.py`)
   - [ ] No deploy step: no file under `scripts/` or `config/` changes, so `skills/deploy/SKILL.md` is not involved.

### Release units
**Unit**: docfile-switch | **Phases**: 2, 3 | **Reason**: while the library, the helpers module, and the quality checker define their own `DocFile` the importing tools do not type-check against each other, and a tool's tests fail until their import changes, so the definers, the tool importers, and the test importers cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_docs_markdown.py` | Unit | `uv run pytest tests/tools/test_docs_markdown.py -v` | all cases pass |
| Each migrated tool | Characterization | the 18 recorded invocations (`uv run python tools/<tool>.py [args]`), exit code and output hash compared with the values recorded before the first edit | equal after every phase |
| Each migrated tool's tests | Regression | `uv run pytest tests/tools -q` | pass, import lines the only change |
| `tools/check_metadata_field_policy.py` | Unit and characterization | `uv run pytest tests/tools/test_check_metadata_field_policy.py -v`; the live output before and after | pass; byte-identical output |
| All changed `tools/*.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit tools/<file>.py`, `uv run python tools/check_compat_shims.py` | clean, no leftover |
| Module size | Gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | pass |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| Whole change | Gates | `uv run python tools/run_validation_gates.py`; `uv run python tools/run_validation_gates.py drift` | no `Fail` or `Blocked`; no drift |

## Risks
- **Risk**: A partial switch leaves two `DocFile` classes and the tools stop type-checking or a test fails (likelihood: medium; blast radius measured: 10 tools and 9 test modules) → **Mitigation**: the release unit `docfile-switch` (Phases 2 and 3), a baseline of the working tree before the first edit, and a full `tests/tools` run and mypy at the end of the unit.
- **Risk**: A migrated tool's output or exit code changes (likelihood: low) → **Mitigation**: the recorded exit code and output hash of 18 invocations, compared after each phase, and the unchanged existing tests; any difference stops the work.
- **Risk**: A baselined tool grows by an import line and fails the module size gate (likelihood: medium; four baselined tools) → **Mitigation**: UNK-02 and row 27; record the new size only where a tool grew.
- **Risk**: A re-export or attribute access hides an importer that `rg` misses (likelihood: low) → **Mitigation**: UNK-03; the consumer scan before Phase 2, mypy, and `tools/check_compat_shims.py` after it.
- **Risk**: Another session edits one of the 30 files while the unit is open (likelihood: medium) → **Mitigation**: `code-implementation` Step 3d stops on a file with uncommitted changes that are not this cycle's, and each edit touches only import lines.
- **Risk**: `tools/check_compat_shims.py` takes about 24 s per run and slows the validation of its row (likelihood: certain) → **Mitigation**: run it once per phase, not per file, as the Plan's Validation plan states.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the shared `DocFile` and `discover_md_files` and their tests | Completed | — | 20261201-165254 |  |
| 2 | Delete the three copies and switch the 10 importing tools | Completed | — | 20261201-165254 |  |
| 3 | Switch the 9 importing test modules | Completed | — | 20261201-165254 |  |
| 4 | Migrate the Front Matter parse of `tools/check_metadata_field_policy.py` | Completed | — | 20261201-165254 |  |
| 5 | Update the baseline and `tools/TOOL_DESCRIPTIONS.md`, and record the characterization and the unmigrated parsers | Completed | — | 20261201-165254 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-144436_01_tools__docs_markdown.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261201-144436_02_tests_tools_test_docs_markdown.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-144436_03_tools__docs_consistency_lib.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_04_tools__docs_content_policy_helpers.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_05_tools_check_docs_quality.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_06_tools__known_deviation_identifiers.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_07_tools__adr_decision_identifier_rules.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_08_tools_check_issue_inventory_conformance.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_09_tools_check_dependency_graph_cycles.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_10_tools_check_adr_structure.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_11_tools_check_known_deviation_sync.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_12_tools_check_needs_confirmation_inventory.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_13_tools_check_docs_content_policy.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_14_tools_check_docs_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_15_tools_check_compat_shims.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-144436_16_tests_tools_test_check_adr_structure.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_17_tests_tools_test_check_agent_docs_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_18_tests_tools_test_check_docs_consistency_checks.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_19_tests_tools_test_check_docs_consistency_port.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_20_tests_tools_test_check_docs_content_policy.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_21_tests_tools_test_check_docs_quality.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_22_tests_tools_test_check_issue_inventory_conformance.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_23_tests_tools_test_check_known_deviation_sync.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_24_tests_tools_test_check_needs_confirmation_inventory.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-144436_25_tools_check_metadata_field_policy.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-144436_26_tests_tools_test_check_metadata_field_policy.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-144436_27_tools_check_module_size_tools_baseline.txt.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-144436_28_tools_TOOL_DESCRIPTIONS.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-143137
- **Evidence revision**: 28af7c3ed1c245ad08274d5b17ebcbbe710d327c
- **Related target files**: `tools/_docs_markdown.py`, `tests/tools/test_docs_markdown.py`, `tools/_docs_consistency_lib.py`, `tools/_docs_content_policy_helpers.py`, `tools/check_docs_quality.py`, `tools/_known_deviation_identifiers.py`, `tools/_adr_decision_identifier_rules.py`, `tools/check_issue_inventory_conformance.py`, `tools/check_dependency_graph_cycles.py`, `tools/check_adr_structure.py`, `tools/check_known_deviation_sync.py`, `tools/check_needs_confirmation_inventory.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_consistency.py`, `tools/check_compat_shims.py`, `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_agent_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_consistency_port.py`, `tests/tools/test_check_docs_content_policy.py`, `tests/tools/test_check_docs_quality.py`, `tests/tools/test_check_issue_inventory_conformance.py`, `tests/tools/test_check_known_deviation_sync.py`, `tests/tools/test_check_needs_confirmation_inventory.py`, `tools/check_metadata_field_policy.py`, `tests/tools/test_check_metadata_field_policy.py`, `tools/check_module_size_tools_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; the shared module | `tools/_docs_markdown.py` | Phase 1 | AC-01 | Tests: shared module | Derived from confirmed evidence |
| REQ-001 | Implementation Intent; the shared module | `tests/tools/test_docs_markdown.py` | Phase 1 | AC-01 | Tests: shared module | Derived from confirmed evidence |
| REQ-002 | Implementation Intent; three local copies | `tools/_docs_consistency_lib.py` | Phase 2 | AC-02 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; three local copies | `tools/_docs_content_policy_helpers.py` | Phase 2 | AC-02 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; three local copies | `tools/check_docs_quality.py` | Phase 2 | AC-02 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/_known_deviation_identifiers.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/_adr_decision_identifier_rules.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_issue_inventory_conformance.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_dependency_graph_cycles.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_adr_structure.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_known_deviation_sync.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_needs_confirmation_inventory.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_docs_content_policy.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_docs_consistency.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tools/check_compat_shims.py` | Phase 2 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_adr_structure.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_agent_docs_consistency.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_docs_consistency_checks.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_docs_consistency_port.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_docs_content_policy.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_docs_quality.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_issue_inventory_conformance.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_known_deviation_sync.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-003 | Required Changes; consumer scan | `tests/tools/test_check_needs_confirmation_inventory.py` | Phase 3 | AC-03 | Tests: regression of the migrated tools | Confirmed by repository evidence |
| REQ-004 | Implementation Intent (Front Matter splitters) | `tools/check_metadata_field_policy.py` | Phase 4 | AC-04 | Tests: Front Matter checker | Confirmed by repository evidence |
| REQ-004 | Implementation Intent (Front Matter splitters) | `tests/tools/test_check_metadata_field_policy.py` | Phase 4 | AC-04 | Tests: Front Matter checker | Confirmed by repository evidence |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_adr_structure.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_agent_docs_consistency.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_docs_consistency_checks.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_docs_consistency_port.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_docs_content_policy.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_docs_quality.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_issue_inventory_conformance.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_known_deviation_sync.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_needs_confirmation_inventory.py` | Phase 3 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tools/check_metadata_field_policy.py` | Phase 4 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-005 | Constraints; Testing Expectations | `tests/tools/test_check_metadata_field_policy.py` | Phase 4 | AC-05 | Validation plan: characterization | Explicit in issue |
| REQ-006 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | Phase 5 | AC-06 | Validation plan: consistency | Explicit in issue |
| REQ-007 | Acceptance Criteria; Constraints (baseline) | `tools/check_module_size_tools_baseline.txt` | Phase 5 | AC-07 | Validation plan: module size gate | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-144436 -->
