## Goal
Create `tools/view_md_sections.py`, a read-only tool that prints named sections of one Markdown file and fails closed when a heading is missing, with tests including a drift guard over the real shared files (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new tool module and its companion test module.
- Not in scope: changes to `tools/_workitem_markdown.py`, `tools/view_workitem.py`, or any instruction file (row 4 uses the tool).

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- `tools/_workitem_markdown.py` provides `section_bounds(lines, heading)` (exact heading line, end at the next heading of the same or a higher level) and imports nothing from `tools`; the new tool imports it and the standard library only.
- None of the seven headings used by `issue-creator` has a heading-like line inside a fenced block, but the tool masks fenced lines anyway so a future fence cannot end a section early.
- `tools/check_tool_descriptions_sync.py` requires the first word of a public tool name to be an allowed verb: `view` is allowed.
- The tool follows the CLI and exit-code convention of `tools/TOOL_DESCRIPTIONS.md` (section "CLI and Exit-Code Convention"): `main(argv: list[str] | None = None) -> int`, `sys.exit(main())`, exit 0 success, 1 a finding, 2 a usage or environment error; read it before writing.

## Design decisions
- A thin CLI over `section_bounds`: `view_md_sections.py FILE --section "<heading line>" [--section ...]`, each heading given as the full heading line including its `#` marks and matched exactly.
- Fail closed: when any heading is missing print nothing to standard output, name the missing heading(s) on standard error, and exit 1.

## Alternatives considered
Rejected: an `awk` one-liner in the skill (silent empty output on a renamed heading, untestable), `Read` with offsets from `rg -n` (two calls, drifting line numbers), widening `tools/view_workitem.py show` (a work-item viewer whose contract rejects other paths), and splitting the shared files (the owner's decision).

## Implementation
### Target file
`tools/view_md_sections.py` (new)

### Procedure
1. Create the module with a docstring (purpose, usage line, the exit codes, the fail-closed rule), `from __future__ import annotations`, the `if __package__ in (None, ""): sys.path.insert(0, ...)` block used by the other tools, and `from tools._workitem_markdown import section_bounds`.
2. Add `REPO_ROOT = Path(__file__).resolve().parent.parent` and the function `_mask_fences` (new) that returns the lines with every line inside a fenced code block (and the fence lines) replaced by an empty string; a fence opens with a line starting with three or more backticks or tildes and closes with a line of the same character and at least the same length.
3. Add the function `extract_sections` (new) taking the lines and the requested headings and returning the found section texts (each `"\n".join(lines[start:end]).rstrip("\n")`, bounds from `section_bounds` on the masked lines, text sliced from the original lines) and the list of missing headings.
4. Add the function `_resolve_markdown_path` (new) that accepts a path relative to `REPO_ROOT` or absolute, requires the suffix `.md`, resolves it, and requires it to lie under `REPO_ROOT`; otherwise it returns a message instead of a path.
5. Add `main(argv)`: parse the positional file and a required repeatable `--section`; on a path error or an unreadable file print `error: ...` to standard error and return 2; print the sections separated by one blank line in request order and return 0; when any heading is missing print `error: heading not found: <heading> in <file>` per missing heading to standard error, print nothing to standard output, and return 1.

### Method
- Keep each function small and typed; no `print` except the CLI output through `sys.stdout.write` or `print` in `main` (the tools do print; follow `tools/find_tool.py`), comments in English.
- Run `uv run ruff format` and `uv run ruff check --fix` on the module, then the validation commands.

### Details
- Read `tools/find_tool.py` for the shape of a small read-only CLI and `tools/_workitem_markdown.py` for the exact semantics of `section_bounds` (heading match is an exact line after stripping whitespace).
- Real-file check before finishing: run the tool on `skills/DESIGN.md` and `rules/ai-execution.md` with the seven headings of row 4 and confirm 7651 B in total (3438 B and 4213 B) of 31607 B read whole before.

### Companion test files
- `tests/tools/test_view_md_sections.py` (new)
  - Procedure: Create the module (pattern of `tests/tools/test_find_tool.py`) with tests for: verbatim sections in request order separated by a blank line; a section ending at the next heading of the same or a higher level and containing a deeper heading; a heading-like line inside a fenced block not ending a section; a missing heading (empty standard output, the heading named on standard error, exit 1) including when another requested heading exists; a non-Markdown path and a path outside the repository (exit 2); a missing file (exit 2); and a drift guard that runs the tool on the real `skills/DESIGN.md` with its five `issue-creator` headings and on the real `rules/ai-execution.md` with its two, asserting exit 0 and a non-empty body for each, so a heading rename fails a test.
  - Validation: `uv run pytest tests/tools/test_view_md_sections.py -v` passes.

## Compatibility considerations
N/A: a new tool; no existing caller or file changes.

## Security considerations
The tool reads only `.md` files under the repository and writes nothing; paths outside the repository are refused (exit 2).

## Rollback considerations
N/A: revert the commit; the tool is independent.

## Validation plan
- `uv run pytest tests/tools/test_view_md_sections.py -v`.
- `uv run ruff format --check tools/view_md_sections.py tests/tools/test_view_md_sections.py`; `uv run ruff check tools/view_md_sections.py tests/tools/test_view_md_sections.py`; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/view_md_sections.py tests/tools/test_view_md_sections.py -c pyproject.toml`.
- `uv run python tools/view_md_sections.py skills/DESIGN.md --section "### Evidence labels" --section "### Confidence levels" --section "### No secrets in output" --section "### Avoid implementation-reference duplication" --section "### Docs content policy — remove"` prints the five sections (exit 0) and the same for `rules/ai-execution.md`.
- `uv run python tools/check_test_taxonomy.py` (the new test module satisfies the taxonomy gate).

## Completion criteria
- The tool prints the requested sections verbatim and fails closed; all listed tests pass, including the drift guard.
- Static checks are clean and the real-file run prints the expected sections.

## Out of Scope
- Registering the tool (row 3), the skill change (row 4), and other stages' reading.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tools/view_md_sections.py`, `tests/tools/test_view_md_sections.py`; stale check clean |
| 2 | Add or update tests per Validation plan | Completed | 20261202-165447 | 20261202-165447 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-165447 | 20261202-165447 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-001`, `REQ-002` (section printer tool and its tests)
- **Source issue**: issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-155243_pipeaudit004_step0-section-scoped-load.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161730
- **Related target files**: `tools/view_md_sections.py`, `tests/tools/test_view_md_sections.py`
