## Goal

Rewrite the two `GV-017` statements in the documentation-checks governance document so each names only the
enforcement points that actually exist after the workflow repair, removing the claim that a disabled workflow
blocks merges (`REQ-003`: the statements become truthful; `REQ-004`: no checker behavior or exception semantics
change).

## Scope
**Release unit**: N/A: not part of a release unit

Two edits in one governance document: the `GV-017` sentence in `### 21. Merge Condition Validation` and the
`GV-017` row of the Governance Verification Matrix. No other section, no matrix column other than `Notes`, and no
checker change.

## Assumptions
- Current text at generation time: `docs/00_governance/governance_04_documentation-checks.md:291` reads
  "A `GV-017` finding blocks the merge because `backward-compat-check.yml` fails on any finding." and the matrix row
  at `:329` records `Auto`, `check_compat_shims.py --check-removed-names`, `PR`, `Blocking`, `Existing`, with Notes
  "Opt-in flag, which CI passes; an approved temporary exception can cover a finding; context-aware case: Accepted
  Limit" (re-read in this cycle). The file is 417 lines and 35144 bytes, far below `MAX_SIZE = 65536`
  (`tools/check_docs_structure.py:41`), so no size exception is involved.
- Enforcement points verified in this cycle: the pre-commit hook `check-compat-shims`
  (`.pre-commit-config.yaml:36-40`) runs `uv run python -m tools.check_compat_shims --check-removed-names
  --check-doc-symbols` with no `continue-on-error`; the validation-gates row (`rules/tool-gates.md:40`) runs
  `uv run python tools/check_compat_shims.py` for the "no backward-compat shims remain" claim, without the
  opt-in removed-names flag; and the workflow step runs
  `python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` (procedure
  `20261210-231056_01`). Any wording must match these three commands exactly.
- Ordering: this edit lands in the same push as the repaired workflow file, after the owner-confirmed re-enable
  (Plan step 2 precedes step 3), and `AC-3` confirms the triggered run before the Plan closes, so the CI claim is
  never documented ahead of a real run.
- Owner gate (`UNK-04`, recommended option): do NOT assert that the install rule at `:60` ("Each docs checker
  workflow installs its third-party dependencies before its first checker step") covers this workflow — that
  sentence was written for the ten docs-consistency workflows. The recommended wording states only that this
  workflow now installs its `PyYAML>=6.0` dependency before its checker step. Naming the rule as covering this
  workflow requires the owner's confirmation and would be a follow-up edit.
- Line numbers drift: the pending procedure
  `implementations/20261210-213047_05_docs_00_governance_governance_04_documentation-checks.md.md` inserts a
  `### 23. Test Taxonomy Check` subsection between `### 22.` and the matrix, so the recorded `:291` and `:329`
  numbers move once that procedure lands. Locate both targets by heading (`### 21. Merge Condition
  Validation`) and by the `| GV-017 |` row prefix, and re-read the file immediately before editing.
- `docs/00_governance/governance_01_documentation-policy.md:456` already names `backward-compat-check.yml` as
  failing on any finding and becomes true again under the repair: not edited (`REQ-003`), and
  `tools/TOOL_DESCRIPTIONS.md:280` ("passed by CI and pre-commit") likewise needs no edit.

## Design decisions
- State the enforcement points rather than a single workflow claim: `GV-017` is enforced by three wired points with
  different bypass properties, and naming them keeps the Blocking status true even if one point is skipped locally
  (Plan Design Decision D2).
- Keep the matrix edit minimal: only the `Notes` column's "which CI passes" phrase is reworded to name the
  workflow; `Auto`, `PR`, `Blocking`, and `Existing` stay, because after the repair they are accurate (`REQ-003`).

## Alternatives considered
- Rewrite the row to `Trigger: Pre-commit; PR` and downgrade `Blocking` to a pre-commit-only claim: rejected —
  the merge-blocking status is documented by `governance_01`'s Blocking conditions and is restored by the repair,
  so weakening it would make the matrix false in the other direction. Recorded as the shape the removal
  amendment (`UNK-03`) would take if the owner prefers that path.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure
1. Re-read `### 21. Merge Condition Validation` and the `| GV-017 |` matrix row immediately before editing.
2. Replace the single sentence at `:291` with the enforcement-point statement below.
3. Replace only the `Notes` cell of the `| GV-017 |` row.
4. Run the docs battery (T-04) and `tools/run_validation_gates.py --full`; record exit codes.

### Method
Sentence before (`:291`):

```markdown
A `GV-017` finding blocks the merge because `backward-compat-check.yml` fails on any finding.
```

Sentence after:

```markdown
A `GV-017` finding blocks the merge because `check_compat_shims.py` is wired at three enforcement points: the
`Backward Compatibility Check` workflow (`backward-compat-check.yml`, which installs `PyYAML>=6.0` before its
checker step and fails on any finding), the `check-compat-shims` pre-commit hook (`.pre-commit-config.yaml`,
which passes both opt-in flags), and the validation-gates row of `rules/tool-gates.md` for the no-leftovers claim
(which runs the checker without the opt-in flags). The workflow is the only point that a local
`git commit --no-verify` cannot bypass.
```

Matrix row `Notes` cell, before and after:

```markdown
Opt-in flag, which CI passes; an approved temporary exception can cover a finding; context-aware case: Accepted Limit
```

```markdown
Opt-in flag, which the `Backward Compatibility Check` workflow and the `check-compat-shims` pre-commit hook pass;
an approved temporary exception can cover a finding; context-aware case: Accepted Limit
```

### Details
- The following sentence in the same section ("Every finding must be resolved or covered by an approved temporary
  exception before merge …") stays byte-identical, as do the `Merge is gated on …` paragraph above it.
- Do not write "runs in CI" or "enforced by CI" anywhere in the new text until `AC-3`'s confirming run exists; the
  wording above describes the wired points and the workflow's own step, and the plan sequence guarantees the run
  before the Plan closes.
- Do not add a `Needs confirmation` marker for `UNK-04`: an unregistered marker fails
  `tools/check_needs_confirmation_inventory.py`, and the open question is about the install rule's scope, which
  stays in the Plan and in this document's Assumptions instead.
- Keep the sentence count compact: `tools/check_docs_content_policy.py --strict` rejects implementation-detail
  prose in docs, so the new text names commands and files, not internal logic.

## Compatibility considerations
- No checker, exit code, or `tools/compat_exceptions.toml` exception semantics change (`REQ-003`); only statements
  about where the checker runs.
- `tools/check_auto_check_inventory.py` checks documented auto-checks for existence and name drift: the documented
  `check_compat_shims.py` exists and is wired, so the edit introduces no documented-but-absent auto-check (`GV-014`).
- Readers of `governance_01_documentation-policy.md:456` keep a consistent picture: that row names the workflow and
  is not edited.
- Cross-document consistency: the new statement must agree with procedure `20261210-231056_01`'s added step; if
  the workflow ends up not re-enabled (owner refusal), the CI clause of this wording MUST be dropped and the Plan
  reports the removal amendment instead of pushing this claim.

## Security considerations
N/A: documentation wording about existing gates; no execution, credential, or path-handling surface, and no new
command is introduced beyond naming commands that already run.

## Rollback considerations
N/A: revert the commit. The T-04 mutation check is the docs battery: reverting restores the single-workflow claim,
and the battery still exits 0 because the checkers validate structure and auto-check existence, not this prose's
truthfulness — which is why `AC-2` is confirmed by diff review against the three verified commands, not by a checker.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_auto_check_inventory.py` | exit 0; no documented-but-absent auto-check reported (T-04, `GV-014`) |
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | exit 0 (T-04) |
| `uv run python tools/check_docs_content_policy.py --strict` | exit 0 (T-04) |
| `uv run python -m tools.check_known_deviation_sync` | exit 0 (T-04) |
| `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` | exit 0 `All checks passed`: the reworded section names no removed name and the hook's own phrasing patterns stay clean (`AC-4`) |
| `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain governance` | exit 0 (this row is a `docs/*.md` edit per `rules/tool-gates.md`) |
| `git diff -- docs/00_governance/governance_04_documentation-checks.md` | only the `:291`-region sentence and the `GV-017` row's `Notes` cell changed (`AC-2`, `AC-4`) |
| `uv run python tools/run_validation_gates.py --full` | Pass |

## Completion criteria
- The `GV-017` statement names the three enforcement points with their actual commands, and no claim of CI
  enforcement remains unbacked by the confirming run recorded by procedure `20261210-231056_01` (`AC-2`, `AC-3`).
- The matrix row's `Notes` cell matches the workflow and hook commands in the repository, and the row's `Auto`,
  `PR`, `Blocking`, and `Existing` columns are unchanged (`REQ-003`).
- Every validation command above has a recorded exit code of 0, and the diff touches only the two intended
  locations of this file.

## Out of Scope
- `.github/workflows/backward-compat-check.yml` and its re-enable (procedure `20261210-231056_01`).
- `docs/00_governance/governance_01_documentation-policy.md:456` and `tools/TOOL_DESCRIPTIONS.md:280` (`REQ-003`:
  both become true again under the repair).
- `tools/check_compat_shims.py`, `tools/compat_exceptions.toml`, `tools/check_auto_check_inventory.py`, and the
  `GV-017` exception manifest semantics (`REQ-004`).
- The `### 23. Test Taxonomy Check` subsection owned by
  `implementations/20261210-213047_05_docs_00_governance_governance_04_documentation-checks.md.md`, and every other
  section of this file.
- Asserting that the install rule at `:60` covers `backward-compat-check.yml` (owner question `UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the `### 21.` section and the `GV-017` matrix row, then rewrite them per Procedure/Method | Completed | 20261211-032502 | 20261211-032502 | Files: docs/00_governance/governance_04_documentation-checks.md. Section 21 names the three enforcement points with their actual commands: the Backward Compatibility Check workflow, which now installs PyYAML before its checker step, the check-compat-shims pre-commit hook that passes both opt-in flags, and the validation-gates row for the no-leftovers claim, which runs the checker without the opt-in flags. The CI clause is written as pending because the workflow is still disabled and no confirming run exists yet, per AC-3 and the plan's Design Decision D2; the sentence does not assert that the ci003 install rule covers this workflow, per UNK-04, and no Needs-Confirmation marker is added. The GV-017 row's Notes cell names the workflow and the hook as the points that pass the opt-in flag; Auto, PR, Blocking, and Existing are unchanged. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no test file targets this documentation row; the docs checkers are the validation |
| 3 | Run the docs battery (T-04) and `tools/run_validation_gates.py --full`, recording exit codes | Completed | 20261211-032502 | 20261211-032502 | Exit codes after the edit: check_auto_check_inventory, check_docs_content_policy with --strict, check_known_deviation_sync, check_docs_quality, check_docs_structure and its schema variant, and check_compat_shims with both opt-in flags all zero. Deviation: check_docs_consistency.py has no governance domain, so the cross-domain check ran as --domain overview, exit zero. run_validation_gates --full reports Pass for every gate except pytest, whose four failures are the untracked out-of-scope tests/tools/test_legacy_memory_surface_inventory.py; the suite is 19033 passed and 1 skipped, and the concurrency pin that failed in the earlier run passes on an isolated rerun. Diff coverage reports no lines with coverage information because the batch is a workflow file and a docs file with no Python change. The diff touches only the section 21 sentence and the GV-017 row. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: this document is the docs target and the other affected documents stay unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Whether the reworded CI clause may be written depends on the owner's re-enable decision (`UNK-02`) and whether the `:60` install rule is named as covering this workflow (`UNK-04`) | Yes — both recommended options applied: the three enforcement points are named without asserting that the `:60` rule covers this workflow, and the CI clause is written as pending because the workflow is still disabled and no confirming run exists | 20261211-032514 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (correct the `GV-017` enforcement statements), `REQ-004` (no checker or exception-semantics change)
- **Source issue**: `issues/20261210-094814_ci005_backward-compat-workflow-disabled.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-223739_ci005_backward-compat-workflow-disabled.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-231056
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
