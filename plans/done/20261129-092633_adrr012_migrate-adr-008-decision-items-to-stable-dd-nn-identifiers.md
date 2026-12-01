## Goal
- Give the 27 Decision Details of ADR-008 stable `DD-NN` identifiers, rewrite ADR-008's own 47 positional citation sites (28 citation lines; the count holds at HEAD `53f63a84c` and at `6836c63a2` under the Plan's counting method, see Background) and the two dangling ADR-006 citations into identifier form, and make the preservation gate treat that rewrite as approval-neutral, without changing any decision or approval wording.

## Priority
Low

## Scope
- **In-Scope**: citation normalization in `tools/check_adr_preservation.py` with tests; `DD-NN` on ADR-008's list and its 47 in-file citation sites; the ADR-006 attribution (`:76`, `:203`); the two size-ceiling re-acceptances; the two documents that describe the gate.
- Step 3a correction 2026-12-01: `## Scope` recorded this In-Scope bullet twice identically; the duplicate is removed here.
- **Out-of-Scope**: the other 13 ADRs with a `### Decision Details` list (maintainer decision 2026-11-29: ADR-008 first); rewriting the attributed citations of ADR-008 items in other files. Corrected 2026-11-30 at HEAD `53f63a84c` with the attributed form `ADR-008 Decision Detail(s)? #N` (one match per citation site, so the range at `tools/check_db_separation.py:62` counts as one): 26 sites in 10 source files at that revision — the 7 files the Issue enumerates (`docs/23_agent/` 3 and 4, `docs/41_db/` 4 and 2, `docs/90_deployment/` 2, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` 4, `tools/check_db_separation.py` 1) plus the enumeration's omissions `scripts/db/schema_sql.py` (1), `scripts/eventbus/schema.sql` (3), and `scripts/shared/mcp_dedup.py` (2). Corrected 2026-12-01 at HEAD `db2d8bd87`: the recorded "20 sites in the 7 files the Issue enumerates" is not reproduced at any revision, because the enumerated per-file figures sum to 18, and "19 attributed citations in 8 other files" is not reproduced either; the source-file count (excluding `plans/`, `issues/`, `implementations/`, so the historical work-item documents that quote ADR-008 citations are not counted) is 28 sites in 12 files — 26 at `53f63a84c` plus `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (+1) and `tests/tools/test_legacy_memory_surface_inventory.py` (+1), both introduced by the adrr010 commit `a8be0918b`. None of these files is a modification target: they stay positional because an identifier equals the item's list number; also the invariant manifest and `adr_01_index.md` (neither cites an ADR-008 item, checked in Step 2); the convention text itself (adrr011).
- **Dependencies**: the identifier convention and the checker rules come from the adrr011 Plan (decision items and their rules); this Plan cannot be implemented before it lands. Resolved 2026-12-01 at HEAD `db2d8bd87`: adrr011 has landed and is archived, so the condition is met and this cycle generated the procedures.
  - **Depends on**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md | phase 2 | the `DD-NN` convention in `governance_01` (phase 1) and the `check_adr_structure.py` rules (phase 2) this migration must satisfy; phase 3 only documents them. Now `plans/done/20261128-230626_adrr011_adr-stable-decision-ids.md`; the reference-file anchors in this Plan (`:329`, `:337`) were re-read at HEAD `db2d8bd87` and the identifier subsection is at `:341`.

## Background
- Maintainer decisions of 2026-11-29: ADR-008 first; a citation-form rewrite inside `## Approval` or `## Known Deviations` is approval-neutral; ADR-006 `:76,203` mean ADR-008 item 22.
- Adversarial verification (Step 2): ADR-008 has 27 items (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`; heading `### Decision Details` at `:115`, items `:117-143`, unchanged at HEAD `53f63a84c`) and 47 citation sites on 28 lines, counted one site per match of `Decision Details? #?[0-9]+|Decision #?[0-9]+` and one line per matching line, which is the method the Plan records; by section: `Decision` 31 sites on 16 lines, `Summary` 4 on 1, `Approval` 4 on 4, `Invariants` 3 on 2 (two `INV-NN` lines), `Known Deviations` 2 on 2, `Rationale`, `Alternatives Considered`, `Consequences` 1 each. The same count holds at `6836c63a2`. Restricting matches to the `#` form gives 44 on 26 (Approval 2), which is a different method and not the one this Plan states, so 47 is used. Counting each number of a range separately gives 56, also not this Plan's method. The Issue's earlier counts (189 items, 107 and 151 citations) were not reproduced and are not used. Re-measured 2026-12-01 at HEAD `db2d8bd87`: 47 sites on 28 lines, the section breakdown as recorded (it sums to 47 sites and 28 lines), and ADR-008 is unchanged since `53f63a84c`; counting each number of a range separately gives 50, not the recorded 56 — the range sites are `:40` (`Decision Details #14 to #21`), `:80` (`Decision Details #15 to #17`), `:138` (item 22 cites `Decision Details #14 to #21`), so 47 + 3 = 50. Under the attributed form each number of a range carries its own attribution, so a range site reads `ADR-008 DD-14 to ADR-008 DD-21`.
- The Issue says the manifest must be regenerated. Verified false for this scope: `registry/manifests/invariant_coverage.yaml:118` and `docs/10_adr/adr_01_index.md:193` cite ADR-003's Decision Detail #15 (anchors re-read 2026-11-30 at HEAD `53f63a84c`, previously `:105` and `:192`), and no ADR-008 item is cited there (checked in Step 2).
- The Issue assumes the preservation gate yields a WARNING needing a sentence-level mapping. Verified incomplete: `tools/check_adr_preservation.py` reports ERROR for any change to `Approval`, `Known Deviations`, or an `INV-NN` line (`:137-165`, re-read 2026-11-30 at HEAD `53f63a84c`, unchanged from `6836c63a2`; previously recorded as `:136-165`), and WARNING for `Decision` (`_WARNING_SECTIONS`). ADR-006 `:203` is an `INV-07` line (ERROR) and `:76` is in `Decision` (WARNING); ADR-008's `Invariants`, `Approval`, and `Known Deviations` citations are ERROR too. So the gate itself must change, not only be reported. Anchors re-measured 2026-12-01 at HEAD `db2d8bd87`: the invariant comparison is `:137-144` (`:145` is blank), `Related ADRs` and `Implementation References` `:147-153`, test citations `:155-160`, the `_ERROR_SECTIONS` loop `:162-164`, so the ERROR-emitting code is `:137-164` rather than `:137-165` (`:165` is the first line of the WARNING loop). `test_run_validation_gates.py:118-124` pins `gate.patterns == ()` for `check_adr_preservation`, so the gate is never auto-selected for an ADR edit and must be run by hand on the migration diff; that test pins the routing entry only, not the row text, so `REQ-002` does not touch it.
- The adrr011 Plan already states that an identifier-only or citation-only edit stays in the class `governance_01:329` defines as not reopening approval, so no `governance_01` edit is needed here. Confirmed landed 2026-12-01 at HEAD `db2d8bd87`: the subsection `### ADR Decision and Invariant Identifiers` is at `:341`, with the whole-list rule at `:348`, the citation-attribution rule at `:349` ("`ADR-008 DD-04`, also when the citation sits inside ADR-008 itself"), and the identifier-only edit class at `:350`; `:329` is the general approval-neutral class and `:337` the current-contract completeness rule, as recorded. adrr011 is archived at `plans/done/20261128-230626_adrr011_adr-stable-decision-ids.md` and its rules are implemented in `tools/_adr_decision_identifier_rules.py`, so this Plan is no longer gated (see UNK-01).
- Ceilings (re-read 2026-11-30 at HEAD `53f63a84c`): ADR-008 is 55792 B and ADR-006 is 43033 B, each already equal to its recorded ceiling at `tools/_docs_size_exceptions.py:74` and `:92`, so any added text fails the docs size gate and both entries must be re-accepted. The Step 2 figures (54845 B against 54865 B, and 40950 B against 40950 B at `:65,74`) described an earlier state of the same table; the conclusion is unchanged. At `6836c63a2` ADR-008 was 55499 B against a 55499 B ceiling recorded at `:71` and ADR-006's entry was at `:89`; commit `01543a92a` raised ADR-008 to 55792 B and re-accepted the same value at `:74`, moved the ADR-006 entry to `:92`, and changed no citation line (the diff is two lines in the Verification and Consequences sections), so the citation counts are identical at both revisions.

## Problem
Positional "Decision Detail #N" citations drift when a decision list is edited, ADR-006 holds a dangling one, and the preservation gate would reject the rewrite that fixes them.

## Reason for Change
The adrr011 convention and checker rules are additive; without the migration no ADR uses them, and the gate blocks the migration as written.

## Implementation Intent
Teach the gate that `Decision Detail #N`, `Decision Details #N`, `Decision N`, and `DD-NN` are the same citation (and an added ADR attribution is reported, not hidden), then migrate ADR-008 and attribute ADR-006 in one commit with the ceilings re-accepted.

## Requirements
- `REQ-001`: `tools/check_adr_preservation.py` normalizes citation forms before comparing: positional and `DD-NN` forms of the same number compare equal; an added ADR attribution on a previously unattributed citation is reported as a WARNING needing a sentence-level mapping; a changed or removed attribution, or a changed number, stays an ERROR.
- `REQ-002`: the gate's description states the rule (`rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`).
- `REQ-003`: each of ADR-008's 27 Decision Details carries `DD-NN` equal to its list number, and its 47 positional citation sites are rewritten to the attributed form `ADR-008 DD-NN` without any other wording change. Corrected 2026-12-01 with user sign-off: the attributed form is the required one, not the bare `DD-NN` — `governance_01:349` requires a citation to name its ADR even inside that ADR, and `check_decision_identifiers` reports the plain form as an ERROR (40 findings on the simulated rewrite, 0 on the attributed form). Each number of a range is attributed separately (`ADR-008 DD-14 to ADR-008 DD-21`), which under the Plan's counting method makes each of the three range sites two sites (47 → 50). The rewrite reduces size rather than adding it: ADR-008 by 97 B and ADR-006 by 60 B, which is what makes row 5 a tightening rather than a gate failure.
- `REQ-004`: `adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` `:76` and `:203` name ADR-008 (`ADR-008 DD-22`) with no other change.
- `REQ-005`: the ceilings of ADR-008 and ADR-006 in `tools/_docs_size_exceptions.py` are re-accepted with a dated comment equal to the new sizes.
- `REQ-006`: after the change `check_adr_preservation.py` reports no ERROR for the migration diff, and the adrr011 checker rules accept the result.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_adr_preservation.py` | Modify: citation normalization and the attribution-added WARNING | The gate errors on any citation-form change in `Approval`, `Known Deviations`, and `INV-NN` lines | `REQ-001`, `REQ-006`; AC-1, AC-6 | `compare` at `:123-185` (anchors re-measured 2026-12-01 at HEAD `db2d8bd87`; `:195` is a module-level regex line outside the function, so the recorded `:123-195` was stale; previously `:123-190`), `_ERROR_SECTIONS` at `:70`, invariant comparison at `:137-144` (`:145` is blank; previously `:136-145` and `:137-145`), and the other ERROR-emitting blocks at `:147-153` (`Related ADRs`, `Implementation References`) and `:162-164` (`_ERROR_SECTIONS` loop); 11713 B (checked in Step 3, re-measured at HEAD `db2d8bd87`; below the 24576 B module limit and not in `tools/check_module_size_baseline.txt`); row 2 is this row's companion test file (Step 3c), so its steps are covered by this row's document | `tests/tools/test_check_adr_preservation.py` | Verified |
| `tests/tools/test_check_adr_preservation.py` | Modify: add cases for form-equivalence, added attribution, changed number, changed attribution | The suite has no decision-item citation case (checked in Step 3); its existing citation case is the test-citation one at `:59` (`test_removed_test_citation_is_an_error`), which covers `path.py::test` citations, not decision-item forms | `REQ-001`; AC-1 | 3686 B existing suite (checked in Step 3, re-measured at HEAD `db2d8bd87`); companion test row (Step 3c, user sign-off 2026-12-01): covered by row 1's document `### Companion test files`, so no standalone document and its `seq` is skipped | `N/A: this row is the test file` | Verified |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify: add `DD-NN` to 27 items and rewrite 47 citation sites to the attributed form `ADR-008 DD-NN` | The migration the maintainer chose | `REQ-003`; AC-3 | `### Decision Details` heading at `:115`, items `:117-143`; 47 citation sites on 28 lines under the Step 2 counting method, re-read 2026-11-30 at HEAD `53f63a84c`, confirmed identical at `6836c63a2`, and re-measured unchanged 2026-12-01 at HEAD `db2d8bd87`; three sites are ranges (`:40`, `:80`, `:138`) and five citation sites sit on list-item lines that also carry the item's own identifier (`:123`, `:125`, `:137`, `:138`, `:139`) | `N/A: documentation row, checked by the ADR checkers` | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify: attribute the citation at `:76` and `:203` | ADR-006 has 20 items, so the unattributed #22 dangles | `REQ-004`; AC-4 | `:76` (item 9 of ADR-006's own decision list, span `:64-116`) and `:203` (`INV-07`) cite #22; ADR-008 item 22 is the schema-mismatch rule at `adr_02_05_008:138` (checked in Step 2); ADR-006 holds 13 citation sites on 11 lines at HEAD `db2d8bd87`, and its list has 20 items (`:64-116`), so #22 is outside its own list | `N/A: documentation row, checked by the ADR checkers` | Verified |
| `tools/_docs_size_exceptions.py` | Modify: re-accept the two ceilings with a dated comment | Both files are already at their recorded ceilings, so any added text exceeds them — corrected 2026-12-01 at HEAD `db2d8bd87`: under the attributed rewrite both files shrink (ADR-008 55792 → 55695 B, ADR-006 43033 → 42973 B), so `check_size` (`tools/check_docs_structure.py:79-84`, a finding only when size exceeds the limit) passes without a table edit; the row stands as the table's own convention that each recorded ceiling equals the accepted size, so the two entries are tightened to the new sizes with a dated comment naming this procedure. `tools/_docs_size_exceptions.py` itself is 17047 B, under the 24576 B module limit and not in `tools/check_module_size_baseline.txt` | `REQ-005`; AC-5 | `:74` (`adr_02_05_008`: 55792, equal to the file) and `:92` (`adr_02_04_006`: 43033, equal to the file) (re-read 2026-11-30 at HEAD `53f63a84c`; previously recorded as `:65` at 54865 and `:74` at 40950, and as `:71` at 55499 and `:89` at 43033 at `6836c63a2`) | `N/A: data table, checked by check_docs_structure.py` | Verified |
| `rules/tool-gates.md` | Modify: the `check_adr_preservation.py` row states the citation rule | The row lists the sections that ERROR and does not mention citation forms | `REQ-002`; AC-2 | Row at `:54` (re-read 2026-11-30 at HEAD `6836c63a2`; previously recorded as `:53`); 20322 B against the 20480 B default limit of `tools/check_skill_size.py:48`, so the headroom is 158 B, not the 717 B recorded in Step 3 (re-measured 2026-12-01 at HEAD `db2d8bd87`); resolved with user sign-off 2026-12-01: the citation-rule clause as one sentence with the `governance_01` citation makes the row 539 B (+129 B), inside the headroom, and `tools/check_skill_size_baseline.txt` has no entry for `rules/tool-gates.md` (only a comment), so the default limit applies and no baseline entry is needed | `N/A: rules file, checked by the skill checkers` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the two `check_adr_preservation.py` rows state the citation rule | Same | `REQ-002`; AC-2 | Rows at `:110` (tool inventory) and `:247` (gate behavior) (re-measured 2026-12-01 at HEAD `db2d8bd87`; previously recorded as `:108` and `:243`, and as `:100` and `:228` before that); rows 173 B and 1016 B, file 159174 B, not covered by a size gate (`check_skill_size.py` reads skill, rule, prompt, template, `routing.md`, and `AGENTS.md` files); the `:208` note is stale — at HEAD `db2d8bd87` line 208 is the invocation-form prose paragraph and the `_tool_common.py` prose paragraph is at `:211`; neither is a row | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | `:329,337` approval-neutral class; the adrr011 subsection lands here | `REQ-001`, `REQ-006` |
| `plans/20261128-230626_adrr011_adr-stable-decision-ids.md` | The convention (`DD-NN` equals the list number, citations name the ADR) | `REQ-003`, `REQ-004` |
| `registry/manifests/invariant_coverage.yaml` | Confirms no ADR-008 item is cited (`:118` cites ADR-003; re-read 2026-11-30 at HEAD `6836c63a2`, previously `:105`) | `REQ-003` |
| `docs/10_adr/adr_01_index.md` | Same (`:193`; re-read 2026-11-30 at HEAD `6836c63a2`, previously `:192`) | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): tests show `Decision Detail #5` ≡ `DD-05` (no finding), an added `ADR-008` attribution gives a WARNING, and a changed number or changed attribution gives an ERROR.
- AC-2 (`REQ-002`): the three descriptions state the rule.
- AC-3 (`REQ-003`): 27 items carry `DD-NN`, 0 positional citations remain in ADR-008 (all 47 sites in the attributed form `ADR-008 DD-NN`, ranges attributed per number), and the diff contains no other wording change.
- AC-4 (`REQ-004`): `:76` and `:203` read `ADR-008 DD-22`.
- AC-5 (`REQ-005`): both ceilings equal the new sizes with a dated comment.
- AC-6 (`REQ-006`): `uv run python tools/check_adr_preservation.py` on the migration diff reports no ERROR, and `tools/check_adr_structure.py` passes (its decision-identifier rules live in `tools/_adr_decision_identifier_rules.py`, `check_decision_identifiers`). Simulated 2026-12-01 at HEAD `db2d8bd87`: 0 findings on the attributed rewrite and 40 on the plain form, so AC-3 and AC-6 hold only under the attributed form.

## Tests
- `REQ-001`: new cases in `tests/tools/test_check_adr_preservation.py`.
- `REQ-003` to `REQ-006`: the ADR checkers named in the Validation plan on the migration diff.

## Documentation Impact
Yes. The two ADRs, `rules/tool-gates.md`, and `tools/TOOL_DESCRIPTIONS.md` (`REQ-002` to `REQ-004`).

## Assumptions
- The 26 attributed citation sites of ADR-008 items in the 10 files outside `docs/10_adr/` stay positional (`ADR-008 Decision Detail #N`): the identifier equals the list number, so they stay correct, and the decision list is append-only under the adrr011 convention.
- Size ceilings now live in `tools/_docs_size_exceptions.py` (commit `b373a3909`); the Plans adrr007, adrr008, adrr009, and adrr010 re-accept ceilings in the same table (corrected 2026-11-29), so whichever lands later re-reads the current value, and row 5 here must do the same (UNK-02 covers the citation count; the ADR-008 value written here on 2026-11-29, 55003 B, is stale: at HEAD `53f63a84c` the recorded ceiling and the file are both 55792 B, which commit `01543a92a` raised from 55499 B, and the original Step 2 figures recorded 54865 B).
- Overlap (Step 8b, judged 2026-11-29): `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is also targeted by adrr005 and adrr009, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` by adrr004 and adrr005, `tools/TOOL_DESCRIPTIONS.md` by adrr009 and adrr011; the edits here are citation-form only, so they are compatible if those Plans land first and their line numbers are re-read.
- Design decision: an added attribution is a WARNING, not neutral, because pointing a citation at a named ADR is a meaning change that the maintainer approved for ADR-006 only; alternative considered: strip attributions before comparing, rejected because it would also hide a changed attribution. Reconciled 2026-12-01: the attributed form is now the required form for ADR-008's own citations too (`governance_01:349`, user sign-off 2026-12-01), so the migration produces added-attribution WARNINGs by design; they are expected output, not a defect, and AC-6 requires no ERROR only.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the adrr011 Plan has landed: the `DD-NN` convention and checker rules this migration must satisfy do not exist yet | Its Execution Status rows are `Pending` and `Implementation steps` unimplemented (`plans/20261128-230626_adrr011_adr-stable-decision-ids.md`, checked in Step 6) | Implement and archive the adrr011 Plan, then re-enter this Plan at Step 8 Reclassified 2026-11-29 (owner-approved integration review): the dependency is a structured `Depends on` that `tools/plan_dependency_order.py` reports as gated until adrr011 phase 2 completes, so plan-to-implementation-procedure stops there; no separate blocking Unknown is needed. Re-checked 2026-11-30 at HEAD `6836c63a2`: still gated, and the convention is absent from the source (`docs/00_governance/governance_01_documentation-policy.md` has no identifier subsection and `tools/check_adr_structure.py` has no `DD-` rule), so adrr011 stays in `plans/` and this Plan remains `Blocked` with no procedure generated. Resolved 2026-12-01 at HEAD `db2d8bd87`: adrr011 landed and is archived at `plans/done/20261128-230626_adrr011_adr-stable-decision-ids.md`; the convention is in `governance_01` § "ADR Decision and Invariant Identifiers" (`:341`) and the rules in `tools/_adr_decision_identifier_rules.py` (`check_decision_identifiers`) used by `check_adr_structure.py`, and `compute_plan_dependency_order.py` reports this Plan as Ready with no gated dependency. | False |
| UNK-02 | The citation count after adrr004, adrr005, and adrr009 edit ADR-008 | Those Plans are archived under `plans/done/` at HEAD `53f63a84c`, so the open-overlap premise no longer holds; adrr009's commit `01543a92a` changed two non-citation lines of ADR-008 | Re-measure the citation count with the Step 2 section count before generating the procedure. Resolved 2026-11-30: 47 citation sites on 28 lines at HEAD `53f63a84c`, identical to `6836c63a2` and to the recorded figure. Re-measured 2026-12-01 at HEAD `db2d8bd87`: unchanged (ADR-008 has no change since `53f63a84c`), so the procedure was generated from this count. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_adr_preservation.py` | Modify | Medium: every ADR edit passes this gate | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_check_adr_preservation.py` | Modify | Low: its own suite | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | High: 47 citation sites in an accepted ADR; 10 files outside `docs/10_adr/` cite its items with attribution | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Medium: two sentences in an accepted ADR | N/A | N/A | not applicable (rsynced) |
| `tools/_docs_size_exceptions.py` | Modify | Low: two numbers | N/A | N/A | not applicable (not rsynced) |
| `rules/tool-gates.md` | Modify | Low: one table row | N/A | N/A | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | N/A | N/A | not applicable (not rsynced) |

## Design
- Path B (7 target rows). Architecture: `check_adr_preservation.py` has no importer except `tools/_validation_gate_defs.py` and its test; no layering contract applies. Operational dependencies: none (no process, port, or lock). Historical: N/A, to be filled by `tools/fill_affected_areas.py` at freeze.
- Gate design: a `_CITE_RE` maps `Decision Details? #?N`, `Decision #?N`, and `DD-NN` to `DD-N` for the comparison of the section, the `INV-NN` line, and the list items; the attribution (`ADR-NNN ` immediately before a citation) is kept as a separate marker: added gives a WARNING with the existing sentence-level-mapping message, changed or removed gives an ERROR.
- Consequence of the attributed form (2026-12-01, user sign-off): the migration adds attribution at all 47 sites inside ADR-008, so the gate reports 47 added-attribution WARNINGs with the existing sentence-level-mapping message and exits 1. AC-6 is read as "no ERROR finding", not "exit 0". Making an added attribution inside its own ADR neutral would change `REQ-001` and needs maintainer sign-off; it is not assumed here. Under the plain form the same rewrite gives 40 `check_decision_identifiers` ERRORs, which is why AC-3 records the attributed form.
- Consumer scan (Step 3): no symbol is renamed; the new regex adds code to a file below the module gate (`wc -c` 11713 B against 24576 B): not affected.
- Predictable fallout check (Step 3): skill size: `rules/tool-gates.md` headroom 158 B (re-measured 2026-11-30 at HEAD `6836c63a2` and again 2026-12-01 at HEAD `db2d8bd87`; Step 3 recorded 717 B), one added clause — the citation-rule clause makes the row 539 B (+129 B), inside the headroom, so this is a size pass, not a blocker (see the Blocker Log); pinned counts: `rg` finds no test pinning the preservation row text — `tests/tools/test_run_validation_gates.py:118-124` pins only `gate.patterns == ()` and the drift invariant reads the row's Run cell, so adding the citation rule to the row description does not affect it; tool inventory: rows edited, none added; generated blocks: not affected; docs size ceilings: the two rows above, which the attributed rewrite lowers rather than raises.
- Validation baseline (Step 5): `radon cc` of `tools/check_adr_preservation.py` is run in the implementation phase; diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Gate and tests (`REQ-001`)**
   - [ ] Add citation normalization to `tools/check_adr_preservation.py` (`REQ-001`).
   - [ ] Add the four cases to `tests/tools/test_check_adr_preservation.py` (`REQ-001`).
2. **Phase 2: ADR text (`REQ-003`, `REQ-004`)**
   - [ ] Add `DD-NN` to the 27 items and rewrite the 47 citation sites to the attributed form `ADR-008 DD-NN` in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (`REQ-003`), attributing each number of the three range sites separately.
   - [ ] Attribute `:76` and `:203` in `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` (`REQ-004`).
3. **Phase 3: Ceilings and descriptions (`REQ-002`, `REQ-005`)**
   - [ ] Re-accept both ceilings in `tools/_docs_size_exceptions.py` (`REQ-005`).
   - [ ] Update the gate row in `rules/tool-gates.md` and the two rows in `tools/TOOL_DESCRIPTIONS.md` (`REQ-002`).
4. **Phase 4: Validation (`REQ-006`)**
   - [ ] Run `tools/check_adr_preservation.py`, `check_adr_structure.py`, `check_docs_structure.py`, the `tools/` validation sequence, and the skill checkers; no deploy step, since no `scripts/` or `config/` file changes (`REQ-006`).

### Release units
**Unit**: adr-008-migration | **Phases**: 2, 3 | **Reason**: once the ADR text grows past its ceiling, `check_docs_structure.py` fails until the ceilings are re-accepted, so the ADR edits and the ceiling change cannot be validated alone

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_adr_preservation.py` | Unit | `uv run pytest tests/tools/test_check_adr_preservation.py`; `ruff`, `mypy`, `bandit` on the file | all pass |
| `docs/10_adr/*.md` | Gate | `uv run python tools/check_adr_preservation.py`; `check_adr_structure.py`; `check_adr_reference.py` | no ERROR |
| `tools/_docs_size_exceptions.py` | Size | `uv run python tools/check_docs_structure.py` | exit 0 |
| `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md` | Checkers | skill checkers; `check_tool_descriptions_sync.py` | exit 0 |

## Risks
- **Risk**: the normalizer hides a real citation change → **Mitigation**: only form equivalence is neutral; a changed number or attribution is an ERROR, with tests for each.
- **Risk**: other Plans edit ADR-008 first and shift lines → **Mitigation**: UNK-02 re-measures before the procedure is generated; the rewrite keys on citation text, not line numbers.
- **Risk**: the rewrite changes a word besides the citation → **Mitigation**: AC-3 requires a diff of citation tokens only, checked by the preservation gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Gate and tests | Completed | 2026-11-30 | 20261201-142437 | Adversarial verification re-read at HEAD `6836c63a2` and again at HEAD `53f63a84c` after the rebase; execution gated by UNK-01 (adrr011 phases 1 and 2 unimplemented); no procedure generated. Blocker resolved 2026-12-01: adrr011 landed, so the `DD-NN` convention and the checker rules exist at HEAD `db2d8bd87`. Procedure generated this cycle: `implementations/20261201-114516_01_tools_check_adr_preservation.py.md`; row 2 is its companion (`### Companion test files`), so it has no document of its own. Executed 2026-12-01 at HEAD `f564e3e64`: the gate compares citation attributions as a multiset and skips an item's own identifier in both written forms; 21 tests pass |
| 2 | ADR text | Completed | 2026-11-30 | 20261201-142437 | Re-read at HEAD `53f63a84c`: 47 citation sites on 28 lines under the Step 2 method, identical to `6836c63a2`; the earlier "44 on 26" was the `#`-required method, so 47 is used. UNK-02 resolved. Cannot proceed while step 1's convention is absent. Procedure generated this cycle: `implementations/20261201-114516_03_docs_10_adr_adr_02_05_008_db-six-sqlite-store-separation.md.md`; counts re-measured 2026-12-01 at HEAD `db2d8bd87` (47 sites on 28 lines; the three range sites make 50 under the Plan's counting method, since each range number carries its own attribution). Executed 2026-12-01 at HEAD `f564e3e64`: ADR-008 grew 55792 -> 55820 B, not a shrink, because the 27 identifier insertions (+189 B) outweigh the citation shrink (-161 B); the cross-ADR citation at `:109` (`ADR-006 Decision Detail 20`) stays as written, so 58 of the 59 tokens changed |
| 3 | Ceilings and descriptions | Completed | 2026-11-30 | 20261201-142437 | Anchors re-read at HEAD `53f63a84c` (`:74` 55792 B, `:92` 43033 B, `TOOL_DESCRIPTIONS.md` `:108`/`:243`, `check_db_separation.py` comment `:62`); the tool-gates row headroom is 158 B, see the Blocker Log. Procedures generated this cycle: `implementations/20261201-114516_05_tools__docs_size_exceptions.py.md`, `implementations/20261201-114516_06_rules_tool-gates.md.md`, `implementations/20261201-114516_07_tools_TOOL_DESCRIPTIONS.md.md`. Row 6's size blocker resolved: the clause fits the 158 B headroom. Row 5 is tightening only: under the attributed rewrite both ADRs shrink, so the gate passes without a table edit, and the rows are kept because the table records the accepted size. Corrected after execution 2026-12-01 at HEAD `f564e3e64`: only ADR-006 shrinks (43033 -> 43021 B); ADR-008 grows 55792 -> 55820 B, so its row is a growth record and the gate does need the table edit. `check_size()` resolves the limit by basename, so the two key strings stayed byte-identical and only the integers changed. Row 6's headroom is 140 B at HEAD `f564e3e64`, not 158 B: `rules/tool-gates.md` measures 20340 B there |
| 4 | Validation | Completed | 2026-11-30 | 20261201-142437 | Not run at the time: no implementation was performed in that cycle. Run 2026-12-01 at HEAD `f564e3e64` after the implementation: the full suite is 17194 passed, 6 skipped, 17 failed, and all 17 are in `tests/integration/test_call_state_crash_injection_across_processes.py` from a pre-existing fixture mismatch (`ToolCallState` requires `args_hash`), not from this Plan's diff; `tests/tools/test_verify_plan_symbol_counts.py` fails `ruff format --check` at HEAD, also outside this diff. Coverage measures `scripts/` only, so `diff-cover` has no changed line to measure here |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The `DD-NN` convention and the `check_adr_structure.py` rules this migration must satisfy do not exist in the source (`governance_01` has no identifier subsection, `check_adr_structure.py` has no `DD-` rule), so the adrr011 dependency stays open and `compute_plan_dependency_order.py` reports this Plan as `gated`; the cycle ended `Blocked` and no procedure was generated | Yes | 2026-12-01 |
| 3 | `rules/tool-gates.md` is 20322 B against the 20480 B default limit of `tools/check_skill_size.py:48`, so the 158 B headroom cannot hold a clause stating the citation rule; the remedy is a baseline entry in `tools/check_skill_size_baseline.txt`, which is not a target row of the frozen table, so row 6 cannot be executed as scoped without amending the table | Yes | 2026-12-01 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-114516_01_tools_check_adr_preservation.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261201-114516_03_docs_10_adr_adr_02_05_008_db-six-sqlite-store-separation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-114516_04_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-114516_05_tools__docs_size_exceptions.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-114516_06_rules_tool-gates.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-114516_07_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-092633
- **Evidence revision**: db2d8bd87d74ff3538c180e3118cf178fdba57b5
  - Re-recorded 2026-12-01 at this HEAD during the procedure-generation pass. Measured against the previous
    recorded revision `53f63a84c379319811ba3f773d94222704fae7f2` (earlier: `3610235ee5df6a2815aeba2a70522a06dbeaa612`
    and `6836c63a283f2987041e1de4888f56ed77b09561`), `uv run python tools/check_evidence_freshness.py check`
    reported 11 changed and 18 unchanged cited files, because adrr011's implementation landed between that
    revision and this HEAD. Every line anchor, byte size, and citation count in this Plan was re-read at this
    HEAD, and the figures that no longer held were corrected in place with dated notes. The earlier claim that
    only `plans/20261128-230626_adrr011_adr-stable-decision-ids.md` had changed held only at `53f63a84c`.
- **Related target files**: `tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `tools/_docs_size_exceptions.py`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Background (gate ERROR, verified Step 2) | `tools/check_adr_preservation.py` | 1 | AC-1, AC-6 | new tests | Confirmed by repository evidence |
| REQ-001 | Testing Expectations | `tests/tools/test_check_adr_preservation.py` | 1 | AC-1 | pytest | Derived from confirmed evidence |
| REQ-003 | Required Changes 3 | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 2 | AC-3 | ADR checkers | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria 3; Required Changes 3 | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 2 | AC-4 | ADR checkers | Confirmed by repository evidence |
| REQ-005 | Required Changes 3; Constraints | `tools/_docs_size_exceptions.py` | 3 | AC-5 | `check_docs_structure.py` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact | `rules/tool-gates.md` | 3 | AC-2 | skill checkers | Derived from confirmed evidence |
| REQ-002 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-2 | `check_tool_descriptions_sync.py` | Derived from confirmed evidence |
