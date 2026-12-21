## Goal
- Make `tools/propose_step_mapping.py` count a step that cites a `Delete`-responsibility target row as modifying that file, extend its verb lists for the plain-text shapes that remain, and keep `uncertain` only for genuinely ambiguous steps.

## Priority
Medium

## Scope
- **In-Scope**: the classification and gap logic of `tools/propose_step_mapping.py`; its companion tests; one sentence in the Step 4 mapping rule of `skills/plan-to-implementation-procedure/workflow.md`; the before/after verdict measurement over archived Plans that carry `Delete` rows
- **Out-of-Scope**: changing the Step 4 mapping rule itself (beyond the one clarifying sentence); the deletion gap in `tools/run_validation_gates.py` (issue `gatesdel001`, already planned); editing any archived Plan
- **Dependencies**: Related to issue `gatesdel001` by subject (same class of deletion blindness in a different tool); no ordering: this Plan changes no file that Plan touches. `tools/finish_plan_procedures.py` imports `Proposal`/`propose` and refuses on `uncertain` steps or gap candidates, so its behavior follows this change and its tests run in validation.

## Background
- The tool implements the Step 4 mapping rule of `skills/plan-to-implementation-procedure/workflow.md` (`:425-430`: propose verdicts; report `Plan Gap: no Implementation step modifies {path}`), and `tools/finish_plan_procedures.py` consumes it (`:392` of that skill file: refuse on an `uncertain` step or a Plan Gap candidate).
- Reproduced on 2026-12-21 at HEAD `6177a79e2`: running the tool on `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` prints `uncertain` for all three steps and 10 gap lines (the 8 retired scripts, `tools/TOOL_DESCRIPTIONS.md`, and `tools/check_tool_descriptions_sync.py`; the Issue's run listed nine because the Plan later gained the `check_tool_descriptions_sync.py` row), then `summary mapped=0 unmapped=0 uncertain=3 gaps=10`.
- Facts (Step 3): `_item_kind` classifies from the first word after `_words` strips backticked text (`tools/propose_step_mapping.py:164-186`); `CHECK_VERBS` (`:49-63`) lacks `present`, `ask`, and `re-run` (the `_WORD` tokenizer splits `re-run` into `re`); `MODIFY_VERBS` (`:65-77`) lacks `retire`; `classify` (`:216-232`) returns `uncertain` for any step that mixes kinds; gaps are built from the mapping (`:343`); `TargetRow.responsibility` already carries the row's Change Responsibility cell (`tools/_workitem_markdown.py:75-81`), and the tool parses rows through `parse_related_targets`.
- 207 files under `plans/done/` carry `Delete` responsibility rows (grep count, Step 3): that is the measurement population for the Issue's Unresolved Question.

## Problem
A Plan whose steps delete files gets `uncertain` steps and a Plan Gap candidate per deleted file, even though the Plan's own target rows record the deletions. The tool guesses from the first word while the structured `Delete` responsibility it already parses says the answer.

## Reason for Change
False gaps push executors to add unneeded procedures or distrust the proposal, and deletion Plans recur (the tool-retirement Plans of 2026-12-13 and 2026-12-20); `finish_plan_procedures.py` refuses archival on exactly these false verdicts.

## Implementation Intent
Use the structured data first: a cited target row whose Change Responsibility starts with `Delete` is modified by any step that cites it, in both the verdict and the gap list. Extend the verb lists only for the plain-text cases that remain (`retire` to modify; `present`, `ask`, and tokenization-fixed `re-run` to check), and decide mixed steps by what covers the cited rows rather than refusing on any mixture.

## Requirements
- `REQ-001`: A step that cites a target row whose responsibility starts with `Delete` counts as modifying that file: the step is not `uncertain` for that reason, and the file is not a gap candidate. A `Delete`-row file cited by no step remains a gap candidate.
- `REQ-002`: Verb coverage for plain text: `retire` joins `MODIFY_VERBS`; `present` and `ask` join `CHECK_VERBS`; the tokenizer keeps hyphenated verbs so `re-run` classifies as check (added to `CHECK_VERBS`), each with its own test.
- `REQ-003`: `uncertain` stays for genuinely ambiguous steps (cited rows whose modify/check coverage conflicts, orphan test rows, no checklist item), and a check-only step must never become `mapped`.
- `REQ-004`: A regression test reproducing the toolretire001 shape (a three-phase deletion Plan with `Delete` rows) gives no `uncertain` step and no gap line for a deleted file.
- `REQ-005`: The verdict vocabulary (`mapped`, `unmapped`, `uncertain`) and exit codes (0/1/2) stay as documented in the module docstring.
- `REQ-006`: The Step 4 mapping rule in `skills/plan-to-implementation-procedure/workflow.md` gains one sentence recording the `Delete`-row rule (the Issue's Documentation Impact question, decided: yes — the tool and the rule the executor reads must agree).
- `REQ-007`: Before and after the change, the tool is run over all archived Plans under `plans/done/` that carry `Delete` rows (207 at Step 3), and the verdict differences are reported; no archived Plan is edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Modify | Verb lists (`:49`, `:65`), tokenizer (pattern `_WORD` at `:103`, applied at `:164-173`), kind/classify logic (`:176-232`), and gap building (`:343`) all implement the guessed mapping this Plan fixes | REQ-001, REQ-002, REQ-003, REQ-005 | Verb tuples at `:49-77`; `_item_kind` first-word rule at `:176-186`; `classify` mixture rule at `:216-232`; gap line at `:343`; tool size 12947 B, under the 32768 B gate and not in `tools/check_module_size_tools_baseline.txt` (all checked in Step 3) | `tests/tools/test_propose_step_mapping.py` | Verified |
| `tests/tools/test_propose_step_mapping.py` | Modify | Companion must pin the `Delete`-row rule, the three verb decisions, the preserved `uncertain` shapes, and the toolretire001 regression | REQ-001, REQ-002, REQ-003, REQ-004 | Companion exists with 16 test definitions (`grep -c` in Step 3) | itself | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | One sentence in the Step 4 mapping rule so the written rule matches the tool's structured-data behavior | REQ-006 | The rule text at `skills/plan-to-implementation-procedure/workflow.md:425-430`; file is 30904 B, under the 32768 B skill-size gate (checked in Step 3) | `tests/tools/test_check_skills_references.py` gates, not a behavior test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` | The reproduction input: three phases, `Delete` rows for the eight scripts, `Modify` rows for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py` | REQ-001, REQ-004 |
| `tools/_workitem_markdown.py` | `TargetRow` (`:75-81`) is the structured source of `responsibility`; unchanged | REQ-001 |
| `tools/finish_plan_procedures.py` | Imports `Proposal`/`propose` (`:45`, `:200`) and refuses on `uncertain`/gaps; its tests run in validation to confirm the consumer keeps working | REQ-003, REQ-005 |
| `tools/check_skill_size.py` | Size gate for the skill-file sentence | REQ-006 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-004): `uv run python tools/propose_step_mapping.py plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` prints no `uncertain` step and no gap line, and exits `0`.
- `AC-002` (REQ-002): the new verb tests pass: a `Retire ...` item classifies modify; `Present ...`, `Ask ...`, and `Re-run ...` items classify check; a backticked-command item whose remaining text starts with a recognized verb classifies by that verb.
- `AC-003` (REQ-003): a fixture mixing check and modify coverage of the same `Modify` row stays `uncertain`; a check-only step citing that row stays unmapped, never `mapped`.
- `AC-004` (REQ-005, REQ-006): all pre-existing tests of `tests/tools/test_propose_step_mapping.py` and `tests/tools/test_finish_plan_procedures.py` pass; `ruff` and `mypy` are clean on the tool; `uv run python tools/check_skill_size.py` and `uv run python tools/check_skills_references.py` exit `0`.
- `AC-005` (REQ-007): the cycle report names the number of archived `Delete`-row Plans whose verdicts changed after the change, with each changed Plan listed.

## Tests
- New companion unit tests: `Delete`-row citation mapping (verdict and gap), uncited `Delete`-row still a gap, the three verb decisions plus tokenizer fix (`re-run`), mixed-coverage `uncertain` preservation, check-only-not-mapped, and the toolretire001-shape regression (constructed Plan text as the companion already does for Plan inputs).
- New tests must fail on the pre-change code (the Issue's Acceptance Criteria) — captured by running them once before landing the tool change in Phase 2.
- Consumer regression: `uv run pytest tests/tools/test_propose_step_mapping.py tests/tools/test_finish_plan_procedures.py -m "not integration and not production_paths_allowed"`.
- Measurement runs over the 207 archived `Delete`-row Plans before and after (REQ-007); the loop is scripted under `./tools/` per `AGENTS.md` Global Rule 7 because before-run, after-run, and diff are the same operation repeated.
- `uv run python tools/run_validation_gates.py` (fast) after the change.

## Documentation Impact
`skills/plan-to-implementation-procedure/workflow.md`: one sentence in the Step 4 mapping rule (REQ-006). No `docs/*.md` document names this tool's verdict behavior.

## Assumptions
- `Delete` responsibility cells may read `Delete`, `Delete:`, or a longer phrase starting with `Delete` (toolretire001 rows use `Delete` bare and `Modify:` forms; the Step 3 grep matched 28 `| Delete` rows there): the rule keys on `responsibility.strip()` starting with `Delete`.
- The 207-file population is measured at the Plan's implementation HEAD; new archived Plans between freeze and implementation only join the population and cannot change the reported baseline shape.
- The sentence addition keeps the skill file under the 32768 B skill-size gate (30904 B now).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How many archived Plans give a different verdict after the change (the Issue's Unresolved Question) | Before/after measurement output | Resolved by the REQ-007 measurement runs in the implementation Phase 1/3; reported in the cycle report (AC-005) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Modify | Medium: the mapping proposal feeds every plan-to-implementation-procedure cycle and `finish_plan_procedures.py` refuses on its verdicts | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_propose_step_mapping.py` | Modify | Low: test additions | 1 | High (100% single author) | not applicable (rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: the skill text every procedure-writing cycle reads | 29 | High (98% single author) | not applicable (not rsynced) |

## Design
Path A classification: three target rows, direct verification in Step 3 with the reproduction run recorded in Background.

- Structured-data rule (the Issue's Implementation Intent): in `classify` and gap building, read `TargetRow.responsibility` (already parsed via `parse_related_targets`); a cited row whose responsibility starts with `Delete` (after strip) is treated as modified by any step citing it. Rationale for accepting a citation-only rule: the deletion is performed exactly once and only steps that name the file can perform it, so the citation — not the verb — is the evidence. Constraint honored: check-only steps gain `mapped` status only through such `Delete` citations, never through ordinary cited rows (`AC-003` pins the ordinary case).
- Mixed-step decision (needed to satisfy `AC-001` for toolretire001 phase 3, whose items genuinely mix `Re-run`/`write` wording over cited `Modify` rows): a step citing target rows is `mapped` when every cited row is covered — covered means a modify-class item names it, a `Delete` responsibility names it, or (for rows whose own responsibility is `Modify`) a mixed item names it; it stays `uncertain` when coverage conflicts (the only items naming a row are check items while its responsibility is `Modify`) and when the existing orphan-test-row rule (`:224`) or empty-item rule (`:221`) fires. This preserves the Issue's "keep `uncertain` for items that really mix check and modify wording" as coverage ambiguity, not word mixture.
- Verb decisions (the Issue's "decide for present, ask, re-run"): `retire` → `MODIFY_VERBS` (repository Plans use it as a synonym of remove/delete, e.g. this cycle's `auditret001`); `present` → `CHECK_VERBS` (it reports an already-produced result); `ask` → `CHECK_VERBS` (it requests input and edits no file); `re-run` → `CHECK_VERBS` after the tokenizer fix keeps hyphenated words (change `_WORD.findall` to accept internal hyphens and add `re-run` to `CHECK_VERBS`); each decision carries its own test per the Issue's Required Changes. Tokenizer risk: backticked names are stripped before tokenizing, so `hand off` and plain words keep working; the existing 16 tests pin the rest.
- Backticked-command shape (`git rm`-then-"the eight scripts" item): after `_words` strips the command, the first surviving word is the classifier; `retire` coverage plus the `Delete`-row rule means such an item maps through the structured rule even when the prose word stays unrecognized — no verb is added for bare `the`.
- Consumer check: `tools/finish_plan_procedures.py` imports `Proposal`/`propose` unchanged in API shape; its refusal gate (`uncertain` or gaps) keeps its meaning with correct verdicts. `tests/tools/test_finish_plan_procedures.py` runs in validation.
- Predictable fallout check (Step 3): module sizes under their gates (12947 B tool, 30904 B skill); skill size gains one sentence only, no covered-instruction-file split needed; pinned counts — the companion's 16 tests pin verdicts on fixture Plan text, none on the live repository; tool inventory `not affected: no tool added or removed`; generated blocks `not affected`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).

## Implementation steps
1. **Phase 1: Before-change measurement capture**
   - [ ] Write the loop script under `./tools/` (per `AGENTS.md` Global Rule 7), run `uv run python tools/propose_step_mapping.py` over every `plans/done/` file that carries a `Delete` responsibility row, and store the per-Plan verdict summary outside the repository tree (REQ-007; N/A: no target file, operational step)
   - [ ] Re-run the single toolretire001 reproduction and confirm the recorded `uncertain=3 gaps=10` baseline still holds (REQ-004; plans/done input only)
2. **Phase 2: Structured-data mapping and verbs**
   - [ ] Implement the `Delete`-row coverage rule in `classify` and the gap builder, keeping the orphan-test-row and empty-item `uncertain` paths (REQ-001, REQ-003; File Path `tools/propose_step_mapping.py`)
   - [ ] Implement the coverage-based mixed-step decision recorded in Design (REQ-003; File Path `tools/propose_step_mapping.py`)
   - [ ] Add `retire` to `MODIFY_VERBS`; `present`, `ask`, `re-run` to `CHECK_VERBS`; fix the tokenizer to keep hyphenated verbs (REQ-002; File Path `tools/propose_step_mapping.py`)
   - [ ] Add the companion tests listed in Tests, run them once against the pre-change verdicts for the fail-first evidence, then against the new code (REQ-001..REQ-004; File Path `tests/tools/test_propose_step_mapping.py`)
3. **Phase 3: Skill sentence, measurement, and verification**
   - [ ] Add the one sentence to the Step 4 mapping rule (`skills/plan-to-implementation-procedure/workflow.md:425-430` area) recording the Delete-row rule (REQ-006; File Path `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] Re-run the measurement loop over the 207-file population, diff against the Phase 1 record, and list every changed Plan verdict for the cycle report (REQ-007, AC-005)
   - [ ] Run `uv run pytest tests/tools/test_propose_step_mapping.py tests/tools/test_finish_plan_procedures.py -m "not integration and not production_paths_allowed"`, `uv run python tools/propose_step_mapping.py plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` (expect `uncertain=0 gaps=0`, exit `0`), `ruff format`, `ruff check`, `mypy` on the tool, `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, and `uv run python tools/run_validation_gates.py` (REQ-004, REQ-005, AC-001, AC-004)
   - N/A deploy step: no `scripts/` or `config/` change, so `skills/deploy/SKILL.md` hand-off does not apply.

### Release units
**Unit**: RU-01 | **Phases**: 2 | **Reason**: the classification changes in `tools/propose_step_mapping.py` and their companion tests land together; tests written first would be red against the old code by design (the Issue's fail-first requirement), so neither half validates alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/propose_step_mapping.py` | Unit (fixture Plan text) | `uv run pytest tests/tools/test_propose_step_mapping.py -m "not integration and not production_paths_allowed"` | 16 existing tests plus the new verb, `Delete`-row, coverage, and regression tests pass |
| `tools/propose_step_mapping.py` | Real-Plan regression | `uv run python tools/propose_step_mapping.py plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` | `summary mapped=3 unmapped=0 uncertain=0 gaps=0`, exit `0` (AC-001) |
| `tools/finish_plan_procedures.py` (consumer) | Unit | `uv run pytest tests/tools/test_finish_plan_procedures.py -m "not integration and not production_paths_allowed"` | All pass unchanged |
| All archived `Delete`-row Plans (207) | Measurement loop (script under `./tools/`) | before and after runs of `uv run python tools/propose_step_mapping.py` per Plan, diff of verdict summaries | Every changed verdict is listed in the cycle report; only deletion-related changes appear (AC-005) |
| `skills/plan-to-implementation-procedure/workflow.md` | Gates | `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py`; `uv run python tools/run_validation_gates.py` | Exit `0` each |
| Static analysis | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/propose_step_mapping.py` | Clean |

## Risks
- **Risk**: the coverage rule maps a step that should stay `uncertain`, weakening the finish gate → **Mitigation**: `uncertain` paths that exist today (orphan test rows, no checklist item, coverage conflict) are kept and pinned by tests (`AC-003`); the 207-Plan before/after measurement lists every behavior change for review (`AC-005`).
- **Risk**: the tokenizer change (internal hyphens) alters classification of existing items (e.g. `re-run`, hyphenated prose) → **Mitigation**: `present`/`ask`/`re-run` decisions are each pinned by a test; the measurement diff surfaces any unintended shift on archived Plans.
- **Risk**: `Delete` responsibility wording varies (bare `Delete`, `Delete:`, longer phrases) → **Mitigation**: the rule keys on `responsibility.strip()` starting with `Delete` (Assumption 1); the toolretire001 fixture covers both bare and compound forms.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Before-change measurement capture (loop + toolretire001 baseline) | Completed | — | — |  |
| 2 | Structured-data mapping and verbs (tool + companion tests, RU-01) | Completed | — | 20261221-160243 |  |
| 3 | Skill sentence, measurement diff, and verification runs | Completed | — | 20261221-160243 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-114656_01_tools_propose_step_mapping.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-114656_02_tests_tools_test_propose_step_mapping.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-114656_03_skills_plan-to-implementation-procedure_workflow.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-122354_stepmap001_step-map-deletions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-075451
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: `tools/propose_step_mapping.py`, `tests/tools/test_propose_step_mapping.py`, `skills/plan-to-implementation-procedure/workflow.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes (Delete-row citation rule) | `tools/propose_step_mapping.py` | 2 | AC-001 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (add retire; decide present, ask, re-run) | `tools/propose_step_mapping.py` | 2 | AC-002 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-003 | Issue Required Changes and Constraints (keep uncertain; never map check-only) | `tools/propose_step_mapping.py` | 2 | AC-003 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-005 | Issue Constraints (verdict vocabulary and exit codes) | `tools/propose_step_mapping.py` | 2 | AC-004 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent and Required Changes (Delete-row citation rule) | `tests/tools/test_propose_step_mapping.py` | 2 | AC-001 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (add retire; decide present, ask, re-run) | `tests/tools/test_propose_step_mapping.py` | 2 | AC-002 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-003 | Issue Required Changes and Constraints (keep uncertain; never map check-only) | `tests/tools/test_propose_step_mapping.py` | 2 | AC-003 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (toolretire001-shape regression test) | `tests/tools/test_propose_step_mapping.py` | 2 | AC-001 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-006 | Issue Documentation Impact (one sentence; decided in this Plan) | `skills/plan-to-implementation-procedure/workflow.md` | 3 | AC-004 | `tests/tools/test_check_skills_references.py` | Explicit in issue |
| REQ-007 | Issue AI Implementation Instruction and Unresolved Questions (measure before/after) | N/A: verification only, no file row | 1, 3 | AC-005 | Before/after measurement loop over the 207 archived Delete-row Plans | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-114656 -->
