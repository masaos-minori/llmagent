## Goal
Add the one `DocFile` record and the one `discover_md_files` function to `tools/_docs_markdown.py` (`REQ-001`: the shared record and discovery with the behavior of the three copies).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: two additions to the existing module. Nothing is removed here; the copies go in seq 03 to 05 and every importer switches in the same unit.
- The names must exist before any importer switches; Phase 1 is valid alone because it only adds names.

## Assumptions
- The three copies are the same frozen dataclass (`path`, `rel_path` relative to `docs/`, `lines` as a list) and three discovery functions that differ only in the glob prefix; all read each file as strict UTF-8 and split with `splitlines` (checked in Step 3a against `tools/_docs_consistency_lib.py`, `tools/_docs_content_policy_helpers.py`, and `tools/check_docs_quality.py`).
- The library's copy has an unused line-count property; the shared record omits it.
- The viewer's richer `Doc` record and `discover_docs` stay unchanged.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- `DocFile` is a frozen dataclass whose `lines` field is a list with a `default_factory`, as in the copies.
- `discover_md_files(docs_dir, *, prefix="")` keeps the strict decode: a file with an invalid byte raises `UnicodeDecodeError`, unlike `read_doc`, so the checkers still fail loudly.

## Alternatives considered
- Reuse `Doc` and `discover_docs` for the checkers: rejected, `rel_path` is relative to `docs/` here and to the root there, `lines` is a list here and a tuple there, and the checkers would need renames in about 30 files.

## Implementation
### Target file
`tools/_docs_markdown.py`

### Procedure
1. Add `field` to the `dataclasses` import of the module.
2. Add the `DocFile` record and `discover_md_files` next to the existing records and functions.

### Method
- `DocFile` (new): frozen, fields `path: Path`, `rel_path: str`, `lines: list[str]` (default empty list).
- `discover_md_files(docs_dir, *, prefix="")` (new): for each path of `sorted(docs_dir.rglob(f"{prefix}*.md"))` read the text as UTF-8 and build `DocFile(path, str(path.relative_to(docs_dir)), text.splitlines())`; return the list.

### Details
- Type annotations complete; comments in English; keep the module well under 24576 B (it is 5.7 KB).

## Compatibility considerations
Additive: the new names are used by nothing until the unit switches the importers.

## Security considerations
N/A: reads local Markdown; nothing is written.

## Rollback considerations
N/A: revert the commit; no importer depends on the names until the unit lands.

## Validation plan
- `uv run ruff format tools/_docs_markdown.py`, `uv run ruff check tools/_docs_markdown.py --fix`, `uv run mypy tools/_docs_markdown.py`, `uv run bandit tools/_docs_markdown.py`.
- `uv run pytest tests/tools/test_docs_markdown.py -v` (seq 02).
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
- One-off live run (not kept): the new function over `docs/` returns the same files, `rel_path` values, and line counts as the three copies.

## Completion criteria
- `DocFile` and `discover_md_files` exist with the contract above, and the live run matches the three copies.
- ruff, mypy, and bandit are clean and the file is under the module size gate.

## Out of Scope
- Removing or switching anything (seq 03 onward) and editing the viewer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-145451 | 20261201-145532 | Files: tools/_docs_markdown.py Added DocFile and discover_md_files; live: the new function equals the three copies on all 176 documents (path, rel_path, lines) and with a prefix (44 files); ruff, mypy, bandit, module size, docstrings pass Added DocFile and discover_md_files (with an is_file filter so a directory named like a document is skipped, as the procedure asked; no change on any real tree); live: equal to the three copies on all 176 documents; ruff, mypy, bandit, module size, docstrings pass |
| 2 | Run the tool's characterization and tests per Validation plan | N/A | — | 20261201-145505 | No test edit here; the tests are seq 02 N/A: tests are procedure seq 02 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-145505 | 20261201-165212 | Static checks pass; awaiting end-of-batch full suite validation sequence and unit gates pass |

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
- **Requirement ID**: `REQ-001` (shared `DocFile` and discovery)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tools/_docs_markdown.py`
