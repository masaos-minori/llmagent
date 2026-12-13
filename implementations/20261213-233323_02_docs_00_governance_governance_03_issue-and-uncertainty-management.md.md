# Procedure: register `NC-022` for the `--no-incremental` owner decision in `governance_03` Part 2

## Goal

- Add the `NC-022` entry to the Part 2 `Active Items` inventory of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, with all fifteen Part 2 fields and `Status: open`, so the open question about keeping `--no-incremental` in the pre-commit mypy hook is tracked instead of being settled by the implementer (`REQ-006`, `AC-6`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new `#### NC-022` entry inserted in Part 2 `Active Items` after the `NC-021` entry (whose last field, `- **Blocking:** None`, is at `:459` at HEAD `e6e0a5861`) and before the `## Part 3: Canonical Source Conflict` heading (`:461`), and only that entry.
- Out of scope: every existing inventory entry, the Part 2 field and value definitions (`:240-262`), Part 1, Part 3 and Part 4, `tools/check_needs_confirmation_inventory.py`, `tools/check_issue_inventory_conformance.py`, `docs/00_governance/governance_04_documentation-checks.md` section 3 (`:81-100`) and rule `GV-008` (`:339`), which document the check the entry must satisfy rather than carry this item, and the `rules/toolchain.md` prose the entry points at (procedure `20261213-233323_01`).

## Assumptions

- `NC-022` is the next free id: Part 2's registered entries end at `NC-021`, and Part 2 states "a resolved or inapplicable item is removed, not kept closed-out" (`:250`), so ids are not reused. Confirm before writing:

  ```bash
  rg -n '^#### NC-' docs/00_governance/governance_03_issue-and-uncertainty-management.md | tail -5
  rg -n 'NC-022' docs/ tools/ plans/ implementations/ rules/ | head
  ```

- Part 2 entries are validated by two independent checkers: `tools/check_needs_confirmation_inventory.py` (`_SOURCE_FILE_RE`, `_STATUS_RE`, `_ASSIGNED_TO_RE`, `_RESOLUTION_TARGET_RE`, `_LAST_REVIEWED_RE`, `_PRIORITY_RE`, `_BLOCKING_RE` at `:78-95`; the Part 2 parser at `:184-251`; the stale-marker and untracked-marker checks at `:261-331`) and `tools/check_issue_inventory_conformance.py::check_template_field_count`, which requires exactly 15 `- **Field:**` bullets in a Part 2 entry.
- The `Line Number` field must be read from the `rules/toolchain.md` produced by procedure `20261213-233323_01`, because the entry names the sentence that procedure writes; the value below (`67`) is the value that insertion produces at HEAD `e6e0a5861` and must be re-read, not assumed.
- Part 2's inline-marker scan covers `docs/` only (`tools/_docs_markdown.py::discover_md_files` walks `docs/`), and `check_untracked_inline_markers` reports an inline marker only when its file has no entry, so registering `NC-022` with `Source File: rules/toolchain.md` needs no matching inline marker in `rules/toolchain.md`, and adding one is out of scope.
- No test asserts the number or ids of live Part 2 entries: `tests/tools/test_check_needs_confirmation_inventory.py` and `tests/tools/test_check_issue_inventory_conformance.py` build their docs from temp fixtures, so adding an entry cannot break an existing assertion.

## Design decisions

- The entry states both options without choosing one. The Plan's recommended framing is that the measured protection has not been shown reachable through this repository's real tooling, so the cost case for dropping the flag is stronger than the correctness case for keeping it; the decision is still the owner's, and `REQ-006` is satisfied only if the entry records a question rather than a verdict.
- `Related NC` stays `None`: `check_referential_integrity` resolves `Related NC` values against Part 2 entry ids, and `UNK-05` lives in `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md:114`, which is not an NC id. The history is carried in `Evidence` instead.
- `Priority: Medium` and `Blocking: None`: the item costs time on every hook trigger but blocks no in-flight work, and `Blocking` must be an NC id or `None` (`:258-262`), with anything else reported by `check_blocking_reference`.
- `Status: open` rather than `investigating`: the measurements are recorded in `rules/toolchain.md`, but the question asked is the owner's approval, which has not begun. `AC-6` names `Status: open` explicitly.

## Alternatives considered

- Register the item in Part 1 (the known-deviation ledger): rejected, because Part 1 entries carry 17 fields and a deviation already adopted, while this is an unconfirmed claim about an existing configuration, which is what Part 2 tracks (`:238-242`).
- Record the decision inside `rules/toolchain.md` and register nothing: rejected, because `REQ-006` and `AC-6` require the owner-facing question in the inventory the governance document designates for unconfirmed claims (`docs/00_index.md:87`).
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
   - **Line Number:** 67
   - **Question:** Is the cost of keeping `--no-incremental` in the pre-commit mypy hook approved as the price of a verdict independent of cache state, or should the flag be removed so the hook runs mypy the way CI and the gate already do?
   - **Evidence:** Four runs on 2026-12-13 at HEAD `e6e0a5861` on the 4-thread `Intel(R) N100` host with mypy 2.1.0: 24.06 s incremental with a fresh `--cache-dir`, 0.53 s incremental warm, 23.82 s with `--no-incremental` against a fresh cache dir, 24.01 s with `--no-incremental` against a warm one, all exit 0 with `Success: no issues found in 731 source files`. A content change that preserves both mtime and size yields a clean verdict from a warm incremental run and `Unused "type: ignore" comment  [unused-ignore]` (exit 1) from `--no-incremental`; changing either mtime or size is detected by a warm run. The 27-hook `--all-files` run costs 24.43 s and 24.48 s with the flag, and the gate path (`tools/_validation_gate_toolchain.py:45-57`) and CI (`.github/workflows/ci.yml:27`) run mypy incrementally. The flag was added by commit `56f41cc4f3b4c02934dd07c59984bb56e94d1155` with the stated reason "without incremental cache"; the undetected-change case has only been produced by an artificially mtime-and-size-preserving write, and pre-commit's staged-files-only path reported the change (exit 1, `unused-ignore`, 0.34 s) because pre-commit restores with `git checkout -- .` (`.venv/lib/python3.14/site-packages/pre_commit/staged_files_only.py:23`), which reads from the index. `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md:114` is the earlier record of this question as `UNK-05`.
   - **Impact:** Keeping the flag costs about 23.5 s on every commit that triggers the mypy hook, against a stale-verdict class measured only through an artificial write and not reproduced by this repository's own tooling; removing it would make the hook, CI and the gate three identical invocations, at the price of a verdict that depends on cache mtime and size state.
   - **Required Action:** The owner chooses one of the two options and records it. Keeping the flag leaves `.pre-commit-config.yaml` unchanged and this entry is removed from the inventory. Removing it edits only the hook `entry` line, rewrites the measurement paragraphs in `rules/toolchain.md` section 2, and updates `tests/tools/test_run_validation_gates.py:470-481`, which parametrizes `uv run mypy --no-incremental` as the non-tool hook entry. Until the choice is recorded, the hook entry and the documented command stay as they are.
   - **Status:** open
   - **Assigned To:** maintainer
   - **Last Reviewed:** 2026-12-13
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

   The inventory checker must print `No issues found.` with exit 0 (`AC-6`). `tools/check_skill_size.py` does not apply here: its covered patterns are `skills/**/*.md`, `rules/*.md`, `prompts/*.md`, `templates/*.md`, `routing.md`, `AGENTS.md`, `CLAUDE.md` (`tools/check_skill_size.py:53-61`), and it reports `not covered by the size gate` for `docs/00_governance/` files.

6. Confirm the other target of this Plan was not touched by this procedure:

   ```bash
   git diff --stat -- docs/00_governance/
   ```

   Expect only `governance_03_issue-and-uncertainty-management.md` in the diff.

### Method

- Insert with the edit tool by anchoring on `NC-021`'s trailing `- **Blocking:** None` line plus the `## Part 3: Canonical Source Conflict` heading, so no existing entry is rewritten and the Part boundary stays intact.
- Field names must be exactly the fifteen the Part 2 template declares at `:242`, in that order, in the `- **Field:** value` form the Part 2 parser reads; `Status` must be one of `open`, `investigating`, `deferred` (`:245-248`) and `Priority` one of `High`, `Medium`, `Low` (`:252-255`).
- Do not edit the Part 2 `Inventory Entry Fields` sentence: it already declares fifteen, which is what `check_declared_field_count` compares the following list against.

### Details

- `check_needs_confirmation_inventory.py` requires `Assigned To`, `Resolution Target`, an ISO `Last Reviewed` date, a `Priority` in High/Medium/Low, and a `Blocking` value that is either `None` or a registered NC id (`check_missing_nc_fields`, `check_last_reviewed`, `check_priority_valid`, `check_blocking_reference` at `:363-487`); `Source File` is parsed from a backticked path and is used only for the stale/resolved-marker pairing (`check_stale_resolved_markers`, `:261-289`), which applies to entries whose `Status` is resolved — Part 2 keeps no such entries.
- `check_issue_inventory_conformance.py::check_template_field_count` counts `- **Field:**` bullets per entry and enforces 17/15/13/6 for Parts 1/2/3/4, so a sixteenth bullet (for example a `Notes` field) fails with an ERROR, and `check_orphaned_bullets` flags stray bullets outside an entry.
- Registered Part 2 ids run NC-003 through NC-021 with gaps (NC-001, NC-002, NC-004, NC-005 were resolved and removed), which is why the next id is NC-022 rather than the count of entries.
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
- Structure gate for this document: `uv run python tools/check_workitem_structure.py --file docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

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
