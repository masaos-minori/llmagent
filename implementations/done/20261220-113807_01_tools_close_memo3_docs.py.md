## Goal
Retire the finished one-shot `tools/close_memo3_docs.py` (`REQ-003`: finished one-shot removal) once the maintainer has confirmed the Plan's Dispositions table (`REQ-002`: no deletion before confirmation).

## Scope
**Release unit**: tool-retirement

In scope: confirm the table, record the pre-change test baseline, delete this one script. Not in scope: its description rows (document 15) and every other tool.

## Assumptions
- Release unit `tool-retirement` (Plan `### Release units`): the sync check `tools/check_tool_descriptions_sync.py` reports a description row whose script is gone until document 15 (`tools/TOOL_DESCRIPTIONS.md`) is done, so this document is validated with the whole unit and the pass is committed once.
- Overlap judgment carried from the Plan: the open Frozen Plan `embedw001` adds one new tool's rows to `tools/TOOL_DESCRIPTIONS.md`; the edits touch different rows, so it is compatible.
- The maintainer's confirmation is a human step; if it is not given, no file is removed and the unit stays `Pending` (`REQ-002`, UNK-01 of the Plan).
- Closure evidence at plan time: `tools/close_memo3_docs.py:4-5` names the four documentation procedures of Plan mcprev006; `uv run python tools/close_memo3_docs.py --dry-run` answers `ERROR: source file not found` for each procedure; no live file or test names the script except `tools/TOOL_DESCRIPTIONS.md`.

## Design decisions
- The confirmation is the first step because it gates every deletion of the pass, not only this one (Plan D5).
- Delete with `git rm` so the removal is staged and restorable by `git revert`.

## Alternatives considered
N/A: the Plan fixed the disposition (rule R1, finished one-shot); the alternative `keep` was examined in the Plan's Design.

## Implementation
### Target file
`tools/close_memo3_docs.py` (delete)

### Procedure
1. Present the Plan's Design Dispositions table to the maintainer and record the answer in this step's Notes; stop the whole pass if it is not confirmed.
2. Record the pre-change baseline: run the full default selection with `--junitxml` into the session scratchpad (outside the repository), for example `/tmp/claude-1000/s/317954507238/scratchpad/toolretire_before.xml` (`uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" --junitxml=<path>`). Document 15 compares against it (`AC-8`).
3. Re-run `uv run python tools/close_memo3_docs.py --dry-run` and confirm every source procedure is reported not found; run `rg -lw close_memo3_docs . --glob '!.git' --glob '!**/done/**'` and confirm only `tools/TOOL_DESCRIPTIONS.md`, the Plan, and this pass's procedure documents name it.
4. Run `git rm -- tools/close_memo3_docs.py`.

### Method
Removal only; no code is written. The dry run and the search are the evidence required by `rules/pipeline.md` "Retiring a tool".

### Details
- The script closes the memo3 batch of Plan mcprev006 with hard-coded procedure paths that are all archived, so it cannot do anything now.
- No test names this script, so there is no companion test row.
- If the maintainer asks to keep it, mark steps 2-4 `N/A` in Notes and report; the Plan is then not completed.

## Compatibility considerations
One command disappears (`tools/close_memo3_docs.py`). No skill, rule, hook, CI job, or other tool names it.

## Security considerations
N/A: deletes a developer script; no input, credential, or runtime path is involved.

## Rollback considerations
Revert the retirement commit: one `git revert` restores the script, its tests, and its description rows together (`Tool lifecycle` of `tools/TOOL_DESCRIPTIONS.md`).

## Validation plan
- `test ! -e tools/close_memo3_docs.py` after the removal.
- `uv run pytest tests/tools -n logical` after the whole unit (no test names this script).
- The sync check and the description-file part are validated in document 15; until then `uv run python tools/check_tool_descriptions_sync.py` is expected to name this script's stale description rows.

## Completion criteria
- The maintainer's confirmation is recorded.
- `tools/close_memo3_docs.py` is deleted and the deletion is staged.
- No file other than the description file, the Plan, and this pass's procedures names the script.

## Out of Scope
- `tools/TOOL_DESCRIPTIONS.md` rows (document 15).
- Any other tool, including the other one-shot of this cluster (document 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the Dispositions table with the maintainer; stop the pass if not confirmed (`REQ-002`) | Completed | 20261220-115204 | 20261220-115204 | Gate for every deletion of the pass User confirmed all 8 deletions and no further taxonomy pass (AskUserQuestion, 2026-12-20) |
| 2 | Record the pre-change full-suite baseline XML (`REQ-002`) | Completed | 20261220-115204 | 20261220-115204 | Compared in document 15 (`AC-8`) Baseline junit /tmp/claude-1000/s/317954507238/scratchpad/toolretire_before.xml: 7 failed, 20208 passed (list in toolretire_before_failed.txt) |
| 3 | Re-verify the closure evidence and `git rm` `tools/close_memo3_docs.py` (`REQ-003`) | Completed | 20261220-115204 | 20261220-115204 | Dry run: 4 of 4 source procedures not found; names only in description file and procedures. Files: tools/close_memo3_docs.py (deleted) |
| 4 | Run the validation sequence for the release unit (`rules/toolchain.md`) | Completed | 20261220-115204 | 20261220-115732 | Sync check passes only after document 15 Gates select nothing for a deletion; sync check red (stale rows) until document 15: allowed red state of the release unit End-of-unit validation passed: full default selection 7 failed/20148 passed, failing set identical to the baseline (same 7); check_tool_descriptions_sync, run_validation_gates drift, check_skill_size, check_skills_references, check_module_size (tools) clean; AC-7 search: no live reference |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261220-111834_toolretire001_retire-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-112906_toolretire001_retire-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-113807
- **Related target files**: `tools/close_memo3_docs.py`
