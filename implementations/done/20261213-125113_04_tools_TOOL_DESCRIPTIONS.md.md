## Goal

- Describe the expectation mode in both `check_adr_preservation.py` rows of
  `tools/TOOL_DESCRIPTIONS.md` — the summary-table row and the detail-table row — so the
  tool inventory stays true after the option is added (REQ-007, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan's `### Release units` is
`N/A: no release unit`)

## Assumptions

- The 20261213 pass re-located both rows at HEAD `a0fe39b21` by tool name:
  `rg -n "check_adr_preservation" tools/TOOL_DESCRIPTIONS.md` reports the summary row at
  line 120 and the detail row at line 289, matching the Plan's recorded lines; neither
  mentions an expected-change mode today.
- `tools/TOOL_DESCRIPTIONS.md` is 212942 B and is not covered by a size gate:
  `tools/check_skill_size.py` covers `rules/*.md`, `skills/**/*.md`, `prompts/*.md`,
  `templates/*.md`, `routing.md`, `AGENTS.md`, `CLAUDE.md`, and `tools/check_module_size.py`
  measures `.py` files under `scripts/` or `--scripts-dir tools/`.
- Overlap judgment (corrected Plan `Assumptions`, `tools/check_plan_target_overlaps.py` at
  HEAD `a0fe39b21`): `plans/20261213-101650_citetool001_consolidate-citation-tools.md`
  deletes three retired citation-tool rows and
  `plans/20261213-104306_toolinv001_triage-unreferenced-tools.md` removes 19 rows plus the
  prose mentions at lines 56, 58, 67 and adds a `Tool lifecycle` section. Those row sets
  are pairwise-disjoint from the two rows this Plan writes, so the overlap is compatible,
  not a conflict; because the other Plans' removals shift line numbers, both rows are
  re-located by tool name immediately before editing.
- `check_adr_preservation.py` is not in `WEAK_VERB_TOOLS`
  (`tools/check_tool_descriptions_sync.py:54-62`), and the pinned prose count on line 5
  ("the seven tools that start with `manage` or `run`") is not touched by these two rows.

## Design decisions

- Extend the existing enumerations in place rather than adding a new table or a new row:
  the summary row gains one clause after its citation-form sentence, and the detail row
  gains one sentence after the ERROR/WARNING lists, in the file's existing terse style.
- Wording states the same contract document 01 implements: `--expect-change <prefix>`
  paired with `--reason` (exit 2 on a mismatch or blank value), the matched finding is
  reported as `EXPECTED` with its reason, an unconsumed expectation is an ERROR, only
  `Related ADRs` and `Implementation References` items are eligible, and `## Approval`,
  `## Known Deviations`, invariants, decision text, and test citations are never exempted.
- The detail row's generic (`--dir docs/24_eventbus`) sentence is left unchanged: the mode
  does not apply there (Plan UNK-02 recommended option, adopted by document 01).

## Alternatives considered

- (The Plan's Design Decision table leaves the Alternatives column empty for row 4: the row
  must change because the file is the documented inventory, and only its wording changes.)
- Documenting the mode only in the tool docstring: rejected — `tools/TOOL_DESCRIPTIONS.md`
  is the inventory operators read, and REQ-007 exists precisely because an inventory that
  omits a finding class is stale in the drift sense the Plan's Issue describes.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Re-locate the two rows by tool name (`rg -n "check_adr_preservation"
   tools/TOOL_DESCRIPTIONS.md`), not by the recorded line numbers, in case a sibling Plan
   already edited the file (Plan Assumptions).
2. Extend the summary row (line 120): after the citation-form clause, add that a
   `--expect-change`/`--reason` pair reports a named `Related ADRs` or `Implementation
   References` item as an expected change (REQ-007).
3. Extend the detail row (line 289): add one sentence covering pairing and exit 2, the
   `EXPECTED` report with its reason and count, the unused-expectation ERROR, the eligible
   classes, and that `## Approval`, `## Known Deviations`, invariants, decision text, and
   test citations stay protected (REQ-007).

### Method
- Match the file's existing idiom inside the row: semicolon-separated clauses, backticked
  options and section names, exit codes in parentheses. No new lines, no new table cells.
- Keep verbs descriptive of what the tool reports; the naming-convention check applies to
  file names, and line 5's pinned weak-verb prose count is not part of these rows.

### Details
- The summary row is the one-line inventory entry; the detail row is the reference-grade
  entry. Both must agree on the eligible classes, so a reader cannot get different rules
  from the two tables (AC-6).
- No other row is touched: the rows for `check_workitem_traceability.py`, the prose
  paragraph at `tools/TOOL_DESCRIPTIONS.md:252` about `_tool_common.py`, and every other
  tool stay as they are.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` compares documented `.py` names with the live
  `tools/` directory: no tool is added or removed, so it stays green (Plan row 4 validation).
- `tests/tools/test_check_tool_descriptions_sync.py` stays unchanged and passes, including
  `test_the_weak_verb_prose_count_matches_the_dict` (`not affected: no tool is added and
  `WEAK_VERB_TOOLS` is unchanged`).
- No generated-reference domain is touched: `generate_reference_table.py --check` inputs are
  unchanged (`not affected: no generated-reference domain is touched`).

## Security considerations

- The wording must not overstate the mode: it names the two eligible item classes, the
  mandatory reason, and the fail-closed rules, so the documentation cannot be read as a
  general way to waive ADR content protection (AC-5, AC-6).

## Rollback considerations

- N/A: revert the commit — two documentation rows, no stored data or configuration touched.

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` exits 0 (AC-6).
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q` exits 0, including the
  pinned weak-verb prose count test (Plan row 4 validation).
- `uv run python tools/check_docs_content_policy.py --strict` and `uv run python
  tools/check_docs_quality.py` exit 0.
- `uv run python tools/detect_stale_references.py`-style reference checks and
  `uv run python tools/run_validation_gates.py` report nothing new for this file.

## Completion criteria

- Both the summary row and the detail row describe `--expect-change`, `--reason`, and the
  `EXPECTED` class with the same eligibility limit (AC-6, REQ-007).
- `tools/check_tool_descriptions_sync.py` and its tests exit 0 unmodified.

## Out of Scope

- The rows of the retired tools owned by `citetool001` and `toolinv001` and the `Tool
  lifecycle` section those Plans add are not written here.
- `docs/*.md` is out of scope for this Plan (`docs/*.md`: N/A): the protected-content rule
  at `docs/00_governance/governance_01_documentation-policy.md:386` is unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261213-163450 | 20261213-163535 | Files: tools/TOOL_DESCRIPTIONS.md. Rows re-located by tool name per Procedure step 1: summary row 121 and detail row 289 (the plan recorded 120 and 289 because the file changed after the Evidence revision). Summary row extended with the --expect-change/--reason expected-change clause; detail row extended with the pairing rule, the eligible finding class, the unconsumed-preference rule, the exit-code contract, and the protected classes. |
| 2 | Add or update tests per Validation plan | N/A | 20261213-163535 | 20261213-163535 | N/A: no test change; tests/tools/test_check_tool_descriptions_sync.py passes unchanged, including the pinned weak-verb prose count test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-163535 | 20261213-165616 | check_tool_descriptions_sync.py exit 0 (AC-6); its tests pass; run_validation_gates.py exit 0 over the batch four changed files. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261213-163535 | 20261213-163535 | N/A: the changed file is the tool inventory itself; no docs/00_index.md task-scope row applies. |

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
- **Requirement ID**: REQ-007 (the tool description rows document the option)
- **Source issue**: `issues/20261211-104230_adrpres001_adr-preservation-mode.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-004519_adrpres001_adr-preservation-mode.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-125113
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
