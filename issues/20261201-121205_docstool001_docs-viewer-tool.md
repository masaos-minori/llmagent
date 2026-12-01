# Add a read-only viewer for the docs tree

## Priority
Medium

## Summary
Add `tools/view_docs.py`, a read-only viewer for `docs/*.md` in the style of `tools/view_workitem.py`, so that a workflow step can list documents by their Front Matter, read the outline of one document, read named sections of several documents, find what links to a document, and look up which documents `docs/00_index.md` names for a task or a changed file, without reading whole files. The viewer's Markdown parsing lives in a new shared module, `tools/_docs_markdown.py`, created here with only what the viewer needs.

## Background
Work items already have a read-only viewer (`tools/view_workitem.py`: `list`, `trace`, `order`, `show --section`) and a shared parsing module (`tools/_workitem_markdown.py`). Documents under `docs/` have neither. The writing and checking side is well covered: `tools/rename_doc.py`, `tools/move_markdown_section.py`, `tools/manage_frontmatter.py`, `tools/generate_reference_table.py`, and about eighteen checkers that `tools/run_validation_gates.py` selects by changed file (measured 2026-12-01: all pass, 7.7 s in total).

Evidence about the reading side (Operationally observed, 2026-12-01): `docs/` holds 176 files of 1.9 MB in total; the median file is 7.7 KB, 26 files exceed 20 KB, the largest is 55.8 KB, and the median file has 10 headings (maximum 77). Every file has Front Matter with `title`, `area`, `tags`, and `related`. A reader today opens whole files or uses `rg`. `docs/00_index.md` "Document References by Task" is a table of task scopes and the documents to load; `skills/code-implementation/workflow.md` Step 5 tells the implementer to match each changed file against it by hand. `tools/view_workitem.py show` rejects any path outside `issues/`, `plans/`, and `implementations/`, so it cannot read a document.

## Problem
There is no tool that answers "which documents are about this area or tag", "what sections does this document have", "show me only this section of these documents", "what links to this document", or "which documents does the index name for this file" without loading whole files. The cost is paid in every workflow step that reads documentation (`python-documentation`, `code-implementation` Step 5, `issue-to-plan` evidence checks), and the larger documents make it worse.

## Reason for Change
The work item side showed that a viewer removes whole-file reads from the workflow. The same reading cost recurs for documents and is higher, since documents are larger. Nothing is time-critical, so the priority is Medium; the writing and checking side needs no change.

## Implementation Intent
- Create `tools/view_docs.py` as a pure reader: no writes, no `git`, no cache (176 files parse in well under a second).
- Create `tools/_docs_markdown.py` with only the functions the viewer needs: enumerate the documents under a root, split Front Matter from the body (parsed as YAML, as `tools/check_metadata_field_policy.py` already does), list headings with levels and line ranges, return a section's text, and list a document's Markdown links. Do not touch any existing tool in this issue; migrating them is the sibling issue's job.
- Subcommands, following the conventions of `tools/view_workitem.py` (`--format text|json`, `--root`, exit codes: 0 success, 1 file or directory missing, 2 usage error, 3 section not found):
  - `list`: one line per document with path, title, area, tags, size, and heading count; filters by `--area`, `--tag` (repeatable), `--grep` (case-insensitive match on the text, with the first matching lines), and `--dir` for one subdirectory.
  - `outline PATH`: the headings with level, line range, and section size.
  - `show PATH [PATH ...] --section NAME [--section NAME ...]`: the same contract as the work item viewer's `show`, including the header lines for several paths or sections and the worst-code rule.
  - `refs PATH`: the documents whose `related:` or body links point to PATH, and PATH's own outgoing `related:` entries and links.
  - `for-file PATH` and `for-task TEXT`: rows of the `docs/00_index.md` "Document References by Task" tables whose task scope mentions the file's base name or contains the text, with the reference documents of each row. The result is a list of candidates, not an authority.
- Read the index table at run time; hardcode no document name, as `skills/DESIGN.md` and `docs/` policy ask.

## Target Files or Areas
- `tools/view_docs.py` (new)
- `tools/_docs_markdown.py` (new)
- `tests/tools/test_view_docs.py` (new)
- `tests/tools/test_docs_markdown.py` (new)
- `tools/TOOL_DESCRIPTIONS.md` (the new tool rows)

## Required Changes
- Implement the shared module and the five subcommands above, with text and JSON output and the exit codes of `tools/view_workitem.py`.
- Treat a document whose Front Matter is missing or malformed as a reportable document, not a crash: `list` shows it with empty fields, and the other subcommands still work.
- Make `for-file` and `for-task` skip table rows whose reference cell is not a document path, and list every document of a row that names several (`+`-joined).
- Add unit tests on a temporary `docs/` tree and a smoke run on the live tree.
- Add the `tools/TOOL_DESCRIPTIONS.md` rows (index, detail, and a `Shared base` row for the module) and run `uv run python tools/check_tool_descriptions_sync.py`.

## Constraints
- Read-only: the tool never writes a file and never runs `git`.
- `tools/check_tool_descriptions_sync.py` requires the name `view_docs.py` to start with an allowed verb (`view` is allowed) and every tool to appear in `tools/TOOL_DESCRIPTIONS.md`.
- Each `tools/*.py` file must stay under the 24576 B module size gate (`tools/check_module_size.py`); split the viewer's rendering into a further `tools/_docs_*.py` module only if needed, and say so in the change.
- Documents are English (`skills/DESIGN.md` Output language); the tool prints what the files contain and adds no Japanese text to any document.
- No existing checker, writer, or `docs/*.md` file changes in this issue.

## Acceptance Criteria
- `uv run python tools/view_docs.py list` lists every `docs/**/*.md` file with the fields above; `--area`, `--tag`, `--grep`, and `--dir` filter as described, and the JSON form carries the same fields.
- `outline` of the largest document lists every heading with consistent line ranges, and `show --section` of a heading returns exactly the text between that heading and the next heading of the same or a higher level.
- `show` over several paths and sections prints each requested section behind a header line, reports a missing file or section on stderr and still prints the rest, and exits with the worst code (2, then 1, then 3).
- `refs` of a document lists the documents that name it in `related:` and the ones that link to it in the body, and agrees with a plain `rg` over the tree for the file name.
- `for-file` of a file named in a row of the index returns that row and its documents; a file named in no row returns an empty result with exit code 0.
- The tool writes nothing: the tree is byte-identical before and after every subcommand.
- `uv run python tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit, the module size check, and the new tests pass.

## Testing Expectations
- Unit tests of `tools/_docs_markdown.py`: Front Matter split (present, absent, unclosed, malformed YAML), heading list with a code fence containing `#` lines, section text, link extraction.
- Unit tests of each subcommand on a temporary tree: filters, JSON output, exit codes, multi-path `show`, `refs` in both directions, `for-file` and `for-task` including a `+`-joined row and a non-document cell, and a snapshot test that nothing is written.
- A manual smoke run on the live `docs/` tree for each subcommand, recorded in the implementing change.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run python tools/check_test_taxonomy.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` must describe the tool and the module (behavior, flags, exit codes). No `docs/*.md` change is required. Pointing the skills (`skills/code-implementation/workflow.md` Step 5, `skills/python-documentation/workflow.md`) at the new tool is a possible follow-up, not part of this issue.

## Out of Scope
- Migrating any existing checker or writer to the shared module (see the sibling issue).
- Write operations on documents; adding a gate, a pre-commit hook, or a row to `rules/tool-gates.md` (that file has little size headroom and its rows are drift-checked against `tools/_validation_gate_defs.py`).
- Changing the format of `docs/00_index.md` or the Front Matter schema.
- Extending `tools/view_workitem.py`, and adding an index cache.

## Dependencies
- Blocks: issues/20261201-121206_docstool002_docs-markdown-library.md, which migrates the existing docs tools to the module created here.
- Related, not blocking: the open Plan `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md` also edits `tools/TOOL_DESCRIPTIONS.md` (other rows); the edits are compatible, and rows are located by tool name.

## Unresolved Questions
- 不明: how precise `for-file` can be. The "Task scope" cells are free text and only some name a file in backticks; the result is a candidate list, and the match rules (base name, directory, module name) need confirmation against the live index during implementation.
- 不明: whether any document has Front Matter that PyYAML rejects. Assumption: none (all 176 parse in the current checkers); the tool must still degrade gracefully.
- Assumption: PyYAML is available to `tools/` at run time, since `tools/check_metadata_field_policy.py` already imports it.
- Needs a decision later: whether to point `skills/code-implementation/workflow.md` Step 5 and `skills/python-documentation/workflow.md` at the tool once it exists.

## AI Implementation Instruction
- Keep the change to the listed files; do not edit existing tools, checkers, or any `docs/*.md` file.
- Follow `tools/view_workitem.py` for flags, output shape, and exit codes; do not invent new conventions.
- Keep the viewer read-only and dependency-light; do not add a cache.
- If a document cannot be parsed, report it and continue; stop and report open questions rather than guessing the match rules of `for-file`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-121205
- **Related target files**: `tools/view_docs.py`, `tools/_docs_markdown.py`, `tests/tools/test_view_docs.py`, `tests/tools/test_docs_markdown.py`, `tools/TOOL_DESCRIPTIONS.md`
