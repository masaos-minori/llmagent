## Goal
Replace the false reason of `run_refactor_validation.py` in `WEAK_VERB_TOOLS` with one that matches the repository (`REQ-006`).

## Scope
**Release unit**: tool-retirement

In scope: the reason string of one `WEAK_VERB_TOOLS` entry. Not in scope: the set of entries, the checker's logic, and `run_refactor_validation.py` itself (kept).

## Assumptions
- Release unit `tool-retirement` (Plan `### Release units`): the sync check `tools/check_tool_descriptions_sync.py` reports a description row whose script is gone until document 15 (`tools/TOOL_DESCRIPTIONS.md`) is done, so this document is validated with the whole unit and the pass is committed once.
- Overlap judgment carried from the Plan: the open Frozen Plan `embedw001` adds one new tool's rows to `tools/TOOL_DESCRIPTIONS.md`; the edits touch different rows, so it is compatible.
- At plan time no skill, rule, prompt, or doc names `run_refactor_validation.py`; two test files and one open Plan name it, so it is kept and only the reason is wrong.
- `tests/tools/test_check_tool_descriptions_sync.py` pins the number of `WEAK_VERB_TOOLS` entries (the weak-verb prose count), not their reasons, so a changed reason does not move the pin.

## Design decisions
- Change the string only: the entry stays, so the pinned count and the stale-entry check are unaffected.

## Alternatives considered
N/A: a one-string correction.

## Implementation
### Target file
`tools/check_tool_descriptions_sync.py` (delete)

### Procedure
1. Re-run `rg -lw run_refactor_validation . --glob '!.git' --glob '!**/done/**'` and confirm no file under `skills/`, `rules/`, `prompts/`, `templates/`, or `docs/` names it.
2. Edit the `run_refactor_validation.py` value in `WEAK_VERB_TOOLS` to a reason that is true: it runs the fixed per-file refactor validation sequence of `rules/toolchain.md` and is named by tests, not by a skill.
3. Run ruff format check, ruff check, mypy, and the test module below.

### Method
One-line string edit in `tools/check_tool_descriptions_sync.py`.

### Details
- Keep the line under the ruff line length; ruff format decides wrapping.
- If the search finds a skill, rule, or doc that does name the tool, keep the old reason and report the discrepancy instead of editing.

## Compatibility considerations
Behavior of the checker is unchanged; only a message source string changes.

## Security considerations
N/A: deletes a developer script; no input, credential, or runtime path is involved.

## Rollback considerations
Revert the commit; the string returns to its previous value.

## Validation plan
- `uv run ruff format --check tools/check_tool_descriptions_sync.py` and `uv run ruff check tools/check_tool_descriptions_sync.py` pass.
- `uv run mypy tools/check_tool_descriptions_sync.py` passes.
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` passes (the weak-verb count pin holds).
- `uv run python tools/check_tool_descriptions_sync.py` reports nothing.

## Completion criteria
- The reason string matches the search result of step 1.
- The four commands above pass.

## Out of Scope
- Other `WEAK_VERB_TOOLS` entries.
- Wiring `run_refactor_validation.py` into a skill.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify that no skill, rule, prompt, or doc names `run_refactor_validation.py` (`REQ-006`) | Completed | 20261220-115732 | 20261220-115732 | rg over skills, rules, prompts, templates, docs, routing, AGENTS, CLAUDE: no file names run_refactor_validation |
| 2 | Edit the reason string in `WEAK_VERB_TOOLS` (`REQ-006`) | Completed | 20261220-115732 | 20261220-115732 | WEAK_VERB_TOOLS reason replaced. Files: tools/check_tool_descriptions_sync.py |
| 3 | Run ruff, mypy, and `tests/tools/test_check_tool_descriptions_sync.py` (`rules/toolchain.md`) | Completed | 20261220-115732 | 20261220-115732 | ruff format/check, mypy, tests/tools/test_check_tool_descriptions_sync.py (9 passed), sync check: all pass |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261220-111834_toolretire001_retire-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-112906_toolretire001_retire-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-113807
- **Related target files**: `tools/check_tool_descriptions_sync.py`
