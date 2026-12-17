## Goal

Reduce `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`'s duplicate posture-gate body to a
zero-argument wrapper that delegates to the shared helper and drop the now-unused
`SecurityCheckStatus` import, keeping both call sites — the server-lifespan call and the direct
start-path tail call — unchanged (mcpsrvrev001 REQ-002 wrapper delegation, REQ-003 launch-path
contract, REQ-005 fail-closed invariance).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope (this document): the `_enforce_posture_gate()` body becomes the single delegation call;
  the `SecurityCheckStatus` import is deleted; `enforce_posture_gate` is imported from
  `shared.security.startup_flow`.
- The helper and the characterization file land first in the `single-source gate` release unit
  (document seq 01). The wrapper name, its longer docstring (which documents the lifespan call), the
  module global, the label literal, and both call-site positions stay unchanged.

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
- The lifespan call (`:116`) stays a plain synchronous call from the async lifespan function: the
  helper raises `SystemExit(1)`, which propagates and aborts startup exactly as today (REQ-003; the
  rag lifespan behavior is pinned by `tests/mcp_servers/test_posture_gate_start_path.py` and the rag
  posture suites).
- Cross-plan overlap (frozen Plan Assumptions): compatible with 004 (its `server`/`models` import
  lines only), 007 (its `github_server.py` block only), 011 (its `_FastAPIApp` import line at `:54`
  and the `cast(...)` argument only), and 015 (its `from shared.logger import` line,
  `logger = Logger(...)` at `:62`, the constant line mcpsrvrev015 adds, and `server_name` lines only); disjoint from this
  document's gate body and import lines. 001 lands first; siblings re-derive anchors by token.

## Design decisions

- The body becomes exactly one call:
  `enforce_posture_gate(_security_posture, logger, "rag-pipeline-mcp")` with the label literal
  byte-identical (REQ-002; Plan Design decision 2).
- The rag variant's multi-line `logger.error(` call disappears with the body; the helper renders the
  same message with lazy `%`-style formatting (Plan Design decision 3), which AC-5 pins.
- The wrapper's existing docstring stays verbatim (Plan Assumptions UNK-03), including the sentence
  stating the gate runs "at the start of the server lifespan (every launch path) and again before
  `run_http()` in the direct start path".

## Alternatives considered

- Deleting the wrapper and calling the helper at the two call sites — rejected: breaks
  `scripts/mcp_servers/server.py:378-381` and `tests/mcp_servers/test_posture_gate_start_path.py:66,82`
  (REQ-003), and would move the lifespan call out of the wrapper the docs describe.
- Keeping the `SecurityCheckStatus` import and silencing F401 — forbidden by suppression governance
  (`rules/coding.md`) and AC-7.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
### Procedure
1. Replace the statements between the wrapper docstring and the end of the function (`if
   _security_posture.validated: return`, the `", ".join`, the multi-line `logger.error(` call,
   `raise SystemExit(1)`) with the single delegation call; keep the `def` line, the docstring, and
   the label literal.
2. Delete the `from shared.security.result_dto import SecurityCheckStatus` line (`:26`) — its only
   use was the gate body (verified at HEAD).
3. Extend the existing `from shared.security.startup_flow import run_startup_validation` line
   (`:27`) to `from shared.security.startup_flow import enforce_posture_gate, run_startup_validation`
   (ruff isort name order).
### Method
Locate the edit region by token (`def _enforce_posture_gate()`, the lifespan call
`_enforce_posture_gate()` inside the lifespan function, and the import lines), not by remembered line
numbers; HEAD anchors are recorded in Details.
### Details

- HEAD anchors: gate def `:360`, body through `:381` (multi-line `logger.error` at `:378-380`),
  lifespan call `:116`, tail call `:385`, `SecurityCheckStatus` import `:26`, `startup_flow` import
  `:27`.
- Both call sites stay byte-identical; the lifespan docstring sentence stays (REQ-003).
- This module's posture suites (Plan `## Tests` baseline) are unchanged and must pass after the edit.

## Compatibility considerations

- The module shrinks by roughly twelve lines (the multi-line log call collapses); no test file
  changes (REQ-006).
- Import-graph effect: one extended `mcp_servers -> shared.security.startup_flow` import line and one
  dropped `result_dto` import; no new package-level edge; `shared` stays a leaf (lint-imports 10 kept
  / 0 broken).

## Security considerations

- The fail-closed semantics are unchanged: `SystemExit(1)`, gate outside any `try` (ebrev003
  contract), log line rendered by the helper with this module's label and only check ids and reason
  codes (REQ-005, AC-5).

## Rollback considerations

- Revert the commit; the wrapper, global, label, lifespan call, and tail call are otherwise untouched.

## Validation plan

- Immediately after this file's edit: `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_posture_gate_characterization.py -q` (start_path first per the Plan run order) and `uv run pytest tests/mcp_servers -k posture -q` — all pass with unchanged assertions.
- Batch run after all ten server documents land (Plan Validation plan): `uv run ruff check scripts`, `uv run mypy --no-namespace-packages scripts tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run vulture scripts/ --min-confidence 80` (no new entry for the helper or wrappers).

## Completion criteria

- The wrapper here has a docstring, delegates with the unchanged label, and contains no join, no
  log call, no `SystemExit` (AC-1/AC-2 shape); the label literal still appears exactly once as the
  delegation argument (AC-2).
- This module's posture suites, `test_posture_gate_start_path.py` (25, file byte-identical), and the
  characterization file all pass; ruff reports no F401.

## Out of Scope

- The helper and characterization file (document seq 01); the other nine server modules (documents
  seq 03-12); `scripts/mcp_servers/server.py` and the reference posture tests — read-only,
  byte-identical.
- The lifespan call, the `if __name__ == "__main__"` tail call, and the gate's position relative to
  any `try`.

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
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
