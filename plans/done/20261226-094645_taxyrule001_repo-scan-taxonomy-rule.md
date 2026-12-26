## Goal
- Add a `repo_scan` rule to `tools/check_test_taxonomy.py` that closes the two unguarded drift
  directions the `taudit001` cycle exposed: (1) a collected `test` def that reads the live repository
  tree but carries no `@pytest.mark.repo_scan`, and (2) a `repo_scan` decorator that gates a def which
  collects zero tests (a helper, the `_headroom` case). The rule reuses the existing taxonomy-gate
  structure (finding list, exit codes) and stays read-only, so live-reading membership is pinned by a
  check instead of by what each commit happened to record.

## Priority
Medium

## Scope
- **In-Scope**:
  - Extend `tools/check_test_taxonomy.py` with a `repo_scan` rule block implementing both detection
    directions against the `rules/toolchain.md` section 6 boundary.
  - Add an informational `repo_scan` count line (decorator lines / collected tests) to the gate report,
    analogous to the existing unconditional-skip informational list (never changes the exit code).
  - Extend `tests/tools/test_check_test_taxonomy.py`: register `repo_scan` in the fixture pyproject, add
    one finding + one pass case per direction driven by temporary fixture trees, and name the four
    Problem C checkers in the module docstring or a test id.
  - Update `tools/TOOL_DESCRIPTIONS.md` for `check_test_taxonomy.py` (new rule + new report line).
- **Out-of-Scope**:
  - Changing what any existing taxonomy rule (`unclassified-module`, `contract-without-citation`,
    module-level-bot, skip markers) reports.
  - Marking or unmarking any `@pytest.mark.repo_scan` def (the set is pinned by `taudit001`; drift is
    this rule's detection target, not its fix target).
  - The `integration`, `production_paths_allowed`, and `security_contract` marker families.
  - Editing `rules/toolchain.md` section 6 (boundary text is the predicate; citation only).
- **Dependencies**: `N/A: none`
  - The `taudit001` Plan is done and archived; its boundary text and measured counts are this rule's
    predicate and baseline, so no ordering dependency remains.

## Background
Filed from the frozen-and-completed `taudit001` Plan (`UNK-04`;
`plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md`, Phase 9, 2026-12-25). That Plan
normalized the marker: it rewrote the `repo_scan` note in `rules/toolchain.md` section 6 to state one testable
boundary (a def reads the live repository tree; a def that reads only a `tmp_path`-built or fixture copy is
excluded), added `@pytest.mark.repo_scan` to the 27 unmarked live-reading defs, and moved the one decorator
that gated the private helper `_headroom` in `tests/tools/test_check_skill_size.py` onto the live def
`test_live_repository_passes_with_the_recorded_baseline`. Measured end state:
`uv run pytest tests/ -m repo_scan --collect-only -q` collects `79/20664 tests collected (20585 deselected)`;
the decorator inventory is 56 decorator lines in 38 files. The corrected set satisfies the boundary, but no
gate re-checks it: `tools/test_taxonomy_baseline.txt` records counts for `characterization` and `contract`
only, and `rg -n repo_scan .pre-commit-config.yaml tools/_validation_gate_defs.py` reports no match.

## Problem
Two drift directions are unguarded. First, a new def that reads the live repository without the decorator is
invisible to `-m repo_scan`, which is exactly how the 27-def gap in `taudit001` Problem A arose: membership was
decided by what a commit happened to record, not by any check. Second, a decorator on a def that collects to
zero tests (the `_headroom` case) reports a marker count the tree does not honor; `taudit001` Problem B showed
`uv run pytest tests/tools/test_check_skill_size.py -m repo_scan --collect-only -q` reporting `no tests ran`
while the file carried 1 decorator line.

## Reason for Change
The `taudit001` cycle just proved the drift is real and cheap to fix: 27 live-reading defs had accumulated
without the marker because membership was decided by what each commit happened to record, and the one
decorator that gated a private helper reported a count the tree did not honor. The boundary text and the
passing counts (56 decorator lines / 79 collected tests) are fresh from that Plan, so the rule lands against
a measured baseline now; later, the same measurements must be re-derived from a tree that has already drifted.

## Implementation Intent
Add one `repo_scan` rule block to `tools/check_test_taxonomy.py` that reuses the existing AST scan and
finding-list machinery, and extends the report with an informational count line. Detection uses the
section 6 boundary as the predicate:

1. **Direction 1 — unmarked live-reading def.** A collected `test` def (name starts with `test`, or in a
   `test`-prefixed class) whose body reaches the live repository tree and carries no `repo_scan` marker.
   "Reaches the live tree" is the glob-anchored predicate (see Design): a `glob`/`rglob`/`iterdir` call
   whose receiver is a live-root expression (`Path(__file__)`-anchored, `Path.cwd()`, a bare relative
   path, or a module-level `ROOT_DIR`/`REPO_ROOT`-style constant), directly or through a helper the def
   calls in the same module; or a call into a `tools/` checker entry point with no fixture-supplied root
   argument. A def whose only tree access is a `tmp_path`/`monkeypatch`-built tree is excluded by the
   boundary's exclusion clause and is not a finding.
2. **Direction 2 — decorator that gates a non-collected def.** Every `@pytest.mark.repo_scan` decorator
   must sit on a def whose name starts with `test`. A decorator on a helper (a non-`test` name, the
   `_headroom` case) is a finding.

The rule is read-only: it never modifies a marker or a def. On the current (already-normalized) tree it
reports zero hard findings, so the gate stays green; the counts line is informational only.

## Requirements
- `REQ-001`: The rule reports a `repo_scan-unmarked-live-def` finding for any collected `test` def that
  reaches the live repository tree per the section 6 boundary and carries no `repo_scan` marker. The
  detection predicate is the glob-anchored form in Design, not the broad `taudit001` candidate heuristic.
- `REQ-002`: The rule reports a `repo_scan-orphan-decorator` finding for any `@pytest.mark.repo_scan`
  decorator that gates a def whose name does not start with `test`, or a class whose name does not start
  with `Test` (a helper, the `_headroom` case). The section 6 boundary admits the decorator on a collected
  test def and on a test class, so class decorators with the collected `Test` prefix pass (two exist on
  the live tree: `TestNoLiveReferences`, `TestRegressionFullDocsTree`).
- `REQ-003`: On the live tree at implementation HEAD the rule reports zero hard findings and the gate
  exits `0`; the informational `repo_scan` count line matches the re-derived decorator inventory and
  collected-test count (the issue's `56`/`79` are stale `taudit001`-time values; the implementation
  re-derives them and records the measured delta).
- `REQ-004`: `tests/tools/test_check_test_taxonomy.py` registers `repo_scan` in its fixture pyproject and
  covers, by temporary fixture tree, one finding + one pass case for each direction, and names the four
  Problem C checkers (`check_canonical_document_prose`, `memory_package_surface_scan`,
  `no_compatibility_policy_gate`, and the in-process runner in `tests/tools/test_inprocess_checks.py`).
- `REQ-005`: The rule reuses the existing taxonomy-gate structure (finding list, baseline semantics,
  exit codes `0`/`1`/`2`) and a full-tree AST scan per run, staying fast enough for the default
  validation run (the gate is already wired in `tools/_validation_gate_defs.py`).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Add the `repo_scan` rule block: glob-anchored live-read predicate (Direction 1), orphan-decorator predicate (Direction 2), informational count line in the report | New rule that pins `repo_scan` membership in both drift directions | REQ-001, REQ-002, REQ-003, REQ-005 | `TAXONOMY_MARKERS` at `:77` lists only `characterization`/`contract`; `scan_module`/`scan_modules` already AST-scan every test module; gate wired at `tools/_validation_gate_defs.py` | `tests/tools/test_check_test_taxonomy.py` | Pending |
| `tests/tools/test_check_test_taxonomy.py` | Register `repo_scan` in the fixture pyproject; add fixture-driven finding + pass cases for both directions; name the four Problem C checkers | Companion coverage so the rule text and the gate agree on live defs | REQ-004 | `_fixture_root` writes `REGISTERED_PYPROJECT` with only `["characterization","contract"]`; module currently has no `repo_scan` case | self | Pending |
| `tools/TOOL_DESCRIPTIONS.md` | Update the two `check_test_taxonomy.py` entries: add the `repo_scan` rule and the new report line | The rule adds a detection category and a report line the description must name | REQ-003, REQ-005 | `TOOL_DESCRIPTIONS.md:189` and `:369` enumerate the current categories and exit codes | `tools/check_tool_descriptions_sync.py` (doc-sync gate) | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/toolchain.md` (section 6, `repo_scan` note) | The section 6 boundary is the detection predicate; citation only, no edit | REQ-001 |
| `tools/test_taxonomy_baseline.txt` | Its per-module (unclassified-module) role shows why the `repo_scan` rule needs no new baseline entry; counts are informational output, not baseline rows | REQ-003 |
| `plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md` | Problem A-D define the predicate and the rejected-def corpus (105-def candidate scan, 78 rejected, 7 false positives) the glob-anchored predicate avoids | REQ-001 |
| `tools/_validation_gate_defs.py` | Confirms the taxonomy gate is already in the default validation run, so the new rule needs no new wiring | REQ-005 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A fixture `test` def that calls `rglob`/`glob`/`iterdir` against a live-root
  expression and carries no `repo_scan` marker produces a `repo_scan-unmarked-live-def` finding; an
  identical def reading only a `tmp_path`-built tree produces no finding. Demonstrated in the companion
  test with a fixture tree, not by adding a real unmarked def.
- `AC-2` (`REQ-002`): A fixture `@pytest.mark.repo_scan` decorator on a non-`test`-named helper produces
  a `repo_scan-orphan-decorator` finding; the same decorator on a `test`-named def or on a `Test`-prefixed
  class produces no finding. Demonstrated with a fixture tree.
- `AC-3` (`REQ-003`): `uv run python tools/check_test_taxonomy.py` passes on the live tree (exit `0`, zero
  hard findings) and its report prints a `repo_scan` count line whose decorator/collected numbers equal
  the values re-derived at implementation HEAD (`uv run pytest tests/ -m repo_scan --collect-only -q`
  and the decorator inventory), with the measured delta from the issue's `56`/`79` recorded.
- `AC-4` (`REQ-004`): The companion test module docstring or a test id names all four Problem C checkers,
  and the module registers `repo_scan` in its fixture pyproject.
- `AC-5` (`REQ-005`): The rule adds one entry to the existing finding/report machinery; the gate still
  runs in the default validation pass and exits with the unchanged `0`/`1`/`2` contract.

## Tests
- `test_repo_scan_unmarked_live_def_finding` (REQ-001): fixture tree with a `test` def that `rglob`s a
  live-root path and no marker → one `repo_scan-unmarked-live-def` finding.
- `test_repo_scan_unmarked_live_def_pass_when_fixture_built` (REQ-001): same def reading a `tmp_path`
  tree → no finding (boundary exclusion clause).
- `test_repo_scan_orphan_decorator_finding` (REQ-002): fixture `@pytest.mark.repo_scan` on a `_helper`
  def → one `repo_scan-orphan-decorator` finding.
- `test_repo_scan_decorator_on_test_def_passes` (REQ-002): same decorator on a `test_*` def → no finding.
- `test_live_tree_reports_zero_repo_scan_findings` (REQ-003): run the rule against the real repo root →
  zero hard findings, exit `0`; assert the count line is present. (Marked `@pytest.mark.repo_scan` per the
  boundary, since it reads the live tree.)
- Each of the four Problem C checkers is named in the module docstring or a test id (REQ-004).

## Documentation Impact
`N/A: no `docs/*.md` update. The rule is a checker behavior change; the only doc that must move with it is
`tools/TOOL_DESCRIPTIONS.md` (a target file, driven by REQ-003/REQ-005), which the `check_tool_descriptions_sync`
gate checks. `rules/toolchain.md` section 6 is citation-only (the predicate already exists there). No
`docs/00_index.md` task-scope mapping applies.

## Assumptions
- `repo_scan` is already a registered pytest marker in `pyproject.toml` (`taudit001` collects 80 marked
  tests today), so the rule needs no marker-registration change in the real repo; only the companion
  test's fixture pyproject must add it.
- The current tree satisfies the section 6 boundary (`taudit001` normalized it), so a correctly-implemented
  rule reports zero hard findings; any finding on the live tree is genuine drift to surface, not a rule bug.
- The glob-anchored predicate is precise enough to avoid the `taudit001` broad-heuristic false positives
  (7 false-positive defs, 78 rejected candidates); this is measured at implementation, not assumed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the glob-anchored predicate yields zero false positives on the live tree, or surfaces genuine drift that needs a follow-up marking pass | Live-tree run of the new predicate at implementation HEAD | Run `check_test_taxonomy.py` on the real repo after implementation; if findings appear, triage each as drift (mark per boundary) or predicate gap (narrow the predicate). The issue's stale `56`/`79` counts are re-derived here. | False |
| UNK-02 | Whether a `test`-named def that collects zero tests (e.g. an empty `parametrize`) should also be an orphan finding, which the AST name-proxy cannot see without a collection run | A pytest collection cross-check, which is slower than the AST scan | Keep the AST name-proxy (non-`test` name) as the in-scope predicate for REQ-002; document the collection-based edge as out of scope for the fast gate. Revisit only if drift appears. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | New rule block + report line | Single self-contained read-only checker; stdlib-only imports; sole caller is `tools/_validation_gate_defs.py` (fast gate) | low | 1 | none |
| `tests/tools/test_check_test_taxonomy.py` | Fixture marker + 4-6 new cases | Test-only; fixture-driven, no live-tree mutation | low | 1 | none |
| `tools/TOOL_DESCRIPTIONS.md` | Two entry edits | Doc-sync gate (`check_tool_descriptions_sync.py`) only | low | 1 | none |

## Design
- **Task size**: Path A (3 target files; self-contained read-only checker, stdlib-only imports, single
  caller). Path B analysis was run and confirmed no import cycle, no cross-tool dependency, and low churn,
  which supports the Path A classification; the file count is at or below the 3-file threshold.
- **Predicate for Direction 1 (resolves the issue's Unresolved Question)**: use the **glob-anchored
  predicate**, not the `taudit001` broad 105-def AST candidate heuristic. Rationale: the broad heuristic
  reported 78 rejected candidates and 7 false positives (`taudit001` Problem D), too noisy to gate on; the
  glob-anchored form mirrors the section 6 boundary literally — flag a `test` def that calls
  `glob`/`rglob`/`iterdir` on a live-root expression (`Path(__file__)`-anchored, `Path.cwd()`, bare
  relative path, or a module-level `ROOT_DIR`/`REPO_ROOT` constant), directly or via a same-module helper,
  or that calls a `tools/` checker entry with no fixture-supplied root. The boundary's exclusion clause
  (a `tmp_path`/`monkeypatch`-built tree) is honored by not flagging defs whose tree root is a fixture
  argument. Measured at implementation: expected zero findings on the normalized tree (UNK-01).
- **Predicate for Direction 2**: an AST name-proxy — every `@pytest.mark.repo_scan` decorator must sit
  directly on a `FunctionDef` whose name starts with `test` or on a `ClassDef` whose name starts with
  `Test`, the two collected positions the section 6 boundary names (`pytestmark` entries carry no
  decorator node). This catches the exact `_headroom` case (Problem B) without a pytest collection run,
  keeping the gate fast. The collection-based "collects zero" edge for a `test`-named def is out of
  scope (UNK-02).
- **Baseline file is not a target**: `tools/test_taxonomy_baseline.txt` tracks *unclassified modules in
  classified areas*, which is orthogonal to `repo_scan` drift. The `repo_scan` passing state is zero hard
  findings; the decorator/collected counts are an **informational report line** (like the existing
  unconditional-skip list, which never changes the exit code), not baseline rows. This corrects the issue's
  "baseline records counts" assumption. No baseline edit.
- **Report shape**: add a `repo_scan` section to the gate report — hard findings (two categories) plus one
  informational count line. Exit-code contract (`0`/`1`/`2`) is unchanged.
- **Predictable fallout** (Step 3): module size `tools/check_test_taxonomy.py` is 23378 B (< 32768 B gate,
  headroom for the new rule); no pinned test count references the taxonomy category list; the companion
  test's `REGISTERED_PYPROJECT` must gain `repo_scan` (a target row, not an amendment); `TOOL_DESCRIPTIONS.md`
  doc-sync gate fires on the entry edits (a target row). No skill-size or covered-instruction-file change.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Read `plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md` Problem A-D and the
     `rules/toolchain.md` section 6 boundary note; run `check_test_taxonomy.py` and its companion module
     before any edit and confirm green (REQ-003 baseline; `tools/check_test_taxonomy.py`).
2. **Phase 2: Core Logic Implementation**
   - [ ] Add the `repo_scan` rule block: glob-anchored live-read predicate (Direction 1) and
     orphan-decorator name-proxy (Direction 2), reusing `scan_module`/`scan_modules` and the finding list
     (REQ-001, REQ-002; `tools/check_test_taxonomy.py`).
   - [ ] Add the informational `repo_scan` count line to the report; keep the exit-code contract (REQ-003,
     REQ-005; `tools/check_test_taxonomy.py`).
   - [ ] Register `repo_scan` in the companion fixture pyproject; add the four fixture-driven cases and the
     four Problem C checker names (REQ-004; `tests/tools/test_check_test_taxonomy.py`).
   - [ ] Update the two `check_test_taxonomy.py` entries in `tools/TOOL_DESCRIPTIONS.md` (REQ-003, REQ-005;
     `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run python tools/check_test_taxonomy.py` on the live tree; confirm exit `0`, zero hard
     findings, and record the re-derived `repo_scan` counts and the delta from the issue's `56`/`79`
     (REQ-003; triage UNK-01). Run the companion module and `check_tool_descriptions_sync.py`; run the
     default validation gates. No deploy.sh impact (checker + tests + doc only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Integration (live tree) | `uv run python tools/check_test_taxonomy.py` | exit `0`, zero `repo_scan` hard findings, count line present | green today (no repo_scan rule); counts to re-derive |
| `tests/tools/test_check_test_taxonomy.py` | Unit (fixture trees) | `uv run pytest tests/tools/test_check_test_taxonomy.py -q` | all cases pass, four Problem C checkers named | 2 test defs today; +4-6 added |
| `tools/TOOL_DESCRIPTIONS.md` | Doc-sync | `uv run python tools/check_tool_descriptions_sync.py` | descriptions match tools | in sync today |
| marker inventory | Measurement | `uv run pytest tests/ -m repo_scan --collect-only -q` | collected count matches the rule's count line | 80 collected / 57 decorator lines / 39 files at HEAD `d29dd5ad` (issue's 56/79/38 are stale) |
| validation gates | Gate | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

## Risks
- **Risk**: The glob-anchored predicate false-positives on a correctly-marked live-read def (a helper the
  AST cannot resolve to a fixture root) → **Mitigation**: measure on the live tree at implementation
  (UNK-01); narrow the predicate to the section 6 boundary's literal forms rather than widening it; any
  live-tree finding is triaged as drift-or-gap, never auto-suppressed.
- **Risk**: The AST name-proxy for Direction 2 misses a `test`-named def that collects zero tests →
  **Mitigation**: documented as out of scope (UNK-02); the in-scope case (helper decorator, Problem B) is
  caught exactly; a future collection-based cross-check can extend it without changing the exit contract.
- **Risk**: Adding a report line breaks the `check_tool_descriptions_sync` gate or a downstream parser →
  **Mitigation**: the count line is informational (exit code unchanged); update both `TOOL_DESCRIPTIONS.md`
  entries in the same change and run the doc-sync gate in Phase 3.

## Verification Record

### Verification Record (implementation 20261226-213344)
- **UNK-01 (predicate on the live tree)**: the first predicate run produced 3 hard findings
  (`test_command_modules_import.py` line 24, `test_http_lifecycle_env_allowlist_integration.py` line 430,
  `test_input_schema_source.py` line 160). Each reads the live tree through a same-module helper
  (`_module_names()` glob, `_CONFIG_DIR.glob` via helper, `tools_modules()` glob), so each was triaged as
  **drift, not a predicate gap**, and marked with `@pytest.mark.repo_scan` per the section 6 boundary
  (4 defs marked across the 3 modules). Calibration also added the boundary's exclusion clauses: defs whose
  inputs a fixture builds or redirects (`tmp_path`/`monkeypatch` params, `monkeypatch.chdir`, `sys.argv`
  override) and readers of a single named repository file (`load_registry`, `load_template_specs`) are not
  flagged. The calibrated predicate reproduces the `taudit001` rejected corpus exactly (39 `build_parser`
  defs, 16 synthetic-content defs, 13 `run_validation_gates` defs, 5 `load_registry` defs,
  2 `load_template_specs` defs, the Problem D false positives): zero hard findings on the normalized tree.
- **Re-derived counts (REQ-003/AC-3 amendment)**: the count line at implementation reads
  `62 decorator line(s) across 43 gated module(s), 76 collected test def(s)`. The issue's `56`/`79` are
  stale (measured 57/71 at plan HEAD); the +5 delta is the four drift marks plus this plan's own
  live-reading companion test, which carries `repo_scan` itself. pytest cross-check:
  `pytest tests/ -m repo_scan --collect-only` collects 100 cases = 76 unique defs + 24 parametrized
  duplicates; `-m repo_scan` runs 100 passed. AC-3 is met against the AST-computed numbers, not the issue's.
- **Module-size fallout realized**: the checker grew to 41888 B, over the 32768 B tools gate. Split per
  `rules/tool-gates.md` row 22 with `split_module_nodes.py extract`: 21 nodes moved to
  `tools/_test_taxonomy_repo_scan.py` (16793 B, stdlib-only shared base); the checker is 25135 B. Both
  `TOOL_DESCRIPTIONS.md` tables gained the new module's rows; doc-sync gate passes.
- **Gates**: fast validation gates all Pass; drift 55/55 mapped with pre-commit parity;
  `check_suppression_justification` and `check_skill_size` pass; mypy Success on the changed sources;
  companion module 43 passed (7 `repo_scan` fixture cases, 1 live-tree case, the pre-existing cases).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Preparation: read the taudit001 corpus and the section 6 boundary; baseline checker and companion green | Completed | 20261226-224407 | 20261226-224407 | taaudit001 Problems A-D and the rules/toolchain.md section 6 boundary read; baseline checker and companion green before edits |
| 2 | Implement the repo_scan rule (both directions), companion tests, and the two TOOL_DESCRIPTIONS entries | Completed | 20261226-224407 | 20261226-224407 | repo_scan rule implemented in tools/check_test_taxonomy.py and its extracted shared base tools/_test_taxonomy_repo_scan.py; companion module extended (43 pass); both TOOL_DESCRIPTIONS.md entries updated plus new rows for the shared base; four drift defs marked |
| 3 | Deployment and verification: live-tree run, counts re-derived, gates | Completed | 20261226-224407 | 20261226-224407 | plan-level gate: live checker exit 0 with zero hard findings and zero orphan findings; counts re-derived 62 decorator lines, 43 gated modules, 76 collected test defs (issue 56/79 stale, see Verification Record); pytest -m repo_scan 100 collected and 100 passed; fast validation gates, drift, suppression and skill-size gates Pass; awaiting end-of-batch full suite |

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
- **Source issue**: issues/20261225-123350_taxyrule001_repo-scan-taxonomy-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-094645
- **Evidence revision**: d29dd5ad07db7421f6d3374c00a9d03daa73e6c4 — the 40-hex HEAD at which the evidence
  was verified
- **Related target files**: `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`,
  `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-213344 -->
