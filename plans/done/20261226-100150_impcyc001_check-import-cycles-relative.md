## Goal
- Fix the `from . import name` mis-resolution in `tools/check_import_cycles.py` so a relative import
  whose AST node carries `module=None` resolves to its true referent (`<importing package>.<name>`)
  instead of the bare containing package, making the cycle gate's verdict independent of which of two
  equivalent import spellings a module uses. Delete the unreachable `module.endswith("__init__")`
  branch, keep the composition-edge exclusion unchanged, and flip the three characterization pins to
  contract pins. The live `scripts/` tree must stay exit `0`.

## Priority
Medium

## Scope
- **In-Scope**:
  - Fix `resolve_target` in `tools/check_import_cycles.py` so a `module=None` `ImportFrom` (level >= 1)
    resolves to `<importing package>.<first imported name>`, computing the importing package correctly
    for both a module file and a package `__init__.py`.
  - Delete the unreachable `module.endswith("__init__")` branch at `:73` (dead because `module_name`
    strips `__init__.py`).
  - Flip the three `@pytest.mark.characterization` defs in `tests/tools/test_check_import_cycles.py` to
    contract pins with the corrected expected output; update the module docstring's mis-resolution note.
  - Update the `check_import_cycles.py` detail row in `tools/TOOL_DESCRIPTIONS.md` (`:222`) and the
    docstring claim at `tools/check_import_cycles.py:12`.
- **Out-of-Scope**:
  - Changing the composition-edge exclusion (`is_composition_edge` at `:81-82`) or the `info:` reporting.
  - Running the checker from a gate or hook (a separate decision; no caller runs it automatically).
  - The `check_procedure_mutations.py` exit-code deviations (tracked separately in `procmut001`).
  - Multi-name `from . import (a, b)` fan-out (the pinned cases are single-name; a multi-name return
    would require `collect_edges` to emit several edges per node — out of scope, recorded as UNK-02).
- **Dependencies**: `N/A: none`
  - The source Plan `toolcheck001` is done and archived (`plans/done/`); the sibling `procmut001`
    Issue is independent. No ordering dependency remains.

## Background
Filed from the `toolcheck001` companion-test cycle
(`plans/done/20261224-182309_toolcheck001_checker-companion-tests.md`, Problem and `UNK-01`), which
characterized the behavior with pins and filed this Issue instead of freezing it. `module_name` at
`tools/check_import_cycles.py:36-42` strips `__init__.py` from the module name, so the
`module.endswith("__init__")` test at `:73` can never fire. For `agent/pkg/a.py` and `agent/pkg/b.py`
importing each other with `from . import b` / `from . import a`, the scan produces the edges
`agent.pkg.a -> agent.pkg` and `agent.pkg.b -> agent.pkg` and prints `0 multi-node cycles among 3
agent.* modules` with exit `0`; with the `from .b import y` form the same pair reports
`cycle component: ['agent.pkg.a', 'agent.pkg.b']` with exit `1`. The companion module
`tests/tools/test_check_import_cycles.py` pins both forms plus the package-`__init__` case as
`@pytest.mark.characterization` defs, and the registry row for the checker in `tools/TOOL_DESCRIPTIONS.md`
states the measured behavior.

## Problem
The docstring claim at `tools/check_import_cycles.py:12` — "relative imports are resolved against their
package" — holds only for the `from .b import y` form. The `from . import name` form resolves to the
containing package, which (a) hides a real package-internal cycle behind a self-referencing edge into the
package, and (b) makes the reported module set count the package instead of the referent. A checker whose
verdict depends on which of two equivalent import spellings a module happens to use is not a trustworthy
cycle gate.

## Reason for Change
The mis-resolution is now pinned and documented, but the pin freezes a defect: every future reader of the
characterization markers needs the owner's decision to know whether the behavior is intended. The fix is
small (compute the referent for `module=None` nodes from `node.level` and the importing package's own
name), and the live `scripts/` tree contains zero `from . import` / `from .. import` forms, so the fix
cannot change any live verdict — deciding and fixing now is cheap and risk-free against the current tree.

## Implementation Intent
Record the owner decision (FIX), then fix `resolve_target` so a `module=None` `ImportFrom` resolves to the
referent the fix decides on, delete the unreachable `__init__` branch, and update the three characterization
pins and the registry row to the decided behavior in the same change. The composition-edge exclusion stays
unchanged; every package `__init__` importing its own submodule remains composition.

## Requirements
- `REQ-001`: A `module=None` relative `ImportFrom` (`from . import name`, level >= 1) resolves to
  `<importing package>.<first imported name>`, where the importing package is the dotted path of the
  directory containing the importing file — for a module file `pkg/mod.py` it is `pkg`, and for a package
  `__init__.py` `pkg/__init__.py` it is `pkg` (not the parent). The `from .b import y` form keeps its
  current correct resolution.
- `REQ-002`: The unreachable `module.endswith("__init__")` branch at `:73` is deleted (fix path), and the
  docstring claim at `:12` states the resolution now holds for both relative-import forms.
- `REQ-003`: The composition-edge exclusion (`is_composition_edge` at `:81-82`) is unchanged; a package
  `__init__` importing its own submodule still resolves to a composition edge excluded from the gated
  scan (reported as `info:` only if it closes a cycle).
- `REQ-004`: The live `scripts/` tree run stays exit `0` (`0 multi-node cycles`); the corrected
  resolution exposes no new cycle. If one appears, it is a real finding to report, not to suppress.
- `REQ-005`: The three `@pytest.mark.characterization` defs in `tests/tools/test_check_import_cycles.py`
  flip to contract pins asserting the corrected output, and the module docstring's mis-resolution note is
  updated; the live def `test_live_repository_scan_reports_no_multi_node_cycle` stays green.
- `REQ-006`: `tools/TOOL_DESCRIPTIONS.md`'s `check_import_cycles.py` detail row (`:222`) matches the
  decided behavior, and `uv run python tools/check_tool_descriptions_sync.py` reports `No issues found.`

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_import_cycles.py` | Fix `resolve_target` for `module=None` relative imports; delete the dead `__init__` branch; correct the `:12` docstring claim | The `from . import name` form resolves to the containing package, hiding package-internal cycles | REQ-001, REQ-002, REQ-003 | `resolve_target` at `:70-78`; `module_name` strips `__init__.py` at `:36-42` so `:73` is dead; docstring `:12` claims resolution holds | `tests/tools/test_check_import_cycles.py` | Pending |
| `tests/tools/test_check_import_cycles.py` | Flip the three characterization defs to contract pins with corrected output; update the module docstring note | The pins freeze the defect; a fixed checker turns them into contract pins | REQ-005 | characterization defs at `:138`, `:160`, `:180`; module docstring `:3-8` names the mis-resolution | self; live def `:212` (`repo_scan`) | Pending |
| `tools/TOOL_DESCRIPTIONS.md` | Update the `check_import_cycles.py` detail row to the fixed resolution | The row currently documents the mis-resolution as intended | REQ-006 | detail row at `:222`; keep-inventory row at `:105` | `tools/check_tool_descriptions_sync.py` | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261224-182309_toolcheck001_checker-companion-tests.md` | `UNK-01` and Problem record the measured mis-resolution and the owner-decision deferral this Issue resolves | REQ-001 |
| `rules/toolchain.md` | Confirms `check_import_cycles.py` is a hand-run validation aid, not a gate (no caller runs it automatically) | REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The pinned pair (`agent/pkg/a.py`, `agent/pkg/b.py`) built with `from . import b` /
  `from . import a` reports `cycle component: ['agent.pkg.a', 'agent.pkg.b']` with exit `1`, and the
  companion test asserts it; the `from .b import y` pair is unchanged.
- `AC-2` (`REQ-002`): The `module.endswith("__init__")` branch is gone from `resolve_target`; the docstring
  at `:12` states relative imports resolve to their referent for both forms.
- `AC-3` (`REQ-003`): A package `__init__` importing its own submodule still resolves to a composition
  edge excluded from the gated scan (the `test_package_composition_edge_is_reported_as_info_only` case and
  the corrected `__init__` case agree).
- `AC-4` (`REQ-004`): `uv run python tools/check_import_cycles.py` exits `0` on the live tree;
  `test_live_repository_scan_reports_no_multi_node_cycle` stays green.
- `AC-5` (`REQ-005`): `uv run pytest tests/tools/test_check_import_cycles.py -q` passes with the three
  contract pins asserting the corrected output.
- `AC-6` (`REQ-006`): `uv run python tools/check_tool_descriptions_sync.py` reports `No issues found.`

## Tests
- `test_from_package_import_form_resolves_to_the_sibling_and_reports_the_cycle` (REQ-001, was
  characterization): `from . import b` / `from . import a` pair → exit `1`,
  `cycle component: ['agent.pkg.a', 'agent.pkg.b']`.
- `test_from_sibling_import_form_unchanged` (REQ-001): `from .b import y` / `from .a import x` pair →
  exit `1`, same cycle (regression guard, behavior unchanged).
- `test_package_init_relative_import_resolves_to_the_referent` (REQ-001, REQ-003, was characterization):
  `from . import a` in `agent/pkg/__init__.py` → resolves to `agent.pkg.a` (a composition edge), gated
  scan reports no cycle; assert the corrected output.
- `test_live_repository_scan_reports_no_multi_node_cycle` (REQ-004): unchanged `repo_scan` live def, exit
  `0`.
- No new test module; the three existing pins are the regression surface (they flip to contract).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` detail row `:222` must move with the fix (REQ-006), driven by the
`check_tool_descriptions_sync` gate. The checker docstring at `tools/check_import_cycles.py:12` is a target
file (REQ-002). No `docs/*.md` update: `docs/00_index.md`'s task-scope mapping does not cover a
hand-run cycle-scan tool's internal resolution. `N/A` for `docs/`.

## Assumptions
- The live `scripts/` tree contains zero `from . import` / `from .. import` forms (verified: `rg` count 0),
  so the corrected resolution cannot change any live verdict; the live run stays exit `0` (REQ-004).
- The owner decision is FIX: the docstring at `:12` claims the resolution holds, a spelling-dependent
  verdict is not a trustworthy gate, and the fix is small and risk-free against the current tree.
- `check_import_cycles.py` has no automatic caller (hand-run validation aid), so the fix changes only
  hand-run verdicts, not any gate.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How to supply the importing package to `resolve_target` so the `__init__.py` case resolves to its own package, given `module_name` strips `__init__.py` and loses that fact | The current `resolve_target(module, node)` signature receives only the stripped module name | Pass the importing file's package (or an `is_package_init` flag / the file path) into `resolve_target`; for `__init__.py` use the module name as the package, for a module file use `module.rsplit(".", 1)[0]`. Decide the exact signature during implementation; both keep the composition exclusion intact. | False |
| UNK-02 | Whether multi-name `from . import (a, b)` should emit one edge per name | `collect_edges` appends a single edge per `ImportFrom` node via `resolve_target` returning one string | Out of scope for this fix (the pinned cases are single-name); record as a follow-up if a multi-name form ever hides a cycle. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_import_cycles.py` | Fix `resolve_target`, delete dead branch, docstring | Self-contained hand-run scan; stdlib + networkx; no automatic caller | low | 1 | none |
| `tests/tools/test_check_import_cycles.py` | Flip 3 pins, update docstring | Test-only; fixture-driven (`SCRIPTS` patched), no live-tree read except the `repo_scan` live def | low | 1 | none |
| `tools/TOOL_DESCRIPTIONS.md` | One detail-row edit | Doc-sync gate only | low | 1 | none |

## Design
- **Task size**: Path A (3 target files; self-contained read-only scan, no automatic caller, no
  cross-module architectural change).
- **Owner decision (resolves the issue's Unresolved Question)**: FIX, not re-document. Rationale: the
  docstring at `:12` already claims relative imports resolve against their package, so the current
  `from . import name` behavior contradicts the documented contract; a cycle gate whose verdict depends on
  import spelling is not trustworthy; and the fix is small and provably safe against the current tree
  (zero `from . import` forms in `scripts/`, so no live verdict changes).
- **Fix shape** (records the decision; exact code is the implementation's): in `resolve_target`, for an
  `ImportFrom` with `level >= 1` and `module=None`, append the first imported name to the resolved base
  (`base = base + [node.names[0].name]`) so the referent is `<importing package>.<name>`. Compute the
  importing package correctly for the `__init__.py` case (UNK-01): a package `__init__.py`'s own package
  is its module name, not its parent. Delete the dead `module.endswith("__init__")` branch. The
  composition-edge exclusion (`is_composition_edge`) is untouched, so a package `__init__` importing its
  own submodule still resolves to a composition edge (excluded from the gated scan).
- **Pin flip**: the three characterization defs become contract pins. The `from . import b` pair now
  reports its cycle (exit `1`); the `__init__` case now resolves to the referent (composition, no gated
  cycle); the `from .b import y` pair is unchanged. The module docstring's "mis-resolution" note is
  rewritten to state the fixed resolution.
- **Predictable fallout** (Step 3): `check_import_cycles.py` module size is far under the 32768 B gate;
  no pinned test count references the resolution; `TOOL_DESCRIPTIONS.md` doc-sync gate fires on the row
  edit (a target row). No skill-size or covered-instruction-file change. No `scripts/` Python change, so
  no diff-cover baseline is required.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Read `tools/check_import_cycles.py` in full and the three characterization defs; run
     `uv run python tools/check_import_cycles.py` and
     `uv run pytest tests/tools/test_check_import_cycles.py -q` before any edit and confirm the
     current green state (REQ-004 baseline; `tools/check_import_cycles.py`).
2. **Phase 2: Core Logic Implementation**
   - [ ] Fix `resolve_target` for the `module=None` relative form (resolve to
     `<importing package>.<first name>`), supplying the importing package correctly for the `__init__.py`
     case; delete the dead `__init__` branch; correct the `:12` docstring (REQ-001, REQ-002, REQ-003;
     `tools/check_import_cycles.py`).
   - [ ] Flip the three characterization defs to contract pins with the corrected expected output; update
     the module docstring note (REQ-005; `tests/tools/test_check_import_cycles.py`).
   - [ ] Update the `check_import_cycles.py` detail row in `tools/TOOL_DESCRIPTIONS.md` (REQ-006;
     `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run python tools/check_import_cycles.py` (live tree stays exit `0`, REQ-004); run
     `uv run pytest tests/tools/test_check_import_cycles.py -q` (all pins pass, REQ-005); run
     `uv run python tools/check_tool_descriptions_sync.py` (`No issues found.`, REQ-006); run the default
     validation gates. No deploy.sh impact (checker + tests + doc only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_import_cycles.py` | Integration (live tree) | `uv run python tools/check_import_cycles.py` | exit `0`, `0 multi-node cycles among 164 agent.* modules` | exit `0`, 164 modules at HEAD `d29dd5ad` |
| `tests/tools/test_check_import_cycles.py` | Unit (fixture trees) | `uv run pytest tests/tools/test_check_import_cycles.py -q` | all defs pass; 3 pins now contract | green today (3 characterization + live def) |
| `tools/TOOL_DESCRIPTIONS.md` | Doc-sync | `uv run python tools/check_tool_descriptions_sync.py` | `No issues found.` | in sync today |
| relative-import forms | Measurement | `rg -c "^\s*from\s+\.+\s+import\s" scripts/` | `0` (fix cannot change a live verdict) | `0` at HEAD `d29dd5ad` |

## Risks
- **Risk**: The fix mis-computes the importing package for a nested `__init__.py` and turns a composition
  edge into a gated cycle → **Mitigation**: the `__init__` case is covered by a dedicated contract pin
  (AC-3); the composition exclusion is unchanged; the live tree has zero `from . import` forms so any
  regression shows up in the companion test, not the live run.
- **Risk**: A future `from . import` form in `scripts/` now reports a cycle that was previously hidden →
  **Mitigation**: that is a real finding the gate should surface (REQ-004 says report, not suppress); the
  fix makes the gate trustworthy by design.
- **Risk**: The doc-sync gate fails because the detail row still describes the old behavior → **Mitigation**:
  update the row in the same change and run `check_tool_descriptions_sync.py` in Phase 3 (REQ-006).

## Verification Record

### Verification Record (implementation 20261226-225032)
- **UNK-01 resolution**: the importing package is supplied by a new path-side helper
  `package_name(path)` — the directory parts of the path under `SCRIPTS`, so a package init module
  resolves to its own package and a module file to its containing package; `resolve_target` now takes
  the package (the dead `module.endswith("__init__")` branch is gone) and appends `node.names[0].name`
  when `module is None`.
- **Fixture outcomes**: the `from . import b` pair exits `1` with
  `cycle component: ['agent.pkg.a', 'agent.pkg.b']` (was exit `0` hiding the cycle); the package-init
  case now prints only `0 multi-node cycles among 0 agent.* modules` — the edge `agent.pkg -> agent.pkg.a`
  is a composition edge, so both the gated set and the full edge set are cycle-free and the former info
  line disappears; the sibling-form pair is unchanged. The three characterization markers are gone from
  the companion module (10 passed).
- **Live tree (REQ-004)**: `rg` relative-import count re-verified `0`; the run exits `0` with the byte-
  identical report (`0 multi-node cycles among 164 agent.* modules` plus the pre-existing composition info
  line) — no new cycle exposed.
- **Doc-sync**: the detail row now states both resolutions; a backticked `__init__.py` mention trips the
  sync gate's mention scan (`mentioned in TOOL_DESCRIPTIONS.md but does not exist in tools/`), so the row
  phrases it as "package init module"; `check_tool_descriptions_sync.py` reports `No issues found.`
- **Gates**: all fast validation gates Pass (module size, tool-descriptions sync, workitem structure,
  mock-patch targets, metadata field policy, three ADR gates, plan target overlaps, taxonomy `--changed`,
  ruff); mypy Success on the two changed sources.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Preparation: read the checker and the three characterization defs; baseline runs green | Completed | 20261226-225553 | 20261226-225553 | checker and the three characterization defs read in full; baseline green: live run exit 0 with 164 modules, companion 10 passed, rg count 0 |
| 2 | Fix `resolve_target` and the package threading, flip the pins, update the detail row | Completed | 20261226-225553 | 20261226-225553 | resolve_target fixed via the package_name threading (UNK-01), dead branch deleted, docstring claim corrected; three pins flipped to contract with corrected outputs; detail row updated |
| 3 | Deployment and verification: live run, companion, doc-sync, gates | Completed | 20261226-225553 | 20261226-225553 | plan-level gate: live tree exit 0 with unchanged verdict (no new cycle), companion 10 passed with the corrected pins, doc-sync No issues found, fast validation gates all Pass; see the Verification Record |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-225032_01_tools_check_import_cycles.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261226-225032_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-124541_impcyc001_check-import-cycles-relative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-182309_toolcheck001_checker-companion-tests.md
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-100150
- **Evidence revision**: d29dd5ad07db7421f6d3374c00a9d03daa73e6c4 — the 40-hex HEAD at which the evidence
  was verified
- **Related target files**: `tools/check_import_cycles.py`, `tests/tools/test_check_import_cycles.py`,
  `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-225032 -->
