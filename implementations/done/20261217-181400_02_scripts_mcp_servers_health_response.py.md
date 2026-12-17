## Goal

Replace the two cross-module `getattr(dispatch, "_dedup_store"/"_dedup_config", None)` lookups in
`scripts/mcp_servers/health_response.py::dedup_health_details()` with one call to the new typed
accessor `dispatch.dedup_store_and_config()`, and reword the docstring sentence that describes the
getattr workaround (mcpsrvrev010 REQ-002, REQ-003).

## Scope
**Release unit**: dispatch.py + health_response.py + test file

Commit together with the other two Scope paths of this Plan (Plan `## Release units`): the call-site
swap only compiles once the accessor exists in `dispatch.py`, and the new purity test asserts
against the accessor — the three files are one atomic change.

- In scope (this document): the two-line getattr block replaced by one accessor call, and the
  docstring workaround sentence reworded while the D-6 paragraph stays verbatim.
- Out of this document: the accessor addition in `scripts/mcp_servers/dispatch.py` (document seq
  01) and the new purity test in `tests/mcp_servers/test_health_response.py` (document seq 03).

## Assumptions

- Anchors revalidated at HEAD `2c35758f7` (Plan Assumptions revalidation note; the file is
  byte-identical to the freeze): `def dedup_health_details()` at `:219`, workaround sentence
  `:222-224`, D-6 paragraph "Degradation is silent by design, mirroring `_purge_once`: ... (D-6)."
  at `:228-229`, function-local `from mcp_servers import dispatch` at `:233`, getattr pair
  `:235-236`, `store is None or config is None -> {}` guard at `:237-238`, `return {"dedup":
  collect_dedup_metrics(store, config)}` at `:240`, `except (sqlite3.Error, OSError)` log-and-
  return-`{}` at `:241-242`.
- The accessor `dedup_store_and_config()` exists in `scripts/mcp_servers/dispatch.py` because
  document seq 01 adds it in the same commit; the function-local import means the call resolves at
  call time with no import-order constraint.

## Design decisions

- Function-local import stays (Plan Design decision 3, Issue Constraints bullet 2): it preserves
  the import-order decoupling (import-linter impact unchanged), and the accessor reads fresh state
  at call time either way; the docstring's old justification ("a module-level name import would
  capture `None` at import time") is what the reword replaces.
- Keep the degradation contract byte-identical (Issue Constraints): the `{}` guard, the
  `except (sqlite3.Error, OSError)` block with its exact warning text "dedup metrics read failed,
  no dedup block reported: %s", and the D-6 docstring paragraph are untouched — only the lookup
  mechanism changes (Plan Reason for Change).

## Alternatives considered

- Module-level `from mcp_servers.dispatch import dedup_store_and_config`: rejected — it would
  capture the function early and break the module's deliberate import-order decoupling; the Issue
  Constraint keeps the function-local import (AC-2).
- Publishing an `"unavailable"` marker instead of `{}` when unconfigured: rejected — a health-
  contract change out of scope (Plan Assumptions Q3 / UNK-03 disposition).

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`
### Procedure
1. In `dedup_health_details()`, replace the two lines

   ```python
   store = getattr(dispatch, "_dedup_store", None)
   config = getattr(dispatch, "_dedup_config", None)
   ```

   (`:235-236`) with the single call

   ```python
   store, config = dispatch.dedup_store_and_config()
   ```

   keeping the `from mcp_servers import dispatch` line (`:233`), the `if store is None or config
   is None: return {}` guard, and the `try/except` block byte-identical.
2. Reword the docstring workaround sentence (`:222-224`) to describe the accessor while keeping
   the function-local-import clause and the D-6 paragraph verbatim. Target wording (AC-2 shape):
   "The store and config come from the dispatcher module's `dedup_store_and_config()` accessor,
   read at call time so no module-level name can capture `None` at import time. The dispatcher
   import is function-local so module import order stays as it is."
3. Change nothing else in the file: `collect_dedup_metrics` import (`:28`), the D-6 paragraph, the
   guard, and the except block stay byte-identical. Run `rg -n "getattr\(dispatch" scripts` (empty)
   and `rg -n "_dedup_store|_dedup_config" scripts/mcp_servers/health_response.py` (empty) (AC-1).
### Method
Two-line-to-one-line call-site swap inside one function plus a one-sentence docstring reword; no
signature, import-list, or contract changes.
### Details

- After the swap the values handed to `collect_dedup_metrics(store, config)` come from the
  accessor's declared `tuple[DedupStore | None, DedupStoreConfig | None]` and are narrowed by the
  existing `is None` guard — mypy checks the call instead of accepting `Any` (Plan Background).
- If mypy cannot narrow the guard, the sanctioned fix per Plan Risks is `assert store is not None
  and config is not None` after the guard, never a `# type: ignore`.

## Compatibility considerations

- `/health` output is byte-identical in every configuration: configured servers publish the same
  dedup metrics block, unconfigured servers keep returning `{}` (Plan Operational dependency
  inspection); the agent-side contract parser reads the same `details.dedup` shape.
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` names neither `getattr` nor `_dedup_store`
  and stays unedited (REQ-006).

## Security considerations

- N/A: no posture, auth, or audit behavior changes; the D-6 "a reported status never gates
  behaviour" contract stays verbatim.

## Rollback considerations

- N/A: revert the single 010 commit; reverting this swap alone would reference a missing accessor
  (Plan Release units).

## Validation plan

- Scoped, after all three release-unit edits are in the working tree: `rg -n "getattr\(dispatch"
  scripts` empty; `rg -n "_dedup_store|_dedup_config" scripts/mcp_servers/health_response.py`
  empty; `rg -n "dedup_store_and_config" scripts/mcp_servers/health_response.py` shows exactly one
  call; the guard/except/D-6 text byte-identical (AC-1, AC-2); `uv run pytest
  tests/mcp_servers/test_health_response.py` 36 pass; `uv run mypy scripts` clean.
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers`, the full marker-filtered suite, `uv run ruff check scripts tests`, and
  `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `dedup_health_details()` contains `dispatch.dedup_store_and_config()` once, no `getattr`, and the
  D-6 paragraph is byte-identical (AC-1, AC-2).
- `git diff --stat` for the commit lists exactly the three Scope paths; the baseline and
  `mcp_02_02` diffs are empty (AC-5).

## Out of Scope

- The accessor addition (document seq 01) and the new purity test (document seq 03).
- The rest of `health_response.py` (posture contract publishing, `make_health_response`, audit
  availability helpers) and every other file.
- Making the dedup metrics read loud, gating behavior on it, or publishing an `"unavailable"`
  marker (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-190851 | 20261217-190851 | Replaced the getattr pair with store, config = dispatch.dedup_store_and_config() and reworded the workaround docstring sentence; guard and except block byte-identical |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: the new purity test is Plan row 3 (document seq 03) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-190851 | 20261217-190851 | Scoped validation 2026-12-17: getattr dispatch sweep empty, _dedup_store or _dedup_config sweep on the file empty, mypy clean, baseline and mcp_02_02 diffs empty |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261214-174010_mcpsrvrev010_replace-dedup-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-082334_mcpsrvrev010_replace-dedup-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-181400
- **Related target files**: `scripts/mcp_servers/health_response.py`
