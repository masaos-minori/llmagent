## Goal
Parse Front Matter with the shared `split_front_matter` and delete the local the old local front-matter function and the `yaml` import (`REQ-004`: one parser, findings identical for every input).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_scan_front_matter`, the deleted the old local front-matter function, and the imports of this file.
- Independent of the `DocFile` switch; the tests are seq 26.

## Assumptions
- `_scan_front_matter` returns no finding unless the parse status is `ok` and the value is a mapping. For every input `split_front_matter` returns `ok` with a mapping exactly when the old local front-matter function returned `ok` with a mapping: an empty block is `ok` with `{}` in both (no keys, so no finding), a list or scalar block is not a mapping in both, and an unclosed or invalid block is an error in both (checked in Step 3a against the code and the live output).
- `yaml` is imported only for the removed function.
- The checker's output on the live tree is 734 B (warnings) with exit code 0 before the change.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Call `split_front_matter(content.splitlines())`; act only when the status is `STATUS_OK`; the mapping from the shared function is always a dictionary, so the `isinstance` check goes.

## Alternatives considered
- Keep the local function and only delegate the YAML call: rejected, the shared function already owns the delimiter and status rules.

## Implementation
### Target file
`tools/check_metadata_field_policy.py`

### Procedure
1. Add `from tools._docs_markdown import STATUS_OK, split_front_matter`.
2. In `_scan_front_matter` replace the the old local front-matter function call and the status and mapping check by `status, parsed, _ = split_front_matter(content.splitlines())` and `if status != STATUS_OK: return []`.
3. Delete the old local front-matter function and the `import yaml` line.

### Method
- Keep the finding text, the severity, and the permitted-key logic unchanged.

### Details
- Compare the live output and exit code with the values recorded before the edit: they must be byte-identical.

## Compatibility considerations
The checker's findings are unchanged for every input. The private name the old local front-matter function is removed; its four tests are removed in seq 26.

## Security considerations
N/A: a parse change on local Markdown; no new input.

## Rollback considerations
N/A: revert the commit together with seq 26.

## Validation plan
- `uv run ruff format tools/check_metadata_field_policy.py`, `uv run ruff check tools/check_metadata_field_policy.py --fix`, `uv run mypy tools/check_metadata_field_policy.py`, `uv run bandit tools/check_metadata_field_policy.py`.
- Characterization (Plan `REQ-005`): run `uv run python tools/check_metadata_field_policy.py` and compare each exit code and output hash with the values recorded before the unit's first edit; they must be equal.
- `uv run pytest tests/tools/test_check_metadata_field_policy.py -v` after seq 26 (its four tests of the private function fail before that, the allowed red state between the two members).
- After the last member of the unit: `uv run pytest tests/tools -q`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run python tools/check_compat_shims.py`.

## Completion criteria
- No the old local front-matter function and no `yaml` import remain; the live output and exit code are byte-identical to the recorded ones.
- ruff, mypy, and bandit are clean.

## Out of Scope
- Any other checker and the finding text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-150507 | split_front_matter adopted; yaml import and _extract_front_matter removed; 18-tool output identical to HEAD |
| 2 | Run the tool's characterization and tests per Validation plan | Completed | — | 20261201-165224 | Characterization: the live output (734 B) and exit code 0 must be byte-identical tests and 18-tool characterization equal to HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261201-165224 | ruff, mypy, bandit, gates pass |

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
- **Requirement ID**: `REQ-004` (Front Matter parse migrated), `REQ-005` (output unchanged)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tools/check_metadata_field_policy.py`
