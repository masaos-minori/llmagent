## Goal
- Add `tools/view_docs.py`, a read-only viewer for `docs/*.md` in the style of `tools/view_workitem.py`, so a workflow step can list documents by Front Matter, read the outline of one document, read named sections of several documents, find what refers to a document, and look up the documents `docs/00_index.md` names for a task or a changed file, without reading whole files; its Markdown parsing and index handling live in two new shared modules.

## Priority
Medium

## Scope
- **In-Scope**: three new modules (`tools/_docs_markdown.py`, `tools/_docs_index.py`, `tools/view_docs.py`) with their tests; the `tools/TOOL_DESCRIPTIONS.md` rows; a smoke run on the live `docs/` tree recorded in the implementing change.
- **Out-of-Scope**: migrating any existing checker or writer to the new shared modules (the sibling issue "docs-markdown-library", id docstool002); write operations on documents; a gate, a pre-commit hook, or a row in `rules/tool-gates.md`; changing the format of `docs/00_index.md` or the Front Matter schema; extending `tools/view_workitem.py`; an index cache; pointers to the tool from the skills.
- **Dependencies**: This Plan waits for nothing. It blocks the issue "docs-markdown-library" (docstool002), which migrates the existing docs tools to the shared module created here.

## Background
Work items have a read-only viewer (`tools/view_workitem.py`) and a shared parsing module (`tools/_workitem_markdown.py`); documents under `docs/` have neither. The writing and checking side is covered: `tools/rename_doc.py`, `tools/move_markdown_section.py`, `tools/manage_frontmatter.py`, `tools/generate_reference_table.py`, and about eighteen checkers that `tools/run_validation_gates.py` selects by changed file (measured 2026-12-01: all pass, 7.7 s in total).

Evidence about the reading side (checked in Step 3): `docs/` holds 176 files of 1.9 MB; the median file is 7.7 KB, 26 files exceed 20 KB, the largest is 55.8 KB, the median file has 10 headings. Every file has Front Matter with `title`, `area`, `tags`, and `related`; the base names are unique across `docs/`, so a `related:` entry (a bare file name) names one document. `tools/view_workitem.py show` rejects any path outside `issues/`, `plans/`, and `implementations/`.

Corrected understanding from Step 2 (the Issue's claims verified against the tree):
- The Issue says only some "Task scope" cells name a file in backticks. In fact no cell names a `.py` or `.md` file in backticks (3 cells use backticks for other names); 9 of the 56 index rows name a module in plain text (for example `crawler.py`, `tool_spec.py`, `http_lifecycle.py`), and 32 rows mention a CamelCase class. `for-file` by base name therefore reaches about one row in six, and `for-task` over the task-scope text is the more useful lookup.
- The Issue says to hold Markdown parsing in a new module. `tools/_workitem_markdown.py` already has `section_bounds` and `parse_table`, but its heading scan is not aware of code fences, and 10 documents contain a `# ` line inside a fenced block, so a docs outline built on it would read those lines as headings. The new module needs its own fence-aware heading scan.
- The Issue says the tool may need splitting for the 24576 B module size gate. `tools/view_workitem.py` is 24171 B for five subcommands; six subcommands plus the index lookup would not fit in one file, so the Plan splits the code into three modules up front.
- PyYAML is a declared runtime dependency (`pyproject.toml`), and `tools/check_metadata_field_policy.py` already imports it.

## Problem
There is no tool that answers "which documents are about this area or tag", "what sections does this document have", "show me only these sections of these documents", "what refers to this document", or "which documents does the index name for this task" without loading whole files. The cost is paid in every workflow step that reads documentation and is higher than for work items because documents are larger.

## Reason for Change
The work item side showed that a viewer removes whole-file reads from the workflow. The same reading cost recurs for documents. Nothing is time-critical, so the priority stays Medium.

## Implementation Intent
- A pure reader: no writes, no `git`, no cache (176 files parse in well under a second).
- `tools/_docs_markdown.py`: enumerate the documents under a root; split and parse Front Matter (YAML) with a status of none, ok, or error; a fence-aware heading list with levels and line ranges; section bounds with the same rule as the work item viewer (the heading to the next heading of the same or a higher level); and the Markdown links of a text outside code fences.
- `tools/_docs_index.py`: parse the "Document References by Task" tables of `docs/00_index.md` into rows (group heading, task scope, reference documents, other paths, note); match a file's base name against the task scope as a whole word; match a text against the task scope case-insensitively; and compute the references between documents (`related:`, body links, bare mentions of a document file name).
- `tools/view_docs.py`: the six subcommands with text and JSON output, following `tools/view_workitem.py` (`--format text|json`, `--root`, exit codes 0 success, 1 file or directory missing, 2 usage error, 3 section not found).
- Read the index at run time and hardcode no document name.

## Requirements
- `REQ-001`: `tools/_docs_markdown.py` MUST enumerate the `*.md` files under `<root>/docs` sorted by path, split a document's Front Matter and parse it as YAML with a status of `none`, `ok`, or `error` (never raising), list the ATX headings with level, title, and line number while ignoring lines inside fenced code blocks, return the line range of a section (heading to the next heading of the same or a higher level), and list the inline Markdown links of a text outside code fences, each with its path part and anchor.
- `REQ-002`: `tools/_docs_index.py` MUST parse the tables of `docs/00_index.md` "Document References by Task" into rows, split a reference cell into document paths (backticked, relative to `docs/`) and other paths and keep a trailing parenthetical note, match a file by the whole-word base name in the task scope, match a text case-insensitively, skip a row whose reference cell names no path, and compute for each document the documents that name it in `related:`, link to it in the body, or mention its file name in backticks.
- `REQ-003`: `tools/view_docs.py list` MUST print one line per document with path, title, area, tags, size, and heading count (JSON: the same fields), filter by `--area`, `--tag` (repeatable, all must match), `--grep` (case-insensitive, with the first matching lines), and `--dir`, and show a document with missing or malformed Front Matter with empty fields.
- `REQ-004`: `tools/view_docs.py outline PATH` MUST print the headings with level, line range, and section size, and `show PATH [PATH ...] --section NAME [--section NAME ...]` MUST print the first section whose heading title equals NAME (case-insensitive, any level) with the same header-line, JSON-list, and worst-code rules as `tools/view_workitem.py show` (2, then 1, then 3).
- `REQ-005`: `tools/view_docs.py refs PATH` MUST print the documents that name PATH through `related:`, through body links, and through bare mentions, and PATH's own outgoing `related:` entries and body links, with unresolved targets marked, in text and JSON.
- `REQ-006`: `tools/view_docs.py for-file PATH` MUST print the index rows whose task scope contains the base name of PATH as a whole word, `for-task TEXT` the rows whose task scope contains TEXT, each row with its group, its reference documents, and its note; an empty result exits 0.
- `REQ-007`: The tool MUST write nothing and run no `git`, MUST NOT hardcode a document name, and MUST NOT modify any existing tool or `docs/*.md` file.
- `REQ-008`: Each new module MUST have unit tests, the viewer MUST have subcommand tests including a test that the tree is byte-identical after every subcommand, the live-tree smoke run MUST be recorded, `tools/TOOL_DESCRIPTIONS.md` MUST describe the viewer and the two modules, and each new file MUST stay under the 24576 B module size gate.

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
| `tools/_docs_markdown.py` | create: document discovery, Front Matter parsing, fence-aware headings and section bounds, links | New file. The existing docs tools each carry their own copy of these steps, and `tools/_workitem_markdown.py` is not fence-aware. | REQ-001, REQ-007; AC-01 | `tools/_workitem_markdown.py` has `section_bounds` and `parse_table` and no fence handling; 10 documents contain a `# ` line inside a code fence; `tools/check_metadata_field_policy.py` already parses Front Matter with `yaml.safe_load`; `PyYAML` is in `pyproject.toml`; `tools/_docs_consistency_lib.py` has the link pattern `\[[^\]]*\]\(([^)]+)\)` (checked in Step 3) | `tests/tools/test_docs_markdown.py` | Verified |
| `tests/tools/test_docs_markdown.py` | create: unit tests of the module | New file, companion test of the parsing module. | REQ-001, REQ-008; AC-01, AC-06 | Existing tool tests build files under `tmp_path` (for example `tests/tools/test_workitem_index_cache.py`) (checked in Step 3) | `tests/tools/test_docs_markdown.py` | Verified |
| `tools/_docs_index.py` | create: the index tables, the file and task matching, and the references between documents | New file. Keeps viewer-specific index logic out of the generic parser and the viewer under the size gate. | REQ-002, REQ-006; AC-02, AC-05 | `docs/00_index.md` "Document References by Task" holds 56 rows in `Task scope`/`Reference docs` tables under group headings; 25 rows list more than one document (up to 3), 8 reference cells carry a parenthetical note, 2 cite a non-docs path; 9 task-scope cells name a module in plain text; base names are unique across `docs/` (checked in Step 3) | `tests/tools/test_docs_index.py` | Verified |
| `tests/tools/test_docs_index.py` | create: unit tests of the module | New file, companion test of the index module. | REQ-002, REQ-008; AC-02, AC-06 | Same test conventions as above (checked in Step 3) | `tests/tools/test_docs_index.py` | Verified |
| `tools/view_docs.py` | create: the CLI with `list`, `outline`, `show`, `refs`, `for-file`, `for-task` | New file. | REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008; AC-03, AC-04, AC-05, AC-07 | `tools/view_workitem.py` is the model for flags, output shape, and exit codes (24171 B, so a docs viewer with six subcommands needs the module split above); `check_tool_descriptions_sync.py` allows the verb `view` (checked in Step 3) | `tests/tools/test_view_docs.py` | Verified |
| `tests/tools/test_view_docs.py` | create: tests of every subcommand and the read-only guarantee | New file, companion test of the viewer. | REQ-003, REQ-004, REQ-005, REQ-006, REQ-008; AC-03, AC-04, AC-05, AC-06 | `tests/tools/test_view_workitem.py` shows the fixture and snapshot patterns to follow (checked in Step 3) | `tests/tools/test_view_docs.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | modify: add the index and detail rows of `view_docs.py` and `Shared base` rows for the two modules | Tool inventory must match `tools/` (`check_tool_descriptions_sync.py`). | REQ-008; AC-08 | Rows for `view_workitem.py` and the `Shared base` rows of `_workitem_*.py` modules exist; the file is not covered by the skill size gate (checked in Step 3) | N/A: documentation; verified by `tools/check_tool_descriptions_sync.py` | Verified |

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
| `tools/view_workitem.py` | The model for subcommand shape, `--format`, `--root`, exit codes, and the multi-path `show` rules | `tools/view_docs.py`, REQ-004 |
| `tools/_workitem_markdown.py` | Source of the section-bound rule and the table helpers (`split_cells`, `parse_table`) that the docs modules may import instead of copying | `tools/_docs_markdown.py`, REQ-001 |
| `tools/check_metadata_field_policy.py` | Shows the existing YAML Front Matter parse and its none, ok, error statuses | `tools/_docs_markdown.py`, REQ-001 |
| `tools/_docs_consistency_lib.py` | Holds the existing link and bare file name patterns the references step must agree with | `tools/_docs_index.py`, REQ-002 |
| `docs/00_index.md` | The live index the tables are parsed from; read only | `tools/_docs_index.py`, REQ-002 |
| `tests/tools/test_view_workitem.py` | The fixture, `_run`, and snapshot patterns the viewer tests follow | `tests/tools/test_view_docs.py`, REQ-008 |
| `tools/check_tool_descriptions_sync.py` | The checker that fails when `tools/` and `tools/TOOL_DESCRIPTIONS.md` drift, and the allowed verbs | `tools/TOOL_DESCRIPTIONS.md`, REQ-008 |

## Acceptance Criteria
- `AC-01` (REQ-001): On a temporary tree the module's tests show the discovery order, the three Front Matter statuses (including an unclosed block and invalid YAML), a heading list that ignores `#` lines inside fenced blocks (both the backtick and the tilde fence), section bounds, and links with their anchors and external links; on the live tree every one of the 176 documents is read without an exception.
- `AC-02` (REQ-002): The tests show the row parse (a group heading, a `+`-joined reference cell, a parenthetical note, a non-docs path, a row with no path), the whole-word file match, the text match, and the three kinds of reference; on the live index the parse returns all 56 rows.
- `AC-03` (REQ-003): `uv run python tools/view_docs.py list` lists every `docs/**/*.md` file, the filters `--area`, `--tag`, `--grep`, and `--dir` behave as described, and the JSON form carries the same fields.
- `AC-04` (REQ-004): `outline` of the largest document lists every heading with consistent line ranges, `show --section` returns exactly the text between that heading and the next one of the same or a higher level, and several paths and sections print behind header lines with the worst exit code.
- `AC-05` (REQ-005, REQ-006): For one document, every document that `rg -l -F` finds by its file name is accounted for by `refs` (as related, link, or mention) or explained in the implementing change; for each of the nine task-scope cells that name a module in plain text, `for-file` of that module's path returns that row; a file named in no row returns an empty result with exit 0.
- `AC-06` (REQ-008): The unit and subcommand tests exist and pass, including the test that the tree is byte-identical after every subcommand.
- `AC-07` (REQ-007): `git status` is clean after the smoke run; no existing tool and no `docs/*.md` file is changed by the implementing change.
- `AC-08` (REQ-008): `uv run python tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` pass, and each new `tools/*.py` file is under 24576 B.

## Tests
- Parsing module (`REQ-001`): Front Matter present, absent, unclosed, invalid YAML, not a mapping; headings with a fenced block (backticks and tildes) containing `#` lines; a heading inside an indented code block; section bounds including the last section; duplicate heading titles (first wins); links with anchors, external links, and a link inside a fence.
- Index module (`REQ-002`): the table parse on a small `00_index.md` fixture (group headings, `+`-joined cell, note, non-docs path, header and separator rows skipped); whole-word match (`crawler.py` does not match `web_crawler.py`); text match; references through `related:`, body links, and bare mentions, and an unresolved target.
- Viewer (`REQ-003` to `REQ-006`): each subcommand on a temporary tree in text and JSON, the filters, exit codes 0, 1, 2, and 3, multi-path `show`, `refs` in both directions, `for-file` and `for-task` including an empty result, and a snapshot test that nothing is written.
- Live tree (`REQ-008`): a smoke run of every subcommand and the `rg` comparison of `AC-05`, recorded in the implementing change.

## Documentation Impact
N/A: no `docs/*.md` change is required. The tool documentation is `tools/TOOL_DESCRIPTIONS.md` (REQ-008). Pointing `skills/code-implementation/workflow.md` Step 5 and `skills/python-documentation/workflow.md` at the tool is a possible follow-up and is not part of this Plan.

## Assumptions
- A heading title is matched case-insensitively at any level, and the first match in document order wins; `outline` shows every heading, so a duplicate title is visible.
- A bare mention of a document is a backticked file name ending in `.md`; a mention without backticks is not counted, so `refs` may list fewer documents than `rg`, and `AC-05` requires each difference to be explained.
- `for-file` matches the base name of the given path as a whole word in the task-scope text (letters, digits, `_`, `.`, and `-` form a word), and does not use the directory; it is a candidate list, not an authority, and is expected to find about one row in six.
- PyYAML is available at run time (declared in `pyproject.toml`).
- No file under `docs/` is changed; the parse reads every document as it is, including the 10 that hold `#` lines in fenced blocks.
- Overlap judgment (Step 8b, `uv run python tools/check_plan_target_overlaps.py` at HEAD `e1da3870b`): no file of this Plan is targeted by another Frozen Plan; the earlier overlaps on `tools/TOOL_DESCRIPTIONS.md` (adrr011, adrr012) no longer apply because those Plans are archived.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/view_docs.py` stays under the 24576 B module size gate with six subcommands | The final size is known only after implementation (the work item viewer is 24171 B with five subcommands) | Measure with `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; if it would pass the gate, move the rendering helpers into the index module's neighbour, which needs a Fallout row for a further `tools/_docs_*.py` file | False |
| UNK-02 | Whether every one of the 176 documents has Front Matter that PyYAML accepts | The live parse has not been run with this module | `AC-01` runs it on the live tree; a document that fails is reported with status `error`, not hidden | False |
| UNK-03 | Whether the first-match rule for duplicate heading titles hides a needed section in some document | Duplicate titles were not counted | At implementation count duplicate titles per document with `outline`; if a document has any, record them in the implementing change | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_docs_markdown.py` | Create | Low: imported only by the new viewer and index module | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_docs_markdown.py` | Create | Low: test only | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tools/_docs_index.py` | Create | Low: imported only by the new viewer | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_docs_index.py` | Create | Low: test only | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tools/view_docs.py` | Create | Low: a new entry point nothing imports | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_view_docs.py` | Create | Low: test only | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: read by `tools/find_tool.py` and `tools/check_tool_descriptions_sync.py` | 115 | High (single author) | not applicable (rsynced) |

## Design
- **Three modules and their boundary**: `tools/_docs_markdown.py` knows documents, Front Matter, headings, sections, and links and nothing about the index; `tools/_docs_index.py` knows the index tables and the references between documents and imports only `tools/_docs_markdown.py`; `tools/view_docs.py` owns the CLI and the rendering and imports both. None imports an existing docs checker, so the sibling migration issue can replace those checkers' copies without touching the viewer.
- **Reuse versus copy**: `split_cells` and `parse_table` are imported from `tools/_workitem_markdown.py` for the index tables; section bounds are written again in `tools/_docs_markdown.py` because the work item version is not fence-aware (10 documents contain a `# ` line in a fenced block). The same-rule duplication is recorded for the sibling issue.
- **Heading scan**: ATX headings (one to six `#` followed by a space) outside fenced blocks (backtick or tilde fences opened at line start); the scan keeps level, title text, and the 1-indexed line.
- **Exit codes and output**: as `tools/view_workitem.py`; the multi-path `show` rule reports each missing file or section on stderr, prints the rest, and exits with the worst code (2, then 1, then 3).
- **Failure behavior**: a document with `none` or `error` Front Matter is listed with empty fields and a status flag; no subcommand raises on it.
- **Consumer scan**: not applicable, no existing symbol changes (three new modules and no edited code). Predictable fallout check: module size — each new file is checked against the 24576 B gate (UNK-01); tool inventory — three new `tools/*.py` files need the `tools/TOOL_DESCRIPTIONS.md` rows (row 7); pinned counts — no test pins the number of tools; skill size and generated blocks — `not affected: no covered instruction file and no generated-reference domain changes`.
- **Path classification**: Path B (more than 3 target files and new modules). Architecture: `tools/` is outside the `scripts/` import-linter contracts. Dependency graph: see Affected areas. Operational dependencies: none (no network, DB, or port).
- **Validation quality baseline** (before any change): no existing Python target, so `radon cc` is not applicable; `vulture scripts/` and `bandit -r scripts/` findings are pre-existing and unrelated (no row is under `scripts/`). `diff-cover` measures `scripts/` only, so changed-line coverage is vacuously met.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: The document parsing module**
   - [ ] Create the parsing module (REQ-001, REQ-007; `tools/_docs_markdown.py`)
   - [ ] Create its tests (REQ-001, REQ-008; `tests/tools/test_docs_markdown.py`)
2. **Phase 2: The index and references module**
   - [ ] Create the index module (REQ-002, REQ-006; `tools/_docs_index.py`)
   - [ ] Create its tests (REQ-002, REQ-008; `tests/tools/test_docs_index.py`)
3. **Phase 3: The viewer**
   - [ ] Create the viewer with the six subcommands (REQ-003 to REQ-007; `tools/view_docs.py`)
   - [ ] Create its tests, including the read-only snapshot test (REQ-003 to REQ-006, REQ-008; `tests/tools/test_view_docs.py`)
4. **Phase 4: Documentation and live-tree smoke run**
   - [ ] Add the tool and module rows (REQ-008; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run every subcommand on the live `docs/` tree, run the `rg` comparison of `AC-05`, and record the results in the implementing change (REQ-005, REQ-006, REQ-008; `tools/view_docs.py`)
   - [ ] No deploy step: no file under `scripts/` or `config/` changes, so `skills/deploy/SKILL.md` is not involved.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_docs_markdown.py` | Unit | `uv run pytest tests/tools/test_docs_markdown.py -v` | all cases pass |
| `tools/_docs_index.py` | Unit | `uv run pytest tests/tools/test_docs_index.py -v` | all cases pass |
| `tools/view_docs.py` | Unit and live smoke | `uv run pytest tests/tools/test_view_docs.py -v`; each subcommand on the live `docs/` tree; `rg -l -F` comparison for `refs` | pass; every difference explained |
| All new `tools/*.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit tools/<file>.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | clean, each file under the gate |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| Whole change | Gates | `uv run python tools/run_validation_gates.py`; `git status --short` after the smoke run | no `Fail` or `Blocked`; the tree is unchanged |

## Risks
- **Risk**: The heading scan misreads a fenced block or an indented code block and `outline` or `show` returns the wrong section (likelihood: medium; 10 documents contain `# ` lines in fences) → **Mitigation**: the heading scan is fence-aware by design and tested with both fence kinds; `AC-04` checks the largest document; the live-tree smoke run compares section text with the file lines.
- **Risk**: `for-file` is mistaken for an authority although only about one row in six names a module (likelihood: medium) → **Mitigation**: the output and the tool description call the result a candidate list, `for-task` is the broader lookup, and the Assumptions state the expected coverage.
- **Risk**: `refs` disagrees with `rg` because of mentions that are not backticked (likelihood: medium) → **Mitigation**: the three kinds are reported separately and `AC-05` requires each difference to be explained.
- **Risk**: The viewer exceeds the 24576 B module size gate (likelihood: low after the three-module split) → **Mitigation**: UNK-01; a further `tools/_docs_*.py` file is a Fallout amendment.
- **Risk**: The parser duplicates yet another copy of document parsing (likelihood: certain, by design) → **Mitigation**: the sibling issue migrates the existing tools to this module; the duplication with `tools/_workitem_markdown.py` is limited to the fence-aware section bounds.
- **Risk**: A document has Front Matter that PyYAML rejects (likelihood: low) → **Mitigation**: UNK-02; status `error` is reported, never raised.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/_docs_markdown.py` and its tests | Completed | — | 20261201-133744 |  |
| 2 | Create `tools/_docs_index.py` and its tests | Completed | — | 20261201-133744 |  |
| 3 | Create `tools/view_docs.py` and its tests | Completed | — | 20261201-133744 |  |
| 4 | Update `tools/TOOL_DESCRIPTIONS.md` and run the live-tree smoke run | Completed | — | 20261201-133744 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-123956_01_tools__docs_markdown.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-123956_02_tests_tools_test_docs_markdown.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-123956_03_tools__docs_index.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-123956_04_tests_tools_test_docs_index.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-123956_05_tools_view_docs.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261201-123956_06_tests_tools_test_view_docs.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-123956_07_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-121205_docstool001_docs-viewer-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-123253
- **Evidence revision**: e1da3870bc889dba78141cd66b2676d7601ad25e
- **Related target files**: `tools/_docs_markdown.py`, `tests/tools/test_docs_markdown.py`, `tools/_docs_index.py`, `tests/tools/test_docs_index.py`, `tools/view_docs.py`, `tests/tools/test_view_docs.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; `_workitem_markdown.py` is not fence-aware | `tools/_docs_markdown.py` | Phase 1 | AC-01 | Tests: parsing module | Confirmed by repository evidence |
| REQ-001 | Testing Expectations | `tests/tools/test_docs_markdown.py` | Phase 1 | AC-01 | Tests: parsing module | Explicit in issue |
| REQ-002 | Implementation Intent (`for-file`, `for-task`); index table format | `tools/_docs_index.py` | Phase 2 | AC-02 | Tests: index module | Confirmed by repository evidence |
| REQ-002 | Testing Expectations | `tests/tools/test_docs_index.py` | Phase 2 | AC-02 | Tests: index module | Explicit in issue |
| REQ-003 | Implementation Intent (`list`) | `tools/view_docs.py` | Phase 3 | AC-03 | Tests: viewer | Explicit in issue |
| REQ-003 | Testing Expectations | `tests/tools/test_view_docs.py` | Phase 3 | AC-03 | Tests: viewer | Explicit in issue |
| REQ-004 | Implementation Intent (`outline`, `show`) | `tools/view_docs.py` | Phase 3 | AC-04 | Tests: viewer | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/tools/test_view_docs.py` | Phase 3 | AC-04 | Tests: viewer | Explicit in issue |
| REQ-005 | Implementation Intent (`refs`) | `tools/view_docs.py` | Phase 3 | AC-05 | Tests: viewer and live tree | Explicit in issue |
| REQ-005 | Testing Expectations | `tests/tools/test_view_docs.py` | Phase 3 | AC-05 | Tests: viewer and live tree | Explicit in issue |
| REQ-006 | Implementation Intent (`for-file`, `for-task`) | `tools/view_docs.py` | Phase 3 | AC-05 | Tests: viewer and live tree | Derived from confirmed evidence |
| REQ-006 | Testing Expectations | `tests/tools/test_view_docs.py` | Phase 3 | AC-05 | Tests: viewer and live tree | Derived from confirmed evidence |
| REQ-007 | Constraints (read-only, no hardcoded name) | `tools/view_docs.py` | Phase 3 | AC-07 | Tests: viewer (snapshot) | Explicit in issue |
| REQ-007 | Constraints | `tools/_docs_markdown.py` | Phase 1 | AC-07 | Validation plan: gates | Explicit in issue |
| REQ-008 | Documentation Impact; Constraints (module size) | `tools/TOOL_DESCRIPTIONS.md` | Phase 4 | AC-08 | Validation plan: consistency | Explicit in issue |
| REQ-008 | Required Changes | `tests/tools/test_view_docs.py` | Phase 3 | AC-06 | Tests: viewer | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-123956 -->
