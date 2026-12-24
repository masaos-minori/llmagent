# Two repository checkers are exercised by no test and five have no companion test file

## Priority
Medium

## Summary
Give the untested `tools/check_*.py` checkers a test home, starting with the two whose names no test
file mentions at all.

## Background
Counts measured at HEAD `10ae7d19c`. The repository ships 45 `tools/check_*.py` checkers
(`ls tools/check_*.py | wc -l` → 45). Five of the 45 have no same-named companion test file
(`for t in tools/check_*.py; do n=tests/tools/test_$(basename "$t" .py).py; [ -f "$n" ] || echo "$t";
done`): `check_adr_authority.py`, `check_docs_consistency.py`, `check_import_cycles.py`,
`check_procedure_mutations.py`, `check_procedures.py`. Two of the five are named by no test file at
all: `rg -c -F "check_import_cycles" tests/` and `rg -c -F "check_procedure_mutations" tests/` both
report nothing. The other three are named by differently-shaped modules: `check_adr_authority` appears
in `tests/tools/test_adr_authority.py` (2) and `tests/tools/test_tool_report_output.py` (1),
`check_docs_consistency` in `tests/tools/test_check_docs_consistency_checks.py` (3),
`tests/tools/test_check_docs_consistency_port.py` (2), `tests/tools/test_check_command_contracts.py`
(2), `tests/tools/test_check_agent_docs_consistency.py` (1) and
`tests/tools/test_removed_memory_surface_scan.py` (1), and `check_procedures` in
`tests/tools/test_procedure_checks.py` (2). Their gap is therefore the missing companion file, not
missing exercise.

The mirroring rule is written: `skills/python-test-and-fix/workflow.md` Test structure lists
`tools/test_<module>.py # mirrors tools/<module>.py` (`:54`) and states that a new test for a `tools/`
module goes at the mirrored path (`:61`). Family context: 18 public tools under `tools/` have no
same-named companion module, and the tool registry records the test status of the ones it triages —
`tools/TOOL_DESCRIPTIONS.md:103` lists `check_import_cycles.py` with "no test: read-only scan".

## Problem
Enforcement is uneven, and the two unreferenced checkers have no pin even for their happy path.

- Only two of the five are automated gates. `check_docs_consistency` is a gate definition
  (`tools/_validation_gate_defs.py:169`) and runs in eight `*-docs-consistency.yml` workflows;
  `check_adr_authority` is a gate definition (`tools/_validation_gate_defs.py:608`) and runs at
  `.github/workflows/ci.yml:43`. `check_import_cycles.py`, `check_procedure_mutations.py`, and
  `check_procedures.py` appear in no gate definition, no `.pre-commit-config.yaml` hook, and no CI
  step.
- `check_import_cycles.py` is not the enforcement of the import-layer contract that `skills/DESIGN.md`
  states as an architectural rule: that contract fails `lint-imports` (`skills/DESIGN.md:117`, and
  `uv run lint-imports` reports `Contracts: 10 kept, 0 broken` at HEAD). The checker is an
  auxiliary `scripts/`-only module-level scan (`SCRIPTS` at `tools/check_import_cycles.py:33`,
  `main` at `:95-113`) whose exit code nothing currently runs.
- `check_procedure_mutations.py` guards the procedure-document mutation rule, and its pass/fail
  signal is the only thing a mutation check produces. Two measured weaknesses make that signal
  unreliable (`/tmp/opencode/toolcheck001_probe.py`, fixture trees under a temporary root):
  - a spec entry missing `file`, `edits`, or `tests` raises an uncaught `KeyError` (traceback, no
    exit code), where `tools/check_procedure_mutations.py:14-15` documents exit `2` for an input
    error, and `tools/TOOL_DESCRIPTIONS.md` "CLI and Exit-Code Convention" says the same;
  - `caught = result.returncode != 0` (`tools/check_procedure_mutations.py:93`) counts a pytest or
    uv usage failure as a caught mutation: a spec naming a test file that does not exist runs
    `uv run pytest -q -p no:randomly <path>`, which exits `4` locally (a run that collects nothing
    exits `5`), and the checker prints `caught` and exits `0`.
- Two further measured deviations are recorded by the same probe class. `check_docs_consistency.py`
  exits `1`, not `2`, when `--docs-dir` does not exist and when the domain subfolder holds no `*.md`
  (the same shape as the four deviations already listed in the `tools/TOOL_DESCRIPTIONS.md` deviation
  table at `:21-26`). `check_import_cycles.py` mis-resolves the relative-import form
  `from . import name`: that AST node has `module=None`, so `resolve_target` at
  `tools/check_import_cycles.py:70-78` returns the containing package, and `agent/pkg/a.py` and
  `agent/pkg/b.py` importing each other that way produce `agent.pkg.a -> agent.pkg` and
  `agent.pkg.b -> agent.pkg` — a run that prints `0 multi-node cycles among 4 agent.* modules` and
  exits `0` where a package-internal cycle exists. The `module.endswith("__init__")` branch at `:73` is
  unreachable because `module_name` at `:36-42` strips `__init__.py` from the module name, so
  `from . import a` inside `agent/pkg/__init__.py` resolves one package level too high, to `agent`. The
  `from .b import y` form resolves correctly and its cycle is reported with exit `1`, so the blind spot
  is specific to `from . import name`.
- A checker that no test reads can regress into a no-op — a wrong path pattern, a swallowed finding, a
  wrong exit code — and every gate keeps reporting Pass.

## Reason for Change
The gates' value is proportional to whether anything verifies they still report what they claim to
report, and the rest of the checker family is already held to that standard by same-named test
modules. The two unreferenced checkers are also the two that no automated caller runs, so nothing
else exercises them.

## Implementation Intent
Follow the family's existing shape: a `tests/tools/test_check_<name>.py` module that builds a small
temporary tree under a fixture root, feeds it to the checker's entry point, and pins the finding set,
the exit code, and the summary line — the shape `tests/tools/test_audit_plan_target_paths.py` and
`tests/tools/test_check_db_separation.py` already use. Each checker needs a different fixture hook:
`check_import_cycles.py` has no path argument, so its `scripts/` root is the module global at `:33`
(`main` reads it at call time), and `check_procedure_mutations.py` resolves `check["file"]` against
the module global `ROOT_DIR` at `:26`; both are patched in the test rather than passed on the command
line. `check_adr_authority.py` already keeps hidden fixture overrides (`--model` at
`tools/check_adr_authority.py:70`, `--adr-dir` at `:72`, `--config` at `:74`), which is why it does not
need a new module. Cover the live-repository run
only where the checker's own tests already do that in the `repo_scan`-marked style.

## Target Files or Areas
- `tests/tools/test_check_import_cycles.py` (new), `tests/tools/test_check_procedure_mutations.py`
  (new)
- `tools/TOOL_DESCRIPTIONS.md` (the registry status claim at `:103` and the exit-code deviation table
  at `:21-26` both become stale once the pins exist)
- `tools/check_import_cycles.py`, `tools/check_procedure_mutations.py`,
  `tools/check_adr_authority.py`, `tools/check_docs_consistency.py`, `tools/check_procedures.py`
  (read only; no checker behavior changes in this issue)

## Required Changes
- Add the two missing test modules for the unreferenced checkers, each covering a clean tree and one
  seeded violation with its finding text, and pinning the exit codes each checker documents: `0` and `1`
  for `check_import_cycles.py` (`main()` takes no arguments and `tools/check_import_cycles.py:22` records
  no third code), and `0`, `1`, and `2` for `check_procedure_mutations.py`.
- Pin the semantics the checkers document: for `check_import_cycles.py`, module-level-only edges, the
  `if TYPE_CHECKING:` exclusion, the package-composition exclusion with its `info:` line, the runtime
  `if`/`try` body scan, and the two relative-import forms (`from .b import y` reported, `from . import b`
  not); for `check_procedure_mutations.py`, the restore guarantee (the file is written back after a caught
  check, a survived check, a `--dry-run`, and a raising subprocess).
- Record the measured deviations as characterization pins labelled with the follow-up Issue, and update
  `tools/TOOL_DESCRIPTIONS.md` in the same change: the `check_import_cycles.py` status cell at `:103` from
  "no test: read-only scan" to tested, the `check_import_cycles.py` scan-semantics row at `:211` with the
  measured relative-import behavior, and exit-code deviation rows for `check_procedure_mutations.py` and
  `check_docs_consistency.py` in the table at `:21-26`.
- Mark any new whole-repository or live-tree pin with `@pytest.mark.repo_scan` per the note
  `rules/toolchain.md` section 6 states at `:120` and the marker registered at `pyproject.toml:149`;
  add no new rule text to `rules/toolchain.md` (the frozen `taudit001` Plan rewrites that note).
- File two follow-up Issues: one for the two `check_procedure_mutations.py` weaknesses (uncaught
  `KeyError` on a malformed spec entry; a pytest or uv usage failure reported as `caught`), and one for
  the `check_import_cycles.py` mis-resolution of `from . import name`. Each is pinned by a
  `@pytest.mark.characterization` def that records behavior this issue does not fix.

## Constraints
- New checker tests must not depend on production state under `/opt/llm`; build temporary trees.
- A test must never mutate a file under the repository working tree: `check_procedure_mutations.py`
  writes to the file it mutates, so `ROOT_DIR` is patched to the fixture root for every case, and its
  `uv run pytest` call is stubbed instead of started.
- Whole-repository runs are slow and belong under the `repo_scan` marker, consistent with the marker
  boundary decision in plans/20261224-154209_taudit001_repo-scan-marker-normalization.md.
- Do not change what a checker reports in this issue; pins record current behavior, and a behavior
  change needs its own decision.

## Acceptance Criteria
- `for t in tools/check_*.py; do n=tests/tools/test_$(basename "$t" .py).py; [ -f "$n" ] || rg -q -F
  "$(basename "$t")" tests/tools || echo "$t"; done` reports nothing: every checker has either a
  same-named companion module or a named test module, and the two unreferenced ones gain the companion.
- Each new module pins a clean-tree Pass, a seeded violation with its finding text, and the exit codes
  its checker documents: `0` and `1` in `tests/tools/test_check_import_cycles.py`, `0`, `1`, and `2` in
  `tests/tools/test_check_procedure_mutations.py`.
- `uv run pytest tests/tools -q` and the documented filtered run pass, and `-m repo_scan` passes when a
  marked live-tree pin is added.
- `tools/TOOL_DESCRIPTIONS.md` records the new test home and each measured deviation.

## Testing Expectations
- Unit pins in `tests/tools/test_check_import_cycles.py` and `tests/tools/test_check_procedure_mutations.py`.
- One `repo_scan`-marked pin that runs `check_import_cycles.main()` against the live `scripts/` tree, in
  the style of `tests/tools/test_check_db_separation.py`'s `test_live_repository_has_no_violations`.
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_conftest_integrity.py`
  report no findings.
- Full: `rules/toolchain.md` section 6 filtered run, plus `-m repo_scan` when a marked pin is added.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` is updated in the same change: the `check_import_cycles.py` test-status
claim at `:103` and the exit-code deviation table at `:21-26`, because the pins record behavior that
differs from the written convention. No `docs/*.md` file requires updating.

## Out of Scope
- Changing checker logic, severity, or exit-code semantics, including the two
  `check_procedure_mutations.py` weaknesses, the `check_import_cycles.py` mis-resolution of
  `from . import name`, and the `check_docs_consistency.py` missing-directory exit code recorded in
  Problem.
- Creating companion modules for `check_adr_authority.py`, `check_docs_consistency.py`, and
  `check_procedures.py`, whose existing coverage is recorded in Unknowns.
- Adding new checkers.
- Consolidating the checker family into one runner.

## Dependencies
Sequenced loosely with plans/20261224-154209_taudit001_repo-scan-marker-normalization.md (whose Issue
archive is issues/done/20261224-111432_taudit001_repo-scan-marker-normalization.md): the marker boundary
decision decides how the new live-tree pin is marked, and that Plan's `REQ-001` rewrites the
`rules/toolchain.md:120` note this issue cites. No functional dependency; selection counts are
re-derived at implementation time.

## Unresolved Questions
- Do `check_adr_authority.py`, `check_docs_consistency.py`, and `check_procedures.py` need companion
  files, or is their existing indirect coverage enough and the naming convention the only thing to
  settle? Recommended option, adopted by the Plan: existing coverage is enough — the three are covered
  by 945 lines of test code in 2 modules, 1259 lines in 5 modules, and 304 lines in 1 module
  respectively, two of them are gate- and CI-enforced, and a same-named module would re-pin what those
  modules already pin. Close the naming gap by the named-test alternative in Acceptance Criteria
  instead of duplicating coverage.

## AI Implementation Instruction
Copy the existing checker-test shape before inventing one. Seed violations in temporary trees under
the fixture root. Pin exit codes explicitly (`== 0`, `== 1`, and `== 2` for the mutation checker), not
truthiness. Patch the checker's module root global instead of running the checker against the working
tree, and stub the `uv run pytest` subprocess rather than starting a nested run.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111444
- **Related target files**: `tools/check_import_cycles.py`, `tools/check_procedure_mutations.py`,
  `tools/check_adr_authority.py`, `tools/check_docs_consistency.py`, `tools/check_procedures.py`,
  `tools/TOOL_DESCRIPTIONS.md`, `tests/tools`
