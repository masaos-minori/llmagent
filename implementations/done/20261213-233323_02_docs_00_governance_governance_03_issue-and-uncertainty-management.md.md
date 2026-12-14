# Procedure: register `NC-022` for the `--no-incremental` owner decision in `governance_03` Part 2

## Goal

- Add the `NC-022` entry to the Part 2 `Active Items` inventory of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, with all fifteen Part 2 fields and `Status: open`, so the open question about keeping `--no-incremental` in the pre-commit mypy hook is tracked instead of being settled by the implementer (`REQ-006`, `AC-6`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new NC-022 entry in Part 2 Active Items of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, inserted after the NC-021 entry and before the Part 3 heading, and only that entry.
- Out of scope: every existing inventory entry, the Part 2 field and value definitions, Part 1, Part 3 and Part 4, `tools/check_needs_confirmation_inventory.py`, `tools/check_issue_inventory_conformance.py`, section 3 of `docs/00_governance/governance_04_documentation-checks.md` and rule GV-008, which document the check the entry must satisfy rather than carry this item, and the `rules/toolchain.md` prose the entry points at (procedure 20261213-233323_01).

## Assumptions

- `NC-022` is the next free id: Part 2's registered entries end at `NC-021`, and Part 2 states "a resolved or inapplicable item is removed, not kept closed-out" (`:250`), so ids are not reused. Confirmed on 2026-12-14 at head 17ffba811 with the two commands below. The live ids are NC-003, NC-006 to NC-010, NC-013 to NC-015, and NC-021, and NC-022 appears only in this procedure document.

  ```bash
  rg -n '^#### NC-' docs/00_governance/governance_03_issue-and-uncertainty-management.md | tail -5
  rg -n 'NC-022' docs/ tools/ plans/ implementations/ rules/ | head
  ```

- Part 2 entries are validated by two independent checkers: `tools/check_needs_confirmation_inventory.py` (`_SOURCE_FILE_RE`, `_STATUS_RE`, `_ASSIGNED_TO_RE`, `_RESOLUTION_TARGET_RE`, `_LAST_REVIEWED_RE`, `_PRIORITY_RE`, `_BLOCKING_RE` at lines 84-94, the Part 2 parser at lines 186-259, and the stale-marker and untracked-marker checks at lines 261-331) and `tools/check_issue_inventory_conformance.py::check_template_field_count`, whose `check_template_field_count` at line 381 requires fifteen `- **Field:**` bullets in a Part 2 entry.
- The `Line Number` field must be read from the `rules/toolchain.md` produced by procedure `20261213-233323_01`, because the entry names the sentence that procedure writes; This cycle's value is 72, the line of the sentence that names NC-022 in the file procedure 20261213-233323_01 wrote, against the plan's 67, and it must be re-read rather than assumed.
- Part 2's inline-marker scan covers `docs/` only (`tools/_docs_markdown.py::discover_md_files` walks `docs/`), and `check_untracked_inline_markers` reports an inline marker only when its file has no entry, so registering `NC-022` with `Source File: rules/toolchain.md` needs no matching inline marker in `rules/toolchain.md`, and adding one is out of scope.
- No test asserts the number or ids of live Part 2 entries: `tests/tools/test_check_needs_confirmation_inventory.py` and `tests/tools/test_check_issue_inventory_conformance.py` build their docs from temp fixtures, so adding an entry cannot break an existing assertion.

## Design decisions

- The entry states both options without choosing one. The Plan's recommended framing is that the measured protection has not been shown reachable through this repository's real tooling, so the cost case for dropping the flag is stronger than the correctness case for keeping it; the decision is still the owner's, and `REQ-006` is satisfied only if the entry records a question rather than a verdict.
- `Related NC` stays `None`: `check_referential_integrity` resolves `Related NC` values against Part 2 entry ids, and `UNK-05` is a plan uncertainty id, not an NC id, so the history is carried in the `Evidence` field as prose about the hookperf001 plan. That prose names the plan without its archived path, because `config/doc_quality_rules.json` rule history_marker_in_active_doc reports an archived-stage path in an active document as ERROR.
- Priority: Medium and Blocking: None, because the item costs time on every hook trigger but blocks no in-flight work, and lines 260-262 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` require Blocking to be an NC id or None.
- `Status: open` rather than `investigating`: the measurements are recorded in `rules/toolchain.md`, but the question asked is the owner's approval, which has not begun. `AC-6` names `Status: open` explicitly.

## Alternatives considered

- Register the item in Part 1, the known-deviation ledger: rejected, because Part 1 entries carry 17 fields and a deviation already adopted, while this is an unconfirmed claim about an existing configuration, which lines 238-242 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` say Part 2 tracks.
- Record the decision inside rules/toolchain.md and register nothing: rejected, because REQ-006 and AC-6 require the owner-facing question in the inventory the governance document designates for unconfirmed claims, which line 87 of `docs/00_index.md` maps to this document.
- Add an inline `Needs confirmation` marker in `rules/toolchain.md` next to the flag sentence: rejected as unnecessary for the checker (its scan covers `docs/`) and out of scope for `REQ-005`, which bounds the `rules/` edit to the section 2 prose of procedure `20261213-233323_01`.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure

1. Confirm `NC-022` is free and locate the insertion point:

   ```bash
   rg -n '^#### NC-|^## Part 3' docs/00_governance/governance_03_issue-and-uncertainty-management.md | tail -6
   rg -n 'Blocking:' docs/00_governance/governance_03_issue-and-uncertainty-management.md | tail -3
   rg -n 'fifteen fields' docs/00_governance/governance_03_issue-and-uncertainty-management.md
   ```

   Expect the last entry heading `#### NC-021`, the `## Part 3: Canonical Source Conflict` heading, and the fifteen-field sentence at `:242`.

2. Read the `Line Number` value from the edited `rules/toolchain.md` (after procedure `20261213-233323_01` step 4 has run):

   ```bash
   rg -n 'owner.s decision, registered as `NC-022`' rules/toolchain.md
   rg -n 'Measured 2026-12-13 at HEAD' rules/toolchain.md
   rg -n -- '--no-incremental' rules/toolchain.md
   ```

   Use the line of the sentence that names `NC-022`; report all three lines in the commit message so the pointer can be re-verified later.

3. Insert the entry immediately after the blank line following `NC-021`'s `- **Blocking:** None` field and immediately before `## Part 3`, keeping one blank line between the last field and the `## Part 3` heading:

   ```text
   #### NC-022
   
   - **ID:** NC-022
   - **Source File:** `rules/toolchain.md`
   - **Section:** Standard validation sequence > 2. Type check (the `--no-incremental` measurement paragraphs)
   - **Line Number:** 72
   - **Question:** Is the cost of keeping `--no-incremental` in the pre-commit mypy hook approved as the price of a verdict independent of cache state, or should the flag be removed so the hook runs mypy the way CI and the gate already do?
   - **Evidence:** Four runs on 2026-12-14 at HEAD `17ffba811` on the 4-thread `Intel(R) N100` host with mypy 2.1.0: 20.85 s incremental with a fresh `--cache-dir`, 0.43 s incremental warm, 20.73 s with `--no-incremental` against a fresh cache dir, and 20.87 s with `--no-incremental` against a warm one, all exit 0 with `Success: no issues found in 732 source files`. The mypy hook took 21.09 s for the 27-hook `--all-files` run. A content change that preserves both mtime and size yields a clean verdict from a warm incremental run and `Unused "type: ignore" comment  [unused-ignore]` with exit 1 from `--no-incremental`, while a change to either mtime or size is detected by a warm run. The gate path (`tools/_validation_gate_toolchain.py`) and CI (`.github/workflows/ci.yml`) run mypy incrementally. The flag was added by commit `56f41cc4f3b4c02934dd07c59984bb56e94d1155` with the stated reason "without incremental cache". The undetected-change case has only been produced by an artificially mtime-and-size-preserving write, and pre-commit's own staged-files-only path reported the change with exit 1 and `unused-ignore` in 1.37 s, because that path restores with `git checkout -- .` in `pre_commit/staged_files_only.py` under the dev venv, which rewrites the file and advances its mtime. The earlier hookperf001 plan recorded this question as `UNK-05`.
   - **Impact:** Keeping the flag costs about 20.4 s on every commit that triggers the mypy hook, against a stale-verdict class measured only through an artificial write and not reproduced by this repository's own tooling; removing it would make the hook, CI and the gate three identical invocations, at the price of a verdict that depends on cache mtime and size state. `types: [python]` makes every staged `.py` change a trigger.
   - **Required Action:** The owner chooses one of the two options and records it. Keeping the flag leaves `.pre-commit-config.yaml` unchanged and this entry is taken out of the inventory. Removing it edits only the hook `entry` line, rewrites the measurement paragraphs in `rules/toolchain.md` section 2, and updates the parametrized non-tool-hook fixture in `tests/tools/test_run_validation_gates.py`. Until the choice is recorded, the hook entry and the documented command stay as they are.
   - **Status:** open
   - **Assigned To:** maintainer
   - **Last Reviewed:** 2026-12-14
   - **Priority:** Medium
   - **Related NC:** None
   - **Resolution Target:** the owner's decision recorded in `rules/toolchain.md` section 2 and, if the flag is dropped, in the hook entry of `.pre-commit-config.yaml`
   - **Blocking:** None
   ```

   Replace the `Line Number` value with the line found in step 2, and replace the timing figures only if procedure `20261213-233323_01` step 1 measured different values; the entry and the `rules/` prose must quote the same numbers.

4. Count the fields before running the checkers, to catch an off-by-one in the fifteen bullets:

   ```bash
   awk '/^#### NC-022$/,/^## Part 3/' docs/00_governance/governance_03_issue-and-uncertainty-management.md | grep -c '^- \*\*'
   ```

   Expect 15.

5. Run the entry's validators and the governance-adjacent gates:

   ```bash
   uv run python tools/check_needs_confirmation_inventory.py
   uv run python tools/check_issue_inventory_conformance.py docs/00_governance/governance_03_issue-and-uncertainty-management.md
   uv run python tools/check_docs_consistency.py
   uv run pytest tests/tools/test_check_needs_confirmation_inventory.py tests/tools/test_check_issue_inventory_conformance.py tests/tools/test_check_known_deviation_sync.py -q
   ```

   The inventory checker must print `No issues found.` with exit 0, which is `AC-6`. `tools/check_skill_size.py` does not apply here, since the governance document is not a covered instruction file.

6. Confirm the other target of this Plan was not touched by this procedure:

   ```bash
   git diff --stat -- docs/00_governance/
   ```

   Expect only `governance_03_issue-and-uncertainty-management.md` in the diff.

### Method

- Insert with the edit tool by anchoring on `NC-021`'s trailing `- **Blocking:** None` line plus the `## Part 3: Canonical Source Conflict` heading, so no existing entry is rewritten and the Part boundary stays intact.
- The entry text carries no `path:line` citation and no archived-stage path, so neither the procedure line-citation checker nor the history_marker_in_active_doc rule in `config/doc_quality_rules.json` can read a finding from it. The supporting line numbers stay in this procedure's Details.
- Field names must be exactly the fifteen the Part 2 template declares at `:242`, in that order, in the `- **Field:** value` form the Part 2 parser reads; `Status` must be one of `open`, `investigating`, `deferred` (`:245-248`) and `Priority` one of `High`, `Medium`, `Low` (`:252-255`).
- Do not edit the Part 2 `Inventory Entry Fields` sentence: it already declares fifteen, which is what `check_declared_field_count` compares the following list against.

### Details

- `check_needs_confirmation_inventory.py` requires `Assigned To`, `Resolution Target`, an ISO `Last Reviewed` date, a `Priority` in High/Medium/Low, and a `Blocking` value that is either `None` or a registered NC id (`check_missing_nc_fields`, `check_last_reviewed`, `check_priority_valid`, `check_blocking_reference` at `:363-487`); `Source File` is parsed from a backticked path and is used only for the stale/resolved-marker pairing (`check_stale_resolved_markers`, `:261-289`), which applies to entries whose `Status` is resolved — Part 2 keeps no such entries.
- `check_issue_inventory_conformance.py::check_template_field_count` counts `- **Field:**` bullets per entry and enforces 17/15/13/6 for Parts 1/2/3/4, so a sixteenth bullet (for example a `Notes` field) fails with an ERROR, and `check_orphaned_bullets` flags stray bullets outside an entry.
- Registered Part 2 ids on 2026-12-14 at head 17ffba811 are NC-003, NC-006 to NC-010, NC-013 to NC-015, and NC-021. The gaps, NC-001, NC-002, NC-004, NC-005, NC-011, NC-012, and NC-016 to NC-020, are removed entries, which is why the next id is NC-022 rather than the count of entries.
- Anchors re-read at head 17ffba811 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: the NC-021 entry ends at line 458, the Part 3 heading is at line 460, the Part 2 purpose sentence is at lines 238-242, the status rule is at lines 246-248, the priority rule is at lines 254-256, and the blocking rule is at lines 260-262.
- `rules/toolchain.md:72` is the sentence that names NC-022, and the entry's Line Number field carries that value.
- `tests/tools/test_run_validation_gates.py:471-484` is the parametrized fixture the Required Action field refers to, and `tools/check_skill_size.py:53-61` is the covered-pattern tuple that excludes this target from the size gate.
- Verification results for this cycle, measured before the edit: `check_needs_confirmation_inventory.py` printed No issues found with exit 0, `check_issue_inventory_conformance.py` passed on the target, `check_docs_quality.py` was clean over 179 files, and `check_procedure_line_citations.py` was clean on this procedure after the anchors above replaced the plan's numbers. After the edit the entry carries fifteen field bullets, both checkers still report clean, `check_docs_quality.py` is clean, and the entry is the only change under docs/00_governance/.
- The Evidence field names the hookperf001 plan without its archived path, because the rule history_marker_in_active_doc in `config/doc_quality_rules.json` reports an archived-stage path in an active document as ERROR. The plan's wording carried the path, so this is a change to the recorded procedure text, not to the fact it reports.
- `check_evidence_freshness.py check` on this procedure reports 2 unchanged, 2 changed and 2 uncommitted against the plan evidence revision `e6e0a5861199`, because the plan was written before procedure `20261213-233323_01` edited `rules/toolchain.md` and before this procedure edited the target document. The entry therefore quotes the measurement date and the head this cycle verified, `17ffba811`, rather than the plan revision.
- `check_workitem_structure.py` reports that the target is not a workitem path, so the structure gate does not apply to it; the gate ran clean over the changed files, including this procedure, in the validation sequence.
- The `Source File` basename form (`rules/toolchain.md`) is a repository path rather than a `docs/` doc name; the checker treats it only as a path string, and no existing Part 2 entry points at a `rules/` file, so this is the first such entry and the reason the entry's `Section` names the section by heading text rather than by a `docs/` heading anchor.

## Compatibility considerations

- Documentation-only change: no code, no public API, no configuration semantics. The pre-commit hook entry and the CI workflow are not touched (`AC-4`).
- `tools/check_known_deviation_sync.py` cross-checks Part 1 deviation entries against `(NC-…)` references in other docs; adding a Part 2 entry with no inline reference changes nothing it compares, and its tests are fixture-based.
- `check-docs-consistency` and `docs-japanese` hooks scan `docs/`; the new entry is English prose with backticked paths, consistent with the neighbouring entries.

## Security considerations

- No new command surface: the procedure only reads the repository with `rg`, `awk`, `grep` and the existing checkers, and writes to one file already tracked in git.
- The evidence strings quote measurements from throwaway probes under `/tmp/opencode/`; running them is procedure `20261213-233323_01`'s responsibility, not this file's.

## Rollback considerations

- Revert with `git checkout -- docs/00_governance/governance_03_issue-and-uncertainty-management.md`; the entry is one contiguous block.
- If `check_template_field_count` reports `NC-022: expected 15 fields, found N`, fix the bullet list rather than editing the declared-field sentence at `:242`, which is the template other entries and their tests are measured against.
- If the inventory checker reports an untracked inline marker anywhere in `docs/`, that finding is not caused by this entry (it existed before the edit); report it instead of resolving unrelated items inside this procedure.

## Validation plan

- Targeted checks (step 5): `tools/check_needs_confirmation_inventory.py` must print `No issues found.` with exit 0; `tools/check_issue_inventory_conformance.py` must report no ERROR for `NC-022`; `pytest tests/tools/test_check_needs_confirmation_inventory.py tests/tools/test_check_issue_inventory_conformance.py tests/tools/test_check_known_deviation_sync.py -q` must pass.
- Full validation sequence: `uv run pre-commit run --all-files`, `uv run python tools/run_validation_gates.py`, and `uv run pytest -q` per `rules/toolchain.md` (`AC-7` names the first two plus `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py tests/tools/test_check_tool_descriptions_sync.py`).
- Structure gate: `check_workitem_structure.py` reads only workitem documents, so running it on this procedure's target reports that the path is not under issues/, plans/, or implementations/; the applicable gate for the target is `check_docs_quality.py`, which is the checker that bounds the Evidence wording.

## Completion criteria

- `AC-6`: `uv run python tools/check_needs_confirmation_inventory.py` exits 0 reporting no issues, and `NC-022` carries all fifteen Part 2 fields with `Status: open`.
- `AC-4`: `git diff --exit-code .pre-commit-config.yaml .github/workflows/ci.yml` reports no change and `tools/_validation_gate_toolchain.py` is absent from the commit diff.
- `AC-7`: the pre-commit run, the gate runner, the named pytest targets, and `check_workitem_structure.py --file` on this Plan all exit 0.
- The `Line Number` field points at the `rules/toolchain.md` line written by procedure `20261213-233323_01`, and the timings it quotes are the ones that procedure recorded.

## Out of Scope

- Writing or changing the `rules/toolchain.md` section 2 prose (procedure `20261213-233323_01`).
- Removing `--no-incremental`, editing `.pre-commit-config.yaml`, or editing `tests/tools/test_run_validation_gates.py` — the owner decision resolves those, not this entry.
- Changing the Part 2 field template, the status or priority vocabularies, or any existing NC entry.
- Adding a `docs/00_index.md` row: both target files are already listed there (`docs/00_index.md:19`, `:87`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-135057 | 20261214-135057 | Entry written after the NC-021 Blocking field and before the Part 3 heading, at the anchors recorded in Details. The field count is 15. Line Number 72 and the timings are this cycle values, and the stale plan anchors, the archived-plan path in Evidence, and the citation style are recorded as corrections in Details. |
| 2 | Add or update tests per Validation plan | Completed | 20261214-135057 | 20261214-135057 | No test changes, per Scope and Out of Scope. The named pytest targets passed, 139 nodes, exit 0. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-135057 | 20261214-135057 | check_needs_confirmation_inventory exit 0, check_issue_inventory_conformance passed, check_docs_quality clean over 179 files, check_procedure_line_citations clean, detect_stale_references clean, run_validation_gates exit 0, pre-commit run --all-files passed. Full suite 19794 passed and 10 skipped, exit 0, and the test_b04 flaky node did not fail in this run. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261214-135057 | 20261214-135057 | The target is the docs file itself, so no other docs update applies. docs/00_index.md already lists both target files and needs no row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (`AC-6`), `REQ-007` (`AC-7`) — the `docs/00_governance/governance_03_issue-and-uncertainty-management.md` row of the Plan's `Implementation Target Files` table
- **Source issue**: `issues/20261212-215343_mypyhook001_measure-the-mypy-hook.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-170138_mypyhook001_measure-the-mypy-hook.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-233323
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
