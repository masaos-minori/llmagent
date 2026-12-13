## Goal
- Remove the three retired citation tools' rows from `tools/TOOL_DESCRIPTIONS.md` so the documented inventory matches the live `tools/` directory after Plan rows 3-5 delete the files (`REQ-006`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: retire-and-inventory

## Assumptions
- `tools/TOOL_DESCRIPTIONS.md` is a contested target: `tools/check_plan_target_overlaps.py` reports three Frozen Plans on it at HEAD `624fda63f` — this Plan, the toolinv001 Plan (15 retired one-shot rows, three prose mentions, plus a new `Tool lifecycle` section), and the compatshim001 Plan (adds a row for its new shared-base helper, refreshes the `check_compat_shims.py` cell). The row sets do not overlap; only anchors shift, so the file MUST be re-read immediately before editing.
- Line numbers in this document are locators measured at HEAD `624fda63f`, not anchors to edit blind.
- `tools/fix_procedure_citations.sh` is the only `.sh` file under `tools/`, and `tools/check_tool_descriptions_sync.py` contains no `.sh` handling: its stale-row check compares documented `.py` rows against live `tools/*.py` files, so this Plan's `.sh` row removal has no checker coupling and is a consistency edit only.
- The three tools have no detail-section entries: each name appears once in the file (verified by `rg -n` over `docs/ rules/ skills/ scripts/ tests/ tools/ .github`), so no second entry needs removal.

## Design decisions
- Row removal, no rewording of neighbors: the surviving `fix_procedure_line_citations.py` and `check_procedure_line_citations.py` rows already describe their own behavior, and `check_procedure_line_citations.py`'s row does not name a retired tool, so nothing else in the file references the deleted rows.
- No new row and no new section in this Plan: the inventory shrinks by three rows, which is what `REQ-006` asks for; the lifecycle prose section belongs to the toolinv001 Plan, not here.

## Alternatives considered
- Keep the retired rows with a "retired" annotation: rejected — `REQ-006` states the inventory must list live tools, and an annotated row keeps a name the sync check cannot pair with a file.
- Fold the removal into a later inventory pass: rejected — `tools/check_tool_descriptions_sync.py:132-136` reports a documented row whose file no longer exists, so the removal must land in the same commit as the file deletions (Plan release unit 1).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- [ ] Re-read `tools/TOOL_DESCRIPTIONS.md` and locate the three rows by their tool names, not by line number (`REQ-006`; AC-4)
- [ ] Delete the `fix_procedure_citations.sh` row (at `:215` at HEAD `624fda63f`), the `verify_procedure_citations.py` row (`:240`), and the `locate_citation_candidates.py` row (`:241`) in the same commit as Plan rows 3-5 (AC-1, AC-4)
- [ ] Run `uv run python tools/check_tool_descriptions_sync.py` and confirm it reports no issue for the three deleted files before committing (AC-4)

### Method
- Row deletion only: no cell rewording, no row addition, no reordering of the remaining rows.

### Details
- Removing three rows shifts every later row's line number by up to three; sibling Plans land in between, so re-locate rather than re-apply numbers after any rebase (Plan Risks).
- The `fix_procedure_line_citations.py` row and the `check_procedure_line_citations.py` row keep their text byte-identical: they are the surviving pair the Plan's `REQ-005` pins.
- The file's naming-convention prose at `:5` names `WEAK_VERB_TOOLS` and the count of weak-verb tools; this Plan changes no entry of `WEAK_VERB_TOOLS`, so that sentence is not touched (the three retired tools do not start with an allowed-verb exception name).

## Compatibility considerations
- `tests/tools/test_check_tool_descriptions_sync.py` is unchanged and must keep passing: it tests the checker's behavior over fixtures, not this file's content (row's Related Tests).
- Documents under `docs/` that describe the citation workflow name the surviving tools; `tools/check_skill_size.py` and the documentation gates are unaffected because this file is not a covered instruction file — the Plan's Validation plan runs `tools/run_validation_gates.py` to confirm.
- After this row lands, `tools/` and `tools/TOOL_DESCRIPTIONS.md` agree for the citation family: two documented tools, two live files (AC-4).

## Security considerations
- N/A: documentation-only edit; no executable behavior changes.

## Rollback considerations
- Revert this row's change together with the three file deletions (they are one commit in the Plan's release unit); reverting the row removal alone leaves documented rows whose files are gone, which `tools/check_tool_descriptions_sync.py` reports as a stale row.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` — exit 0, no stale documented row and no unmentioned `tools/` file (AC-4).
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` — unchanged tests pass (AC-4).
- `rg -n "verify_procedure_citations|locate_citation_candidates|fix_procedure_citations\.sh" tools/TOOL_DESCRIPTIONS.md` — no matches.
- `uv run python tools/detect_stale_references.py` on this document and on the Plan, plus `uv run python tools/run_validation_gates.py` after the release unit lands (AC-6).

## Completion criteria
- The three rows are absent from `tools/TOOL_DESCRIPTIONS.md`, and every other row is byte-identical to its pre-change text.
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 on the committed tree (AC-4).
- The file's row count is three lower than before the commit.

## Out of Scope
- Adding a `Tool lifecycle` section or retiring the 15 one-shot rows: that is the toolinv001 Plan's row 16.
- Modifying `tools/check_tool_descriptions_sync.py` (no exemption, no new entry) or `tests/tools/test_check_tool_descriptions_sync.py`.
- Reconciling the weak-verb prose count, which no open Plan changes at HEAD.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the three retired tools' rows from `tools/TOOL_DESCRIPTIONS.md` in the release-unit commit | Completed | — | — | re-read the file first: three Frozen Plans share it adversarial verification at 4895d1cd2, rows 215 240 241 confirmed, file re-read before edit |
| 2 | Run the inventory checker and its tests for this row | Completed | — | — | three rows removed, documented row count 290 to 287, sync check exit 0, plan citation parity delta is only the line-count locator 482 to 479, no docs change required |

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
- **Requirement ID**: REQ-006, REQ-002, REQ-003
- **Source issue**: issues/20261212-130112_citetool001_consolidate-citation-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-101650_citetool001_consolidate-citation-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-175457
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
