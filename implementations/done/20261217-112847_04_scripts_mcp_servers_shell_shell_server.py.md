## Goal

Reduce `scripts/mcp_servers/shell/shell_server.py`'s duplicate posture-gate body — the canonical
body the shared helper was copied from — to a zero-argument wrapper that delegates to
`shared.security.startup_flow.enforce_posture_gate` (mcpsrvrev001 REQ-002 wrapper delegation,
REQ-003 launch-path contract, REQ-005 fail-closed invariance).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope (this document): the `_enforce_posture_gate()` body becomes the single delegation call;
  `enforce_posture_gate` is imported from `shared.security.startup_flow`. The
  `SecurityCheckStatus` import stays — this module has 5 uses outside the gate body (the health
  probes).
- The helper and the characterization file land first in the `single-source gate` release unit
  (document seq 01). The wrapper name, docstring, module global, label literal, and the call-site
  position stay unchanged.

## Assumptions

- `enforce_posture_gate` (new) is delivered by the earlier-`seq` document 01 (resolved from sibling).
- The delegation passes `_security_posture` by name so the module global is resolved at call time
  (monkeypatch compatibility, REQ-002).
- Verification correction (AC-1 grep): with the validated check living in the helper (REQ-001),
  no wrapper retains the text `if _security_posture.validated` after this edit; the AC-1 sentence
  expecting ten such matches describes the pre-edit state. The post-edit shape this document
  satisfies is: `def _enforce_posture_gate` still present here with a docstring-carrying body that
  contains no `", ".join`, no `logger.error`, and no `raise SystemExit(1)` (Plan AC-1/AC-2 shape
  check; the characterization file covers behavior).
- Cross-plan overlap (frozen Plan Assumptions): compatible with 004 (its `server`/`models` import
  lines only), 011 (its `_FastAPIApp` import line at `:58` and the `cast(...)` argument only), and
  015 (its `from shared.logger import` line, `logger = Logger(...)` at `:87`, the constant line mcpsrvrev015 adds, and
  `server_name` lines only); those edits are disjoint from this document's gate body. 001 lands
  first and each sibling re-derives its anchors by token.

## Design decisions

- The body becomes exactly one call: `enforce_posture_gate(_security_posture, logger, "shell-mcp")`
  with the label literal byte-identical (REQ-002; Plan Design decision 2).
- The wrapper's existing docstring stays verbatim (Plan Assumptions UNK-03: per-server sensitive-path
  notes keep their locality).
- This module keeps its `SecurityCheckStatus` multi-line import block (`:34-41`): 5 uses outside the
  gate body (Plan In-Scope list).

## Alternatives considered

- Deleting the wrapper and calling the helper at the call sites — rejected: breaks
  `scripts/mcp_servers/server.py:378-381` (the `getattr` lookup and `RuntimeError` text) and
  `tests/mcp_servers/test_posture_gate_start_path.py:66,82`, both pinned by REQ-003.
- Dropping the `SecurityCheckStatus` import here — wrong: the probes still use it (ruff F401 would
  not even fire).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. Replace the statements between the wrapper docstring and the end of the function (`if
   _security_posture.validated: return`, the `", ".join`, the `logger.error`, `raise SystemExit(1)`)
   with the single delegation call; keep the `def` line, the docstring, and the label literal.
2. Extend the existing `from shared.security.startup_flow import run_startup_validation` line
   (`:42`) to `from shared.security.startup_flow import enforce_posture_gate, run_startup_validation`
   (ruff isort name order).
3. Do not touch the `from shared.security.result_dto import (...)` block (`:34-41`).
### Method
Locate the edit region by token (`def _enforce_posture_gate()` and the `startup_flow` import line),
not by remembered line numbers; HEAD anchors are recorded in Details.
### Details

- HEAD anchors: gate def `:451`, body through `:468`, tail call `:470`. This is the body the seq 01
  helper copies verbatim, so the rendered behavior must stay byte-identical (AC-5 pins the line).
- The `if __name__ == "__main__": _enforce_posture_gate()` tail call stays byte-identical.
- This module's posture suites (Plan `## Tests` baseline) are unchanged and must pass after the edit.

## Compatibility considerations

- The module shrinks by roughly ten lines; no test file changes (REQ-006).
- Import-graph effect: one extended `mcp_servers -> shared.security.startup_flow` import line; no
  new package-level edge; `shared` stays a leaf (lint-imports 10 kept / 0 broken).

## Security considerations

- The fail-closed semantics are unchanged: `SystemExit(1)`, gate outside any `try` (ebrev003
  contract), log line rendered by the helper with this module's label and only check ids and reason
  codes (REQ-005, AC-5).

## Rollback considerations

- Revert the commit; the wrapper, global, label, and call sites are otherwise untouched.

## Validation plan

- Immediately after this file's edit: `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_posture_gate_characterization.py -q` (start_path first per the Plan run order) and `uv run pytest tests/mcp_servers -k posture -q` — all pass with unchanged assertions.
- Batch run after all ten server documents land (Plan Validation plan): `uv run ruff check scripts`, `uv run mypy --no-namespace-packages scripts tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run vulture scripts/ --min-confidence 80` (no new entry for the helper or wrappers).

## Completion criteria

- The wrapper here has a docstring, delegates with the unchanged label, and contains no join, no
  log call, no `SystemExit` (AC-1/AC-2 shape); the label literal still appears exactly once as the
  delegation argument (AC-2).
- This module's posture suites, `test_posture_gate_start_path.py` (25, file byte-identical), and the
  characterization file all pass; the retained `SecurityCheckStatus` import stays used (no F401).

## Out of Scope

- The helper and characterization file (document seq 01); the other nine server modules (documents
  seq 03-12); `scripts/mcp_servers/server.py` and the reference posture tests — read-only,
  byte-identical.
- The `if __name__ == "__main__"` tail call and the gate's position relative to any `try`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-120030 | 20261217-120530 | delegation call + import lines applied per file |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row changes no test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-121000 | 20261217-122020 | batch gates: tests/mcp_servers 4782 passed 4 skipped (= baseline 4763 collected + 23 new pins, 0 failed); start_path 25; characterization 23; -k posture 235; production_security_regression 8 passed 1 skipped; ruff/mypy clean; lint-imports 10 kept; module-size OK; check_docstrings no new violations; vulture no new entries |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs change is seq 13 |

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
- **Requirement ID**: REQ-002, REQ-003, REQ-005
- **Source issue**: `issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-065940_mcpsrvrev001_consolidate-posture-gate-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-112847
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
