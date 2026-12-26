## Goal
Fix `resolve_target` so a `module=None` relative `ImportFrom` resolves to `<importing package>.<first imported name>` (`REQ-001`), delete the unreachable `module.endswith("__init__")` branch and correct the `:12` docstring claim (`REQ-002`), keeping the composition-edge exclusion unchanged (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `resolve_target` and its call chain in `collect_edges`/`main`, the importing-package computation, the dead branch, and the module docstring claim at `:12`.

## Assumptions
- The owner decision is FIX (Plan Design): the `:12` docstring already claims both relative-import forms resolve against their package, so the `from . import name` behavior contradicts the documented contract.
- The live `scripts/` tree contains zero `from . import` / `from .. import` forms (`rg` count 0 re-verified at batch time), so the fix cannot change the live verdict (REQ-004).
- `check_import_cycles.py` has no automatic caller (hand-run validation aid; `rules/toolchain.md`), so the fix changes only hand-run verdicts.

## Design decisions
- Supply the importing package as a separate value computed from the file path (UNK-01): the package a relative import resolves against is the directory part of the path under `SCRIPTS` — for a module file `pkg/mod.py` it is `pkg`, for a package `__init__.py` `pkg/__init__.py` it is `pkg` itself; `module_name` keeps its existing strip-`__init__` semantics for the importer side.
- `from . import name` resolves to the first imported name only (`node.names[0]`); multi-name fan-out stays out of scope (UNK-02).
- The composition-edge exclusion (`is_composition_edge`) is untouched (REQ-003): a fixed `__init__.py` resolution lands on its own submodule and remains a composition edge.

## Alternatives considered
- Re-document the mis-resolution as intended instead of fixing it: rejected in the Plan Design (a cycle gate whose verdict depends on import spelling is not trustworthy, and the fix is provably safe against the current tree).

## Implementation
### Target file
`tools/check_import_cycles.py`

### Procedure
1. Add a path-side helper next to `module_name` returning the importing package: `".".join(path.relative_to(SCRIPTS).parts[:-1])` — the directory parts only, so a package `__init__.py` yields its own package and a module file yields its containing package (`""` for a top-level file).
2. Thread the package through `collect_edges` into `resolve_target` (`main` computes it once per file); in `resolve_target`, for `node.level >= 1` keep the `base = parts[: len(parts) - (node.level - 1)]` walk on the package, append `node.module` when present, else append `node.names[0].name` when `module is None`; return `None` on an empty base as today.
3. Delete the unreachable `package = module if module.endswith("__init__") else ...` branch; `resolve_target` no longer needs the importer name.
4. Update the docstring bullet at `:12` so it states that both relative forms resolve to their referent: `from .b import y` to `<package>.b` and `from . import name` to `<package>.<name>`.

### Method
- Keep the AST-only, read-only shape, the exit-code contract (`0`/`1`), and the `agent.*` filter; no call-site outside this module passes `resolve_target` (it is module-internal).

### Details
- `from . import *` yields a `"*"` name that never starts with `agent`, so it produces no edge, matching today's silent skip.
- Level arithmetic is unchanged: a level deeper than the package parts yields an empty base and `None`, as before.

### Companion test files
- `tests/tools/test_check_import_cycles.py` (Plan target row 2; the row has no own procedure doc — the pin flip is executed with this procedure)
  - Procedure: remove the three `@pytest.mark.characterization` markers; rename the defs to `test_from_sibling_import_form_unchanged` (new), `test_from_package_import_form_resolves_to_the_sibling_and_reports_the_cycle` (new), `test_package_init_relative_import_resolves_to_the_referent` (new); rewrite their docstrings to the fixed behavior; correct the expected outputs — the `from . import b` pair now exits `1` with `cycle component: ['agent.pkg.a', 'agent.pkg.b']`, the `__init__.py` case now yields only `0 multi-node cycles among 0 agent.* modules` (both edges become composition edges, so no info line and an empty gated set); the sibling-form case's assertions are unchanged; update the module docstring's mis-resolution note.
  - Validation: `uv run pytest tests/tools/test_check_import_cycles.py -q` (all 10 defs pass, no characterization marker left).

## Compatibility considerations
- The live-tree summary line (`0 multi-node cycles among 164 agent.* modules`) must be byte-identical after the fix; the fixture summary counts are pinned per test and only the `__init__.py` case's count changes (2 -> 0) because its gated edge disappears.

## Security considerations
- Read-only scan: parses with `ast` only, writes nothing; the fix adds no new file or subprocess access.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_import_cycles.py` on the live tree: exit `0`, unchanged summary line (`REQ-004`).
- `uv run pytest tests/tools/test_check_import_cycles.py -q`: all defs pass with the corrected pins (`REQ-005`).
- Then the standard gate sequence (`rules/toolchain.md`).

## Completion criteria
- The `from . import b` fixture pair reports its cycle with exit `1`; the `__init__.py` fixture case resolves to `agent.pkg.a` as a composition edge with no gated cycle; the dead branch is gone; the live run stays exit `0` with the same module count.

## Out of Scope
- `is_composition_edge` and the `info:` reporting machinery: unchanged.
- Running the checker from a gate or hook: separate decision, no caller change.
- `check_procedure_mutations.py` exit-code deviations: tracked in `procmut001`.
- Multi-name `from . import (a, b)` fan-out (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fix `resolve_target` and the package threading, delete the dead branch, correct the `:12` docstring | Completed | 20261226-225553 | 20261226-225553 | package_name helper added (directory parts under SCRIPTS); resolve_target takes the package and appends node.names[0].name when module is None; the unreachable module.endswith(__init__) branch deleted; collect_edges and main thread the package; docstring bullet at :12 states both forms resolve to their referent |
| 2 | Flip the three characterization defs to contract pins and update the companion docstring | Completed | 20261226-225553 | 20261226-225553 | three characterization defs flipped to contract pins and renamed (test_from_sibling_import_form_unchanged, test_from_package_import_form_resolves_to_the_sibling_and_reports_the_cycle, test_package_init_relative_import_resolves_to_the_referent); corrected outputs pinned: the from . import pair exits 1 with the cycle component line, the package-init case prints only 0 multi-node cycles among 0 agent.* modules (both edges composition); companion module docstring updated, SCRIPTS line reference refreshed to :34; 10 passed, no characterization marker left |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-225553 | 20261226-225553 | live checker exit 0 with byte-identical report (0 multi-node cycles among 164 agent.* modules plus the pre-existing composition info line); rg relative-import forms in scripts/ re-verified 0; companion 10 passed; all fast validation gates Pass (module size, tool-descriptions sync, workitem structure, mock-patch targets, metadata field policy, adr x3, plan target overlaps, taxonomy --changed, ruff); mypy Success on the two sources; awaiting end-of-batch full suite |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261225-124541_impcyc001_check-import-cycles-relative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-100150_impcyc001_check-import-cycles-relative.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-225032
- **Related target files**: `tools/check_import_cycles.py`, `tests/tools/test_check_import_cycles.py`
