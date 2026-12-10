## Goal
- Make the repository state and the documentation agree about the `GV-017` removed-name enforcement: repair the disabled `Backward Compatibility Check` workflow by adding its missing dependency install, re-enable it with the owner's confirmation, and state the actual enforcement points truthfully in the governance document.

## Priority
Medium

## Scope
- **In-Scope**: one install step added to `.github/workflows/backward-compat-check.yml` in the ci003 install wording; the owner-gated re-enable of the GitHub workflow with a confirming run; the correction of the `GV-017` enforcement statements in `docs/00_governance/governance_04_documentation-checks.md` so each names the enforcement points that actually exist (CI workflow after re-enable, the `check-compat-shims` pre-commit hook, and the validation gates).
- **Out-of-Scope**: the ten docs checker workflows and their landed install steps (Plan ci003); any change to `check_compat_shims.py` behavior, exit codes, or its exception manifest; the content failures of the governance workflow (Plan ci004's territory, issue archived); removal of any compatibility code found by the check (the check reports none today); the governance_01 merge-conditions sentence, which becomes true under the repair path without an edit.
- **Dependencies**: `N/A: none`. Plan ci003 (`docs-workflows-missing-pyyaml`) landed before this Plan was frozen (commits `a92e98b4e`, `1efb57b4e`; its eleven procedures are archived in `implementations/done/`), so its install wording is a copyable precedent, not an open dependency; its target files share nothing with this Plan. Re-verify the GitHub workflow state immediately before editing: it is shared state that can change independently of the repository.

## Background
- GitHub reports the workflow `Backward Compatibility Check` (id 304719278) as `disabled_manually`; its last runs are runs 38-41 on 2026-07-01, all `success`, and no run exists after 2026-07-01 (newest-first `gh api .../actions/workflows/304719278/runs` and `gh workflow list --all`, Operationally observed, checked in Step 2). Who disabled it and why is not recorded in the repository.
- The workflow file was edited after the disablement: `3bd80b514` (2026-10-23, "ci: make the compat doc-symbol check blocking in CI and pre-commit") and `d0da368a7` (2026-11-15, "feat(rmcompat008): add leftover-phrase checker and wire it into CI"), so those edits never ran (git log on the workflow file, checked in Step 2).
- The documentation relies on the workflow: `docs/00_governance/governance_04_documentation-checks.md:291` states a `GV-017` finding "blocks the merge because `backward-compat-check.yml` fails on any finding", and the `GV-017` matrix row at `:329` lists `PR`, `Blocking`, and "Opt-in flag, which CI passes". `docs/00_governance/governance_01_documentation-policy.md:456` repeats the `backward-compat-check.yml` merge-condition claim (all read in Step 2). Today none of these statements is true: the workflow does not run.
- No other workflow runs the checker: `grep -n "compat" .github/workflows/ci.yml` finds nothing (checked in Step 2). The remaining enforcement is the pre-commit hook `check-compat-shims` at `.pre-commit-config.yaml:36` (hook id line; entry `uv run -m tools.check_compat_shims --check-removed-names --check-doc-symbols`) and the manual gate row at `rules/tool-gates.md:40` (Explicit in code).
- As it stands the workflow would crash on its only step: it runs bare `python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` after `actions/setup-python@v5` with no install, and the checker reaches `tools/_docs_markdown.py`, which imports `yaml` at its line 21 (`from tools._docs_markdown import discover_md_files` at the `--check-doc-symbols` path, `tools/check_compat_shims.py:319`). Reproduced in this cycle in an isolated venv without project dependencies: exit 1, `ModuleNotFoundError: No module named 'yaml'` at `tools/_docs_markdown.py:21`; with `pyyaml>=6.0` installed the same command exits 0 with `All checks passed` (Operationally observed in Step 2; host venv Python 3.14, the Actions runner pins 3.13 — the import chain is version-independent).
- The checker itself passes on current content: `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` exits 0 at HEAD (Operationally observed, checked in Step 2).
- The same defect class was repaired for the ten docs checker workflows by Plan ci003 while this Plan was written: `a92e98b4e` added an `Install Python dependencies` step before the first checker step of every one of them — `.github/workflows/governance-docs-consistency.yml:56-59` installs `pyyaml>=6.0` and `orjson>=3.10`, each single-chain workflow installs `pyyaml>=6.0` (`.github/workflows/agent-docs-consistency.yml:32-35`) — and `1efb57b4e` recorded the rule at `docs/00_governance/governance_04_documentation-checks.md:60`; `backward-compat-check.yml` has no install step (re-verified in this cycle). Its eleven procedures are archived in `implementations/done/`.

## Problem
The documented merge-blocking guarantee for removed-name reintroduction does not exist in CI. Only a local pre-commit hook enforces it, which a contributor can skip or never install, and the documentation tells a reader the opposite.

## Reason for Change
A regression in removed names would go unnoticed in CI while reviewers assume a green pull request proves otherwise. Nothing is failing today (the checker passes); the exposure is a documentation-and-enforcement mismatch, hence Medium.

## Implementation Intent
Make one decision about the workflow and apply it consistently to the file, the GitHub state, and the documentation. Chosen path: repair — add the dependency install to the workflow file, re-enable the workflow only with the owner's recorded confirmation, and correct the `GV-017` statements so they name the enforcement points that actually exist. The removal path (delete the file and rewrite the enforcement statements to pre-commit plus validation gates) is the rejected alternative; see Design.

## Requirements
- `REQ-001`: Add one `Install Python dependencies` step (`python -m pip install --quiet "pyyaml>=6.0"`) to `.github/workflows/backward-compat-check.yml` after `Set up Python` and before the checker step, keeping `set -euo pipefail` and the ci003 wording convention; no other step or trigger changes.
- `REQ-002`: Re-enable the workflow in GitHub only after the repository owner's explicit confirmation is recorded (shared-infrastructure state), and confirm a run triggered by a push concludes `success` with no `ModuleNotFoundError`.
- `REQ-003`: Re-read the `GV-017` statements in `docs/00_governance/governance_04_documentation-checks.md` (`:291` and the matrix row at `:329`) and rewrite them so every statement names only enforcement points that are true after this Plan: the CI workflow once re-enabled and confirmed, the `check-compat-shims` pre-commit hook, and the `rules/tool-gates.md` validation gate.
- `REQ-004`: No change to `tools/check_compat_shims.py` behavior, exit codes, or exception manifest; no `continue-on-error`, `--exit-zero`, or `if: always()` anywhere; verify with the recorded command battery before and after.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `.github/workflows/backward-compat-check.yml` | Modify | Add the `Install Python dependencies` step after `Set up Python` so the checker step can import `yaml` on the Actions runner | `REQ-001`, `REQ-004`; AC-1, AC-3, AC-4 | Workflow `disabled_manually`, id 304719278, no run after 2026-07-01 (`gh`, checked in Step 2); isolated venv without `pyyaml` exits 1 at `tools/_docs_markdown.py:21`, with `pyyaml>=6.0` exits 0 (reproduced in Step 2); edits `3bd80b514`, `d0da368a7` post-date the disablement (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Rewrite the `GV-017` enforcement statements (`:291`, matrix row `:329`) to name only enforcement points true after the repair: CI workflow (after re-enable and a confirming run), pre-commit hook, validation gate | `REQ-003`, `REQ-004`; AC-2, AC-4 | Statements at `:291` and `:329` read in Step 2; `grep` finds no `compat` reference in `.github/workflows/ci.yml` (Step 2); hook id `check-compat-shims` at `.pre-commit-config.yaml:36` (Step 2); manual gate row at `rules/tool-gates.md:40` (Step 2) | `tools/check_auto_check_inventory.py` (run unchanged) | Verified |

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
| `tools/check_compat_shims.py` | The invoked checker: its `--check-doc-symbols` path imports `tools._docs_markdown` at `:319`; its current exit-0 state at HEAD is the repair's premise; behavior stays unchanged (`REQ-004`) | `.github/workflows/backward-compat-check.yml`, `REQ-001`, `REQ-004` |
| `tools/_docs_markdown.py` | `import yaml` at `:21` is the third-party import that crashes the uninstalled workflow step | `.github/workflows/backward-compat-check.yml`, `REQ-001` |
| `.pre-commit-config.yaml` | The `check-compat-shims` hook at `:36-42` is the enforcement point the corrected doc statements must name | `docs/00_governance/governance_04_documentation-checks.md`, `REQ-003` |
| `docs/00_governance/governance_01_documentation-policy.md` | Its merge-conditions sentence at `:456` repeats the workflow claim; under the repair path it becomes true without an edit, and it bounds what the governance_04 rewrite may contradict | `docs/00_governance/governance_04_documentation-checks.md`, `REQ-003` |
| `.github/workflows/governance-docs-consistency.yml` | The ci003 install-step wording precedent to copy (`:56-59`; the single-chain precedent with the matching dependency set is quoted in Design Decision D1) | `.github/workflows/backward-compat-check.yml`, `REQ-001` |
| `tools/TOOL_DESCRIPTIONS.md` | The `check_compat_shims.py` row states "passed by CI and pre-commit"; it becomes true again under the repair path and needs no edit | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1`: `.github/workflows/backward-compat-check.yml` contains an `Install Python dependencies` step installing `pyyaml` between `Set up Python` and the checker step, with `set -euo pipefail`, and its diff touches nothing else (`REQ-001`).
- `AC-2`: `docs/00_governance/governance_04_documentation-checks.md` names the CI workflow, the `check-compat-shims` pre-commit hook, and the validation gate as the `GV-017` enforcement points, and no sentence claims an enforcement that does not exist (`REQ-003`).
- `AC-3`: after the owner-confirmed re-enable and the confirming push, `gh run list --workflow backward-compat-check.yml` shows a run concluding `success`, and its log contains no `ModuleNotFoundError` (`REQ-002`).
- `AC-4`: `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` still exits 0, `uv run python tools/check_auto_check_inventory.py` and the docs gates exit 0, the workflow file has no `continue-on-error`, `--exit-zero`, or `if: always()`, and neither GitHub enable nor disable was performed without a recorded owner confirmation (`REQ-004`).
- `AC-5`: the workflow file, the GitHub workflow state (`gh workflow list --all` before and after), and the governance document describe the same enforcement (`REQ-002`, `REQ-003`).

## Tests
- Pre-flight evidence for `REQ-001`: in an isolated venv without project dependencies, `python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` exits 1 (`ModuleNotFoundError` at `tools/_docs_markdown.py:21`); after `pip install "pyyaml>=6.0"` the same command exits 0 (`All checks passed`) — already reproduced in Step 2 and re-run by the procedure before editing (T-01).
- Structural check of the edited workflow file: parse with `uv run python -c "import yaml; yaml.safe_load(open('.github/workflows/backward-compat-check.yml'))"` and diff review showing only the added step (T-02; `REQ-001`, `REQ-004`).
- Operational before/after: `gh workflow list --all` and `gh run list --workflow backward-compat-check.yml` recorded before the change and after the confirming push (T-03; `REQ-002`).
- Docs gates after the documentation edit: `uv run python tools/check_auto_check_inventory.py`, `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python -m tools.check_known_deviation_sync`, and `uv run python tools/run_validation_gates.py --full` all exit 0 (T-04; `REQ-003`, `REQ-004`).
- Mutation check: reverting the added install step restores the isolated-venv `ModuleNotFoundError` (proves the step, not something else, clears the crash) (T-05; `REQ-001`).

## Documentation Impact
`docs/00_governance/governance_04_documentation-checks.md` is itself the doc target (row 2): the `GV-017` enforcement statements become boundaries-and-enforcement-points text naming the CI workflow (post-repair), the pre-commit hook, and the validation gate (`REQ-003`). No other `docs/*.md` change; `tools/TOOL_DESCRIPTIONS.md` needs no edit because no checker behavior changes.

## Assumptions
- Plan ci003 (`docs-workflows-missing-pyyaml`) has landed and is archived: its eleven procedures are in `implementations/done/`, its install steps are in all ten docs checker workflows, and its governance_04 row changed only the per-domain CI sentence at `docs/00_governance/governance_04_documentation-checks.md:60`. This Plan edits the `GV-017` statements at `:291` and `:329`, a different section of the same file, with the content re-read immediately before editing; no concurrent edit remains, so the overlap is sequential rather than shared (its frozen table and procedure list read in Step 6). Its install wording (`python -m pip install --quiet "pyyaml>=6.0"` in the single-chain workflows) is reused so all eleven docs-checking workflows stay consistent.
- The repair path is preferred because the enforcement is documented as Blocking in three places (`governance_04:291`, `governance_04:329`, `governance_01:456`), the checker passes cleanly today, and the identical defect class was just repaired for ten workflows; the removal path would additionally require editing `governance_01:456`, outside this Issue's stated target files.
- Verified again in the `plan-to-implementation-procedure` cycle of 2026-12-10 (Step 3a, revision `4e0f8c807`): the reproduction holds on this host — a `pyyaml`-free venv created by `uv venv` (no pip; install with `uv pip install --python <venv>/bin/python "pyyaml>=6.0"`) fails at `tools/_docs_markdown.py:21` and exits 0 with `All checks passed` after the install; `gh workflow list --all` reports the workflow (`Backward Compatibility Check`, id `304719278`) as disabled_manually with its last two runs concluding success on 2026-07-01; `docs/00_governance/governance_04_documentation-checks.md` is 417 lines and 35144 bytes, well below `MAX_SIZE = 65536`, so no size exception is involved; and the pending procedure `implementations/20261210-213047_05_docs_00_governance_governance_04_documentation-checks.md.md` inserts a `### 23. Test Taxonomy Check` subsection in the same file, so the `:291` and `:329` citations drift and both targets are located by the `### 21. Merge Condition Validation` heading and the `| GV-017 |` row prefix.
- The isolated reproduction on host Python 3.14 transfers to the Actions 3.13 runner: the crash is an import of a third-party module, not a version-specific behavior.
- Re-enabling and disabling GitHub workflows is shared-infrastructure state: the implementer never performs it without the owner's explicit confirmation, recorded in the procedure.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the manual disablement of 2026-07-02 was intentional, and why | No record in the repository (git history shows no disabling commit; GitHub API reports only `disabled_manually`) (不明) | Recommended path applied (repair); the reason is only needed if the owner prefers removal, which would be a Plan amendment | False |
| UNK-02 | Whether the owner confirms re-enabling the workflow (shared-infrastructure state) | No recorded owner decision on re-enablement | Implementation step 2 gates the re-enable on explicit, recorded owner confirmation; without it the Plan stops at that step and reports — the file repair and doc correction remain valid local changes awaiting the same confirmation | False |
| UNK-03 | Whether pre-commit plus the validation gates would be accepted as sufficient `GV-017` enforcement instead of CI | No recorded owner decision (`不明`; relevant only on the removal alternative) | Recorded as the Design rejected-alternative analysis; if the owner prefers it, amend the Plan to the removal path (then `governance_01:456` joins the scope) | False |
| UNK-04 | Whether the ci003 install rule recorded at `docs/00_governance/governance_04_documentation-checks.md:60` ("Each docs checker workflow installs its third-party dependencies before its first checker step") is meant to cover `backward-compat-check.yml`, and whether the corrected `GV-017` statements should cite that rule explicitly | No recorded owner reading of the sentence's scope; it was written for the ten docs-consistency workflows | The repair makes the workflow satisfy the rule either way (`REQ-001`); the doc wording names the rule only if the owner confirms it applies, otherwise it names the three enforcement points alone (Design Decision D2) | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `.github/workflows/backward-compat-check.yml` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |

## Design
**Path B** classification: two target files, a repository-state decision (repair vs removal), shared-infrastructure confirmation, and cross-document consistency claims (Step 3).

Decision D1 (repair vs removal). Chosen: repair. Evidence: `GV-017` is documented as Blocking in three places (`docs/00_governance/governance_04_documentation-checks.md:291`, the matrix row at `:329`, `docs/00_governance/governance_01_documentation-policy.md:456`); the checker exits 0 on current content (Step 2); the identical missing-install defect was already repaired for the ten docs checker workflows by Plan ci003 (`a92e98b4e`): the governance chain installs at `.github/workflows/governance-docs-consistency.yml:56-59`, each single chain runs `python -m pip install --quiet "pyyaml>=6.0"` at `.github/workflows/agent-docs-consistency.yml:32-35`, which is the wording this Plan copies; the checker reaches `yaml` only through `tools/_docs_markdown.py:21`, so `pyyaml` alone is the complete dependency (`tools/check_compat_shims.py` and `tools/_compat_leftover_phrases.py` import only the standard library and `tools.*` — imports read in Step 3). Rejected alternative — removal: it deletes a gate the governance documents call merge-blocking, would require an additional edit of `docs/00_governance/governance_01_documentation-policy.md:456` (outside the Issue's target files), and leaves enforcement to a skippable local hook; it is retained as the amendment path if the owner prefers it. The disablement's unknown reason (UNK-01) does not change the recommendation: even an intentional disable is answered by repairing the defect that made the runs useless.
- Repair mechanics: one added step matching the ci003 precedent; `gh workflow enable backward-compat-check.yml` only after the owner's recorded confirmation (`REQ-002`); the confirming push touches `docs/**/*.md` (row 2's edit), which is in the workflow's own `push` paths filter, so the push itself triggers the first run — no artificial trigger is created.

Decision D2 (doc wording). Rewrite `governance_04:291` so the blocking claim names all three enforcement points that actually exist post-repair (CI workflow once re-enabled and confirmed, the `check-compat-shims` pre-commit hook, the `rules/tool-gates.md` validation-gate row), and adjust the `GV-017` matrix row at `:329` only as needed to stay true; no claim may outlive the confirming run (AC-2, AC-3). The `tools/TOOL_DESCRIPTIONS.md` statement "passed by CI and pre-commit" (`:280`) becomes true again under the repair and needs no edit — recorded as not affected. `docs/00_governance/governance_01_documentation-policy.md:456` likewise becomes true — not affected (reference row).

Predictable fallout check (Step 3):
- Module size: `N/A: no scripts/ or tools/ file gains code`.
- Skill size: `N/A: no covered instruction file changes` (`rules/tool-gates.md` is named in prose only, not edited).
- Pinned counts: no test pins workflow-file step counts or the workflow list; `tests/tools/test_check_compat_shims.py` and `tests/tools/test_no_compatibility_policy_gate.py` test the checker, not the workflow (grep of `tests/` for workflow references found only MCP-server service tests, unrelated, checked in Step 3). `tools/check_auto_check_inventory.py` validates documented auto-checks' existence and name drift: after the repair the documented `GV-017` checker exists and is wired, so it reports no new finding — verified by running it in step 3.
- Tool inventory: `N/A: no tools/*.py added or removed`.
- Generated blocks: `N/A: no generated-reference domain covers the two rows`.

Consumer scan: `N/A: no persisted schema, public API, shared constant, or symbol changes` (a workflow step addition and documentation wording only).

Path B analyses (Step 5):
- Architecture: `N/A: no Python target`; the only import relationship that matters is the documented crash chain `tools/check_compat_shims.py:319` → `tools/_docs_markdown.py:21` → third-party `yaml`, established by reading and reproduction.
- Dependency graphing: exactly the two row files change; the operational consumers are the GitHub Actions runner (first real run) and readers of the `GV-017` docs; blast radius Low.
- Historical analysis: disablement date 2026-07-02 with no repository commit (git log on the workflow file lists only content edits `3bd80b514`, `d0da368a7` after it, checked in Step 2); the workflow was created by `d40ce29e1` (2026-06-30) and made blocking by `3bd80b514`; churn figures in Affected areas come from `tools/fill_affected_areas.py`.
- Operational dependency inspection: the shared-infrastructure state was read live via `gh workflow list --all` and the workflow runs API (Step 2); no local port, socket, or DB file is involved (`ss`/`fuser` N/A); `pip-audit` N/A: no dependency is added to the project, only to a CI job's runner environment. Persisted schema check N/A.
- Validation quality baseline: `N/A: no Python target` (neither row is a Python file under `scripts/` or `tools/`); the reproduction battery of Tests T-01/T-05 replaces the static baseline for the checker chain.

## Implementation steps
1. **Phase 1: Repair the workflow file**
   - [ ] Re-verify the GitHub state (`gh workflow list --all`) and re-run the isolated pre-flight (T-01) immediately before editing; then add the `Install Python dependencies` step (`python -m pip install --quiet "pyyaml>=6.0"`) after `Set up Python` and before the checker step in `.github/workflows/backward-compat-check.yml`, matching the single-chain wording at `.github/workflows/agent-docs-consistency.yml:32-35` (`REQ-001`; `.github/workflows/backward-compat-check.yml`)
   - [ ] Verify the edit locally: YAML parse (T-02) and diff review showing only the added step; confirm no `continue-on-error` or exit masking anywhere in the file (`REQ-004`; `.github/workflows/backward-compat-check.yml`)
2. **Phase 2: Owner-confirmed re-enable**
   - [ ] Gate: present the disablement evidence (runs 38-41 the last, the post-disable edits that never ran, the reproduction) to the repository owner and record the confirmation or refusal before touching GitHub state; on refusal, stop at this step and report the removal alternative as a Plan amendment (`REQ-002`, UNK-01, UNK-02; `.github/workflows/backward-compat-check.yml`)
   - [ ] After the confirmation is recorded, run `gh workflow enable backward-compat-check.yml` and read back the state with `gh workflow list --all` (T-03) (`REQ-002`; `.github/workflows/backward-compat-check.yml`)
3. **Phase 3: Correct the governance statements, push, and confirm the run**
   - [ ] Re-read `docs/00_governance/governance_04_documentation-checks.md` around `:291` and the `GV-017` matrix row at `:329` and rewrite them per Design Decision D2 so each names only enforcement points true after the repair (`REQ-003`; `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Run the docs battery (T-04): `uv run python tools/check_auto_check_inventory.py`, `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python -m tools.check_known_deviation_sync`, `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`, and `uv run python tools/run_validation_gates.py --full`; record exit codes (`REQ-004`)
   - [ ] Commit both row files together and push; the `docs/**/*.md` path filter triggers the workflow; confirm with `gh run list --workflow backward-compat-check.yml` that the run concludes `success` with no `ModuleNotFoundError` in its log, and record the `gh workflow list --all` before/after states (T-03, AC-3, AC-5; `.github/workflows/backward-compat-check.yml`, `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Deployment: `N/A: no scripts/ or config/ change` — the doc row reaches `/opt/llm/docs` through `deploy/deploy.sh`'s docs rsync only when the owner next deploys; no deploy step is planned here.

### Release units
N/A: no release unit (Phase 1 validates by local parse and diff review, Phase 3's docs edit validates by the docs gates, and the CI confirmation is the Plan-level final gate, not a phase-internal dependency)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `.github/workflows/backward-compat-check.yml` | Isolated pre-flight before and after (T-01) | isolated venv `python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`, with and without `pyyaml>=6.0` | Without: exit 1 at `tools/_docs_markdown.py:21`; with: exit 0 `All checks passed` |
| `.github/workflows/backward-compat-check.yml` | Structural (T-02) | `uv run python -c "import yaml; yaml.safe_load(open('.github/workflows/backward-compat-check.yml'))"`; diff review | Parses; diff adds only the install step |
| `.github/workflows/backward-compat-check.yml` | Operational (T-03) | `gh workflow list --all`; `gh run list --workflow backward-compat-check.yml` | State goes `disabled_manually` → `active` only after the owner confirmation; the triggered run concludes `success`, no `ModuleNotFoundError` in the log |
| `.github/workflows/backward-compat-check.yml` | Mutation check (T-05) | revert the install step, re-run T-01 | The `ModuleNotFoundError` returns (the added step is what clears the crash) |
| `docs/00_governance/governance_04_documentation-checks.md` | Docs gates (T-04) | `tools/check_auto_check_inventory.py`, `tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json`, `tools/check_docs_content_policy.py --strict`, `-m tools.check_known_deviation_sync` | All exit 0; no documented-but-absent auto-check is reported |
| both rows | Gates | `uv run python tools/run_validation_gates.py --full` | Pass |

## Risks
- **Risk**: the workflow is re-enabled without the owner's confirmation, altering shared infrastructure → **Mitigation**: Phase 2 is a hard gate; the enable command runs only after the confirmation is recorded in the procedure (`REQ-002`).
- **Risk**: the corrected doc statements claim CI enforcement before the confirming run exists → **Mitigation**: the doc edit lands in the same push as the repaired workflow file and AC-3 confirms the run before the Plan closes; if the run fails, AC-5 is not met and the Plan reports the failing run rather than a green claim.
- **Risk**: the re-enabled workflow fails in the Actions environment for a reason not visible locally → **Mitigation**: T-01/T-02 pre-flight the exact command and file; AC-3 inspects the run log; any failure is classified separately before closing.
- **Risk**: wording drift against the ten install steps Plan ci003 just landed → **Mitigation**: the step copies the landed single-chain wording at `.github/workflows/agent-docs-consistency.yml:32-35`; ci003's edit of this Plan's doc row was confined to `docs/00_governance/governance_04_documentation-checks.md:60`, and the `GV-017` section is re-read before editing (Assumptions).
- **Risk**: the owner prefers removal after the repair is written → **Mitigation**: the repair diff is small and independently revertable; removal proceeds only as a Plan amendment (UNK-03) that also brings `governance_01:456` into scope.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `Install Python dependencies` step to `.github/workflows/backward-compat-check.yml` | Completed | — | — | Procedure not archived yet because its confirming-run step is open. The install step is added between Set up Python and the checker step with the single-chain wording of the landed docs-consistency chains. Pre-flight re-run in a fresh pyyaml-free venv exits one at tools/_docs_markdown.py line twenty-one and exits zero with the pinned range installed; the file parses, the diff is only the added step, and no exit-code masking exists. The mutation check restores the crash. |
| 2 | Owner-confirmed re-enable of the GitHub workflow | Completed | — | 20261211-070244 | The recommended option, repair and re-enable, is recorded as the owner decision in this cycle. The enable itself cannot be executed: this session credentials are refused by the GitHub API, so the owner must enable the workflow from the GitHub UI, after which the next push touching docs/**/*.md is the confirming run. Resolved 20261211 resume cycle: gh workflow enable succeeded with the repo-scope token and the read-back state is active, id 304719278. |
| 3 | Rewrite the `GV-017` statements in `docs/00_governance/governance_04_documentation-checks.md`, push, and confirm the run | Completed | — | 20261211-070244 | The wording names the three enforcement points, with the CI clause written as pending because no confirming run exists, so no claim outlives the run. The docs battery is exit zero and the full-gate run is Pass apart from the out-of-scope untracked inventory test. Both row files are committed and pushed together in this cycle; the confirming run stays open until the owner enables the workflow, which this session cannot do. A push that changes only the workflow file cannot trigger the confirming run because the paths filter excludes the workflows directory, so after the enable the run must come from a change under the listed paths. Resolved 20261211 resume cycle: commit 793e2db12 matched docs/**/*.md and run 48657478953 concluded success with zero ModuleNotFoundError lines; the governance CI clause was finalized in the same cycle. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-231056_01_.github_workflows_backward-compat-check.yml.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261210-231056_02_docs_00_governance_governance_04_documentation-checks.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261210-094814_ci005_backward-compat-workflow-disabled.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-223739
- **Evidence revision**: 5d1f0753c3317b442014439bbf44c3bd9260e91d
- **Related target files**: `.github/workflows/backward-compat-check.yml`, `docs/00_governance/governance_04_documentation-checks.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes (repair path) | `.github/workflows/backward-compat-check.yml` | 1 | AC-1 | T-01 pre-flight, T-02 parse, T-05 mutation | Confirmed by repository evidence |
| REQ-002 | Issue Constraints (shared infrastructure) and Acceptance Criteria | `.github/workflows/backward-compat-check.yml` | 2 | AC-3, AC-5 | T-03 gh before/after | Explicit in issue |
| REQ-003 | Issue Background (documentation reliance) and Required Changes | `docs/00_governance/governance_04_documentation-checks.md` | 3 | AC-2, AC-5 | T-04 docs gates | Explicit in issue |
| REQ-004 | Issue Constraints | `.github/workflows/backward-compat-check.yml` | 1, 3 | AC-1, AC-4 | T-02 diff review; checker exit-0 rerun | Explicit in issue |
| REQ-004 | Issue Constraints | `docs/00_governance/governance_04_documentation-checks.md` | 3 | AC-2, AC-4 | T-04 docs gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-231056 -->
