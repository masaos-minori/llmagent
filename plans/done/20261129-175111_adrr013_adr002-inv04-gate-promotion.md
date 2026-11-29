## Goal
- Apply the recorded maintainer decision on ADR-002 INV-04: promote the invariant's verification row from `Non-Blocking` / `Not verified` to `Blocking` / `Partial` across the ADR invariant matrix, the ADR-002 body `### Automated Tests` row, the coverage manifest, and the pinned cross-check counts, in one validated commit.

## Priority
High

## Scope
- **In-Scope**:
  - `docs/10_adr/adr_01_index.md`: ADR-002 INV-04 matrix row flip (Gate `Blocking`; Verification Status `Partial` with the three boundary-test citations, `Cadence:` and `Expected evidence:` fields) and the Pipeline Mapping Summary group move (`Not verified` -> `CI (pull request), Partial`).
  - `docs/10_adr/adr_02_01_002_platform-config-isolation.md`: the `### Automated Tests` INV-04 row only (Blocking `No` -> `Yes`; Implementation cell cites the same three test nodes).
  - `registry/manifests/invariant_coverage.yaml`: regenerate via `tools/generate_reference_table.py --manifests` (never hand-edited).
  - `tools/_docs_size_exceptions.py`: re-accept the `adr_01_index.md` size ceiling at the new measured byte count in the same commit.
  - `tests/test_run_cited_adr_tests.py`: update the pinned unique cited-node count `107` to the new measured value.
- **Out-of-Scope**:
  - ADR-002 `## Approval` section (protected by `tools/check_adr_preservation.py`; the `Current Decision Approval` bullet update belongs to the follow-on work item `adrr017`, whose single bullet is committed in the same commit as this Plan's release unit — decision recorded 2026-11-29 by work item `adrr015`). No ADR Approval Ledger entry is added (same decision).
  - Behavioral tests for the remaining Agent-side MCP transports (filed follow-on work item `adr002-inv04-behavioral-test`, GitHub #19).
  - Any change to invariant description text, `## Known Deviations`, front matter, or other ADR sections.
- **Dependencies**: Compatible same-file overlap with the in-flight Plans `adrr008`-`adrr012` on `docs/10_adr/adr_01_index.md` (distinct table rows; verified by `tools/check_plan_target_overlaps.py` at freeze, see Design). Amendment 2026-11-29 (work item id `adrr015`): the follow-on `adrr017` does not proceed after this Plan lands — its one approval-record bullet lands in the same commit as this Plan's release unit, and its procedure is generated before this Plan's procedures execute. The behavioral-test follow-on (`adrr016`) proceeds after this Plan lands.
  - **Depends on**: issues/20261129-183033_adrr017_adr002-approval-record-bullet.md | phase all | its approval-record procedure must be generated before this Plan's procedures execute, and both land in one commit (decision recorded 2026-11-29 by `adrr015`)

## Background
- The source issue is UNK-01 of `plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md` (Phase 2 exit, 2026-11-29). The boundary tests landed in `tests/agent/test_security_audit_config_isolation.py` and pass; the index row at `docs/10_adr/adr_01_index.md:190` still records `Non-Blocking` / `Not verified`, and `registry/manifests/invariant_coverage.yaml` (entry at lines 71-76) mirrors that state.
- **Decision input (recorded 2026-11-29, this Plan is its approval-trail record per `docs/00_governance/governance_03_issue-and-uncertainty-management.md` approval-trail rule: ADR `## Approval` section or plan/issue trail)**: the maintainer chose **promote to Blocking / Partial**. Rationale: the three landed tests prove the connection-only key set and the empty-token startup abort, but not that the remaining Agent-side MCP transports carry no server-owned settings; `Partial` records that gap in the row itself (index `:170` requires `Cadence:` and `Expected evidence:` on `Partial` rows, enforced as ERROR by `tools/check_adr_invariant_matrix.py:300-305`).

## Problem
- The matrix, manifest, and ADR-002 body row understate the verification that has actually landed, and the decision gate (UNK-01) blocks the mechanical state that the CI evidence already supports.

## Reason for Change
- The maintainer decision is now recorded; leaving the row `Not verified` contradicts the landed tests, keeps the invariant out of the Blocking gate set, and leaves the manifest/index/body inconsistent with the CI reality that `tools/generate_reference_table.py --manifests` derives from the index.

## Implementation Intent
- Flip one matrix row and its three derived artifacts (ADR-002 body evidence row, manifest entry, pinned counts/ceiling) in one commit, citing only test nodes that already exist and pass. No Python behavior change; only data/constant edits in two Python files.

## Requirements
- `REQ-001`: Flip the ADR-002 INV-04 row in `docs/10_adr/adr_01_index.md` to Gate `Blocking` and Verification Status starting `Partial`, citing in the status cell `tests/agent/test_security_audit_config_isolation.py::test_agent_config_holds_only_connection_keys`, `tests/agent/test_security_audit_config_isolation.py::test_enabled_server_with_empty_auth_token_is_fatal`, and `tests/agent/test_security_audit_config_isolation.py::test_empty_control_auth_token_closes_control_paths_without_abort`, plus `Cadence:` and `Expected evidence:` fields; move `ADR-002 INV-04` in the Pipeline Mapping Summary from the `Not verified` group to the `CI (pull request), Partial` group.
- `REQ-002`: Flip the INV-04 row of the `### Automated Tests` table in `docs/10_adr/adr_02_01_002_platform-config-isolation.md` to Blocking `Yes` with an Implementation cell citing the same three test nodes (the reverse-evidence checker reports index-only citations as a WARNING unless the body row carries them; `check_index_only_evidence` in `tools/_adr_matrix_core.py`). No other section of the file changes.
- `REQ-003`: `registry/manifests/invariant_coverage.yaml` ADR-002 INV-04 entry reads `gate: Blocking` / `status: Partial` after `uv run python tools/generate_reference_table.py --manifests`; entry count stays 64; a second regeneration and `--check` are no-ops.
- `REQ-004`: `tools/_docs_size_exceptions.py` re-accepts `adr_01_index.md` at its new measured byte size (currently `47164`, exactly at the ceiling, so growth MUST be re-accepted in the same commit) with a dated re-acceptance comment matching the existing comment format at lines 134-137.
- `REQ-005`: `tests/test_run_cited_adr_tests.py` pinned unique cited-node count (line 163, currently `107`) equals the new measured count (expected `110`: the three cited nodes appear zero times in the index today) with a dated comment matching the existing comment at lines 159-162.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 Implementation Target Files Validation
passed 2026-11-29: `tools/audit_plan_target_paths.py` 0 findings, all rows `Verified`,
`tools/check_plan_target_overlaps.py` exit 0 with the compatibility judgment recorded in
Design — see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_01_index.md` | Flip the ADR-002 INV-04 matrix row and move the Pipeline Mapping Summary group entry | Maintainer decision promotes the row to Blocking / Partial with cited evidence | REQ-001 / AC-001 | Row at :190; Partial cadence rule at :170; summary groups at :252-258 | `tests/tools/test_check_adr_invariant_matrix.py`, `tests/test_run_cited_adr_tests.py` | Verified |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Flip the `### Automated Tests` INV-04 row (Blocking Yes, cited Implementation cell); no other section touched | Matrix cross-check requires body-row evidence to match the index row | REQ-002 / AC-002 | Body row at :232 (`No` / `Not verified (no complete automated test proves the amended contract)`) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Regenerate from the index via `tools/generate_reference_table.py --manifests` | Manifest is derived data; hand-editing is prohibited | REQ-003 / AC-003 | Entry at :71-76 (`gate: Non-Blocking`, `status: Not verified`); generator reads index rows at `tools/generate_reference_table.py:930-960` | `tests/tools/test_generate_reference_table.py` | Verified |
| `tools/_docs_size_exceptions.py` | Re-accept the `adr_01_index.md` size ceiling at the new measured byte count with a dated comment | Index sits exactly at its ceiling (47164 B); growth trips `check_docs_structure.py` | REQ-004 / AC-004 | Exception entry at :137 with re-acceptance comment at :134-136 | `tests/tools/test_check_docs_structure.py` (corrected 2026-11-29 by `plan-to-implementation-procedure` Step 3a: `tests/test_docs_structure.py` does not exist in this repository) | Verified |
| `tests/test_run_cited_adr_tests.py` | Update the pinned unique cited-node count and its dated comment | The flip adds three new cited nodes to the index | REQ-005 / AC-005 | Pin at :163 (`== 107`) with dated comment at :159-162 | `tests/test_run_cited_adr_tests.py` (this file's own tests) | Verified |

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
| `tools/_adr_matrix_core.py` | Matrix rule engine: Rule 2 (empty Implementation cell), Rule 4 (reverse `check_index_only_evidence`), Rule 5 (`Not verified` must be Non-Blocking) | REQ-001, REQ-002 |
| `tools/check_adr_invariant_matrix.py` | Enforcement including REQ-004 cadence fields (`_CADENCE_FIELDS` at :300) and Rule 5 index side (:354-375) | REQ-001 |
| `tools/generate_reference_table.py` | Manifest generator; confirms index rows are the manifest source and status is taken from the status-cell prefix token | REQ-003 |
| `tools/check_adr_preservation.py` | Protected-section model; test-citation additions are ERROR (:155-161) — expected-ERROR precedent recorded in Design | REQ-002 |
| `tests/agent/test_security_audit_config_isolation.py` | The three cited test nodes (:104, :136, :161); confirm no `skip`/`skipif`/`xfail` markers so citations count as evidence (index `:170`) | REQ-001 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Approval-trail rule and Part 5 ADR Approval Ledger boundary (ledger entry is adrr015's scope) | Background decision record |
| `rules/tool-gates.md` | Gate applicability: `check_adr_preservation.py` trigger is shortening/rewording changes | Validation plan |

## Acceptance Criteria
- `AC-001` (REQ-001): `uv run python tools/check_adr_invariant_matrix.py` exits 0 with the INV-04 row `Blocking` / `Partial` carrying `Cadence:` and `Expected evidence:`; the Pipeline Mapping Summary lists `ADR-002 INV-04` only under `CI (pull request), Partial`.
- `AC-002` (REQ-002): the matrix checker reports no forward/reverse evidence WARNING for ADR-002 INV-04; the body row carries the same three citations and Blocking `Yes`.
- `AC-003` (REQ-003): the regenerated manifest entry reads `gate: Blocking`, `status: Partial`; entry count remains 64; `uv run python tools/generate_reference_table.py --check` exits 0 and a second `--manifests` run leaves the file unchanged.
- `AC-004` (REQ-004): `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` exits 0 (the flag form `--area docs/10_adr` compares Front Matter `area` values and reports unrelated `db_*`/`deployment_*`/`security_*` findings; corrected 2026-11-29 by `plan-to-implementation-procedure` Step 3a, per the precedent note in `implementations/done/20261129-154534_04_tools__docs_size_exceptions.py.md`).
- `AC-005` (REQ-005): `uv run pytest tests/test_run_cited_adr_tests.py` passes with the updated pinned count and `test_all_cited_files_exist_on_disk` green.
- `AC-006`: the full suite `uv run pytest` adds no failure beyond the recorded HEAD baseline (pre-existing `tests/integration/test_http_lifecycle_env_allowlist_integration.py` local-state failure).

## Tests
- REQ-001/REQ-002: `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` and `uv run python tools/check_adr_invariant_matrix.py` (gate) must pass after rows 1-2.
- REQ-003: `uv run pytest tests/tools/test_generate_reference_table.py -q`; regeneration idempotence via a second `--manifests` run producing no diff.
- REQ-004: `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` exits 0 with the raised ceiling (the `--area docs/10_adr` flag form compares Front Matter `area` values and reports unrelated findings; corrected 2026-11-29 by Step 3a).
- REQ-005: `uv run pytest tests/test_run_cited_adr_tests.py -q`.
- No new test file is required: the changed values are asserted by the existing pinned tests and checker gates; the cited test nodes already exist and pass.

## Documentation Impact
- Yes: the ADR documents themselves are the target (`docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, REQ-001/REQ-002 rows). N/A for all other `docs/*.md`: no `docs/00_index.md` "Document References by Task" entry points to another document for this matrix-state change.

## Assumptions
- The maintainer decision (promote to Blocking / Partial) recorded in this Plan's Background satisfies the governance approval-trail requirement for the matrix flip; the ADR-side `Current Decision Approval` bullet is the follow-on `adrr017`'s scope and lands in the same commit as this Plan's release unit, and no ADR Approval Ledger entry is added (decided 2026-11-29 by `adrr015`, GitHub #20).
- Expected new unique cited-node count is 110 (107 + 3); the three node ids occur zero times in `docs/10_adr/adr_01_index.md` today (grep-verified 2026-11-29). Final value is measured, not assumed.
- Bus factor 1 for the affected files (single-maintainer repository); `git-fame` was not run, this is an assumption.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Exact post-edit byte size of `docs/10_adr/adr_01_index.md` (drives the new ceiling) | File not yet edited | Measure with `stat -c %s` at row 4 of the frozen table | False |
| UNK-02 | Measured unique cited-node count after the flip (expected 110) | Pin not yet re-measured | Run `helper.extract_cited_node_ids` over the edited index at row 5 | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_01_index.md` | edit | ADR matrix gate tests, manifest generator input, ceiling exception | 29 | 1 (assumed) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | edit | ADR matrix cross-check (body side) | 11 | 1 (assumed) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | regenerate (derived) | `tests/tools/test_generate_reference_table.py`, `--check` drift gate | 16 | 1 (assumed) | not applicable (rsynced) |
| `tools/_docs_size_exceptions.py` | edit | `tools/check_docs_structure.py` size gate only (sole referencer, rg-verified) | 5 | 1 (assumed) | not applicable (rsynced) |
| `tests/test_run_cited_adr_tests.py` | edit | its own pinned-count test only | 11 | 1 (assumed) | not applicable (rsynced) |

## Design
- **Decision shape**: `Partial`, not `Confirmed`. `tools/generate_reference_table.py` derives the manifest status from the status-cell prefix token, so the cell MUST start with `Partial`; `tools/check_adr_invariant_matrix.py:304-305` (REQ-004) ERRORs a `Partial` row without `Cadence:` and `Expected evidence:` inside the cell. Row text therefore follows the existing `Partial` row format at `docs/10_adr/adr_01_index.md:198`: evidence citations + unverified-scope sentence + `Cadence: each release review.` + `Expected evidence: coverage proving the remaining Agent-side MCP transports carry no server-owned settings.` + `Owner: Repository owner`.
- **Cited evidence validity**: the index `:170` evidence rule requires cited nodes to exist, define their `::` segments, carry no `skip`/`skipif`/`xfail` marker, and execute in CI. The three nodes in `tests/agent/test_security_audit_config_isolation.py` (:104, :136, :161) are marker-free (grep-verified) and run in the CI pytest job; `tests/test_run_cited_adr_tests.py::TestRealMatrixRegression` re-checks citation existence.
- **Body/index symmetry**: Rule 4 (`check_index_only_evidence` in `tools/_adr_matrix_core.py`) reports an index row citing evidence the body row lacks; the same three citations MUST land in both the index status cell (row 1) and the body Implementation cell (row 2). Rule 5 body side reports a body row with an Implementation cell starting `Not verified` and Blocking `Yes`, so the body Implementation cell MUST NOT keep the `Not verified` prefix.
- **Protected sections**: `tools/check_adr_preservation.py` reports ERROR for added backtick test citations (:155-161, body-wide extraction) and for `## Approval` text changes. Its gate trigger scope in `rules/tool-gates.md` is shortening/rewording an ADR without intending to change decisions — this Plan is an intentional decision-row flip, so the expected `test citation added` ERRORs are recorded in the commit message per the established precedent (`implementations/done/20261019-095521_01_docs_10_adr_adr_02_008_sqlite-4db-separation.md.md` step: "an ERROR ... is expected ... record it in the commit message"). `## Approval` is not touched by this Plan; the stale `Current Decision Approval` bullet at `docs/10_adr/adr_02_01_002_platform-config-isolation.md:307` is superseded by the follow-on `adrr017` bullet committed with this Plan's release unit.
- **Predictable fallout check** (workflow-edge Step 3, recorded 2026-11-29):
  - Pinned cited-node count 107 in `tests/test_run_cited_adr_tests.py:163`: hit -> target row 5.
  - Index size ceiling 47164 in `tools/_docs_size_exceptions.py:137` (file is exactly at the ceiling): hit -> target row 4.
  - Manifest entry count 64: not affected: no test pins the count; regeneration preserves entries (status values only), verified at row 3.
  - Pipeline Mapping Summary text: not enforced: `tools/check_adr_invariant_matrix.py` has no summary-group rule (grep-verified); updated as manual consistency (row 1).
  - ADR-002 body size: not affected: 25082 B against the 32768 B default ceiling (`tools/check_docs_structure.py:81`); the row edit grows it well below the limit.
  - Module size gate (24576 B) for `tools/` gains: not affected: `tools/_docs_size_exceptions.py` is 15114 B and gains only a constant value plus a comment.
  - Skill size: not affected: no covered instruction file gains text.
  - `tests/tools/test_check_adr_invariant_matrix.py`: not affected: contains no real-matrix INV-04 assertion (grep-verified); fixtures only.
- **Path B analysis notes**: no import-graph change (no imports added or removed in any target file; `tools/_docs_size_exceptions.py` is referenced only by `tools/check_docs_structure.py`, rg-verified). `radon cc tools/_docs_size_exceptions.py -s`: no block above rank A (data-only module). `vulture` / `bandit` baselines unchanged (no new Python logic; only a dict constant and a test constant change). Churn (30d) and reference scans recorded in Affected areas. Coverage: diff-cover gate applies to `scripts/` lines only; this Plan adds no `scripts/` code, so the gate outcome is unchanged.
- **Overlap judgment**: the in-flight Plans `adrr008`-`adrr012` all list `docs/10_adr/adr_01_index.md` as a target; this Plan edits a distinct table row and a distinct summary group. `tools/check_plan_target_overlaps.py` at freeze (2026-11-29): report-only, exit 0; `adrr008` and `adrr009` already target `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, `tests/test_run_cited_adr_tests.py`, and `tools/_docs_size_exceptions.py` at the same time (that file is shared by four Frozen Plans). Judgment: compatible — each Plan edits distinct matrix rows/manifest entries, and the ceiling and pinned-count values are measured at implementation time rather than copied across Plans, so each sequential edit re-accepts the then-current value. Proceeds with rebase onto origin before push.

## Implementation steps
Release unit declared below; each Phase touches exactly the frozen-table row(s) it cites. Each Phase's
first bullet cites its target `File Path` in backticks (corrected 2026-11-29 by
`plan-to-implementation-procedure` Step 3a: `tools/append_plan_work_items.py` maps a row to its phase
from backticked paths in the step bullets, not from the Phase heading).

1. **Phase 1: Index row flip** (REQ-001; `docs/10_adr/adr_01_index.md`)
   - [ ] Rewrite the ADR-002 INV-04 row of `docs/10_adr/adr_01_index.md`: Gate `Blocking`; Verification Status cell starting `Partial`, citing the three boundary-test nodes in backticks, carrying `Cadence:`, `Expected evidence:`, and `Owner:` fields (format precedent at index `:198`).
   - [ ] Move `ADR-002 INV-04` from the `Not verified` summary group to the `CI (pull request), Partial` group in the Pipeline Mapping Summary.
2. **Phase 2: ADR-002 body evidence row** (REQ-002; `docs/10_adr/adr_02_01_002_platform-config-isolation.md`)
   - [ ] Flip the `### Automated Tests` INV-04 row of `docs/10_adr/adr_02_01_002_platform-config-isolation.md`: Blocking `Yes`; Implementation cell citing the same three nodes with a Partial scope note. Touch no other section (invariant text, Approval, Known Deviations, front matter unchanged).
3. **Phase 3: Manifest regeneration** (REQ-003; `registry/manifests/invariant_coverage.yaml`)
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` to regenerate `registry/manifests/invariant_coverage.yaml`; confirm the ADR-002 INV-04 entry (`gate: Blocking`, `status: Partial`), entry count 64, idempotent second run, and `--check` exit 0.
4. **Phase 4: Ceiling re-acceptance** (REQ-004; `tools/_docs_size_exceptions.py`)
   - [ ] Measure the new `adr_01_index.md` byte size (UNK-01) and set the exception ceiling in `tools/_docs_size_exceptions.py` to the measured value with a dated re-acceptance comment matching the :134-137 format; run the docs structure gate and compare findings against the HEAD baseline.
5. **Phase 5: Pinned citation count** (REQ-005; `tests/test_run_cited_adr_tests.py`)
   - [ ] Measure the unique cited-node count (UNK-02, expected 110) with the test helper over the edited index and update the assertion in `tests/test_run_cited_adr_tests.py` plus its dated comment; run the file's tests.
6. **Phase 6: Verification and commit**
   - [ ] Run the Validation plan below in full (targeted tests, matrix/manifest/docs gates, preservation expected-ERROR recording, full suite, diff-cover); deploy/scripts check: no `deploy.sh` line change (all files rsynced, `rules/env.md` Architecture).
   - [ ] Commit as one commit (release unit below) with the expected preservation ERRORs recorded in the message; `git-commit-and-sync` workflow.

### Release units
**Unit**: adr002-inv04-promotion-commit | **Phases**: 1, 2, 3, 4, 5 | **Reason**: the index row, body row, manifest entry, size ceiling, and pinned count cross-validate one matrix state; any intermediate state fails `check_adr_invariant_matrix.py`, `check_docs_structure.py`, or `tests/test_run_cited_adr_tests.py`, so all five phases land and are validated together in one commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_01_index.md` | Gate check | `uv run python tools/check_adr_invariant_matrix.py` | exit 0, no INV-04 finding (AC-001/AC-002) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Gate check | `uv run python tools/check_adr_invariant_matrix.py` (body rules) | no Rule 1-5 finding for ADR-002 |
| `registry/manifests/invariant_coverage.yaml` | Derived-data regeneration + drift gate | `uv run python tools/generate_reference_table.py --manifests` twice; `--check` | second run no-op; `gate: Blocking`, `status: Partial`; 64 entries (AC-003) |
| `tools/_docs_size_exceptions.py` | Structure gate on the changed file | `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` | exit 0 with the raised ceiling (AC-004) |
| `tests/test_run_cited_adr_tests.py` | Unit (own tests) | `uv run pytest tests/test_run_cited_adr_tests.py tests/tools/test_check_adr_invariant_matrix.py tests/tools/test_generate_reference_table.py -q` | all pass (AC-005) |
| Cross-cutting (ADR docs) | Intentional-change ERROR record | `uv run python tools/check_adr_preservation.py` | expected `test citation added` ERRORs; recorded in the commit message per the 20261019-095521_01 precedent; not a gate blocker per `rules/tool-gates.md` trigger scope |
| Whole repository | Full suite + diff coverage | `uv run pytest`; `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | no new failure beyond the HEAD baseline (AC-006); diff-cover pass (no `scripts/` lines changed) |

## Risks
- **Risk**: the `Current Decision Approval` bullet at `docs/10_adr/adr_02_01_002_platform-config-isolation.md:307` still states the row is Non-Blocking / Not Verified, contradicting the flipped row → **Mitigation**: decision recorded in this Plan's Background (approval trail); the follow-on `adrr017` bullet is committed in the same commit as this Plan's release unit, so no commit carries the flipped row without its approval record (`docs/00_governance/governance_01_documentation-policy.md:329`). No ADR Approval Ledger entry is added (decided 2026-11-29 by `adrr015`).
- **Risk**: in-flight Plans `adrr008`-`adrr012` also edit `docs/10_adr/adr_01_index.md`; a rebase landing their rows changes the index size and possibly the ceiling/pin values computed here → **Mitigation**: measure size (row 4) and pin count (row 5) after all index edits in the same working tree; `tools/check_plan_target_overlaps.py` run at freeze; rebase onto origin before push (`git-commit-and-sync`), re-run the gate set after any rebase.
- **Risk**: `tools/check_adr_preservation.py` ERRORs if run as a strict gate on this commit → **Mitigation**: the established precedent policy (expected ERROR for intentional decision changes, recorded in the commit message, never `--no-verify`); the tool's gate trigger scope is shortening/rewording edits only.
- **Risk**: citing a node whose pytest collection name changes later would make the row's evidence stale → **Mitigation**: `tests/test_run_cited_adr_tests.py` real-matrix regression re-executes citations each run and fails on missing nodes.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: index row flip (REQ-001) | Completed | 2026-11-29 | 2026-11-29 | procedure 20261129-193507_01 landed: index row :190 flipped Blocking / Partial, Pipeline Mapping Summary group moved, index 47164 -> 47753 bytes; archived 2026-11-29 |
| 2 | Phase 2: ADR-002 body evidence row (REQ-002) | Completed | 2026-11-29 | 2026-11-29 | procedure 20261129-193507_02 landed: body evidence row :232 flipped Blocking with the three node ids, 25082 -> 26191 bytes with the adrr017 bullet; archived 2026-11-29 |
| 3 | Phase 3: manifest regeneration (REQ-003) | Completed | 2026-11-29 | 2026-11-29 | procedure 20261129-193507_03 landed: manifest regenerated by the generator, INV-04 entry Blocking / Partial with cadence and expected evidence, 64 entries, 21402 -> 21880 bytes; archived 2026-11-29 |
| 4 | Phase 4: ceiling re-acceptance (REQ-004) | Completed | 2026-11-29 | 2026-11-29 | procedure 20261129-193507_04 landed: measured ceiling 47753 recorded in tools/_docs_size_exceptions.py; archived 2026-11-29 |
| 5 | Phase 5: pinned citation count (REQ-005) | Completed | 2026-11-29 | 2026-11-29 | procedure 20261129-193507_05 landed: measured pin 107 -> 110 in tests/test_run_cited_adr_tests.py; archived 2026-11-29 |
| 6 | Phase 6: verification and commit | Completed | 20261129-202524 | 20261129-202524 | Validation plan run in full: targeted tests 256 passed across the six gate modules plus 1939 passed in the testmon-selected set; full suite 16716 passed / 4 skipped; diff-cover reports no coverable diff lines; gates via run_validation_gates.py, check_docs_structure (path form), generate_reference_table.py --check, ruff, mypy all pass; check_adr_preservation reports the seven approved ERRORs recorded in the commit message; deploy/scripts check N/A (no deployed file changed); committed as one release unit with the adrr017 bullet |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-193507_01_docs_10_adr_adr_01_index.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-193507_02_docs_10_adr_adr_02_01_002_platform-config-isolation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261129-193507_03_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261129-193507_04_tools__docs_size_exceptions.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261129-193507_05_tests_test_run_cited_adr_tests.py.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md (this issue is its UNK-01 work item)
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-175111
- **Evidence revision**: 76145fde8356fbd3537c532107a1c1403200db1e
- **Related target files**: `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, `registry/manifests/invariant_coverage.yaml`, `tools/_docs_size_exceptions.py`, `tests/test_run_cited_adr_tests.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary + Constraints; index row `:190`, cadence rule `:170` | `docs/10_adr/adr_01_index.md` | Phase 1 | AC-001 | `tools/check_adr_invariant_matrix.py`; `tests/test_run_cited_adr_tests.py` | Planned |
| REQ-002 | Constraints (citations backed by body evidence); body row `:232` | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Phase 2 | AC-002 | `tools/check_adr_invariant_matrix.py` | Planned |
| REQ-003 | Confirmed state (64 entries); manifest entry `:71-76` | `registry/manifests/invariant_coverage.yaml` | Phase 3 | AC-003 | `tools/generate_reference_table.py --check`; `tests/tools/test_generate_reference_table.py` | Planned |
| REQ-004 | Constraints (same-commit ceiling re-acceptance); exception `:137` | `tools/_docs_size_exceptions.py` | Phase 4 | AC-004 | `tools/check_docs_structure.py --area docs/10_adr` | Planned |
| REQ-005 | Constraints (update pinned count 107); pin `:163` | `tests/test_run_cited_adr_tests.py` | Phase 5 | AC-005 | `uv run pytest tests/test_run_cited_adr_tests.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-193507 -->
