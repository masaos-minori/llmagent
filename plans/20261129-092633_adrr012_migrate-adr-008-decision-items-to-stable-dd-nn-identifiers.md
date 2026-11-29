## Goal
- Give the 27 Decision Details of ADR-008 stable `DD-NN` identifiers, rewrite ADR-008's own 47 positional citations and the two dangling ADR-006 citations into identifier form, and make the preservation gate treat that rewrite as approval-neutral, without changing any decision or approval wording.

## Priority
Low

## Scope
- **In-Scope**: citation normalization in `tools/check_adr_preservation.py` with tests; `DD-NN` on ADR-008's list and its 47 in-file citations; the ADR-006 attribution (`:76`, `:203`); the two size-ceiling re-acceptances; the two documents that describe the gate.
- **Out-of-Scope**: the other 13 ADRs with a `### Decision Details` list (maintainer decision 2026-11-29: ADR-008 first); rewriting the 19 attributed citations of ADR-008 items in 8 other files (`docs/23_agent/`, `docs/41_db/`, `docs/90_deployment/`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, and a comment in `tools/check_db_separation.py`): they stay valid because an identifier equals the item's list number; the invariant manifest and `adr_01_index.md` (neither cites an ADR-008 item, checked in Step 2); the convention text itself (adrr011).
- **Dependencies**: the identifier convention and the checker rules come from the adrr011 Plan (decision items and their rules); this Plan cannot be implemented before it lands.
  - **Depends on**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md | phase 2 | the `DD-NN` convention in `governance_01` (phase 1) and the `check_adr_structure.py` rules (phase 2) this migration must satisfy; phase 3 only documents them

## Background
- Maintainer decisions of 2026-11-29: ADR-008 first; a citation-form rewrite inside `## Approval` or `## Known Deviations` is approval-neutral; ADR-006 `:76,203` mean ADR-008 item 22.
- Adversarial verification (Step 2): ADR-008 has 27 items (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:115-143`) and 47 positional citations on 28 lines, by section: `Decision` 31, `Summary` 4, `Approval` 4, `Invariants` 3 (two `INV-NN` lines), `Known Deviations` 2, `Rationale`, `Alternatives Considered`, `Consequences` 1 each. The Issue's earlier counts (189 items, 107 and 151 citations) were not reproduced and are not used.
- The Issue says the manifest must be regenerated. Verified false for this scope: `registry/manifests/invariant_coverage.yaml:105` and `docs/10_adr/adr_01_index.md:192` cite ADR-003's Decision Detail #15, and no ADR-008 item is cited there (checked in Step 2).
- The Issue assumes the preservation gate yields a WARNING needing a sentence-level mapping. Verified incomplete: `tools/check_adr_preservation.py` reports ERROR for any change to `Approval`, `Known Deviations`, or an `INV-NN` line (`:136-165`), and WARNING for `Decision` (`_WARNING_SECTIONS`). ADR-006 `:203` is an `INV-07` line (ERROR) and `:76` is in `Decision` (WARNING); ADR-008's `Invariants`, `Approval`, and `Known Deviations` citations are ERROR too. So the gate itself must change, not only be reported.
- The adrr011 Plan already states that an identifier-only or citation-only edit stays in the class `governance_01:329` defines as not reopening approval, so no `governance_01` edit is needed here.
- Ceilings: ADR-008 is 54845 B against 54865 B and ADR-006 is 40950 B against 40950 B (`tools/_docs_size_exceptions.py:65,74`); 27 identifiers (about 6 B each) and the attributions exceed both.

## Problem
Positional "Decision Detail #N" citations drift when a decision list is edited, ADR-006 holds a dangling one, and the preservation gate would reject the rewrite that fixes them.

## Reason for Change
The adrr011 convention and checker rules are additive; without the migration no ADR uses them, and the gate blocks the migration as written.

## Implementation Intent
Teach the gate that `Decision Detail #N`, `Decision Details #N`, `Decision N`, and `DD-NN` are the same citation (and an added ADR attribution is reported, not hidden), then migrate ADR-008 and attribute ADR-006 in one commit with the ceilings re-accepted.

## Requirements
- `REQ-001`: `tools/check_adr_preservation.py` normalizes citation forms before comparing: positional and `DD-NN` forms of the same number compare equal; an added ADR attribution on a previously unattributed citation is reported as a WARNING needing a sentence-level mapping; a changed or removed attribution, or a changed number, stays an ERROR.
- `REQ-002`: the gate's description states the rule (`rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`).
- `REQ-003`: each of ADR-008's 27 Decision Details carries `DD-NN` equal to its list number, and its 47 positional citations are rewritten to `DD-NN` without any other wording change.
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
| `tools/check_adr_preservation.py` | Modify: citation normalization and the attribution-added WARNING | The gate errors on any citation-form change in `Approval`, `Known Deviations`, and `INV-NN` lines | `REQ-001`, `REQ-006`; AC-1, AC-6 | `compare` at `:123-190`, `_ERROR_SECTIONS` at `:70`, invariant comparison at `:136-145` (checked in Step 2); 11713 B (checked in Step 3) | `tests/tools/test_check_adr_preservation.py` | Verified |
| `tests/tools/test_check_adr_preservation.py` | Modify: add cases for form-equivalence, added attribution, changed number, changed attribution | The suite has no citation case (checked in Step 3) | `REQ-001`; AC-1 | 3686 B existing suite (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify: add `DD-NN` to 27 items and rewrite 47 citations | The migration the maintainer chose | `REQ-003`; AC-3 | Items at `:115-143`; 47 citations on 28 lines (checked in Step 2) | `N/A: documentation row, checked by the ADR checkers` | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify: attribute the citation at `:76` and `:203` | ADR-006 has 20 items, so the unattributed #22 dangles | `REQ-004`; AC-4 | `:76` (Decision) and `:203` (`INV-07`) cite #22; ADR-008 item 22 is the schema-mismatch rule at `adr_02_05_008:138` (checked in Step 2) | `N/A: documentation row, checked by the ADR checkers` | Verified |
| `tools/_docs_size_exceptions.py` | Modify: re-accept the two ceilings with a dated comment | Both files exceed their ceilings after the edit | `REQ-005`; AC-5 | `:65` (54865) and `:74` (40950) (checked in Step 2) | `N/A: data table, checked by check_docs_structure.py` | Verified |
| `rules/tool-gates.md` | Modify: the `check_adr_preservation.py` row states the citation rule | The row lists the sections that ERROR and does not mention citation forms | `REQ-002`; AC-2 | Row at `:53`; 19763 B, headroom 717 B (checked in Step 3) | `N/A: rules file, checked by the skill checkers` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the two `check_adr_preservation.py` rows state the citation rule | Same | `REQ-002`; AC-2 | Rows at `:100` and `:228` (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | `:329,337` approval-neutral class; the adrr011 subsection lands here | `REQ-001`, `REQ-006` |
| `plans/20261128-230626_adrr011_adr-stable-decision-ids.md` | The convention (`DD-NN` equals the list number, citations name the ADR) | `REQ-003`, `REQ-004` |
| `registry/manifests/invariant_coverage.yaml` | Confirms no ADR-008 item is cited (`:105` cites ADR-003) | `REQ-003` |
| `docs/10_adr/adr_01_index.md` | Same | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): tests show `Decision Detail #5` ≡ `DD-05` (no finding), an added `ADR-008` attribution gives a WARNING, and a changed number or changed attribution gives an ERROR.
- AC-2 (`REQ-002`): the three descriptions state the rule.
- AC-3 (`REQ-003`): 27 items carry `DD-NN`, 0 positional citations remain in ADR-008, and the diff contains no other wording change.
- AC-4 (`REQ-004`): `:76` and `:203` read `ADR-008 DD-22`.
- AC-5 (`REQ-005`): both ceilings equal the new sizes with a dated comment.
- AC-6 (`REQ-006`): `uv run python tools/check_adr_preservation.py` on the migration diff reports no ERROR, and `tools/check_adr_structure.py` passes.

## Tests
- `REQ-001`: new cases in `tests/tools/test_check_adr_preservation.py`.
- `REQ-003` to `REQ-006`: the ADR checkers named in the Validation plan on the migration diff.

## Documentation Impact
Yes. The two ADRs, `rules/tool-gates.md`, and `tools/TOOL_DESCRIPTIONS.md` (`REQ-002` to `REQ-004`).

## Assumptions
- The 19 attributed citations of ADR-008 items in other files stay positional (`ADR-008 Decision Detail #N`): the identifier equals the list number, so they stay correct, and the decision list is append-only under the adrr011 convention.
- Size ceilings now live in `tools/_docs_size_exceptions.py` (commit `b373a3909`); the Plans adrr007, adrr008, adrr009, and adrr010 re-accept ceilings in the same table (corrected 2026-11-29), so whichever lands later re-reads the current value, and row 5 here must do the same (UNK-02 covers the citation count; the ADR-008 ceiling is 55003 B today, not 54865 B).
- Overlap (Step 8b, judged 2026-11-29): `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is also targeted by adrr005 and adrr009, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` by adrr004 and adrr005, `tools/TOOL_DESCRIPTIONS.md` by adrr009 and adrr011; the edits here are citation-form only, so they are compatible if those Plans land first and their line numbers are re-read.
- Design decision: an added attribution is a WARNING, not neutral, because pointing a citation at a named ADR is a meaning change that the maintainer approved for ADR-006 only; alternative considered: strip attributions before comparing, rejected because it would also hide a changed attribution.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the adrr011 Plan has landed: the `DD-NN` convention and checker rules this migration must satisfy do not exist yet | Its Execution Status rows are `Pending` and `Implementation steps` unimplemented (`plans/20261128-230626_adrr011_adr-stable-decision-ids.md`, checked in Step 6) | Implement and archive the adrr011 Plan, then re-enter this Plan at Step 8 Reclassified 2026-11-29 (owner-approved integration review): the dependency is a structured `Depends on` that `tools/plan_dependency_order.py` reports as gated until adrr011 phase 2 completes, so plan-to-implementation-procedure stops there; no separate blocking Unknown is needed. | False |
| UNK-02 | The citation count after adrr004, adrr005, and adrr009 edit ADR-008 | Those Plans are open and target the same file | Re-measure the 47 citations with the Step 2 section count before generating the procedure | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_adr_preservation.py` | Modify | Medium: every ADR edit passes this gate | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_check_adr_preservation.py` | Modify | Low: its own suite | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | High: 47 citations in an accepted ADR; 8 other files cite its items | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Medium: two sentences in an accepted ADR | N/A | N/A | not applicable (rsynced) |
| `tools/_docs_size_exceptions.py` | Modify | Low: two numbers | N/A | N/A | not applicable (not rsynced) |
| `rules/tool-gates.md` | Modify | Low: one table row | N/A | N/A | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | N/A | N/A | not applicable (not rsynced) |

## Design
- Path B (7 target rows). Architecture: `check_adr_preservation.py` has no importer except `tools/_validation_gate_defs.py` and its test; no layering contract applies. Operational dependencies: none (no process, port, or lock). Historical: N/A, to be filled by `tools/fill_affected_areas.py` at freeze.
- Gate design: a `_CITE_RE` maps `Decision Details? #?N`, `Decision #?N`, and `DD-NN` to `DD-N` for the comparison of the section, the `INV-NN` line, and the list items; the attribution (`ADR-NNN ` immediately before a citation) is kept as a separate marker: added gives a WARNING with the existing sentence-level-mapping message, changed or removed gives an ERROR.
- Consumer scan (Step 3): no symbol is renamed; the new regex adds code to a file below the module gate (`wc -c` 11713 B against 24576 B): not affected.
- Predictable fallout check (Step 3): skill size: `rules/tool-gates.md` headroom 717 B, one added clause; pinned counts: `rg` finds no test pinning the preservation row text; tool inventory: rows edited, none added; generated blocks: not affected; docs size ceilings: the two rows above.
- Validation baseline (Step 5): `radon cc` of `tools/check_adr_preservation.py` is run in the implementation phase; diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Gate and tests (`REQ-001`)**
   - [ ] Add citation normalization to `tools/check_adr_preservation.py` (`REQ-001`).
   - [ ] Add the four cases to `tests/tools/test_check_adr_preservation.py` (`REQ-001`).
2. **Phase 2: ADR text (`REQ-003`, `REQ-004`)**
   - [ ] Add `DD-NN` and rewrite the 47 citations in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (`REQ-003`).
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
| 1 | Gate and tests | Pending | — | — | |
| 2 | ADR text | Pending | — | — | |
| 3 | Ceilings and descriptions | Pending | — | — | |
| 4 | Validation | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-092633
- **Evidence revision**: 3610235ee5df6a2815aeba2a70522a06dbeaa612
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
