## Goal
Create the parsing module of the docs viewer: document discovery, Front Matter parsing, a fence-aware heading scan, section ranges, and Markdown links (`REQ-001`: the parsing module; `REQ-007`: no hardcoded document name, nothing written).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module only. The index logic is seq 03, the CLI is seq 05, and the tests are seq 02, 04, and 06.
- The module must exist before the index module and the viewer import it.

## Assumptions
- Every one of the 176 current documents starts with Front Matter; the module must still return a status for a document without it, with an unclosed block, or with invalid YAML (Plan UNK-02).
- 10 documents hold a `# ` line inside a fenced block, so the heading scan must skip fenced blocks; `tools/_workitem_markdown.py` is not fence-aware and is not reused for headings (Plan Background).
- The base names of the documents are unique across `docs/` (checked in the Plan cycle), so a `related:` entry (a bare file name) names one document.
- PyYAML is a declared dependency; `yaml.safe_load` is used as in `tools/check_metadata_field_policy.py`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Documents are identified by their path relative to the root (`docs/23_agent/x.md`); the module also reports the path relative to `docs/`.
- A heading is an ATX heading: one to six `#`, a space, and a title, at line start, outside a fenced block. A fence opens at a line starting with three backticks or three tildes and closes at a line starting with the same marker. Indented code blocks are not treated specially because the documents do not use `#` headings inside them (Plan UNK-03 covers duplicate titles).
- Section bounds follow the work item viewer's rule: from the heading to the next heading of the same or a higher level, or the end of the file; the first heading whose title equals the name (case-insensitive, any level) wins.
- Parsing never raises on document content: a failed Front Matter parse is a status, not an exception.

## Alternatives considered
- Reuse `section_bounds` of `tools/_workitem_markdown.py`: rejected, it is not fence-aware and finds a heading by exact line text including its level.
- Parse Front Matter with a text split only (as `tools/check_adr_preservation.py` does): rejected, the viewer needs `area`, `tags`, and `related` as values.

## Implementation
### Target file
`tools/_docs_markdown.py` (new)

### Procedure
1. Create the module with a docstring stating that it parses documents under `docs/` and writes nothing.
2. Add the names listed under Method.
3. Import only the standard library and `yaml`.

### Method
- `STATUS_NONE` (new), `STATUS_OK`, `STATUS_ERROR` (new): the three Front Matter statuses, the strings `none`, `ok`, `error`.
- `Heading` (new): a frozen record with `level`, `title`, and `line` (1-indexed).
- `Link` (new): a frozen record with `line`, `path` (the part before `#`, empty for a same-document anchor), `anchor` (empty when absent), and `external` (true for a target with a URL scheme).
- `Doc` (new): a frozen record with `path`, `rel` (relative to the root), `lines` (tuple), `front` (mapping), `front_status` (new), `body_start` (new) (index of the first body line), and `headings` (tuple of `Heading`).
- `discover_docs(root)` (new): the `*.md` files under `<root>/docs`, sorted by path; an absent `docs` directory gives an empty list.
- `split_front_matter(lines)` (new): returns the status, the mapping, and the body start; a first line `---` and a later line equal to `---` delimit the block; an unclosed block, invalid YAML, or a non-mapping gives `error` with an empty mapping and body start 0; no first-line `---` gives `none`.
- `find_headings(lines, start)` (new): the fence-aware heading scan from index `start`.
- `section_range(headings, total, name)` (new): the 0-indexed `[start, end)` line range of the first heading titled NAME, or `None`.
- `find_links(lines, start)` (new): the inline links `[text](target)` outside fenced blocks, each as a `Link`.
- `read_doc(root, path)` (new): read the file as UTF-8 (replacement on errors) and build the `Doc`.

### Details
- Type annotations complete; comments in English; no `print`; keep the module well under 24576 B.
- The link pattern is the inline form `\[[^\]]*\]\(([^)]+)\)`, the one `tools/_docs_consistency_lib.py` uses; a target is split at the first `#`.

## Compatibility considerations
New module with no importer yet; nothing existing changes. The sibling migration issue will later point the existing docs tools at it.

## Security considerations
N/A: reads local Markdown and parses YAML with `safe_load`; no code runs from a document and nothing is written.

## Rollback considerations
Revert the commit. No other file depends on the module until seq 03 and seq 05 land; revert those first if they did.

## Validation plan
- `uv run ruff format tools/_docs_markdown.py`, `uv run ruff check tools/_docs_markdown.py --fix`, `uv run mypy tools/_docs_markdown.py`, `uv run bandit tools/_docs_markdown.py`.
- `uv run pytest tests/tools/test_docs_markdown.py -v` (seq 02).
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
- A one-off live run (not kept): read every document of `docs/` and report the counts of statuses; every one of the 176 documents is read without an exception.

## Completion criteria
- The module exists with the names above, never raises on document content, and ignores `#` lines inside fenced blocks.
- ruff, mypy, and bandit are clean and the file is under the module size gate.

## Out of Scope
- Index parsing (seq 03), the CLI (seq 05), and editing any existing tool or document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-130550 | 20261201-130625 | Files: tools/_docs_markdown.py Module created; live run read 176 documents (front matter ok 176), 2679 headings, 8 documents with duplicate heading titles (Plan UNK-02 and UNK-03 evidence); ruff, mypy, bandit, module size, docstrings pass |
| 2 | Add or update tests per Validation plan | N/A | — | 20261201-130625 | Tests are the next procedure (seq 02) N/A: tests are procedure seq 02 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-130625 | 20261201-133709 | Static checks pass; awaiting end-of-batch full suite End-of-batch full suite (all seven procedures): 17189 passed, 4 skipped, 1 failed (tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes; the module passes whole in isolation, 7 passed in 60 s; it imports no file this change edited); classified an unrelated load-dependent failure (the run took 702 s), recorded and continued; diff-cover: no lines with coverage information (no scripts/ change), N/A |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 20261201-130625 | Documentation is a later procedure (seq 07) N/A: tool docs are procedure seq 07; no docs/00_index.md mapping |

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
- **Requirement ID**: `REQ-001` (parsing module), `REQ-007` (read-only, no hardcoded name)
- **Source issue**: issues/20261201-121205_docstool001_docs-viewer-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-123253_docstool001_docs-viewer-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-123956
- **Related target files**: `tools/_docs_markdown.py`
