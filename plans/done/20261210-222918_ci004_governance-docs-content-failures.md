## Goal
- Clear both standing content failures that keep the Governance Docs Consistency workflow red: the `MCP-003` `Related` field rejected by the issue inventory conformance checker, and the ADR-008 size breach against its recorded ceiling. Both findings are repaired at their cause; every checker stays as strict as it is today.

## Priority
High

## Scope
- **In-Scope**: reword the `MCP-003` `Related` value in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; record an owner-approved corrected size ceiling for ADR-008 in `tools/_docs_size_exceptions.py`; local and CI verification of every blocking command of the Governance Docs Consistency workflow.
- **Out-of-Scope**: the dependency-install change in the docs workflows (Plan ci003, already landed while this Plan was written — see Assumptions); the informational duplicate-link step of the governance workflow; the decision recorded in `MCP-003` itself (the registry `failure_category`); raising `MAX_SIZE` or any other file's ceiling; the executed memc006 procedures' own edits; the archived ci003 procedures.
- **Dependencies**: N/A: none. Plan ci003 (`docs-workflows-missing-pyyaml`) landed before this Plan was frozen (commits `a92e98b4e`, `1efb57b4e`; its eleven procedures are archived in `implementations/done/`), so the ordering earlier drafted as sequencing-only is already satisfied: the workflow now installs its dependencies and reaches the two checker steps that this Plan repairs. The two memc006 procedures (`implementations/done/20261210-085517_02_tools_check_docs_structure.py.md`, `implementations/done/20261210-085517_06_docs_10_adr_adr_01_index.md.md`) are archived and touched neither target; re-check current content before editing.

## Background
- Two blocking steps of `.github/workflows/governance-docs-consistency.yml` exit 1 on the current content (reproduced in Step 2 in the project venv):
  - `uv run python tools/check_issue_inventory_conformance.py` exits 1: `governance_03_issue-and-uncertainty-management.md:114: MCP-003: Related → ADR-004 unresolved (neither heading nor placeholder exists)`.
  - `uv run python tools/check_docs_structure.py "docs/**/*.md"` exits 1: `adr_02_05_008_db-seven-sqlite-store-separation.md: size 68132 bytes exceeds 66597 byte limit`; the `--schema schemas/doc_front_matter.json` invocation exits 1 on the same finding.
- The workflow's checker steps all run under `set -euo pipefail` with no `continue-on-error` (only the duplicate-link step is `continue-on-error: true`), so both findings are merge-blocking in CI, not just locally (checked in Step 2).
- The finding is confirmed in the Actions environment: run 48558541527 (2026-12-10, on the tree that already carries the ci003 install steps) concludes `failure` with `Install Python dependencies` and `Run Needs Confirmation inventory checks` both `success`, `Check issue inventory conformance` `failure`, and every later step `skipped` (`gh run view --json jobs`, re-checked in this cycle). The structural check therefore never gets to report the ADR-008 finding in CI yet; locally both are reproduced.
- The Issue cites the violation at `governance_03` line 94 and the `Related` value at line 106; the current file reports it at line 114 with the value at line 126 — line drift since the Issue was written, same finding (checked in Step 2).
- MCP-003 cause: the `Related` value is `ADR-004 Approval Record (RAG derived-index classification, approved 2026-12-04), registry/component_mandatoriness.yaml` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:126`). The checker splits `Related` on commas and whitespace and treats every token matching `^[A-Z]+-\d+$` as an inventory ID (the loop over `Related`, `Related NC`, and `Target` at `tools/check_issue_inventory_conformance.py:544-581`), so the document identifier `ADR-004` is looked up as an inventory entry and not found. No other `Related` or `Related NC` value in the file names an `ADR-NNN` token (checked in Step 3). The value was written by `23ac5048d` (2026-12-04) (git history, checked in Step 3).
- ADR-008 cause: `tools/_docs_size_exceptions.py:24` records the ceiling `66597`, added by `e31ce577a` (2026-12-08); the file was already 68132 bytes at that same commit and is 68132 at HEAD, so the recorded ceiling was 1535 bytes below the real size when it was written and matches no historical size of the file (`50fb4d5f4` 63881, `c837fd789` 64888, `7cce1aec3` 65369, `b6761166f` 65168, `c1c915979` 66703, `e31ce577a` 68132, measured with `git show | wc -c`, checked in Step 2). The file crossed `MAX_SIZE = 65536` (`tools/check_docs_structure.py:41`) at `c1c915979` without a ceiling being recorded (checked in Step 3).
- Citation drift found and corrected by the `plan-to-implementation-procedure` cycle of 2026-12-10 (Step 3a, re-verified at `4e0f8c807`): the `SHARED-003` `Related` precedent is at `governance_03:166` (the Plan cited `:179`); the `Related` split is `tools/check_issue_inventory_conformance.py:552` with the ID-shape filter at `:558` (the Plan cited `:556`); the `SIZE_EXCEPTIONS` lookup is `tools/check_docs_structure.py:79` in `check_size` (the Plan cited `:81`); and the file carries 6 other path-bearing `Related` values (`:106`, `:146`, `:166`, `:186`, `:206`, `:226`), not 22. Only line references changed: the checker exits 1 on `MCP-003` with the value at `:126`, `ADR-004` is the only `ADR-NNN` token in any `Related` or `Related NC` value, ADR-008 is 68132 B, and both rows keep their chosen repair paths.

## Problem
The workflow that verifies the governance and ADR documents cannot conclude `success`: a reader cannot tell a real regression from this standing noise, and a genuine new violation in the same two checkers would be indistinguishable from it.

## Reason for Change
Plan ci003's dependency fix has landed, so the workflow now runs past its install step and fails on exactly these two findings. Clearing them gives the first green run of this workflow. Severity is High because a documented CI gate stays permanently red.

## Implementation Intent
Resolve each finding at its cause with the smaller, spec-conformant change:
- MCP-003: reword the `Related` entry into the annotated-document-path form that `SHARED-003` already uses in the same file, instead of narrowing the checker. The field spec (`governance_03` line 80: `Related` is `None` or a comma-separated list of Known Issue IDs and repository-relative document paths) is the rule the entry violates; the checker's rule for real inventory IDs stays byte-identical.
- ADR-008: record a corrected ceiling equal to the file's accepted size (68132) in `tools/_docs_size_exceptions.py` under the exceptions-file convention, gated on explicit repository-owner approval; compression of the file's optional content is the rejected alternative (see Design).

## Requirements
- `REQ-001`: Reword the `MCP-003` `Related` value so no `^[A-Z]+-\d+$` token names a non-inventory identifier, preserving the ADR-004 approval-record reference as an annotated document path; `tools/check_issue_inventory_conformance.py` then exits 0 with unchanged checker code.
- `REQ-002`: Replace the stale `66597` ceiling for `adr_02_05_008_db-seven-sqlite-store-separation.md` with the corrected ceiling `68132` plus a dated comment naming the accepting procedure, only after the repository owner's explicit approval is recorded; `tools/check_docs_structure.py` (plain and `--schema`) then exits 0. `MAX_SIZE` and every other ceiling are unchanged.
- `REQ-003`: Keep every checker's behavior and every protected ADR content unchanged: no edit to `tools/check_issue_inventory_conformance.py` or `tools/check_docs_structure.py`, no edit to the ADR-008 file, no approval text written by the implementer; the checker keeps failing on an unresolved real inventory ID.
- `REQ-004`: Verify locally with the exact blocking commands of `.github/workflows/governance-docs-consistency.yml` plus the ADR checkers and the validation gates, recording each exit code, and confirm the workflow conclusion in GitHub after the change is pushed.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Reword the `MCP-003` `Related` value (`:126`) into the annotated document-path form used by `SHARED-003` (`:166`) so the checker resolves the field; clears the conformance error | `REQ-001`, `REQ-003`, `REQ-004`; AC-1, AC-3, AC-4 | Checker exits 1 on `MCP-003` (reproduced in Step 2); value at `:126` names `ADR-004`; splitting loop at `tools/check_issue_inventory_conformance.py:544-581` (read in Step 3); form precedent at `SHARED-003` `Related` in the same file (checked in Step 3) | `tests/tools/test_check_issue_inventory_conformance.py` (run unchanged) | Verified |
| `tools/_docs_size_exceptions.py` | Modify | Replace `66597` with `68132` for `adr_02_05_008_db-seven-sqlite-store-separation.md` and add the dated comment naming the accepting procedure, gated on the owner's recorded approval | `REQ-002`, `REQ-003`, `REQ-004`; AC-2, AC-3, AC-4 | Ceiling at `:24`; file 68132 B at HEAD and at `e31ce577a` (measured in Step 2); both `check_docs_structure.py` invocations exit 1 (reproduced in Step 2); `MAX_SIZE = 65536` at `tools/check_docs_structure.py:41` (checked in Step 2) | `tests/tools/test_check_docs_structure.py`, `tests/tools/test_generate_reference_table.py` (run unchanged) | Verified |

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
| `tools/check_issue_inventory_conformance.py` | The `Related`/`Related NC`/`Target` splitting and resolution logic at `:544-581` that must stay byte-identical (`REQ-003`) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `REQ-001`, `REQ-003` |
| `tests/tools/test_check_issue_inventory_conformance.py` | Holds the negative-fixture behavior (an unknown inventory ID fails); confirms no test change is needed on the chosen path | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `REQ-001` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 68132 B at HEAD; its section byte table (Decision 27036 B, Approval 7281 B, Alternatives Considered 3282 B) grounds the removable-vs-protected classification | `tools/_docs_size_exceptions.py`, `REQ-002`, `REQ-003` |
| `tools/check_adr_preservation.py` | `_ERROR_SECTIONS = ("Known Deviations", "Approval")` at `:98` and the invariant/verification ERRORs show what a compression would endanger; run after the change | `tools/_docs_size_exceptions.py`, `REQ-003` |
| `tools/check_docs_structure.py` | `MAX_SIZE = 65536` (`:41`) and the ceiling lookup `SIZE_EXCEPTIONS.get(path.name, MAX_SIZE)` at `check_size` (`:79`); must stay unchanged | `tools/_docs_size_exceptions.py`, `REQ-002`, `REQ-003` |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | The ADR the reworded `Related` value points at (`ADR-004`); its Approval Record must exist for the reference to be truthful | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `REQ-001` |
| `docs/00_governance/governance_01_documentation-policy.md` | The Current-Specification-Only ADR classification (`:370-382`) that makes `Alternatives Considered` optional; needed only to weigh the rejected compression alternative | `tools/_docs_size_exceptions.py`, `REQ-002` |
| `.github/workflows/governance-docs-consistency.yml` | The canonical list of blocking checker commands the verification run must reproduce | `REQ-004` |

## Acceptance Criteria
- `AC-1`: `uv run python tools/check_issue_inventory_conformance.py` exits 0 (`REQ-001`).
- `AC-2`: `uv run python tools/check_docs_structure.py "docs/**/*.md"` and the same command with `--schema schemas/doc_front_matter.json` exit 0 (`REQ-002`).
- `AC-3`: every blocking-step command of `.github/workflows/governance-docs-consistency.yml` (all checker steps except the `continue-on-error` duplicate-link step) exits 0 locally, each exit code recorded (`REQ-004`).
- `AC-4`: `uv run python tools/check_adr_preservation.py` reports no ERROR for the ADR-008 file, neither checker file's content is byte-identical-unchanged in the diff, and no approval text was written by the implementer; the ceiling edit exists only after a recorded owner approval (`REQ-003`).
- `AC-5`: after this change is pushed, a run of Governance Docs Consistency concludes `success` (the ci003 install steps are already in the workflows), or each remaining failing step is classified separately (`REQ-004`).

## Tests
- Regression command pair for `REQ-001`: run `uv run python tools/check_issue_inventory_conformance.py` before (exit 1, the `MCP-003` error) and after (exit 0); mutation check — reverting the rewording restores the identical error (T-01).
- Regression command pair for `REQ-002`: run both `tools/check_docs_structure.py` invocations before (exit 1) and after (exit 0); mutation check — reverting the ceiling restores the size finding (T-02).
- `uv run pytest tests/tools/test_check_issue_inventory_conformance.py tests/tools/test_check_docs_structure.py tests/tools/test_generate_reference_table.py` stay green with no test edits (`REQ-001`, `REQ-002`).
- `uv run python tools/check_adr_preservation.py`, `tools/check_adr_structure.py`, `tools/check_adr_reference.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_known_deviation_sync.py`, `tools/check_needs_confirmation_inventory.py`, and `uv run python tools/run_validation_gates.py --full` all exit 0 (`REQ-003`, `REQ-004`).
- CI confirmation via `gh run list --workflow governance-docs-consistency.yml` after the confirming push (`REQ-004`).

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md` changes only in the `MCP-003` `Related` field (row 1, `REQ-001`); it is itself the doc target, named here because this Plan's doc change is an inventory entry, not a technical doc needing `docs/00_index.md` routing. No other `docs/*.md` change; `tools/TOOL_DESCRIPTIONS.md` is untouched because no checker's documented behavior changes.

## Assumptions
- Plan ci003 (`docs-workflows-missing-pyyaml`) has landed: `a92e98b4e` added an `Install Python dependencies` step before the first checker step of every docs checker workflow (`.github/workflows/governance-docs-consistency.yml:56-59` names both `pyyaml>=6.0` and `orjson>=3.10`; each single-chain workflow installs `pyyaml>=6.0` at its own first position, e.g. `.github/workflows/agent-docs-consistency.yml:32-35`), `1efb57b4e` recorded the rule in `docs/00_governance/governance_04_documentation-checks.md:60`, and its eleven procedures are archived in `implementations/done/` (re-verified in this cycle). Its targets share no file with this Plan (`governance_03`, `_docs_size_exceptions.py`, and ADR-008 are untouched by it; verified by its frozen table, checked in Step 6), so no ordering remains.
- The repo pattern "a new or corrected ceiling is recorded with a dated comment naming the accepting procedure, per owner instruction" (commits `4cda37ed9`, `8488752c6`) is the established repair for a size breach of legitimately grown ADR content.
- The `Related` field spec (`governance_03:80`) and the `SHARED-003` precedent (`:166`) make the annotated document-path form compliant; the reworded value therefore needs no checker change.
- The owner decision items are carried with the recommended option per `rules/skill-runtime.md`; the ceiling edit itself still requires the owner's explicit approval at execution time and is never inferred.
- The memc006 procedures named in the Issue are archived in `implementations/done/` and left the two row files untouched (verified in Step 3); content of both row files is re-verified immediately before editing.
- `issues/20261210-095717_adrdev001_adr008-known-deviation-drift.md` is open and names ADR-008, this Plan's `governance_03` row file, and the security overview among its own target areas, while deferring the ADR-008 ceiling decision to this Plan (`:40`) and requiring that its ADR-008 edit adds no bytes. No conflict and no dependency: this Plan edits only the `MCP-003` entry (`:114-132`) and no SHARED-005 to SHARED-006 entry, and never edits ADR-008; clearing the ceiling here is what makes that Issue's ADR-008 edit pass `tools/check_docs_structure.py` under its no-added-bytes constraint, so this Plan runs first (re-verified in the 2026-12-10 procedure cycle).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the repository owner approves the corrected ceiling 68132 for `adr_02_05_008_db-seven-sqlite-store-separation.md` (recommended) or requires compression of optional ADR-008 content to the recorded 66597 instead | No recorded owner decision for 68132; the exceptions file records the 2026-12-08 approval for 66597 only, and 66597 matches no historical size of the file | Recommended option applied to the frozen table (row 2); Step 2 of Implementation steps gates the edit on the owner's explicit approval recorded in the procedure; a rejection routes to a Plan amendment for the compression alternative (Design, rejected-alternative analysis) | False |
| UNK-02 | Whether the governance workflow's blocking steps after `Check issue inventory conformance` pass in the Actions environment | They have never executed there: run 48558541527 fails at `Check issue inventory conformance` and skips every later step, so the ADR-008 finding is confirmed only locally so far | Local reproduction of every blocking command in Step 3 of Implementation steps plus `gh run list --workflow governance-docs-consistency.yml` after the confirming push (AC-5) | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | 65 | High (100% single author) | not applicable (rsynced) |
| `tools/_docs_size_exceptions.py` | Modify | Low | 19 | High (100% single author) | not applicable (not rsynced) |

## Design
**Path B** classification: two independent findings, five Issue-named target areas, two owner decision items, a tools/ target and a docs/ target (Step 3).

Decision D1 (MCP-003 path). Chosen: reword the entry. The `Related` field spec (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:80`) allows only Known Issue IDs and repository-relative document paths; the current value's `ADR-004 Approval Record (…)` text is neither, so the entry — not the checker — deviates from the documented rule. The conforming replacement keeps the reference and follows the existing in-file form of `SHARED-003` (`:166`, `Approval Record in \`docs/…md\` (approved …)`): replace the value with `Approval Record in \`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md\` (RAG derived-index classification, approved 2026-12-04), \`registry/component_mandatoriness.yaml\``. After the split (`tools/check_issue_inventory_conformance.py:552`), the ID-shape filter at `:558` skips every token, so no token matches `^[A-Z]+-\d+$` and the field is skipped exactly like the file's 6 other `Related` values, all of which carry paths (`:106`, `:146`, `:166`, `:186`, `:206`, `:226`). Rejected alternative — narrow the checker (skip `ADR-NNN` tokens or whitelist ADR IDs): it weakens the documented referential-integrity rule (GV-007), would need positive/negative test fixtures plus a `tools/TOOL_DESCRIPTIONS.md` row update, and would still leave the entry violating `governance_03:80`. Not affected: `tools/check_issue_inventory_conformance.py`, `tests/tools/test_check_issue_inventory_conformance.py` (no behavior change, checked in Step 3).

Decision D2 (ADR-008 size path). Chosen: record the corrected ceiling `68132` in `tools/_docs_size_exceptions.py`, replacing the stale `66597`, with a dated comment naming the accepting procedure — the documented convention of the same file ("each ceiling equals the file's accepted size"). Root cause: the ceiling was recorded 1535 B below the file's then-current size at `e31ce577a`, and the file had already crossed `MAX_SIZE` at `c1c915979` without a ceiling being recorded; the growth (63881 → 68132 across five commits) came from required invariant and store-separation evidence written by executed procedures, matching the repo's established re-accept-the-ceiling pattern (`4cda37ed9`, `8488752c6`). Execution gate: the edit MUST NOT be made before the repository owner's explicit approval is recorded (`docs/00_governance/governance_04_documentation-checks.md:146`: per-file exceptions are owner-approved; `docs/00_governance/governance_03`-level rule in the exceptions file). Rejected alternative — compress 1535 B of ADR-008 content: the only non-protected candidate is `## Alternatives Considered` (3282 B, optional per `docs/00_governance/governance_01_documentation-policy.md:372`), requiring a ≥47% cut of rejection rationales and reconsideration conditions while `docs/00_governance/governance_01_documentation-policy.md:382` forbids losing rationale; `## Approval` (7281 B) and `## Known Deviations` are ERROR-protected by `tools/check_adr_preservation.py:98`, and `## Invariants`, `## Verification`, Decision, and Consequences are protected or requirement-bearing. Compression also leaves the next legitimate edit failing the 66597 ceiling again. Both paths leave `MAX_SIZE` untouched. Not affected: `tools/check_docs_structure.py`, the ADR-008 file itself on the chosen path.

Consumer scan (Step 3): `SIZE_EXCEPTIONS` is imported by `tools/check_docs_structure.py:28` (lookup at `:79`), `tests/tools/test_check_docs_structure.py:22`, and `tests/tools/test_generate_reference_table.py:23`; all three are value-agnostic (tests use a synthetic `excepted.md` key), so a value change plus comment touches no consumer behavior — recorded as not affected. `MCP-003` is named outside `governance_03` only in a comment at `tools/check_known_deviation_sync.py:348` (example, not a pin) — not affected.

Predictable fallout check (Step 3):
- Module size: `tools/_docs_size_exceptions.py` is 1473 B; after the corrected value plus one dated comment it stays far below the 32768 B gate, and it is not listed in `tools/check_module_size_tools_baseline.txt` (7 entries, none a target) — no baseline row, shrink rule not triggered.
- Skill size: `N/A: no covered instruction file changes` (the docs row is under `docs/`, not `skills/`, `rules/`, `prompts/`, `templates/`, or `routing.md`).
- Pinned counts: no test pins the `SIZE_EXCEPTIONS` entry count or the `MCP-003` inventory count (`grep` over `tests/` found only synthetic-key uses, checked in Step 3) — no test row.
- Tool inventory: `N/A: no tools/*.py added or removed`.
- Generated blocks: `N/A: no generated-reference domain covers the two rows` (`tests/tools/test_generate_reference_table.py:907-915` checks ceilings only for the two generated agent reference docs, which pass today).

Path B analyses (Step 5):
- Architecture: `uv run lint-imports` reports 10 contracts kept, 0 broken; `tools/_docs_size_exceptions.py` has no imports (constant table) and one production consumer (`check_docs_structure.py`).
- Dependency graphing: exactly the two row files plus the consumer set above require changes; blast radius Low for both rows.
- Historical analysis: blame on the `Related` value → `23ac5048d` (2026-12-04); ceiling history → added at `e31ce577a` (2026-12-08) already stale; size history per commit as listed in Background; churn figures in Affected areas come from `tools/fill_affected_areas.py`.
- Operational dependency inspection: no port, socket, or DB file is involved (`ss`/`fuser` checks N/A: the change touches no runtime state); `pip-audit` N/A: no dependency change. Persisted schema check N/A: no DDL, schema version, or migration.
- Validation baseline at HEAD (Step 5): `radon cc tools/_docs_size_exceptions.py -s` finds no blocks; `vulture tools/_docs_size_exceptions.py --min-confidence 80` reports nothing (four unused-variable findings exist only in unrelated `scripts/` files); `bandit -r scripts/ -c pyproject.toml` reports 44 Low findings at HEAD (pre-existing, outside both rows; the target file reports zero findings and this Plan adds no Python statement); `diff-cover` has no diff to measure at a clean HEAD, so the validation plan runs the `rules/toolchain.md` section 7 sequence with `--fail-under=90` after the implementation diff exists.

## Implementation steps
1. **Phase 1: Reword the MCP-003 Related field**
   - [ ] Re-read `docs/00_governance/governance_03_issue-and-uncertainty-management.md` around `MCP-003` (`#### MCP-003` at `:114`, `Related` at `:126`) and replace the `Related` value with the annotated document-path form fixed in Design Decision D1, matching the `SHARED-003` form (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Run `uv run python tools/check_issue_inventory_conformance.py` (expect exit 0), `uv run python tools/check_known_deviation_sync.py`, `uv run python tools/check_needs_confirmation_inventory.py`, and `uv run pytest tests/tools/test_check_issue_inventory_conformance.py -q`; record exit codes (T-01; `REQ-001`, `REQ-004`)
2. **Phase 2: Record the owner-approved corrected ADR-008 ceiling**
   - [ ] Gate: present the two options and the byte evidence (68132 measured, 66597 stale, section byte table, `check_adr_preservation.py` protected sections) to the repository owner and record the approval as an owner instruction before any edit; if approval is withheld, stop this step and route to the Design rejected-alternative amendment (`REQ-002`, `REQ-003`, UNK-01; `tools/_docs_size_exceptions.py`)
   - [ ] After the approval is recorded, change `"adr_02_05_008_db-seven-sqlite-store-separation.md": 66597` to `68132` at `tools/_docs_size_exceptions.py:24` and add the dated comment naming the accepting procedure, as the file's comment convention requires (`REQ-002`; `tools/_docs_size_exceptions.py`)
   - [ ] Run `uv run python tools/check_docs_structure.py "docs/**/*.md"` and the same with `--schema schemas/doc_front_matter.json` (expect exit 0), `uv run pytest tests/tools/test_check_docs_structure.py tests/tools/test_generate_reference_table.py -q`, `uv run python -m tools.check_module_size`, and `uv run python tools/check_adr_preservation.py`; record exit codes (T-02; `REQ-002`, `REQ-003`, `REQ-004`)
3. **Phase 3: Full local verification, push, and CI confirmation**
   - [ ] Run every blocking-step command of `.github/workflows/governance-docs-consistency.yml` in order (`tools/check_needs_confirmation_inventory.py`; `tools/check_issue_inventory_conformance.py`; `-m tools.check_known_deviation_sync`; `tools/check_dependency_graph_cycles.py`; `tools/check_canonical_source_conflicts.py`; `tools/check_canonical_document_prose.py`; `tools/check_docs_structure.py "docs/**/*.md"`; the `--schema` variant; `tools/check_auto_check_inventory.py`; `tools/check_docs_content_policy.py --strict`) with `pyyaml` and `orjson` installed, and record each exit code (AC-3; `REQ-004`)
   - [ ] Run `uv run python tools/run_validation_gates.py --full` and the `rules/toolchain.md` section 7 coverage/diff-cover sequence with `--fail-under=90`; record the numbers (`REQ-004`)
   - [ ] Commit and push; confirm the conclusion with `gh run list --workflow governance-docs-consistency.yml` and classify any remaining failing step separately (AC-5; `REQ-004`)
   - [ ] Deployment: `N/A: no scripts/ or config/ change` — docs reach `/opt/llm/docs` through `deploy/deploy.sh`'s docs rsync only when the owner next deploys; no deploy step is planned here.

### Release units
N/A: no release unit (each phase passes its own validation alone; Phase 1 clears AC-1 without Phase 2 and vice versa)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Regression command pair + mutation check | `uv run python tools/check_issue_inventory_conformance.py` | Before: exit 1 with the `MCP-003` error; after: exit 0; revert restores the identical error |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Existing suite, no test edits | `uv run pytest tests/tools/test_check_issue_inventory_conformance.py -q` | Green |
| `tools/_docs_size_exceptions.py` | Regression command pair + mutation check | `uv run python tools/check_docs_structure.py "docs/**/*.md"` and the `--schema schemas/doc_front_matter.json` variant | Before: exit 1 on the size finding; after: exit 0; revert restores the finding |
| `tools/_docs_size_exceptions.py` | Existing suites, no test edits; module-size gate | `uv run pytest tests/tools/test_check_docs_structure.py tests/tools/test_generate_reference_table.py -q`; `uv run python -m tools.check_module_size` | Green; file stays far below the 32768 B gate and the baseline file is untouched |
| both rows | ADR protection gate | `uv run python tools/check_adr_preservation.py`, `tools/check_adr_structure.py`, `tools/check_adr_reference.py`, `tools/check_adr_invariant_matrix.py` | All exit 0; no ERROR for the ADR-008 file |
| whole workflow | Command-list reproduction | the ten blocking commands listed in Phase 3 | All exit 0 (AC-3) |
| whole repo | Gates and coverage | `uv run python tools/run_validation_gates.py --full`; `rules/toolchain.md` section 7 with `--fail-under=90` | Gates pass; diff-cover ≥ 90 (no new Python statement is added, so coverage is not lowered) |
| CI | Operational confirmation | `gh run list --workflow governance-docs-consistency.yml` | `success` on the run triggered by this change, or each remaining failing step classified |

## Risks
- **Risk**: the ceiling edit is made without a recorded owner approval, violating the exceptions rule → **Mitigation**: Phase 2 Step 1 is a hard gate — no edit exists before the owner's approval is recorded in the procedure; `REQ-003` forbids inferred approval.
- **Risk**: the reworded `Related` value drifts from the field spec and a later checker hardening re-flags it → **Mitigation**: the value follows the exact `SHARED-003` precedent form already accepted by the checker in the same file; the conformance checker is run in the same step.
- **Risk**: the workflow stays red in CI for reasons other than these two findings (e.g. another checker fails in the Actions environment) → **Mitigation**: AC-5 classifies each remaining failing step separately (UNK-02); the local reproduction covers every blocking command before the push.
- **Risk**: concurrent edits to `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (churn 20/30d) by other cycles → **Mitigation**: re-read the entry immediately before editing (the file was re-verified in Step 2); the diff is one field line.
- **Risk**: the owner later chooses compression instead of the corrected ceiling → **Mitigation**: UNK-01 records the alternative with its full byte and protection analysis, and a Plan amendment (not a silent edit) is the route.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the `MCP-003` `Related` field in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Completed | — | 20261211-025323 |  |
| 2 | Record the owner-approved corrected ADR-008 ceiling in `tools/_docs_size_exceptions.py` | Completed | — | 20261211-025323 |  |
| 3 | Full local verification, push, and CI confirmation | Pending | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-230250_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-230250_02_tools__docs_size_exceptions.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261210-094739_ci004_governance-docs-content-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-222918
- **Evidence revision**: 5d1f0753c3317b442014439bbf44c3bd9260e91d
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `tools/_docs_size_exceptions.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Background (MCP-003 cause) and Implementation Intent | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | T-01 command pair; `tests/tools/test_check_issue_inventory_conformance.py` | Confirmed by repository evidence |
| REQ-002 | Issue Background (ADR-008 cause) and Required Changes | `tools/_docs_size_exceptions.py` | 2 | AC-2 | T-02 command pair; `tests/tools/test_check_docs_structure.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-4 | checker diff review; conformance rerun | Explicit in issue |
| REQ-003 | Issue Constraints | `tools/_docs_size_exceptions.py` | 2 | AC-4 | `tools/check_adr_preservation.py`; `tools/check_module_size` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria and Testing Expectations | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 3 | AC-3, AC-5 | workflow command list; gates | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria and Testing Expectations | `tools/_docs_size_exceptions.py` | 3 | AC-3, AC-5 | workflow command list; gates; diff-cover ≥ 90 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-230250 -->
