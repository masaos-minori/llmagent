## Goal
- Bring `tools/TOOL_DESCRIPTIONS.md` in line with the live `tools/` directory after the 15 retirements, and record in the same file the rule that says when a one-shot script leaves `tools/` plus the command that reproduces the unreferenced-tool inventory (`REQ-002` inventory is a recorded command, `REQ-005` inventory rows and prose follow the deletions, `REQ-006` the sync check stays green).

## Scope
**Release unit**: retire-and-sync

## Assumptions
- This document is the inventory half of the Plan's two removal phases: its row and prose removals land inside the Phase 1 and Phase 2 commits that delete the files, not in their own commit. A row removed while its file still exists is an undocumented-file finding, and a file deleted while its backticked name survives is a stale-documented finding (`tools/check_tool_descriptions_sync.py:132-136`, `rules/tool-gates.md:26`).
- The line numbers below are locators measured at HEAD `624fda63f`, not anchors, and they had already drifted before execution, so the edit pass re-read the file and located each entry by its backticked name.
- Verified at execution: the sibling row and its refreshed cell are already in this file, and the three citation rows the citetool001 procedures removed have landed, so no pending sibling edit was outstanding. That sibling Plan is still open and cites one Index row by line, which the new section shifts, so its recorded anchor needs the freshness record pass after the commit.
- `tools/fill_blast_radius.py` is the only retired tool with both an Index row and a detail row, so 15 tools correspond to 16 row entries.
- The file's `seven` in the weak-verb line at `tools/TOOL_DESCRIPTIONS.md` is pinned against `len(WEAK_VERB_TOOLS)` by `tests/tools/test_check_tool_descriptions_sync.py`. This document neither reads nor writes that sentence; it is named here only so an editor does not touch it while editing neighbouring rows.

## Design decisions
- Record the lifecycle rule inside the tools overview rather than in `rules/` or a new tool (Plan Design decision `D4`): the overview is the file the sync check already couples to the directory, and a new inventory tool would itself join the unreferenced set the Plan is shrinking.
- Edit in place with row-level deletions rather than regenerating the file: `tools/check_tool_descriptions_sync.py` derives the documented set from the file text (`tools/check_tool_descriptions_sync.py`), so a rewritten file with the same names passes or fails identically, and a regeneration would touch rows this Plan must not change (`REQ-005`).

## Alternatives considered
- Leave the rows and annotate them as retired: rejected — `_documented_tool_files` reads every backticked `*.py` name in the file (`tools/check_tool_descriptions_sync.py`, `69-71`), so an annotated row is still a documented name with no live file, which is exactly the finding `REQ-006` forbids.
- Defer the `Tool lifecycle` section to a separate documentation Plan: rejected — `REQ-002` and `REQ-005` name this file as where the rule and the command live, and the Plan's Phase 3 is the validation step that proves the removals against them.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- [ ] Re-read the file and locate each entry by its backticked tool name before editing (the Plan's Background row map gives the HEAD locators)
- [ ] Phase 1 commit (with the six cluster deletions): remove the six detail rows in the `## Test-Related Checkers` table — `build_mcp_test_backup.py` (`334`), `fix_hand_conversions.py` (`335`), `fix_helper_defs.py` (`336`), `apply_audit_conversion_cycle.py` (`337`), `render_hand_from_decisions.py` (`338`), `fix_audit_client_imports.py` (`340`) (`REQ-005`; `AC-4`)
- [ ] Phase 2 commit (with the nine rewriter and wrapper deletions): remove the nine Index rows — `fill_blast_radius.py` (`137`), `replace_hand_maintained_schemas.py` (`193`), `replace_dispatch_postcondition_doubles.py` (`194`), `normalize_test_args_hash.py` (`198`), `fix_mock_context_manager.py` (`199`), `append_journal_assertions.py` (`200`), `replace_stub_dns_pins.py` (`231`), `retarget_http_lifecycle_integration_tests.py` (`237`), `split_audit_capture_rules.py` (`238`) — and the `fill_blast_radius.py` detail row in the `## Work Items` table (`376`) (`REQ-005`; `AC-4`)
- [ ] In the same Phase 2 commit edit the three prose mentions so no retired name survives as a backticked `*.py` token: drop `replace_stub_dns_pins.py` from the `--dry-run` writer list (`56`); drop `normalize_test_args_hash.py`, `fix_mock_context_manager.py`, and `replace_stub_dns_pins.py` from the `_atomic_write.py` writer list (`58`); reword the `_audit_capture_rules.py` Index row (`67`) so the split is attributed to `normalize_audit_capture_tests.py` alone instead of naming `split_audit_capture_rules.py` (`REQ-005`, `REQ-006`; `AC-4`)
- [ ] Phase 3: add the `Tool lifecycle` (new) section with the leaving rule, the `git revert` restore path, and the two-stage inventory command (`REQ-002`, `REQ-005`; `AC-2`)

### Method
- Markdown table row deletion: delete the whole table line for each named tool, and repair the surrounding list punctuation in the three prose sentences so each stays grammatical. No other row, cell, or section heading changes, and no `WEAK_VERB_TOOLS` naming-convention line is touched (`REQ-005`).
- New section placement: `## Tool lifecycle` as a level-2 heading after `## --dry-run Convention` and before `## Index`, in the same position as the other convention sections the file already carries (`CLI and Exit-Code Convention`, `Output Format Audit`, `--format Convention`).

### Details
- `Tool lifecycle` section content (from the Plan's Design decisions `D1` and `D4`):
  - Leaving rule: a one-shot script written to change repository files leaves `tools/` in the close-out of the cycle whose Plan is archived, once its rewritten tree state is verified in the tree; a script whose operation is cycle-scoped or general stays with its reason recorded in the triage Plan.
  - Restore path: `git revert` of the removal commit, which restores the file and its inventory entries together.
  - Inventory command, two stages: stage 1 lists public tools (`ls tools/*.py` with `_`-prefixed helpers excluded); stage 2 keeps the names that no file under `skills/`, `prompts/`, `rules/`, `docs/`, `AGENTS.md`, `routing.md`, or `CLAUDE.md` names, and then the subset also unnamed by another tool or a test file, excluding the tool's own file, this file, and `tools/check_tool_descriptions_sync.py`. The Plan's Background first bullet records the command form and its HEAD result (144 public tools, 69 unnamed, 31 also unnamed by tools and tests).
- Keep the `## Work Items` table coherent after removing `fill_blast_radius.py`: the sibling `fill_affected_areas.py` row stays, because the Plan keeps that tool and the skills reference it.
- Do not add a row or mention for any of the 13 kept tools: this document's edits are limited to the 16 removals, the three prose rewords, and the new section.

## Compatibility considerations
- Historical records that name the retired tools (`plans/`, `implementations/done/`, `issues/done/`) are not edited; the sync check reads only this file and the directory, so they stay as the record of the pass that used them (`REQ-003`).
- Row anchors shift while `compatshim001` and the citetool001 procedures land; the Plan records the row map as locators for the same reason (`AC-4`).
- The 16 removed rows all sit at line `137` or later, so the deletions alone do not move anything above `## Index`. The new section does: inserting `## Tool lifecycle` before `## Index` shifts every Index row down, and `plans/20261213-162301_compatshim001_check-compat-shims-costs.md` cites one Index row by line (`tools/TOOL_DESCRIPTIONS.md`). Either place the new section after the category tables when anchor stability matters more than convention grouping, or re-run `uv run python tools/check_plan_citations.py` on that Plan after this document's Phase 3 commit and let its `check_evidence_freshness.py record --write` refresh the anchor.
- `tools/check_module_size_tools_baseline.txt` needs no edit: no baseline entry names a removed file, and a deletion cannot exceed a limit (`REQ-007`).

## Security considerations
- N/A: documentation-only edit of a Markdown inventory; no credential, config, or production code path is touched.

## Rollback considerations
- Revert the commit. Because each half of this document's work is bound to its phase's deletions by the release unit, reverting the phase commit restores the files and their entries together; reverting only this document's rows leaves undocumented live files, which `tools/check_tool_descriptions_sync.py` reports (`REQ-006`).

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` — exit 0: no undocumented live file, no stale documented name, no dangling config reference, no naming violation (`AC-5`).
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` — exit 0, including the weak-verb prose-count test that must keep passing untouched (`AC-5`).
- Run the recorded inventory command from the new `Tool lifecycle` section — the listed set contains the 13 kept tools and none of the 15 retired names (`AC-2`).
- `rg -F "<tool-name>" .` for each retired name after the commits — matches only `plans/`, `implementations/done/`, `issues/done/`, and commit history (`AC-1`).
- `uv run python tools/detect_stale_references.py` on this document and `uv run python tools/run_validation_gates.py` after the Plan's phases land (`AC-7`).

## Completion criteria
- The file carries no Index row, detail row, or prose mention for the 15 retired tools, and its documented names pair one-to-one with the live `tools/` directory for the affected set (`AC-4`, `AC-5`).
- The `Tool lifecycle` section exists, states the leaving rule, the `git revert` restore path, and the two-stage inventory command, and running that command reproduces the kept set (`AC-2`).
- No row other than the 16 removals changed, and the weak-verb naming-convention line is byte-identical (`REQ-005`).

## Out of Scope
- Editing `tools/check_tool_descriptions_sync.py`, `tests/tools/test_check_tool_descriptions_sync.py`, or any of the 13 kept tools (`AC-3`, `AC-5`).
- Editing the naming convention (`ALLOWED_VERBS`, `WEAK_VERB_TOOLS`) or the weak-verb prose count (`REQ-005`).
- Editing archived records that name a retired tool, or dispositioning the kept conversion driver and decisions tools a later inventory run will list as unreferenced.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the six cluster detail rows in the Phase 1 commit | Completed | 2026-12-13 | 2026-12-13 | release unit retire-and-sync six detail rows removed in commit ddfcd11d4, each entry located by its backticked name after re-reading the file |
| 2 | Remove the nine Index rows, the `fill_blast_radius.py` detail row, and the three prose mentions in the Phase 2 commit | Completed | 2026-12-13 | 2026-12-13 | release unit retire-and-sync nine Index rows, the fill_blast_radius detail row, and the three prose mentions removed in commit ddfcd11d4, both Plan phases landed in one commit because this file's edits cannot be split by path |
| 3 | Add the `Tool lifecycle` section with the rule and the inventory command | Completed | 2026-12-13 | 2026-12-13 | Plan Phase 3 Tool lifecycle section added after the --dry-run Convention section with the leaving rule, the git revert restore path, and the two-stage command, and the open sibling Plan's anchor was refreshed by the freshness record against commit ddfcd11d4 |
| 4 | Run the sync check, its test module, the recorded inventory command, and the gate runner | Completed | 2026-12-13 | 2026-12-13 | sync check exit 0, its 9 tests passed, size gate exit 0, the recorded command lists 127 public tools, 52 unnamed, and 15 in stage 3, the 13 kept plus the conversion driver and planning aid this document's Out of Scope anticipates, full suite 19622 passed and 1 skipped, diff-cover skipped as no scripts file changed |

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
- **Requirement ID**: REQ-002 inventory command is recorded, REQ-005 inventory follows the deletions, REQ-006 sync check stays green / AC-2, AC-4, AC-5
- **Source issue**: issues/20261212-130113_toolinv001_triage-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-104306_toolinv001_triage-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-181356
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
