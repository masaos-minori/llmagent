## Goal
- Replace the ADR "always retain" rule for Alternatives Considered, the approval history, and Withdrawn ADRs with a current-state retention rule, changing the policy document, the structure and preservation checkers, the generated heading mirror, the dependent documents, and the tests together, while keeping the approval state, the pending-amendment form, and the `AAL-NNN` correspondence unchanged.

## Priority
Medium

## Scope
- **In-Scope**: `governance_01` retention, Status, Acceptance Evidence, Change Protocol, Classification, and Merge Conditions text; `tools/check_adr_structure.py` (optional Alternatives Considered, approval record format check); `tools/check_adr_preservation.py` (opt-in history-cleanup marker); `tools/generate_adr_authority.py` (render the optional heading, then regenerate the `governance_01` mirror); one consolidated Needs confirmation entry in `governance_03` for approvals that cannot be traced; the ADR Structure Check list in `governance_04`; the two `rules/tool-gates.md` rows; the `tools/TOOL_DESCRIPTIONS.md` rows of the three tools; the `adr-template.md` Alternatives Considered and Approval Record blocks; regression tests for the three tools.
- **Out-of-Scope**: rewriting or shortening any existing ADR body; deleting Withdrawn ADR files or resolving the references to ADR-010 (separate follow-up Issue); approving any pending ADR amendment; changing application code behavior (`scripts/`); introducing a pull-request review process; aligning the rest of `adr-template.md` (its Japanese text and its headings that the checker does not allow) with the checker (see UNK-03); any edit of `config/adr_authority.toml`, `governance_05`, `adr_00_document-guide.md`, `adr_01_index.md`, or `tools/check_docs_quality.py`, which hold no statement of the old rule (Assumptions).
- **Dependencies**: N/A: none. No open Issue or Plan has to land first. Two other Frozen Plans (the RAG contract drift CI Plan, ragrem010, and the memory docs gate regeneration Plan, memc006) also target some of the same files; the overlap judgment is recorded in Assumptions.

## Background
- The Current-Specification-Only Policy in `governance_01` still lists Alternatives Considered, Approval Record, and Withdrawn ADRs as always-retained content (Confirmed by repository evidence: `docs/00_governance/governance_01_documentation-policy.md:47` and the Retain row of the classification table at `:360`, checked in Step 2).
- The `ADR Acceptance Evidence Standard` wording is cited from 19 files, not 18: `governance_01`, `governance_05`, 16 of the 17 ADR files, and `tools/check_docs_quality.py` (Confirmed, corrects the Issue: `rg -l`, checked in Step 2). Renaming the heading would break all of them, so the heading and the other policy headings keep their names (D4).
- `tools/check_adr_structure.py` holds `_REQUIRED_HEADINGS` (18 headings, `Alternatives Considered` among them), `_CONDITIONAL_HEADINGS`, and `_HEADING_ORDER`; `tools/generate_adr_authority.py` renders the `governance_01` mirror from those constants and CI runs it with `--check` (Confirmed by repository evidence, checked in Step 3). The Issue lists the generator as "run only"; that is wrong: `render_header_list` numbers `_REQUIRED_HEADINGS` and has no optional heading, so the generator needs a code change (Confirmed, corrects the Issue).
- `tools/check_adr_preservation.py` reports ERROR for a changed H2 heading sequence, an `INV-NN` change, and changed `## Known Deviations` or `## Approval` text; `compare` is complexity D (22) (Confirmed by repository evidence, checked in Step 3 and Step 5).
- `tools/_adr_authority_core.py` already gives a Withdrawn ADR no authority and `tests/tools/test_adr_authority.py` covers it (Confirmed by repository evidence). ADR-010 is the only Withdrawn ADR (Confirmed); the Issue's "10 references" count differs from the 17 mentions found outside `plans/`, `issues/`, and `implementations/`, which does not change the decision (D5 defers them).
- The repository has no pull-request review flow: work is committed directly on `master`, so a commit or merge is not approval evidence (Operationally observed; user instruction recorded in project memory). The `adr-template.md` Approval Record still says `Approval Reference: Pull Request, Issue, Review record`, which contradicts D1 and is a target of this Plan (Confirmed by repository evidence, checked in Step 3).
- `issues/done/20260831-191101_govdocs003_missing_approval_record_across_adrs.md` made missing approval records a merge blocker; this change must not undo it (Explicit in issue).
- The owner confirmed decisions D1 to D6 on 2026-12-07 (Explicit in issue).

## Problem
- Mandatory Alternatives Considered and detailed approval-history content make ADRs long and costly to keep current, but approval history cannot move to Git or PR history because Git history does not prove approval. Removing required headings without updating the checkers would break CI, and loosening the preservation checker without a design would disable its protection of decisions and invariants.

## Reason for Change
- The policy and its checkers must change together in one commit so the documents and the gates never disagree. The change is not time-critical, but the current rules force new ADRs to carry content that no longer serves the current specification.

## Implementation Intent
- Deliver the Issue's confirmed decisions: D1 minimal in-ADR approval record cross-referenced with the ledger, no external dependency; D2 grandfather existing task-level approvals and register untraceable ones as Needs confirmation; D3 opt-in history cleanup guarded by an explicit in-ADR marker with Decision, invariants, and `## Approval` protected in every case; D4 Alternatives Considered optional, never forbidden, no bulk rewrite; D5 keep Withdrawn ADR files and the Index reference; D6 run the standard pipeline without rewriting ADR bodies.
- Order inside the single commit: checkers first (with their tests), then the generator and the regenerated mirror, then `governance_01`, then the dependent documents.

## Requirements
- `REQ-001`: `governance_01` states the current-state retention rule instead of the always-retain exception for Alternatives Considered, Approval Record, and Withdrawn ADRs, and the classification table (Retain, Rewrite, Remove, Move, Needs confirmation) follows it (D1, D4, D5).
- `REQ-002`: The ADR Acceptance Evidence Standard is redefined around the minimal in-ADR approval record and the ledger cross-reference, forbids inferred approval and Git or PR history as evidence, and states the grandfathering rule for existing task-level approvals (D1, D2).
- `REQ-003`: The pending amendment form and the `Current Decision Approval (pending)` to `AAL-NNN` correspondence, in the policy text and in the checkers, stay unchanged.
- `REQ-004`: Merge Conditions name the missing-evidence blocker: an Accepted ADR whose approval record is missing, malformed, or inferred.
- `REQ-005`: `check_adr_structure.py` treats `Alternatives Considered` as an optional heading between `Rationale` and `Consequences`, keeps the approval-state and `AAL` checks, and reports a missing or malformed approval record of an Accepted ADR.
- `REQ-006`: `check_adr_preservation.py` accepts the removal of `## Alternatives Considered` only when the new ADR text carries the history-cleanup marker, and keeps Decision, invariants, `## Approval`, Known Deviations, and the citation checks protected in every case.
- `REQ-007`: `generate_adr_authority.py` renders the optional heading and the `governance_01` mirror is regenerated; `--check` reports no diff and a test pins the mirror to the checker constants.
- `REQ-008`: The dependent statements (`governance_04` ADR Structure Check, the two `rules/tool-gates.md` rows, the `tools/TOOL_DESCRIPTIONS.md` rows, the `adr-template.md` blocks) match the new behavior, and no document keeps a statement of the old always-retain rule.
- `REQ-009`: Regression tests cover the new structure, approval-format, marker, and mirror behavior, and every existing ADR still passes every ADR checker without an edit.
- `REQ-010`: Existing task-level approvals that cannot be traced to a recorded instruction are registered as one Needs confirmation entry in `governance_03`; no approval record or evidence is created and no ADR body is edited (D2, D6).
- `REQ-011`: Withdrawn ADRs keep their files and the Index reference, and a Withdrawn ADR does not appear in the authority graph (D5; verified, not changed).

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_adr_structure.py` | Make `Alternatives Considered` optional (new optional-heading constant, order, required list) and add the approval record format check | The checker requires the heading today and checks no approval record format | REQ-005, REQ-003, AC-1, AC-2, AC-4 | `tools/check_adr_structure.py:165` (`_REQUIRED_HEADINGS`), `:185`, `:190`, `:234` (`check_section_headings`); the module is 22025 B, under the 32768 B gate; `check_pending_approval_form` (C, 11) is not changed (checked in Step 3) | `tests/tools/test_check_adr_structure.py` | Verified |
| `tests/tools/test_check_adr_structure.py` | Cover the optional heading and the approval format cases | The tests build documents from `_REQUIRED_HEADINGS` and pin the heading order | REQ-009, REQ-005, AC-1, AC-2 | `tests/tools/test_check_adr_structure.py:127`, `:141`, `:154`, `:166`; `:190` and `:646` pin ADR file counts, which do not change (checked in Step 3) | itself | Verified |
| `tools/check_adr_preservation.py` | Add the history-cleanup marker handling in a helper outside `compare` | The checker reports the H2 change of a removed `## Alternatives Considered` as ERROR with no opt-out | REQ-006, AC-3 | `tools/check_adr_preservation.py:211` (`compare`, D 22), `:86` (`_ERROR_SECTIONS`); `compare` must not gain complexity (checked in Step 3) | `tests/tools/test_check_adr_preservation.py` | Verified |
| `tests/tools/test_check_adr_preservation.py` | Cover the marker cases and the protections that stay | No test covers an opt-in cleanup | REQ-009, REQ-006, AC-3 | `tests/tools/test_check_adr_preservation.py` exists (213 lines) and drives `compare` (checked in Step 3) | itself | Verified |
| `tools/generate_adr_authority.py` | Render the optional heading in the header-list mirror | `render_header_list` numbers `_REQUIRED_HEADINGS` and knows no optional heading | REQ-007, AC-6 | `tools/generate_adr_authority.py:168` (`render_header_list`), `:176` to `:192` (the numbering), `:60` (the imported constants) (checked in Step 3) | `tests/tools/test_generate_adr_authority.py` | Verified |
| `tests/tools/test_generate_adr_authority.py` | Pin the mirror to the new constants | The test loops over `_REQUIRED_HEADINGS` and `_CONDITIONAL_HEADINGS` only | REQ-007, REQ-009, AC-6 | `tests/tools/test_generate_adr_authority.py:25`, `:292`, `:294` (checked in Step 3) | itself | Verified |
| `docs/00_governance/governance_01_documentation-policy.md` | Rewrite the retention sentence, Status Definitions, the Acceptance Evidence Standard, the Change Protocol wording, the classification table, and Merge Conditions; regenerate the guarded mirror with the generator, never by hand | The policy states the old always-retain rule | REQ-001, REQ-002, REQ-003, REQ-004, REQ-007, AC-6, AC-7 | `docs/00_governance/governance_01_documentation-policy.md:47`, `:279`, `:292`, `:339`, `:354`, `:360`, `:391` to `:418` (generated block), `:427` (checked in Step 3) | `uv run python tools/generate_adr_authority.py --check` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Add one Needs confirmation entry for the approvals that cannot be traced, and state the cross-reference of the approval ledger to the minimal record | The inventory is the place D2 names; Part 5 Rules describe removal on approval | REQ-010, REQ-002, AC-8 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md:214` (Part 2), `:499` to `:515` (Part 5 Rules) (checked in Step 3) | `uv run python tools/check_needs_confirmation_inventory.py` | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Update the ADR Structure Check list and the section 18 pointer | The list names the required heading set and no approval record format check | REQ-008, REQ-005, AC-7 | `docs/00_governance/governance_04_documentation-checks.md:166` (section 10), `:252` (section 18) (checked in Step 3) | `uv run python tools/check_docs_structure.py` | Verified |
| `rules/tool-gates.md` | Update the preservation and structure rows without growing the file | The rows describe the old checks | REQ-008, AC-7 | `rules/tool-gates.md:54` and `:60`; the file is 20476 B with a 20480 B ceiling, so the edit must not grow it (`check_skill_size.py --headroom`, checked in Step 3) | `uv run python tools/check_skill_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the rows of the three changed tools | The rows state the old behavior | REQ-008, AC-7 | `tools/TOOL_DESCRIPTIONS.md:108`, `:118`, `:176`, `:273`, `:280`, `:290` (checked in Step 3) | `uv run python tools/check_tool_descriptions_sync.py` | Verified |
| `adr-template.md` | Mark Alternatives Considered optional and make the Approval Record block carry the minimal record, with no Git or PR reference | The template says `Approval Reference: Pull Request, Issue, Review record` and shows Alternatives Considered as always present | REQ-008, REQ-002, AC-7 | `adr-template.md:151` (Alternatives Considered), `:431` to `:445` (Approval) (checked in Step 3) | `uv run python tools/check_skills_references.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_adr_authority_core.py` | Gives a Withdrawn ADR no authority; the code behind AC-5 | REQ-011 |
| `tests/tools/test_adr_authority.py` | Already tests that a Withdrawn ADR owns nothing; AC-5 relies on it | REQ-011 |
| `config/adr_authority.toml` | Confirms no change is needed: it holds decision targets and edges, not retention or heading rules | REQ-007 |
| `tools/_adr_decision_identifier_rules.py` | Shares the protected-section helpers the structure checker imports; the new check must not clash with it | REQ-005 |
| `tools/check_needs_confirmation_inventory.py` | Defines how an inventory entry and an inline marker must correspond; the new entry must satisfy it | REQ-010 |
| `tools/check_docs_quality.py` | Exempts `Approval Record` from the duplicate-prose check by section name; confirms no change is needed | REQ-008 |
| `tools/_validation_gate_defs.py` | Maps the two ADR checkers to the gate runner; the `tool-gates.md` drift check reads it | REQ-008 |
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Cites the Acceptance Evidence Standard for `@lead`; confirms no change is needed while the heading keeps its name | REQ-002 |
| `docs/10_adr/adr_00_document-guide.md` | States no retention rule; confirms no change is needed | REQ-011 |
| `docs/10_adr/adr_01_index.md` | Holds the ADR-010 Withdrawn row (the minimal reference D5 keeps); no change needed | REQ-011 |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Carries named approval records beside a task-level one: a fixture the format check must accept | REQ-005 |
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | The Withdrawn ADR with a `### Withdrawal Approval Record`: a fixture for the format check and the authority graph | REQ-011 |
| `issues/done/20260831-191101_govdocs003_missing_approval_record_across_adrs.md` | The earlier Issue whose merge blocker this change must not undo | REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-005`): An Accepted ADR without `## Alternatives Considered` passes `check_adr_structure.py`, one with it still passes, and the heading is rejected outside the position between `Rationale` and `Consequences`.
- `AC-2` (`REQ-005`): An Accepted ADR whose `### Approval Record` is missing, lacks `Approved By`, `Approval Date`, or `Approval Reference`, uses a placeholder value (`pending`, `TBD`, empty), or carries a date that is neither `YYYY-MM-DD` nor the legacy `Not recorded` form is reported as ERROR.
- `AC-3` (`REQ-006`): Removing `## Alternatives Considered` without the marker still produces ERROR; with the marker only that section may differ; a change to Decision, an invariant, `## Approval`, or Known Deviations still reports its existing severity with the marker present; a marker naming any other section is ERROR.
- `AC-4` (`REQ-003`): The pending-amendment and `AAL-NNN` correspondence checks and their tests are unchanged and pass.
- `AC-5` (`REQ-011`): A Withdrawn ADR does not appear in the authority graph: `check_adr_authority.py` and `tests/tools/test_adr_authority.py` pass unchanged.
- `AC-6` (`REQ-007`): `uv run python tools/generate_adr_authority.py --check` reports no diff and a test shows the `governance_01` mirror equals the render of the checker constants.
- `AC-7` (`REQ-001`, `REQ-002`, `REQ-004`, `REQ-008`): Every target document that cited the old rule states the new rule; `rg -n "keeps its .Alternatives Considered. section|record of a .Withdrawn. ADR" docs rules tools adr-template.md` finds no statement of the old rule; the Acceptance Evidence Standard, Pending Amendment Form, and Classifying headings keep their names.
- `AC-8` (`REQ-010`): `governance_03` Part 2 holds the one new entry, `check_needs_confirmation_inventory.py` passes, and `git diff --stat -- docs/10_adr` lists no file.
- `AC-9` (`REQ-009`): Every existing ADR passes `check_adr_structure.py`, `check_adr_preservation.py`, `check_adr_invariant_matrix.py`, `check_adr_reference.py`, and `check_adr_authority.py` with no edit.
- `AC-10` (`REQ-008`, `REQ-009`): `uv run python tools/run_validation_gates.py` passes as the final gate, `check_skill_size.py` passes for `rules/tool-gates.md`, and the new tests pass.

## Tests
- `REQ-005`: structure checker cases for an ADR with and without the optional heading, the optional heading out of position, and the approval format (missing record, missing key, placeholder, malformed date, legacy `Not recorded`, the Withdrawn record).
- `REQ-006`: preservation cases for removal without the marker, with the marker, a marker naming a protected or unknown section, and each protection with the marker present.
- `REQ-007`: a mirror test that renders the block from the constants and compares it with the committed `governance_01` block, plus the optional-heading rendering.
- `REQ-003`, `REQ-011`: the existing pending-form, ledger, and Withdrawn-authority tests keep passing unchanged.
- `REQ-009`: a run of the five ADR checkers over all current ADRs (no fixture copies).
- `REQ-001`, `REQ-002`, `REQ-004`, `REQ-008`, `REQ-010`: the documentation checkers named in the Validation plan.

## Documentation Impact
- `docs/*.md` MUST be updated for `REQ-001`, `REQ-002`, `REQ-004`, `REQ-008`, and `REQ-010`: the governance documents named in `Implementation Target Files` (see `docs/00_index.md` "Document References by Task"), in English, recording intent, boundaries, constraints, and failure behavior of the retention rule and the approval record, with no file trees, symbol tables, or implementation-location statements. `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, and `adr-template.md` are updated because they restate the checks. The generated mirror is produced by `tools/generate_adr_authority.py` and never hand-edited.

## Assumptions
- No existing ADR body is edited (D6, Constraints). The format check and the marker are designed so all 17 current ADR files pass unchanged; a throwaway probe of the proposed format rules over the 17 files reported no failure (Step 3, 17 of 17 pass).
- The Issue's "17 existing task-level approvals" is read as the 17 ADR files. By their approval record text, five carry a dated record (ADR-003, 015, 016, 017, 018) and twelve carry `Not recorded` dates with the policy document itself as the reference (ADR-001, 002, 004, 005, 006, 007, 008, 009, 010, 012, 013, 014). All 17 stay valid by grandfathering (D2); the twelve are the untraceable set registered in one Needs confirmation entry (REQ-010). Whether the five dated ones trace to an original instruction beyond their record text is not verifiable from the repository and is stated as a limit in that entry.
- `Approval` stays protected in every case (D3). "Approval history stops being mandatory" therefore means a new ADR needs only the minimal record; an existing ADR's approval text is never removed under the cleanup marker.
- `config/adr_authority.toml`, `governance_05`, `adr_00_document-guide.md`, `adr_01_index.md`, and `tools/check_docs_quality.py` need no change: none states the old rule (Confirmed by search, Step 3). This resolves the Issue's first open question.
- Overlap judgment (Step 8b): all three findings are compatible. The RAG contract drift CI Plan (ragrem010) adds the row of a new checker to `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, and the tool table of `governance_04`; this Plan edits only existing rows of three other tools and the ADR Structure Check list of `governance_04`, so no row or section is shared. The memory docs gate regeneration Plan (memc006) updates only the `check_docs_consistency.py` row of `tools/TOOL_DESCRIPTIONS.md`. One interaction remains: `rules/tool-gates.md` has 4 B of headroom, so a Plan that adds a row (ragrem010) and this Plan (which must not grow the file) must each re-run `check_skill_size.py` against the file as the other left it; whoever lands second re-checks the size.
- The 4 B headroom of `rules/tool-gates.md` means the two row edits replace text and must not add bytes.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner confirmation of the proposed history-cleanup marker syntax: the HTML comment line `<!-- adr-history-cleanup: Alternatives Considered -->` placed on its own line directly under the `## Status` value (D3 fixes the principle, not the syntax; the Issue assigns the proposal to this Plan) | The owner has not seen the exact syntax | The owner's approval of this Plan carries the confirmation; the syntax lives in one constant of `tools/check_adr_preservation.py`, so a later change is a one-line amendment | False |
| UNK-02 | Whether the five dated approval records trace to an original instruction beyond their record text | The instructions were given in sessions that the repository does not keep | The Needs confirmation entry states the limit; the owner may confirm or add evidence later | False |
| UNK-03 | Whether `adr-template.md` should be aligned with the checker beyond the two blocks this Plan edits: it is written in Japanese and lists headings (`Migration and Rollout`, `Related Documents`, `Change History`) that `check_adr_structure.py` does not allow | A decision on the template's language and heading set | A separate Issue; this Plan edits only the Alternatives Considered and Approval Record blocks | False |
| UNK-04 | The pipeline tools map an Implementation step to a target row only through a backticked path that contains a `/`, so the repository-root file `adr-template.md` is reported as cited by no step (`generate_requirement_traceability.py` printed `unmapped`) although step 5 names it | Whether `plan-to-implementation-procedure` Step 4 and `append_plan_work_items.py` report a false Plan Gap for it | `plan-to-implementation-procedure` records `adr-template.md` as modified by step 5 by hand in the Execution Status and its final report; a tool fix for root-level paths is a separate Issue and is not part of this Plan | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_adr_structure.py` | Modify | Medium | 5 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_adr_structure.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tools/check_adr_preservation.py` | Modify | Medium | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_adr_preservation.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/generate_adr_authority.py` | Modify | Medium | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_adr_authority.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_01_documentation-policy.md` | Modify | High | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium | 63 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Medium | 16 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 125 | High (100% single author) | not applicable (not rsynced) |
| `adr-template.md` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |

## Design
Path B (more than three files, a changed checker contract). Architecture, dependency, historical, and operational analyses were run once each (Step 3); the persisted-schema check does not apply because no DDL, schema version, or migration changes.

**Architecture and dependencies.** All code targets are `tools/` modules outside the `scripts/` import-linter contract (`lint-imports`: 10 kept, 0 broken at baseline). The heading constants have exactly three importers: `generate_adr_authority.py`, `tests/tools/test_check_adr_structure.py`, and `tests/tools/test_generate_adr_authority.py` (`scan_change_consumers.py --seed _REQUIRED_HEADINGS`, text search only); all three are target rows. `check_adr_preservation.py` imports only `tools._docs_consistency_lib` and `tools._tool_common`; it shares no code with the structure checker.

**Historical analysis (30 days).** Highest-churn targets: `tools/TOOL_DESCRIPTIONS.md` (125 commits), `governance_03` (63), `rules/tool-gates.md` (16), `governance_04` (11), `governance_01` (7), `tests/tools/test_check_adr_structure.py` (6); the others have at most 5. Re-read each file before editing and change only the named text.

**Operational dependency.** None: documents and tools only; no service, port, process, or database is involved, and no `scripts/` or `config/` file changes, so there is no deploy step.

**Decisions.**
- **D1 — heading model.** Add `_OPTIONAL_HEADINGS = ("Alternatives Considered",)` and drop it from `_REQUIRED_HEADINGS`; `_HEADING_ORDER` places the optional heading after `Rationale` and the conditional headings before `Verification`. The generated mirror gains the line `Optional heading, allowed only between Rationale and Consequences`. Alternative considered: keep the heading in `_REQUIRED_HEADINGS` and add a skip set — rejected, the mirror would keep calling it required. Compatibility impact: existing ADRs all carry the heading and still pass.
- **D2 — approval record format.** For an Accepted ADR the check requires a `### Approval Record` section with `Approved By`, `Approval Date`, and `Approval Reference` bullets; a value must not be empty or a placeholder (`pending`, `TBD`, `N/A`, a dash); a date must be `YYYY-MM-DD` or start with the legacy form `Not recorded`. It reads the first record of the section only for presence and keeps ADR-003's sub-record style valid. Withdrawn and Proposed ADRs are not checked. The proposed rules passed all 17 current ADRs in a probe. Alternative considered: require a dated, referenced record for every approval — rejected, it fails the 12 grandfathered ADRs and contradicts D2 of the Issue.
- **D3 — cleanup marker.** The new ADR text carries `<!-- adr-history-cleanup: Alternatives Considered -->` on its own line under the `## Status` value (that section is not compared). A helper `strip_cleanup_sections` outside `compare` reads the marker from the new text, rejects a marker that names any section other than the permitted constant (ERROR), and removes the permitted sections from both versions before `compare` runs, so `compare` gains no complexity (baseline D, 22). Everything `compare` protects today stays protected, including `## Approval` and Known Deviations (UNK-01 for the syntax).
- **D4 — policy wording.** Keep the headings `ADR Acceptance Evidence Standard`, `ADR Pending Amendment Form`, `ADR Status Definitions`, and `Classifying ADR Content Under the Current-Specification-Only Policy`; change only their content, so the 19 citing files stay valid. The Pending Amendment Form and the `Reading an Accepted ADR with Pending Amendments` section are not edited (REQ-003).
- **D5 — Merge Conditions.** Add one blocking bullet: an Accepted ADR whose approval record is missing or malformed, or whose approval is inferred from Git or PR history. It adds to, and does not replace, the existing RACI approval bullet that the govdocs003 Issue introduced.
- **D6 — Needs confirmation entry.** One consolidated entry in `governance_03` Part 2 for the twelve undated approvals (Source File and Section name the Acceptance Evidence Standard; Evidence lists the twelve ADR ids; Required Action: the maintainer states or confirms the instruction), because an entry per ADR would register twelve identical questions. It adds no inline marker to any ADR body, which `check_needs_confirmation_inventory.py` allows (only an inline marker without an entry, or a resolved entry with a marker, is reported).
- **D7 — Withdrawn.** No checker change: authority exclusion already exists and is tested; the policy text keeps the file and the Index row and no longer calls the Withdrawn record always-retained content.

**Consumer scan (`tools/scan_change_consumers.py`, seed `_REQUIRED_HEADINGS`; testmon state not relied on).** Scripts/tools: `tools/check_adr_structure.py` (target row 1) and `tools/generate_adr_authority.py` (row 5). Tests: `tests/tools/test_check_adr_structure.py` (row 2) and `tests/tools/test_generate_adr_authority.py` (row 6). Docs: the mirror in `governance_01` (row 7). `TOOL_DESCRIPTIONS.md` row 290 names the constants (row 11). No other consumer; the scan is text search only.

**Predictable fallout check.**
- Module size: `tools/check_adr_structure.py` is 22025 B (gate 32768 B), `tools/check_adr_preservation.py` 15962 B, `tools/generate_adr_authority.py` 14802 B; the planned additions (about 2 KB, 1 KB, 0.3 KB) pass: no split row.
- Skill size: `rules/tool-gates.md` has 4 B headroom (ceiling 20480 B), so row 10 replaces text and must not grow; the other instruction files are not touched.
- Pinned counts: `tests/tools/test_check_adr_structure.py:190` and `:646` pin ADR file counts that do not change; the heading count of `_REQUIRED_HEADINGS` (18) is not asserted anywhere: not affected beyond rows 2 and 6.
- Tool inventory: no `tools/*.py` is added or removed: `check_tool_descriptions_sync.py` needs no new row, but row 11 corrects three descriptions.
- Generated blocks: the `governance_01` mirror is regenerated by the generator (row 7); `generate_reference_table.py --check` covers other domains: not affected.

## Implementation steps
Each step cites rows of `Implementation Target Files` in row order; every path is written in backticks.

1. **Phase 1: Structure checker**
   - [ ] Add the optional heading and the approval record format check (REQ-005, REQ-003; row 1 `tools/check_adr_structure.py`)
   - [ ] Add and update tests, then run them against all current ADRs (REQ-009, REQ-005; row 2 `tests/tools/test_check_adr_structure.py`)
2. **Phase 2: Preservation checker**
   - [ ] Add the marker helper and wire it before the comparison (REQ-006; row 3 `tools/check_adr_preservation.py`)
   - [ ] Add the marker and protection tests (REQ-009, REQ-006; row 4 `tests/tools/test_check_adr_preservation.py`)
3. **Phase 3: Generator**
   - [ ] Render the optional heading in the header-list mirror (REQ-007; row 5 `tools/generate_adr_authority.py`)
   - [ ] Pin the mirror to the constants (REQ-007, REQ-009; row 6 `tests/tools/test_generate_adr_authority.py`)
4. **Phase 4: Policy documents**
   - [ ] Rewrite the policy text and regenerate the mirror with `uv run python tools/generate_adr_authority.py` (REQ-001, REQ-002, REQ-003, REQ-004, REQ-007; row 7 `docs/00_governance/governance_01_documentation-policy.md`)
   - [ ] Add the Needs confirmation entry (REQ-010, REQ-002; row 8 `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Update the ADR Structure Check list (REQ-008, REQ-005; row 9 `docs/00_governance/governance_04_documentation-checks.md`)
5. **Phase 5: Dependent statements**
   - [ ] Update the two gate rows without growing the file (REQ-008; row 10 `rules/tool-gates.md`)
   - [ ] Update the three tool descriptions (REQ-008; row 11 `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Update the Alternatives Considered and Approval Record blocks (REQ-008, REQ-002; row 12 `adr-template.md`)
6. **Phase 6: Final validation (no file row)**
   - [ ] Run the five ADR checkers over all ADRs, `uv run python tools/generate_adr_authority.py --check`, the documentation checkers, and `uv run python tools/run_validation_gates.py` (REQ-009, REQ-008, AC-9, AC-10)
   - [ ] Confirm `git diff --stat -- docs/10_adr` lists no file (REQ-010, AC-8)

### Release units
**Unit**: adr-retention-cutover | **Phases**: 1, 2, 3, 4, 5 | **Reason**: the Issue requires one commit so the policy, the checkers, the generated mirror, and the tests never disagree; Phase 1 alone fails `generate_adr_authority.py --check` (the mirror still lists the heading as required), and the documents of Phases 4 and 5 describe behavior that does not exist before Phases 1 to 3.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_adr_structure.py` | Unit | `uv run pytest tests/tools/test_check_adr_structure.py -v` | New optional-heading and approval-format cases pass; existing pending-form cases unchanged |
| `tools/check_adr_preservation.py` | Unit | `uv run pytest tests/tools/test_check_adr_preservation.py -v` | Marker cases pass; protections hold with the marker |
| `tools/generate_adr_authority.py` | Unit | `uv run pytest tests/tools/test_generate_adr_authority.py tests/tools/test_adr_authority.py -v` | Mirror and Withdrawn-authority tests pass |
| All ADRs | Integration | `uv run python tools/check_adr_structure.py && uv run python tools/check_adr_preservation.py && uv run python tools/check_adr_invariant_matrix.py && uv run python tools/check_adr_reference.py && uv run python tools/check_adr_authority.py` | Exit 0 with no ADR edit |
| Generated mirror | Drift | `uv run python tools/generate_adr_authority.py --check` | No diff |
| All Python rows | Static | `uv run ruff format tools/ tests/tools/ && uv run ruff check tools/ tests/tools/ && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && uv run bandit tools/check_adr_structure.py tools/check_adr_preservation.py tools/generate_adr_authority.py -c pyproject.toml` | Clean; no new bandit finding; `compare` complexity not above D (22) |
| Module size | Gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No new violation |
| Documents and rules | Checkers | `uv run python tools/check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain deployment`, `check_needs_confirmation_inventory.py`, `check_skill_size.py`, `check_tool_descriptions_sync.py` | Pass |
| Whole change | Suite and gates | `uv run pytest tests/tools -n logical`, then `uv run python tools/run_validation_gates.py` | Pass |

Validation baseline (Step 5, recorded before any change): `radon cc -n C` on the three Python targets lists `check_pending_approval_form` (C, 11) in `tools/check_adr_structure.py`, `compare` (D, 22) in `tools/check_adr_preservation.py`, and `main` (C, 16) and `render_intentional_cycles` (C, 13) in `tools/generate_adr_authority.py`; the Plan raises none of them (D3 keeps `compare` unchanged). `vulture` at `--min-confidence 80` over the three files reports nothing. `bandit` over the three files reports 0 issues (1159 lines). The working tree equals `master` at baseline, so `diff-cover` has no changed lines to report; the 90% threshold of `rules/toolchain.md` section 7 applies to the change this Plan makes.

## Risks
- **Risk**: The new heading model or the format check rejects an existing ADR and breaks CI → **Mitigation**: the rules were probed over all 17 ADRs before the Plan (17 of 17 pass); AC-9 runs every ADR checker over every ADR; the legacy `Not recorded` form and ADR-003's sub-record style are accepted by design.
- **Risk**: The cleanup marker weakens the preservation checker's protection of decisions and approvals → **Mitigation**: the marker permits only `Alternatives Considered` (one constant), a marker naming another section is ERROR, `## Approval`, Known Deviations, invariants, and citations stay protected, and tests assert each protection with the marker present (AC-3).
- **Risk**: The generated mirror drifts from the constants and fails the CI `--check` → **Mitigation**: the generator and the regenerated block are in the same release unit and commit; a test pins the block to the constants (AC-6).
- **Risk**: Renaming a policy heading breaks the 19 citing files and the checker that reads it → **Mitigation**: D4 keeps every heading name; only content changes; `check_docs_structure.py` runs in Phase 6.
- **Risk**: `rules/tool-gates.md` has 4 B of headroom, so a longer row fails `check_skill_size.py` → **Mitigation**: row 10 replaces text and the size check runs in its validation; if the replaced text cannot shrink enough, report it instead of raising the ceiling.
- **Risk**: High-churn files (`tools/TOOL_DESCRIPTIONS.md` 125 commits, `governance_03` 63, `rules/tool-gates.md` 16 in 30 days) conflict with parallel sessions → **Mitigation**: re-read each file before the edit, change only the named text, and commit once.
- **Risk**: Wording of the new Acceptance Evidence Standard weakens approval evidence or undoes govdocs003 → **Mitigation**: the standard names Git and PR history as never evidence, forbids inferred approval, and Merge Conditions keep the existing RACI bullet and add the missing-evidence bullet (D5); the format check rejects the placeholder `pending`.
- **Risk**: The Needs confirmation entry is read as invalidating the twelve grandfathered approvals → **Mitigation**: the entry and the policy wording state they stay valid under grandfathering and only the instruction trace is unconfirmed.
- **Risk**: The pipeline tools cannot map the repository-root `adr-template.md` to a step, so a later phase may report a false Plan Gap → **Mitigation**: UNK-04 states the manual mapping (step 5); the row stays because the Issue lists the template and its Approval Record block contradicts D1.
- **Risk**: The marker comment breaks another ADR checker or the docs quality gate → **Mitigation**: the new tests put the marker in a fixture ADR and run the structure checker over it; Phase 6 runs the documentation checkers over a fixture with the marker before any real ADR uses it.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Structure checker | Completed | — | 20261209-175119 | rows 1, 2 |
| 2 | Preservation checker | Completed | — | 20261209-175119 | rows 3, 4; UNK-01 |
| 3 | Generator | Completed | — | 20261209-175119 | rows 5, 6 |
| 4 | Policy documents | Completed | — | 20261209-175119 | rows 7 to 9; row 7 regenerates the mirror |
| 5 | Dependent statements | Completed | — | 20261209-175119 | rows 10 to 12; row 10 must not grow ; adr-template.md is mapped by hand (UNK-04) |
| 6 | Final validation | Pending | — | — | no file row |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-172818_01_tools_check_adr_structure.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-172818_03_tools_check_adr_preservation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-172818_05_tools_generate_adr_authority.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-172818_07_docs_00_governance_governance_01_documentation-policy.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-172818_08_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-172818_09_docs_00_governance_governance_04_documentation-checks.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-172818_10_rules_tool-gates.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-172818_11_tools_TOOL_DESCRIPTIONS.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-172818_12_adr-template.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-171429
- **Evidence revision**: 168efceaee6010e1898de379065c372314001a25
- **Related target files**: `tools/check_adr_structure.py`, `tests/tools/test_check_adr_structure.py`, `tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py`, `tools/generate_adr_authority.py`, `tests/tools/test_generate_adr_authority.py`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/00_governance/governance_04_documentation-checks.md`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, `adr-template.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-005 | Required Changes (optional heading, approval record format check); Step 3 probe of the format rules over 17 ADRs | `tools/check_adr_structure.py` | 1 | AC-1, AC-2, AC-4 | `tests/tools/test_check_adr_structure.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (pending form and AAL correspondence unchanged) | `tools/check_adr_structure.py` | 1 | AC-1, AC-2, AC-4 | `tests/tools/test_check_adr_structure.py` | Explicit in issue |
| REQ-009 | Required Changes (regression tests); Acceptance Criteria (existing ADRs pass) | `tests/tools/test_check_adr_structure.py` | 1 | AC-1, AC-2 | `uv run pytest tests/tools/test_check_adr_structure.py -v` | Explicit in issue |
| REQ-005 | Required Changes (optional heading, approval record format check); Step 3 probe of the format rules over 17 ADRs | `tests/tools/test_check_adr_structure.py` | 1 | AC-1, AC-2 | `uv run pytest tests/tools/test_check_adr_structure.py -v` | Derived from confirmed evidence |
| REQ-006 | Required Changes (opt-in cleanup marker); D3 | `tools/check_adr_preservation.py` | 2 | AC-3 | `tests/tools/test_check_adr_preservation.py` | Explicit in issue |
| REQ-009 | Required Changes (regression tests); Acceptance Criteria (existing ADRs pass) | `tests/tools/test_check_adr_preservation.py` | 2 | AC-3 | `uv run pytest tests/tools/test_check_adr_preservation.py -v` | Explicit in issue |
| REQ-006 | Required Changes (opt-in cleanup marker); D3 | `tests/tools/test_check_adr_preservation.py` | 2 | AC-3 | `uv run pytest tests/tools/test_check_adr_preservation.py -v` | Explicit in issue |
| REQ-007 | Required Changes (regenerate the mirror); corrected in Step 2 (the generator needs a code change) | `tools/generate_adr_authority.py` | 3 | AC-6 | `tests/tools/test_generate_adr_authority.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes (regenerate the mirror); corrected in Step 2 (the generator needs a code change) | `tests/tools/test_generate_adr_authority.py` | 3 | AC-6 | `uv run pytest tests/tools/test_generate_adr_authority.py -v` | Derived from confirmed evidence |
| REQ-009 | Required Changes (regression tests); Acceptance Criteria (existing ADRs pass) | `tests/tools/test_generate_adr_authority.py` | 3 | AC-6 | `uv run pytest tests/tools/test_generate_adr_authority.py -v` | Explicit in issue |
| REQ-001 | Required Changes (replace the always-retain exception); D1, D4, D5 | `docs/00_governance/governance_01_documentation-policy.md` | 4 | AC-6, AC-7 | `uv run python tools/generate_adr_authority.py --check` | Explicit in issue |
| REQ-002 | Required Changes (Acceptance Evidence Standard); D1, D2 | `docs/00_governance/governance_01_documentation-policy.md` | 4 | AC-6, AC-7 | `uv run python tools/generate_adr_authority.py --check` | Explicit in issue |
| REQ-003 | Required Changes (pending form and AAL correspondence unchanged) | `docs/00_governance/governance_01_documentation-policy.md` | 4 | AC-6, AC-7 | `uv run python tools/generate_adr_authority.py --check` | Explicit in issue |
| REQ-004 | Required Changes (missing-evidence merge blocker) | `docs/00_governance/governance_01_documentation-policy.md` | 4 | AC-6, AC-7 | `uv run python tools/generate_adr_authority.py --check` | Explicit in issue |
| REQ-007 | Required Changes (regenerate the mirror); corrected in Step 2 (the generator needs a code change) | `docs/00_governance/governance_01_documentation-policy.md` | 4 | AC-6, AC-7 | `uv run python tools/generate_adr_authority.py --check` | Derived from confirmed evidence |
| REQ-010 | D2 (mark untraceable approvals as Needs confirmation); Step 3 inventory of the 17 approvals | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 4 | AC-8 | `uv run python tools/check_needs_confirmation_inventory.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes (Acceptance Evidence Standard); D1, D2 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 4 | AC-8 | `uv run python tools/check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-008 | Required Changes (synchronize dependent documents and tool-gates rows); Step 3 fallout check | `docs/00_governance/governance_04_documentation-checks.md` | 4 | AC-7 | `uv run python tools/check_docs_structure.py` | Explicit in issue |
| REQ-005 | Required Changes (optional heading, approval record format check); Step 3 probe of the format rules over 17 ADRs | `docs/00_governance/governance_04_documentation-checks.md` | 4 | AC-7 | `uv run python tools/check_docs_structure.py` | Derived from confirmed evidence |
| REQ-008 | Required Changes (synchronize dependent documents and tool-gates rows); Step 3 fallout check | `rules/tool-gates.md` | 5 | AC-7 | `uv run python tools/check_skill_size.py` | Explicit in issue |
| REQ-008 | Required Changes (synchronize dependent documents and tool-gates rows); Step 3 fallout check | `tools/TOOL_DESCRIPTIONS.md` | 5 | AC-7 | `uv run python tools/check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-008 | Required Changes (synchronize dependent documents and tool-gates rows); Step 3 fallout check | `adr-template.md` | 5 | AC-7 | `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-002 | Required Changes (Acceptance Evidence Standard); D1, D2 | `adr-template.md` | 5 | AC-7 | `uv run python tools/check_skills_references.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-172818 -->
