## Goal
- Give `tools/check_import_cycles.py` and `tools/check_procedure_mutations.py` the same-named test
  modules every other checker in the family has, pin each checker's documented exit codes and scan
  semantics against temporary fixture trees, and record the measured deviations in
  `tools/TOOL_DESCRIPTIONS.md` so the registry stops claiming what no test holds.

## Priority
Medium

## Scope
- **In-Scope**: `tests/tools/test_check_import_cycles.py` and `tests/tools/test_check_procedure_mutations.py`
  as new companion modules; the fixture hooks each needs (module-root monkeypatch, `subprocess.run`
  stub); one `@pytest.mark.repo_scan` def that runs `check_import_cycles.main()` against the live
  `scripts/` tree; the `tools/TOOL_DESCRIPTIONS.md` status cell, scan-semantics row, and two exit-code
  deviation rows; the two follow-up Issues the characterization pins make visible.
- **Out-of-Scope**: changing what any checker reports, its severity, or its exit-code semantics;
  companion modules for `tools/check_adr_authority.py`, `tools/check_docs_consistency.py`, and
  `tools/check_procedures.py`; any edit to `rules/toolchain.md` or `pyproject.toml` (the frozen
  `taudit001` and `taudit003` Plans own those surfaces); adding a gate or CI step that runs either
  checker; `docs/*.md` files; consolidating the checker family into one runner.
- **Dependencies**: None blocking. Sequenced loosely after `taudit001`: its marker boundary decision
  governs how the new live-tree pin is marked, and the marker already exists (`pyproject.toml:150`
  registers `repo_scan`, and 42 defs are marked at HEAD), so no functional dependency and either landing
  order is safe. This Plan's Phase 1 re-verifies every citation at the then-current HEAD.

## Background
Counts and behavior measured at HEAD 10ae7d19cec1b2b408f9cbd5baf6b7e5378379d8 (2026-12-24).

- `ls tools/check_*.py | wc -l` reports 45 checkers. Five have no same-named companion test module
  (`for t in tools/check_*.py; do n=tests/tools/test_$(basename "$t" .py).py; [ -f "$n" ] || echo "$t";
  done`): `check_adr_authority.py`, `check_docs_consistency.py`, `check_import_cycles.py`,
  `check_procedure_mutations.py`, `check_procedures.py`. Two of the five are named by no test file at
  all: `rg -c -F "check_import_cycles" tests/` and `rg -c -F "check_procedure_mutations" tests/` report
  nothing. The other three are named by 945 lines of test code in 2 modules, 1259 lines in 5 modules,
  and 304 lines in 1 module respectively.
- Gate membership: `tools/_validation_gate_defs.py:169` defines `name="check_docs_consistency"` and
  `tools/_validation_gate_defs.py:608` defines `name="check_adr_authority"`; `.github/workflows/ci.yml:43`
  runs `check_adr_authority.py`. Neither target checker appears in any gate definition,
  `.pre-commit-config.yaml` hook, or CI step. Measured for the record: `rg -l
  "check_import_cycles|check_procedure_mutations" --glob '!tests/**' --glob '!plans/**' --glob
  '!issues/**' --glob '!implementations/**' .` names only the two checker files themselves and
  `tools/TOOL_DESCRIPTIONS.md`.
- `tools/check_import_cycles.py` scans the `scripts/` tree only: the module global `SCRIPTS` at `:33` is
  the single root, `main` at `:95` takes no arguments, and `module_name` at `:36` resolves each path
  against `SCRIPTS`. Its docstring at `:22` records two exit codes: `0 no multi-node cycle, 1 cycles
  found in the gated scan`. Against the live tree it prints one `info:` line and
  `0 multi-node cycles among 163 agent.* modules` in 1.31s.
- `tools/check_procedure_mutations.py` resolves `check["file"]` against the module global `ROOT_DIR` at
  `:26`, and `main` at `:42` takes argv. Its docstring at `:14-15` records `0 every mutation was caught,
  1 a mutation survived or could not be applied, 2 usage or input error`. Its restore guarantee is at
  `:6` and the `finally` block at `:102-103`.
- Probe results (ephemeral probe script since deleted; every printed line and exit code is recorded below,
  fixture trees under a temporary root, module
  globals patched): a two-node cycle prints `cycle component: ['agent.a', 'agent.b']` with exit `1`;
  function-body imports and `if TYPE_CHECKING:` bodies print `0 multi-node cycles among 0 agent.*
  modules` with exit `0`; `try:` and non-`TYPE_CHECKING` `if:` bodies produce the same cycle line with
  exit `1`; a package `__init__.py` importing its own submodule prints
  `info: pre-existing package-internal cycle (composition edges): ['agent', 'agent.sub']` with exit `0`.
  For the mutations checker: a surviving mutation exits `1` with `mutation_survived:`, a missing target
  exits `1` with `missing_file:`, an ambiguous `old` exits `1` with `edit_not_applied: m (old text does
  not match uniquely)` and leaves the file untouched, a caught mutation exits `0` with `Every mutation
  check was caught.`, `--dry-run` mutates, prints `m: scripts/thing.py mutated, tests=[...]`, restores
  the file, and exits `0`, and the file is restored when `subprocess.run` itself raises.
- Two measured weaknesses of the mutations checker: a spec entry missing `file`, `edits`, or `tests`
  raises an uncaught KeyError (a traceback, no exit code) where
  `tools/check_procedure_mutations.py:14-15` documents exit `2` for `caught`, `survived`, and input
  errors; and the `caught` line at `tools/check_procedure_mutations.py:93` treats a pytest usage failure
  as a caught mutation — a nonexistent test path exits `4` and a run that collects nothing exits `5`,
  both printed as `caught` with exit `0`.
- Two measured deviations of the other checkers: `tools/check_docs_consistency.py` exits `1`, not `2`,
  when `--docs-dir` does not exist (`ERROR: docs directory not found: ...`) and when the domain
  subfolder holds no `*.md` (`ERROR: no *.md files in docs/23_agent/.`); and
  `tools/check_import_cycles.py` mis-resolves `from . import name`, whose AST node carries `module=None`,
  so `resolve_target` at `:70-78` returns the containing package: `agent/pkg/a.py` and `agent/pkg/b.py`
  importing each other that way produce the edges `agent.pkg.a -> agent.pkg` and
  `agent.pkg.b -> agent.pkg` and print `0 multi-node cycles among 4 agent.* modules` with exit `0`. The
  `module.endswith("__init__")` branch at `:73` is unreachable, because `module_name` at `:36-42` strips
  `__init__.py` from the module name, so `from . import a` in `agent/pkg/__init__.py` resolves to
  `agent`. The `from .b import y` form resolves correctly and its cycle is reported with exit `1`.
- Suite denominators at this HEAD: `uv run pytest tests/ --collect-only -q` reports `20786 tests
  collected`; `-m repo_scan` collects `42/20786` and passes (`42 passed, 20744 deselected` in 48.56s);
  the documented filter collects `20625/20786` (`161 deselected`) and runs `20624 passed, 1 skipped` in
  326.91s; `uv run pytest tests/tools -q` reports `3889 passed` in 136.39s and the filtered variant
  `3864 passed, 25 deselected` in 94.23s.
- The mirroring rule is written: `skills/python-test-and-fix/workflow.md:54` lists
  `tools/test_<module>.py # mirrors tools/<module>.py` and `:61` sends a new `tools/` module test to the
  mirrored path. `tools/TOOL_DESCRIPTIONS.md:103` records the status of `check_import_cycles.py` as
  "no test: read-only scan".

## Problem
Two checkers have no pin at all, and the registry states a scan semantics that measurement contradicts.

- `check_import_cycles.py` and `check_procedure_mutations.py` have no test reference, so a regression
  that turns either into a no-op — a wrong root pattern, a swallowed finding, a wrong exit code — is not
  caught by any test, and neither is run by a gate, hook, or CI step that could notice.
- `check_procedure_mutations.py` is the only thing that turns a procedure document's `Validation plan`
  mutation entries into a verdict, and two measured weaknesses make that verdict unreliable: a malformed
  spec entry produces a traceback instead of the documented exit `2`, and any non-zero pytest exit is
  read as a caught mutation, so a spec naming a test file that no longer exists reports success.
- `tools/TOOL_DESCRIPTIONS.md:211` omits any relative-import claim, while
  `tools/check_import_cycles.py:12` says "relative imports are resolved against their package"; measurement
  shows that claim holds only for the `from .b import y` form — the `from . import name` form resolves to the
  containing package and hides a package-internal cycle. `tools/TOOL_DESCRIPTIONS.md:103` claims "no
  test" for the same checker.
- Three checkers (`check_adr_authority.py`, `check_docs_consistency.py`, `check_procedures.py`) lack the
  companion filename while holding substantial pins under other names, which is the naming gap the Issue
  raises; measurement shows it is not a coverage gap.

## Reason for Change
The value of a checker is proportional to whether anything verifies it still reports what it claims.
The rest of the family is already held to that standard by same-named modules, and the two unreferenced
checkers are also the two no automated caller runs.

## Implementation Intent
Copy the family's existing shape rather than invent one: a module that builds a small temporary tree,
points the checker's root global at it, calls the checker's entry point, and pins the finding lines, the
exit codes, and the summary line — the shape `tests/tools/test_audit_plan_target_paths.py` uses for a
checker with no path argument and `tests/tools/test_check_db_separation.py` uses for a live-tree pin.
Where the checker starts a subprocess, stub it (`tests/tools/test_procedure_checks.py` already stubs
`run_checker` with a `FakeRunner`), so no test starts a nested `uv run pytest`. Pins that record a
measured deviation instead of a documented contract carry `@pytest.mark.characterization` and name their
follow-up Issue, and the fix belongs to that Issue, not to this Plan.

## Requirements
- `REQ-001`: Create `tests/tools/test_check_import_cycles.py` as the companion module for
  `tools/check_import_cycles.py`, pinning a clean fixture tree (exit `0` and the
  `0 multi-node cycles among 0 agent.* modules` summary) and a seeded two-node cycle (exit `1` and the
  `cycle component: ['agent.a', 'agent.b']` finding line), each built under a fixture `scripts/` root
  patched onto the checker's `SCRIPTS` global.
- `REQ-002`: In that module, pin the four scan semantics the checker's docstring states at
  `tools/check_import_cycles.py:10-17`: imports inside a function or class body produce no edge, `if
  TYPE_CHECKING:` bodies are excluded, `try:` and non-`TYPE_CHECKING` `if:` bodies are scanned, and
  package-composition edges are excluded from the gated scan and reported instead as the
  `info: pre-existing package-internal cycle (composition edges):` line.
- `REQ-003`: In that module, characterize the measured relative-import behavior: `from .b import y`
  resolves to the sibling module and its cycle is reported with exit `1`; `from . import b` resolves to
  the containing package and its package-internal cycle is not reported (exit `0`); `from . import a` in
  a package `__init__.py` resolves one package level too high. Mark each such def
  `@pytest.mark.characterization` and name its follow-up Issue in its docstring.
- `REQ-004`: Create `tests/tools/test_check_procedure_mutations.py` as the companion module for
  `tools/check_procedure_mutations.py`, pinning the caught path (exit `0`, the `<name>: caught (exit N)`
  line, and `Every mutation check was caught.`), the survived path (exit `1`, `mutation_survived:`), the
  unmatchable-edit path (exit `1`, `edit_not_applied: <name> (old text does not match uniquely)`), the
  missing-target path (exit `1`, `missing_file:`), and the three input-error paths that return exit `2`
  (`environment_error:` for a spec that is not a file, for unreadable JSON, and for a non-array or empty
  array) plus the argparse usage exit `2`.
- `REQ-005`: In that module, pin the restore guarantee the docstring states at
  `tools/check_procedure_mutations.py:6` in four states — after a caught check, after a survived check,
  after `--dry-run`, and when the test-runner call raises — and keep the module free of any write to the
  repository working tree by patching `ROOT_DIR` to the fixture root for every case and stubbing
  `subprocess.run` instead of starting a nested run.
- `REQ-006`: In that module, characterize the two exit-code weaknesses: a spec entry missing `file`,
  `edits`, or `tests` raising an uncaught `KeyError` instead of returning `2`, and a non-zero pytest exit
  that is not a test failure (exit `4` for a nonexistent path, `5` for a selection that collects nothing)
  being reported as `caught` with exit `0`. Mark each such def `@pytest.mark.characterization` and name
  its follow-up Issue in its docstring.
- `REQ-007`: Add one def to `tests/tools/test_check_import_cycles.py` marked `@pytest.mark.repo_scan`
  that runs `main()` with the checker's real `scripts/` root and pins exit `0`, the summary line
  `0 multi-node cycles among N agent.* modules` with `N` read from the printed line rather than a
  hand-copied constant, and that every other printed line starts with `info:`.
- `REQ-008`: Update `tools/TOOL_DESCRIPTIONS.md` in the same change: the `check_import_cycles.py` status
  cell at `:103` from "no test: read-only scan" to tested with the new module named, the
  `check_import_cycles.py` semantics row at `:211` with the measured `from . import name` behavior, and
  two rows in the exit-code deviation table at `:21-26` for `check_procedure_mutations.py` (a malformed
  spec entry raising instead of exiting `2`, a pytest usage failure read as `caught`) and
  `check_docs_consistency.py` (exit `1` for a missing `--docs-dir` and for a domain folder with no
  `*.md`).
- `REQ-009`: File the two follow-up Issues the characterization pins make visible — `procmut001` for the
  `tools/check_procedure_mutations.py` weaknesses and `impcyc001` for the
  `tools/check_import_cycles.py` relative-import resolution — generated with
  `tools/generate_workitem.py --kind issue`, filled from this Plan's measurements, recorded in Work Items
  Created, and kept out of this Plan's own changes.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_import_cycles.py` | Create: the companion module for `tools/check_import_cycles.py`, with fixture-tree pins for the clean run, the seeded cycle, the four scan semantics, the two relative-import forms, and one `repo_scan` live run. | No test file names `check_import_cycles` (`rg -c -F "check_import_cycles" tests/` reports nothing) while `tools/check_import_cycles.py:95` `main` prints a verdict no caller runs. | REQ-001, REQ-002, REQ-003, REQ-007; AC-1, AC-2, AC-3, AC-4, AC-6, AC-8 | `tools/check_import_cycles.py:33` `SCRIPTS`, `:36` `module_name`, `:70-78` `resolve_target`, `:95` `main`, `:22` documented exit codes (checked in Step 1, Step 5) | itself | Verified |
| `tests/tools/test_check_procedure_mutations.py` | Create: the companion module for `tools/check_procedure_mutations.py`, with fixture-root and subprocess-stub hooks, pins for the caught, survived, unmatchable, missing-target, and exit-2 paths, the four restore states, and the two characterization pins. | No test file names `check_procedure_mutations` (`rg -c -F "check_procedure_mutations" tests/` reports nothing) while `tools/check_procedure_mutations.py:93` `caught` decides the mutation verdict. | REQ-004, REQ-005, REQ-006; AC-1, AC-2, AC-4, AC-5, AC-8 | `tools/check_procedure_mutations.py:26` `ROOT_DIR`, `:42` `main`, `:73` `check["file"]`, `:93` `caught`, `:102-103` `finally` restore, `:14-15` documented exit codes (checked in Step 1, Step 5) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the `check_import_cycles.py` status cell, the `check_import_cycles.py` semantics row, and two exit-code deviation rows. | `tools/TOOL_DESCRIPTIONS.md:103` states "no test: read-only scan" and `:211` states relative-import resolution that measurement contradicts, so both claims become stale once the pins exist. | REQ-008; AC-7 | `tools/TOOL_DESCRIPTIONS.md:103` "no test: read-only scan", `:211` `check_import_cycles.py` row, `:21-26` deviation table (checked in Step 4) | `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_find_tool.py` | Verified |

### Direct route details
- `tests/tools/test_check_import_cycles.py`: location: a new module, defs in the order clean tree, seeded
  cycle, the four semantics pins, the three relative-import pins, one `repo_scan` live def; method: build
  a fixture tree under `tmp_path`, `monkeypatch.setattr(ci, "SCRIPTS", root)`, call `ci.main()` under
  `capsys`, and assert the exit code and the printed lines, with `@pytest.mark.characterization` on the
  `from . import name` pins and `@pytest.mark.repo_scan` on the live def; validation: `uv run pytest
  tests/tools/test_check_import_cycles.py -q`, then `uv run pytest tests/ -m repo_scan -q` and
  `uv run python tools/check_test_taxonomy.py`.
- `tests/tools/test_check_procedure_mutations.py`: location: a new module, defs in the order caught,
  survived, unmatchable edit, missing target, the three exit-2 input errors, the four restore states, the
  two characterization pins; method: write the spec JSON and the target file under `tmp_path`,
  `monkeypatch.setattr(mod, "ROOT_DIR", root)`, replace `mod.subprocess.run` with a stub returning a
  `CompletedProcess` of the chosen code or raising, call `mod.main([...])` under `capsys`, and assert the
  exit code, the finding lines, and the target file's restored text; validation: `uv run pytest
  tests/tools/test_check_procedure_mutations.py -q`, then `git status --porcelain` and
  `uv run python tools/check_test_taxonomy.py`.
- `tools/TOOL_DESCRIPTIONS.md`: location: the status cell of the `check_import_cycles.py` row in the
  overlap-group table at `:103`, the `check_import_cycles.py` row at `:211`, and two appended rows at the
  end of the deviation table that ends at `:26`; method: keep each row's existing column count, name the
  new test modules by full path in backticks, and state each deviation with its measured output text;
  validation: `uv run python tools/check_tool_descriptions_sync.py`, `uv run pytest
  tests/tools/test_check_tool_descriptions_sync.py tests/tools/test_find_tool.py -q`, and
  `uv run python tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_import_cycles.py` | The checker under test: `SCRIPTS` at `:33`, `module_name` at `:36`, `is_type_checking` at `:46`, `collect_edges` at `:50`, `resolve_target` at `:70`, `is_composition_edge` at `:81`, `main` at `:95`, and the exit codes at `:22`. | `REQ-001` to `REQ-003`, `REQ-007` |
| `tools/check_procedure_mutations.py` | The checker under test: `ROOT_DIR` at `:26`, `_apply` at `:29`, `main` at `:42`, the `check["file"]` read at `:73`, the `caught` decision at `:93`, and the `finally` restore at `:102-103`. | `REQ-004` to `REQ-006` |
| `tools/check_docs_consistency.py` | The third measured deviation (exit `1` for a missing `--docs-dir` and for an empty domain folder) is recorded only in the registry row; its composed `main` is already pinned elsewhere and must not be re-pinned here. | `REQ-008` |
| `tests/tools/test_check_db_separation.py` | The live-run shape the `repo_scan` def copies: `@pytest.mark.repo_scan` at `:31` on `test_live_repository_has_no_violations` at `:32`. | `REQ-007` |
| `tests/tools/test_audit_plan_target_paths.py` | The fixture shape for a checker with no path argument: `_plan` and `_touch` helpers at `:25-:35` and `monkeypatch.chdir(tmp_path)` at `:40`. | `REQ-001`, `REQ-004` |
| `tests/tools/test_procedure_checks.py` | The stub shape for a checker that starts a subprocess (`FakeRunner` replacing `run_checker`), and the existing coverage of `check_procedures.py` this Plan must not duplicate; its 12 `cp.main(` defs are pin idioms to copy. | `REQ-004`, `REQ-005` |
| `tests/tools/test_adr_authority.py` | The CLI pin idiom for a checker with hidden fixture overrides (`--model` at `:70`, `--adr-dir` at `:72`, `--config` at `:74` of the checker) and capsys output; its module docstring states that the live repository model is not re-validated there, which is why no new module is added for it. | `REQ-008` |
| `tests/tools/test_check_docs_consistency_checks.py` | Existing coverage of `check_docs_consistency.main` under `--docs-dir` fixtures, including the exit `1` pin at `:347`; read so `REQ-008` records the deviation without adding a duplicate pin. | `REQ-008` |
| `tools/check_test_taxonomy.py` | The marker rule the new defs must satisfy: `TAXONOMY_MARKERS` at `:77` covers `characterization` and `contract`, `CLASSIFIED_AREAS` at `:72` excludes `tests/tools`, and `contract-without-citation` at `:390` is why defect pins take `characterization`. | `REQ-003`, `REQ-006` |
| `tools/check_tool_descriptions_sync.py` | The gate that reads the registry: `_BACKTICKED_PY_RE` at `:36` matches a bare `` `name.py` `` as a tool name, which is why the new rows name the test modules by full path. | `REQ-008` |
| `tools/generate_workitem.py` | The generator for the two follow-up Issue skeletons (`--kind issue`, `--id`, `--title`), which never invents field content. | `REQ-009` |
| `pyproject.toml` | `repo_scan` is registered at `:150` and the filter is documented at `:148-151`; this Plan reads both and changes neither. | `REQ-007` |
| `rules/toolchain.md` | The marker boundary the live def follows is stated in the section 6 note at `:120`, and the filtered command this Plan measures is at `:98`; the frozen `taudit001` and `taudit003` Plans own those lines, so this Plan reads and does not edit them. | `REQ-007`, Dependencies |
| `tools/_validation_gate_defs.py` | `name="check_docs_consistency"` at `:169` and `name="check_adr_authority"` at `:608` establish that neither target checker is a gate, which is why the pins are the only enforcement they get. | `REQ-001`, `REQ-004` |
| `docs/00_index.md` | `:137` maps the `tools/` scripts overview task to `tools/TOOL_DESCRIPTIONS.md`, which is why no `docs/*.md` file needs updating. | `REQ-008` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-004`): `for t in tools/check_*.py; do n=tests/tools/test_$(basename "$t" .py).py;
  [ -f "$n" ] || rg -q -F "$(basename "$t")" tests/tools || echo "$t"; done` prints nothing, and the two
  new files exist at the mirrored paths.
- `AC-2` (`REQ-001`, `REQ-004`): `rg -c "== 0$" tests/tools/test_check_import_cycles.py` and
  `rg -c "== 1$" tests/tools/test_check_import_cycles.py` are non-zero and `rg -c "== 2$"
  tests/tools/test_check_import_cycles.py` is zero, matching the two codes documented at
  `tools/check_import_cycles.py:22`; for `tests/tools/test_check_procedure_mutations.py` all three
  counts are non-zero, matching `tools/check_procedure_mutations.py:14-15`.
- `AC-3` (`REQ-002`, `REQ-007`): `tests/tools/test_check_import_cycles.py` holds one def per semantics
  named in `REQ-002` plus the live def, each with an assertion on the printed lines and on the exit code,
  and none of them asserts a hand-copied module count.
- `AC-4` (`REQ-003`, `REQ-006`): `rg -c "pytest.mark.characterization"` is non-zero in each new module,
  every characterization def's docstring names its follow-up Issue path, and
  `uv run python tools/check_test_taxonomy.py` reports `test taxonomy: no findings`.
- `AC-5` (`REQ-005`): `rg -c "uv run pytest" tests/tools/test_check_procedure_mutations.py` is zero, the
  module patches `ROOT_DIR` in every def that mutates a file, and after `uv run pytest
  tests/tools/test_check_procedure_mutations.py -q` the commands `git status --porcelain` and
  `git diff --stat` print nothing.
- `AC-6` (`REQ-007`): `uv run pytest tests/ -m repo_scan --collect-only -q` reports one more collected def
  than the same command run before the change, and `uv run pytest tests/ -m repo_scan -q` passes.
- `AC-7` (`REQ-008`): `rg -n "no test: read-only scan" tools/TOOL_DESCRIPTIONS.md` no longer names
  `check_import_cycles.py`, the deviation table names both `check_procedure_mutations.py` and
  `check_docs_consistency.py`, the `check_import_cycles.py` row at `:211` states the measured
  `from . import name` behavior, and `uv run python tools/check_tool_descriptions_sync.py` reports
  `No issues found.`
- `AC-8` (`REQ-001` to `REQ-006`): each pin fails under a temporary local mutation of the checker branch
  it pins — a branch of `resolve_target`, `is_composition_edge`, the `is_type_checking` test, `collect_edges`,
  `_apply`, or the `caught` line — with the mutation reverted by `git checkout -- tools/<checker>.py` before
  the commit and never committed.
- `AC-9` (`REQ-009`): two Issue files under `issues/` named `procmut001` and `impcyc001` exist, each
  passing `uv run python tools/check_workitem_structure.py --file`, and both are recorded in Work Items
  Created.
- `AC-10` (`REQ-001` to `REQ-008`): `uv run pytest tests/tools -q`, the filtered full suite named in the
  Validation plan, `uv run pytest tests/ -m repo_scan -q`, `uv run python tools/check_conftest_integrity.py`,
  `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/run_validation_gates.py` report no
  failure and no finding beyond the baseline recorded in the Validation plan.

## Tests
- `REQ-001`: a clean tree giving exit `0` with the summary line; a seeded `agent.a` / `agent.b` cycle
  giving exit `1` with `cycle component: ['agent.a', 'agent.b']`; a one-way edge giving exit `0`.
- `REQ-002`: an import inside a function body and inside a class body (no edge); an `if TYPE_CHECKING:`
  pair (no edge); a `try:` body and a non-`TYPE_CHECKING` `if:` body pair (edge, exit `1`); a package
  `__init__.py` importing its own submodule (exit `0` and the `info:` line).
- `REQ-003`: `from .b import y` in two submodules (exit `1`, `cycle component: ['agent.pkg.a',
  'agent.pkg.b']`); `from . import b` in the same pair (exit `0`, no cycle line); `from . import a` in a
  package `__init__.py` (the printed edge names the parent package, not the submodule).
- `REQ-004`: caught (stub exit `1`) → `0` with the `caught (exit 1)` line and
  `Every mutation check was caught.`; survived (stub exit `0`) → `1` with `mutation_survived:`; ambiguous
  `old` → `1` with `edit_not_applied:` and the target file unchanged; missing target → `1` with
  `missing_file:`; spec that is not a file, unreadable JSON, and a non-array or empty array → `2` with the
  matching `environment_error:` line on stderr; `main([])` → `SystemExit` with code `2`.
- `REQ-005`: the target file's text is unchanged after a caught check, a survived check, a `--dry-run`
  (which mutates and prints `<name>: <file> mutated, tests=[...]` first), and a raising runner.
- `REQ-006`: a spec entry without `file`, without `edits`, and without `tests` each raising `KeyError`;
  a stub returning the pytest usage codes `4` and `5` being reported as `caught` with checker exit `0`.
- `REQ-007`: the live `scripts/` run exits `0`, prints the `0 multi-node cycles among N agent.* modules`
  summary, and every other line starts with `info:`; the module count is parsed from the line.
- `REQ-008`, `REQ-009`: no new test file; validation is the registry and work-item gate commands in `AC-7`
  and `AC-9`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` is the only documentation surface this Plan changes, driven by `REQ-008`: the
status cell at `:103`, the semantics row at `:211`, and the exit-code deviation table at `:21-26`. No
`docs/*.md` file is required: `docs/00_index.md:137` maps the `tools/` scripts overview task to
`tools/TOOL_DESCRIPTIONS.md` itself, and no `docs/` document describes the two target checkers.
`docs/test_audit_report.md` records the audit pass that raised this Issue and stays as recorded history.

## Assumptions
- The Issue's open question is answered by the recommended option, adopted as a Design decision: the three
  indirectly covered checkers do not get companion modules; only the two unreferenced ones do.
- The new live def is wanted: `tools/check_import_cycles.py` is a whole-tree checker run whose cost is
  1.31s, which is the boundary the frozen taudit001 Plan describes at `rules/toolchain.md:120`, so the
  def takes `repo_scan` rather than running in the filtered suite.
- Pins record behavior at HEAD 10ae7d19cec1b2b408f9cbd5baf6b7e5378379d8. Where measured behavior differs from
  a written claim, the pin follows the measurement and the claim is corrected in the same change.
- Selection counts are re-derived in Phase 1 of implementation: the suite total moves under upstream
  commits, so `AC-6` states a delta rather than an absolute number.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the two `tools/check_procedure_mutations.py` weaknesses (uncaught `KeyError` on a malformed spec entry; a pytest usage failure reported as `caught`) and the `tools/check_import_cycles.py` relative-import mis-resolution are defects to fix or intended behavior. | No issue, ADR, or test records an intended decision for either behavior; the docstrings at `tools/check_procedure_mutations.py:14-15` and `tools/check_import_cycles.py:12` contradict the measurements. | Adopted: characterize with pins, file `procmut001` and `impcyc001` (`REQ-009`), and let the owner decide the fix there. This Plan changes no checker logic. | False |
| UNK-02 | Whether a `repo_scan` pin that runs a whole-tree checker against the live repository should assert the live module count it finds. | Nothing in the repo pins such a count today, and the live count moves with every `scripts/` commit. | Adopted: parse the count from the printed summary and assert its shape, not its value (`REQ-007`, `AC-3`); record the value measured at HEAD in the change summary as evidence. | False |
| UNK-03 | Whether `tools/check_docs_consistency.py`'s missing-directory exit `1` needs a pin, given that its composed `main` is already pinned under `--docs-dir` fixtures. | `tests/tools/test_check_docs_consistency_checks.py` pins exit `1` for a finding at `:347` but no def targets the missing-directory branch. | Adopted: record the deviation in the registry only (`REQ-008`); adding a pin there would edit a module this Plan lists as out of scope, and the deviation table already carries three rows of the same shape with no pin. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_check_import_cycles.py` | Create | Low: one new test module; the checker it pins is imported by no module and run by no gate, hook, or CI step. | 0 (new file); the checker it pins has 1 commit in the window | High (100% single author) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/tools/test_check_procedure_mutations.py` | Create | Low: one new test module; the checker it pins is invoked only by hand from a procedure cycle. | 0 (new file); the checker it pins has 1 commit in the window | High (100% single author) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium: it is `tools/`'s own inventory doc, read by `tools/check_tool_descriptions_sync.py`, `tools/find_tool.py`, and every triage Plan. | 150 | High (99% single author, 2 name spellings) | not applicable: `deploy/deploy.sh` copies no registry file |

## Design
- Companion-vs-existing-coverage decision (the Issue's open question, `UNK-01` of the Issue). Alternatives:
  (a) create companion modules for all five missing names, (b) create them only for the two checkers no test
  names, (c) rename the existing modules to the mirrored names. Chosen: (b). Measurement:
  `check_adr_authority` is pinned by 945 lines in 2 modules and its `main()` CLI is pinned through
  `--model`/`--adr-dir`/`--config` overrides with capsys text and JSON output; `check_docs_consistency` by
  1259 lines in 5 modules including `cdc.main(["--domain", ...])` runs under fixture roots; `check_procedures`
  by 304 lines that stub `run_checker` and pin every exit code. (a) would re-pin what those modules already
  pin and (c) would rewrite 2504 lines of passing tests for a naming rule. The naming gap is closed by the
  named-test alternative in `AC-1` instead.
- Fixture hooks per checker. `tools/check_import_cycles.py` has no path argument, so the test patches the
  module global `SCRIPTS` (`:33`) with `monkeypatch.setattr` and `module_name` (`:36`) resolves the fixture
  paths against it at call time; `tools/check_procedure_mutations.py` resolves `check["file"]` and the
  subprocess `cwd` against `ROOT_DIR` (`:26`), so the test patches that instead. Patching a module global is
  the only hook available and it is restored by the fixture, which is also what keeps every case off the
  repository working tree — the mutations checker writes the file it mutates, so an unpatched run would edit
  a real file.
- Subprocess stub, not a nested run. `main` calls `subprocess.run(["uv", "run", "pytest", ...])` at `:87-92`.
  The test replaces `mod.subprocess.run` with a stub that returns a `CompletedProcess` carrying the code the
  case needs (`0` survived, `1` caught, `4` and `5` for the characterization pins) or raises, exactly as
  `tests/tools/test_procedure_checks.py` replaces `run_checker` with a `FakeRunner`. A real nested
  `uv run pytest` would make the module's cost depend on the suite and would re-enter the conftest guards.
- Marker design. Defect pins take `@pytest.mark.characterization`, which is the taxonomy kind for
  "observed behavior with no requirement source" (`tools/check_test_taxonomy.py:7-8`), and `tests/tools` is
  outside `CLASSIFIED_AREAS` (`:72`), so a marker there is permitted and needs no requirement citation; the
  citation the def carries instead is its follow-up Issue path. Per the boundary the frozen taudit001
  Plan states at `rules/toolchain.md:120`, the live def takes `repo_scan`. Both markers go on the
  individual def, never as a module `pytestmark`, matching that Plan's placement rule.
- Registry placement. The exit-code deviation table at `:21-26` is where a code that differs from the
  convention is recorded, and it already holds four rows of exactly that shape, so the two exit-code
  deviations go there with their measured output text. The `from . import name` mis-resolution is a scan
  semantics, not an exit code, so it goes in the `check_import_cycles.py` inventory row at `:211`, which
  already states the scan's exclusions. New test modules are named with their full path in backticks:
  `tools/check_tool_descriptions_sync.py:36` matches a bare `` `test_x.py` `` as a tool name and would report
  it as a stale inventory entry.
- Live-pin assertion design. The def runs `ci.main()` with the real `SCRIPTS`, asserts exit `0`, parses `N`
  out of `0 multi-node cycles among N agent.* modules` and asserts only that `N` is positive, and asserts
  every other printed line starts with `info:`. The value at HEAD (`163`) and the one `info:` line naming
  `agent.workflow`, `agent.workflow.state_store`, and `agent.workflow.workflow_engine` go in the change
  summary as evidence, not in an assertion (`UNK-02`).
- Consumer scan: not triggered. No symbol, column, table, shared constant, public API, or mocked method
  changes, and nothing is removed or renamed. Measured for the record: `rg -l
  "check_import_cycles|check_procedure_mutations"` outside `tests/`, `plans/`, `issues/`, and
  `implementations/` names only the two checker files and `tools/TOOL_DESCRIPTIONS.md` — `not affected:
  production imports unchanged`. The one written claim whose consumers matter is the registry text, handled
  by `REQ-008` in the same change.
- Predictable fallout check:
  - Module size: `not affected`. The `tools/check_module_size.py` gate covers `scripts/` and `tools/`, and
    the two new files are under `tests/`; `tools/check_import_cycles.py` (4420 B) and
    `tools/check_procedure_mutations.py` (3859 B) are not edited.
  - Skill size: `not affected`. `uv run python tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md`
    reports `tools/TOOL_DESCRIPTIONS.md: not covered by the size gate`, and no `rules/`, `skills/`,
    `prompts/`, `templates/`, or `routing.md` file gains text.
  - Pinned counts: `not affected`. No test asserts a registry row count or the size of the deviation table;
    `tests/tools/test_find_tool.py` reads a synthetic `TOOL_DESCRIPTIONS.md` it writes under `tmp_path` at
    `:40-44`, and `tests/tools/test_check_tool_descriptions_sync.py` compares names, not counts. The suite
    totals this Plan cites move with upstream commits, which is why `AC-6` is a delta.
  - Tool inventory: `not affected`. No `tools/*.py` is added, removed, or renamed, so
    `tools/check_tool_descriptions_sync.py`'s name cross-check and naming-convention check are unchanged
    apart from the registry text this Plan edits.
  - Generated blocks: `not affected`. Nothing under a generated-reference documentation domain changes.
- Mutation check policy (`AC-8`): each pin is verified against a temporary local mutation of the checker line
  it pins (`resolve_target`, `is_composition_edge`, `is_type_checking`, `collect_edges`, `_apply`, the
  `caught` line), reverted with `git checkout -- tools/check_import_cycles.py` or
  `git checkout -- tools/check_procedure_mutations.py` before any commit. A pin that cannot be made to fail is
  a weak pin and is reported as a finding, not relaxed.
- Follow-up Issue placement: the two Issue files are generated in Phase 6 and recorded in Work Items
  Created, not added as target rows, following the `taudit001` Plan's Phase 9 precedent; a Plan that filed
  its own follow-ups as rows would exceed the direct-route row limit and couple the fixes to this Plan's
  scope, which `REQ-009` and Out-of-Scope exclude.

## Implementation steps
1. **Phase 1: Preparation — checker and coverage inventory**
   - [x] Read `tools/check_import_cycles.py` and `tools/check_procedure_mutations.py` in full, and list the
      branch each pin must cover with its line citation (`REQ-001`, `REQ-004`).
   - [x] Re-run the companion-gap command and the four reference coverage modules named in Reference Files,
      and record what is already pinned so the new defs do not restate it (`REQ-001`, `REQ-004`;
      `tests/tools/test_adr_authority.py`, `tests/tools/test_check_docs_consistency_checks.py`,
      `tests/tools/test_procedure_checks.py`).
   - [x] Re-run the probe measurements in Background against the then-current HEAD and record any line
      citation that moved (`REQ-001` to `REQ-007`).
2. **Phase 2: Companion module for the import-cycle checker**
   - [x] Create `tests/tools/test_check_import_cycles.py` with the fixture-root helper that patches
      `SCRIPTS`, the clean-tree and seeded-cycle defs, and the four semantics pins (`REQ-001`, `REQ-002`;
      `AC-1` to `AC-3`).
   - [x] Add the three relative-import characterization defs to `tests/tools/test_check_import_cycles.py`,
      each marked `@pytest.mark.characterization` with its follow-up Issue path in the docstring (`REQ-003`;
      `AC-4`).
   - [x] Add the `@pytest.mark.repo_scan` live def to `tests/tools/test_check_import_cycles.py` in the shape
      `tests/tools/test_check_db_separation.py:31-32` uses, parsing `N` from the summary line (`REQ-007`;
      `AC-3`, `AC-6`).
3. **Phase 3: Companion module for the mutation checker**
   - [x] Create `tests/tools/test_check_procedure_mutations.py` with the spec-and-target fixture that patches
      `ROOT_DIR`, the `subprocess.run` stub, and the caught, survived, unmatchable, missing-target, and
      exit-2 defs (`REQ-004`; `AC-1`, `AC-2`).
   - [x] Add the four restore-state defs and the two characterization defs to
      `tests/tools/test_check_procedure_mutations.py`, the latter marked
      `@pytest.mark.characterization` with their follow-up Issue paths (`REQ-005`, `REQ-006`; `AC-4`, `AC-5`).
4. **Phase 4: Registry update**
   - [x] Update `tools/TOOL_DESCRIPTIONS.md`: the status cell at `:103`, the semantics row at `:211`, and the
      two deviation rows in the table that ends at `:26`, naming the new modules by full path in backticks
      (`REQ-008`; `AC-7`).
5. **Phase 5: Verification and gate run**
   - [x] Run the mutation check for every new pin against the checker line it pins, revert each mutation with
      the `git checkout --` command named in Design, and record which pin failed under which mutation (`AC-8`).
   - [x] Run `uv run pytest tests/tools/test_check_import_cycles.py tests/tools/test_check_procedure_mutations.py -q`,
      `uv run pytest tests/tools -q`, `uv run pytest tests/ -m repo_scan -q`, and `git status --porcelain`, and
      confirm the counts in `AC-1` to `AC-6` and an empty working tree (`AC-5`).
   - [x] Run the static gates `uv run python tools/check_tool_descriptions_sync.py`,
      `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_conftest_integrity.py`, and the
      registry-reading test modules named in the Validation plan, and confirm no finding (`AC-7`, `AC-10`).
   - [x] Run the deployment and script gate check `uv run python tools/run_validation_gates.py` (no `deploy/`,
      script, config, or schema file changes, so the deployment row is N/A), then the filtered full suite named
      in the Validation plan, and confirm no failure beyond the recorded baseline (`AC-10`).
6. **Phase 6: Follow-up Issues**
   - [x] Generate `procmut001` and `impcyc001` with `uv run python tools/generate_workitem.py --kind issue`,
      fill each from this Plan's Problem and Design measurements, and confirm each passes
      `uv run python tools/check_workitem_structure.py --file` (`REQ-009`; `AC-9`).
   - [x] Record both Issue paths, the measured live-checker output, and the before-and-after `repo_scan`
      counts in this Plan's change summary (`REQ-007`, `REQ-009`).

### Release units
**Unit**: registry claim coherence | **Phases**: 2, 3, 4 | **Reason**: the status cell at `tools/TOOL_DESCRIPTIONS.md:103` and the deviation rows are only true once both companion modules exist, and no gate compares that text against the test tree, so a registry-only landing would assert a test home that does not exist.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/tools/test_check_import_cycles.py` | Unit | `uv run pytest tests/tools/test_check_import_cycles.py -q` | every def passes; the exit-code counts match `AC-2` | File does not exist at HEAD 10ae7d19cec1b2b408f9cbd5baf6b7e5378379d8; the checker itself runs in 1.31s and prints `0 multi-node cycles among 163 agent.* modules` plus one `info:` line |
| `tests/tools/test_check_procedure_mutations.py` | Unit | `uv run pytest tests/tools/test_check_procedure_mutations.py -q` | every def passes; the target file is restored in every case and nothing outside `tests/` changes | File does not exist at HEAD; probe exit codes and finding texts recorded in Background (the probe script itself was ephemeral and is deleted) |
| `tests/tools/` | Unit regression | `uv run pytest tests/tools -q` | no new failure | `3889 passed` in 136.39s at HEAD; the filtered variant reports `3864 passed, 25 deselected` in 94.23s |
| marked selection | Selection | `uv run pytest tests/ -m repo_scan -q` | one more def collected than before the change, and the run passes | `42 passed, 20744 deselected` in 48.56s at HEAD (`-m repo_scan --collect-only -q` reports `42/20786`) |
| checker branches | Mutation check (local, reverted) | edit `resolve_target`, `is_composition_edge`, `is_type_checking`, `collect_edges`, `_apply`, or the `caught` line, re-run the new module, then `git checkout -- tools/check_import_cycles.py` or `git checkout -- tools/check_procedure_mutations.py` | the pin covering the mutated branch fails; every other pin passes | Not run at plan time: applied in Phase 5 |
| registry and taxonomy gates | Static gate | `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_conftest_integrity.py`; `uv run pytest tests/tools/test_check_tool_descriptions_sync.py tests/tools/test_find_tool.py -q` | `No issues found.`; `test taxonomy: no findings`; `No findings.`; both test modules pass | all clean at HEAD: sync `No issues found.`, taxonomy `test taxonomy: no findings`, conftest `No findings.` |
| full suite | Regression | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` | no new failure | selection at HEAD collects `20625/20786 tests collected (161 deselected)`; the same selection ran `20624 passed, 1 skipped` in 326.91s at HEAD (`-p no:randomly` added) |
| diff coverage | Coverage gate | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | skipped: this Plan changes no `scripts/` Python file | Not run at plan time: `rules/toolchain.md` section 7 skips `--cov` and `diff-cover` when no `scripts/` file changed |

## Risks
- **Risk**: a characterization pin freezes a defect and a later reader takes it as intended behavior →
  **Mitigation**: every such def carries `@pytest.mark.characterization`, names its follow-up Issue in its
  docstring, and `REQ-009` files that Issue in the same cycle; `UNK-01` records that the fix needs an owner
  decision.
- **Risk**: the mutations checker writes to the file it mutates, so an unpatched def could edit a real
  repository file → **Mitigation**: `ROOT_DIR` is patched in every def that mutates, `AC-5` asserts an empty
  `git status --porcelain` after the module runs, and no def calls `uv run pytest` (`tools/check_procedure_mutations.py:87-92`
  is stubbed).
- **Risk**: a live-tree pin makes the filtered suite depend on `scripts/` growth → **Mitigation**: the live def
  is marked `repo_scan` and deselected by both documented runs (`rules/toolchain.md:98`), and it asserts the
  shape of the summary line rather than the module count (`UNK-02`).
- **Risk**: the registry edit is not verified by any gate, so a wrong claim could land with the pins →
  **Mitigation**: the Release unit binds Phases 2, 3, and 4 into one landing, and `AC-7` re-reads the three
  edited cells after the change.
- **Risk**: the suite denominator moves under upstream commits between this freeze and implementation →
  **Mitigation**: Phase 1 re-derives every citation and count at the then-current HEAD, and `AC-6` states the
  `repo_scan` delta rather than an absolute count.

## Execution Status

### Verification Record
Adversarial verification pass at `3a32eb083` (2026-12-25), one day after freeze:

- Companion gap re-measured: `ls tools/check_*.py | wc -l` reports 45 checkers; the same-named-companion loop
  names the same five (`check_adr_authority.py`, `check_docs_consistency.py`, `check_import_cycles.py`,
  `check_procedure_mutations.py`, `check_procedures.py`); `rg -c -F` for both target checker names under
  `tests/` reports nothing. Both target test modules do not exist.
- Every checker citation re-checked and exact: `check_import_cycles.py` `:10-12` docstring semantics, `:22`
  exit codes, `:33` `SCRIPTS`, `:36` `module_name`, `:70-78` `resolve_target` (the `endswith("__init__")`
  branch at `:73`), `:95` `main`; `check_procedure_mutations.py` `:6` restore guarantee, `:14-15` exit codes,
  `:26` `ROOT_DIR`, `:29` `_apply`, `:42` `main`, `:73` `check["file"]`, `:87-92` `subprocess.run`, `:93`
  `caught`, `:102-103` `finally`.
- Live checker run reproduces the plan-time measurement: one `info:` line naming `agent.workflow`,
  `agent.workflow.state_store`, `agent.workflow.workflow_engine`, then `0 multi-node cycles among 163
  agent.* modules` in 1.33s.
- Registry citations: `tools/TOOL_DESCRIPTIONS.md:103` still reads "no test: read-only scan"; the deviation
  table still spans `:21-26` with four rows; `:211` is the `check_import_cycles.py` inventory row. One claim
  corrected in Problem: `:211` does not state relative-import resolution — that claim lives only in the
  checker docstring at `:12`; the registry row omits it. REQ-008's action (update the `:211` row with the
  measured `from . import name` behavior) is unchanged.
- Reference idioms re-checked: `test_check_db_separation.py:31-32`, `test_audit_plan_target_paths.py:25-35`
  helpers and `:40` chdir, `FakeRunner` at `test_procedure_checks.py:30`, the exit-1 pin at
  `test_check_docs_consistency_checks.py:347`, `check_tool_descriptions_sync.py:36`, `workflow.md:54`/`:61`,
  gate names at `_validation_gate_defs.py:169`/`:608`, `ci.yml:43`, `docs/00_index.md:137` — all exact.
  Two citation shifts corrected inline: `CLASSIFIED_AREAS` moved `:71` to `:72`, and the `repo_scan` marker
  comment in `pyproject.toml` moved `:149` to `:150`.
- Suite denominators at plan time (20786 total) are historical; current re-measurement at `3a32eb083` is 20664
  total, `42/20664` marked, `161` deselected under the documented filter. `AC-6` states a delta by design, so
  no count in the Plan body needs updating.
- Direct route confirmed: `**Implementation route**: direct` with `### Direct route details` for all three
  target rows; `check_workitem_structure.py --file` direct-route finding is re-checked at D1 entry.

No blocking factors found. The plan remains valid as frozen, with the corrections above.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: checker and coverage inventory | Completed | 20261225-124549 | 20261225-124549 | Inventory and citations re-verified at 3a32eb083 in the Verification Record; companion gap and live checker run reproduced; no citation moved |
| 2 | Phase 2: create `tests/tools/test_check_import_cycles.py` | Completed | 20261225-124715 | 20261225-124715 | Files: tests/tools/test_check_import_cycles.py 10 defs; module 10 passed; exit-code counts 7/5/0 per AC-2; 3 characterization + 1 repo_scan; Files: tests/tools/test_check_import_cycles.py |
| 3 | Phase 3: create `tests/tools/test_check_procedure_mutations.py` | Completed | 20261225-125025 | 20261225-125025 | Files: tests/tools/test_check_procedure_mutations.py 18 defs incl. parametrize; module 18 passed; exit-code counts 4/4/4 per AC-2; no 'uv run pytest' literal; working tree untouched by the module run |
| 4 | Phase 4: update `tools/TOOL_DESCRIPTIONS.md` | Completed | 20261225-125025 | 20261225-125025 | Status cell, semantics row, two deviation rows; sync gate 'No issues found.', registry test modules 24 passed, size gate not covered |
| 5 | Phase 5: mutation check, gates, runs | Completed | 20261225-125025 | 20261225-130255 | Mutation check + gates + suite runs Mutation check: M1 resolve_target->test_from_sibling_import_form failed; M2 is_composition_edge->3 failed incl. live def; M3 is_type_checking->test_try_and_plain_if_bodies failed; M4 collect_edges->test_try_and_plain_if_bodies failed; M5 _apply->9 failed incl. KeyError[tests]; M6 caught->2 failed incl. usage_failure[5]; all checkers restored (empty diff). Runs: modules 10+18 passed; tests/tools 3917 passed (baseline 3889 +28); repo_scan 80 passed (79+1 per AC-6); filtered full suite 10 failed = recorded baseline (7 tests/deploy + 3 test_tool_runner), 20482 passed, 1 skipped. Gates: run_validation_gates fast = all Pass except check_test_taxonomy --changed Fail on the 3 pre-existing unclassified tests/agent modules (full scan triggered by staged pyproject.toml; unchanged files; covered by issues/20261225-123350_taxyrule001); taxonomy --changed on new modules = no findings; conftest No findings; sync No issues found |
| 6 | Phase 6: file `procmut001` and `impcyc001` | Completed | 20261225-130255 | 20261225-130255 | issues/20261225-124541_procmut001_check-procedure-mutations-exit.md and issues/20261225-124541_impcyc001_check-import-cycles-relative.md generated, filled from Problem/Design measurements, check_workitem_structure --file both 'No findings.'; recorded in Work Items Created; live checker output in Verification Record (one info line + '0 multi-node cycles among 163 agent.* modules'); repo_scan counts before/after: 79 -> 80 defs (AC-6 delta +1) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| issues/20261225-124541_procmut001_check-procedure-mutations-exit.md | 6 | Issue | Pending | — | — |
| issues/20261225-124541_impcyc001_check-import-cycles-relative.md | 6 | Issue | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111444_toolcheck001_checker-companion-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-182309
- **Evidence revision**: 10ae7d19cec1b2b408f9cbd5baf6b7e5378379d8
- **Related target files**: `tests/tools/test_check_import_cycles.py`, `tests/tools/test_check_procedure_mutations.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (first bullet); `tools/check_import_cycles.py`:95-113 | `tests/tools/test_check_import_cycles.py` | 1, 2 | AC-1, AC-2, AC-3, AC-10 | `tests/tools/test_check_import_cycles.py` | Explicit in issue |
| REQ-002 | Required Changes (second bullet); `tools/check_import_cycles.py`:10-17 | `tests/tools/test_check_import_cycles.py` | 2 | AC-3, AC-8, AC-10 | `tests/tools/test_check_import_cycles.py` | Confirmed by repository evidence |
| REQ-003 | Problem (third bullet); Required Changes (second bullet) | `tests/tools/test_check_import_cycles.py` | 2 | AC-3, AC-4, AC-8 | `tests/tools/test_check_import_cycles.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (first bullet); `tools/check_procedure_mutations.py`:14-15 | `tests/tools/test_check_procedure_mutations.py` | 1, 3 | AC-1, AC-2, AC-8, AC-10 | `tests/tools/test_check_procedure_mutations.py` | Explicit in issue |
| REQ-005 | Constraints (second bullet); `tools/check_procedure_mutations.py`:102-103 | `tests/tools/test_check_procedure_mutations.py` | 3 | AC-5, AC-8 | `tests/tools/test_check_procedure_mutations.py` | Confirmed by repository evidence |
| REQ-006 | Problem (second bullet); Required Changes (fifth bullet) | `tests/tools/test_check_procedure_mutations.py` | 3 | AC-4, AC-8, AC-9 | `tests/tools/test_check_procedure_mutations.py` | Confirmed by repository evidence |
| REQ-007 | Testing Expectations (second bullet); Constraints (third bullet) | `tests/tools/test_check_import_cycles.py` | 2 | AC-3, AC-6, AC-10 | `tests/tools/test_check_import_cycles.py` | Explicit in issue |
| REQ-008 | Required Changes (third bullet); Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 4 | AC-7, AC-10 | `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_find_tool.py` | Explicit in issue |
| REQ-009 | Required Changes (fifth bullet); Unresolved Questions | `tests/tools/test_check_procedure_mutations.py` | 6 | AC-9 | `uv run python tools/check_workitem_structure.py --file issues/<generated>.md` | Explicit in issue |
