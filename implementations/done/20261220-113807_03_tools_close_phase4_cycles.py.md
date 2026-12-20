## Goal
Retire `tools/close_phase4_cycles.py` (closer of the Phase 4 cycles; imports the three family modules below it) as a member of the closed Phase 4 taxonomy family, together with its test module `tests/tools/test_close_phase4_cycles.py` (`REQ-004`: remove the family and its six tests as one unit). This document also holds the maintainer gate for the whole family (`REQ-002`, UNK-02).

## Scope
**Release unit**: tool-retirement

In scope: delete `tools/close_phase4_cycles.py` and `tests/tools/test_close_phase4_cycles.py`. Not in scope: the other family members (their own documents) and the description rows (document 15).

## Assumptions
- Release unit `tool-retirement` (Plan `### Release units`): the sync check `tools/check_tool_descriptions_sync.py` reports a description row whose script is gone until document 15 (`tools/TOOL_DESCRIPTIONS.md`) is done, so this document is validated with the whole unit and the pass is committed once.
- Overlap judgment carried from the Plan: the open Frozen Plan `embedw001` adds one new tool's rows to `tools/TOOL_DESCRIPTIONS.md`; the edits touch different rows, so it is compatible.
- Closure evidence at plan time: Plan mdqmcp010 (the origin of the family) is archived; all 53 `tests/mcp_servers/mdq/test_*.py` modules carry `pytestmark`; `uv run python tools/check_test_taxonomy.py` reports no findings; the family's consumers are its own members, their test modules, and the description file.
- Document 01's confirmation gate has passed; this document adds the second gate (UNK-02) for the whole family.

## Design decisions
- Importers are removed before the modules they import (order of rows 3, 5, 7, 9, 11, 13), so no intermediate state has a dangling import.
- Delete the script and its test module in one `git rm` so no test is left without its subject.

## Alternatives considered
N/A: disposition fixed by the Plan (rule R1, closed family); keeping only part of the family was rejected because the members import each other.

## Implementation
### Target file
`tools/close_phase4_cycles.py` (delete)

### Procedure
1. Ask the maintainer whether a taxonomy pass beyond the MDQ test modules is planned (UNK-02 of the Plan; 644 of 769 test modules carry no `pytestmark`). If one is planned, stop: mark every Phase 2 document `N/A` in Notes, keep the family, and report.
2. Confirm the family's closure still holds: `uv run python tools/check_test_taxonomy.py` reports no findings and every `tests/mcp_servers/mdq/test_*.py` module carries `pytestmark` (`rg --files-without-match pytestmark tests/mcp_servers/mdq --glob 'test_*.py'` prints nothing).
3. Run `rg -lw close_phase4_cycles tools tests --glob '*.py'` and confirm every hit is imported by nothing outside this family (it is the last importer).
4. Run `git rm -- tools/close_phase4_cycles.py tests/tools/test_close_phase4_cycles.py`.

### Method
Removal only. The consumer search is read-only evidence required by `rules/pipeline.md` "Retiring a tool".

### Details
- The test module `tests/tools/test_close_phase4_cycles.py` has no other subject; other family test modules that also name this tool leave in their own documents.
- A hit that is a member of this family removed in a later document is expected and not a blocker; a hit anywhere else is an additional-target discovery: stop and report `Blocked`.

### Companion test files
- `tests/tools/test_close_phase4_cycles.py`
  - Procedure: Delete the module with `git rm`; it tests only `tools/close_phase4_cycles.py`.
  - Validation: `test ! -e tests/tools/test_close_phase4_cycles.py`; `uv run pytest tests/tools -n logical` collects no error from a missing module.

## Compatibility considerations
One command disappears. No skill, rule, hook, CI job, or live tool outside this family names it.

## Security considerations
N/A: deletes a developer script; no input, credential, or runtime path is involved.

## Rollback considerations
Revert the retirement commit: one `git revert` restores the script, its tests, and its description rows together (`Tool lifecycle` of `tools/TOOL_DESCRIPTIONS.md`).

## Validation plan
- `test ! -e tools/close_phase4_cycles.py` and `test ! -e tests/tools/test_close_phase4_cycles.py` after the removal.
- `uv run python tools/check_test_taxonomy.py` still reports no findings (it does not use this tool).
- `uv run pytest tests/tools -n logical` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` after the whole unit.
- The sync check and the description-file part are validated in document 15; until then `uv run python tools/check_tool_descriptions_sync.py` is expected to name this script's stale description rows.

## Completion criteria
- `tools/close_phase4_cycles.py` and `tests/tools/test_close_phase4_cycles.py` are deleted and the deletion is staged. The maintainer's UNK-02 answer is recorded in the step Notes.
- No live file outside the family names the tool except the description file handled in document 15.

## Out of Scope
- `tools/TOOL_DESCRIPTIONS.md` rows (document 15).
- The other five family members and their tests, each in its own document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Ask the maintainer whether a further taxonomy pass is planned; stop Phase 2 if it is (`REQ-002`) | Completed | 20261220-115246 | 20261220-115246 | Gate for documents 03 to 13 User answered UNK-02: no taxonomy pass beyond MDQ is planned; retire the family (AskUserQuestion, 2026-12-20) |
| 2 | Re-verify the closure evidence and the consumers of `tools/close_phase4_cycles.py` (``REQ-004``) | Completed | 20261220-115246 | 20261220-115246 | check_test_taxonomy: no findings; 0 of 53 mdq modules without pytestmark (checked with rg --files-without-match; the document first said rg -L, which means --follow: corrected in documents 03-13 per Step 3b); consumer search: only the script and its test |
| 3 | `git rm` `tools/close_phase4_cycles.py` and its companion test `tests/tools/test_close_phase4_cycles.py` (``REQ-004``) | Completed | 20261220-115246 | 20261220-115246 | Importers are removed first, so no import dangles Files: tools/close_phase4_cycles.py, tests/tools/test_close_phase4_cycles.py (deleted) |
| 4 | Run the validation sequence for the release unit (`rules/toolchain.md`) | Completed | 20261220-115246 | 20261220-115732 | Sync check passes only after document 15 Sync check red until document 15: allowed red state of the release unit End-of-unit validation passed: full default selection 7 failed/20148 passed, failing set identical to the baseline (same 7); check_tool_descriptions_sync, run_validation_gates drift, check_skill_size, check_skills_references, check_module_size (tools) clean; AC-7 search: no live reference |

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
- **Requirement ID**: `REQ-002`, `REQ-004`
- **Source issue**: issues/20261220-111834_toolretire001_retire-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-112906_toolretire001_retire-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-113807
- **Related target files**: `tools/close_phase4_cycles.py`, `tests/tools/test_close_phase4_cycles.py`
