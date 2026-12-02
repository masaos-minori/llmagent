## Goal
Make `set_generated_at` overwrite the value of the Traceability `Generated at` bullet (and of a present leading `Generated at:` line), never prepend a line, replace the token only on those two line forms, and reject a block that has neither (`REQ-001`); update the tests (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `set_generated_at`, its call in `render_document`, the unused `_GENERATED_AT_PLACEHOLDER` constant, the module docstring, and the companion test module.
- Not in scope: timestamp and path allocation, the collision check, spec parsing, reference resolution, and the checker run after writing.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- `set_generated_at` and `render_document` have no caller outside the module and its tests (searched in Step 3 of the Plan).
- The leading `Generated at:` line stays supported (rewritten when present) so existing specs and the current fixture keep working; the branch that adds a line is removed. This supersedes the behavior recorded in the archived Plan wftool005 (Decision 4) and its test, as the Issue requires.
- `render_document` runs before any write (in `main`'s validation block), so the new error is raised before any file is written and `main` already maps `GenerationError` to exit 2.

## Design decisions
- Process the block line by line: a line starting with `Generated at:` gets its value replaced; a line matching the bullet `- **Generated at**:` (any indent) gets its value replaced; no other line changes, so a quoted token elsewhere survives.
- Count the replaced lines and raise `GenerationError` naming the issue id when the count is zero, instead of prepending.

## Alternatives considered
Rejected: keeping the whole-body token replacement (it rewrites quoted tokens) and keeping the prepend branch (it adds a line the template does not define and leaves the template's own field unset).

## Implementation
### Target file
`tools/generate_issue_batch.py`

### Procedure
1. Change the signature to `set_generated_at(body: str, timestamp: str, issue_id: str) -> str` and rewrite it as described under Method.
2. In `render_document`, pass `block.issue_id` as the third argument.
3. Remove the constant `_GENERATED_AT_PLACEHOLDER`, which no longer has a use (keep `_GENERATED_AT_PREFIX`); add a compiled pattern for the bullet, `_GENERATED_AT_FIELD_RE` (new), matching `^(\s*- \*\*Generated at\*\*:).*$`.
4. Rewrite the module docstring sentence "the `Generated at` field is set to the block's allocated timestamp; no other content changes" to: the value of the Traceability bullet `- **Generated at**:` and of a leading `Generated at:` line, when the block has one, is overwritten with the block's allocated timestamp whatever text it held; a block with neither is rejected; no other content changes.

### Method
- Implementation: `lines = body.splitlines()`; for each index, if `line.startswith(_GENERATED_AT_PREFIX)` set `lines[index] = f"Generated at: {timestamp}"`; else if the bullet pattern matches, set `lines[index] = f"{match.group(1)} {timestamp}"`; count both; after the loop raise `GenerationError(f"issue {issue_id!r} has no Generated at field: add the Traceability '- **Generated at**:' line or a leading 'Generated at:' line")` when the count is zero; return `"\n".join(lines)`.
- Keep the function free of side effects and under the module's complexity level (the module's highest is B, `parse_spec`).
- Run `uv run ruff format` and `uv run ruff check --fix` on the module.

### Details
- Behavior table to test: leading line only -> rewritten; bullet only -> rewritten, first line stays the heading; both -> both rewritten; neither -> error, no file written; a prose line that quotes the token -> unchanged.
- The final newline is added by `_write_documents`; do not add one in `set_generated_at`.

### Companion test files
- `tests/tools/test_generate_issue_batch.py`
  - Procedure: Replace the test that asserts the line is added when absent with tests for: the bullet overwritten with arbitrary text and with the template placeholder (first line stays `# `, remainder unchanged), a quoted token in prose left unchanged, the leading line rewritten, both forms rewritten, and the neither case (exit 2, no file created, message names the block id); keep the other tests, which use the leading-line fixture.
  - Validation: `uv run pytest tests/tools/test_generate_issue_batch.py -v` passes.

## Compatibility considerations
Behavior change by design: a spec with neither form now fails (exit 2) instead of getting a prepended line; the error names the block and the fix. A spec with the leading line or the bullet keeps working.

## Security considerations
N/A: local file generation; no new input surface.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_issue_batch.py -v`.
- `uv run ruff format --check tools/generate_issue_batch.py`; `uv run ruff check tools/generate_issue_batch.py`; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/generate_issue_batch.py -c pyproject.toml`.
- Smoke: `uv run python tools/generate_issue_batch.py --dry-run <two-block spec>` in a scratch copy prints the planned paths and writes nothing; a spec block without the field exits 2.

## Completion criteria
- A generated issue ends with the allocated timestamp in its Traceability field and a heading on the first line; no line is added.
- The neither case fails before any write; all listed tests and static checks pass.

## Out of Scope
- Other tools, the spec grammar, and the checker (rows 3 and 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tools/generate_issue_batch.py`, `tests/tools/test_generate_issue_batch.py`; stale check clean |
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
- **Requirement ID**: `REQ-001`, `REQ-002` (Generated at contract; tests)
- **Source issue**: issues/20261202-153146_pipeaudit002_issue-batch-generated-at.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154626_pipeaudit002_issue-batch-generated-at.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161351
- **Related target files**: `tools/generate_issue_batch.py`, `tests/tools/test_generate_issue_batch.py`
