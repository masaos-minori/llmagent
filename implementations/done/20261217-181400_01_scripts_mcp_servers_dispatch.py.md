## Goal

Add the side-effect-free read accessor `dedup_store_and_config()` to `scripts/mcp_servers/dispatch.py`
and give both dedup read accessors a consumer docstring sentence, so the cross-module `getattr`
lookups in `health_response.py` can be replaced by one typed call (mcpsrvrev010 REQ-001).

## Scope
**Release unit**: dispatch.py + health_response.py + test file

Commit together with the other two Scope paths of this Plan (Plan `## Release units`): the
call-site swap only compiles once the accessor exists, and the new purity test asserts against the
accessor — the three files are one atomic change.

- In scope (this document): the new `dedup_store_and_config()` function and the docstring-only
  consumer note on `_dedup_context()`.
- Out of this document: the call-site swap and docstring reword in `health_response.py` (document
  seq 02) and the new purity test (document seq 03).

## Assumptions

- Anchors revalidated at HEAD `2c35758f7` (Plan Assumptions revalidation note): globals block
  `:193-198`, `def configure_dedup` at `:201`, `def _dedup_context()` at `:235` with its closing
  `return None, None` at `:248`, `def _purge_once` at `:251`, file 28736 B; the new accessor is
  inserted between `_dedup_context()` and `_purge_once()`. Locate all positions by token
  (`def _dedup_context()`, `def _purge_once(`), not by line number (Plan Risks: landed Plan
  `mcpsrvrev004` already shifted these anchors once via its import-block edits).
- `_dedup_context()`'s body — `global _dedup_disabled, _dedup_start_state`, the lazy
  `_dedup_disabled = True` / `_dedup_start_state = "not_configured"` set, and the `logger.warning`
  at `:245` — is confirmed side-effectful and stays byte-identical; only its docstring gains one
  sentence (Plan Assumptions intent-tension resolution).
- The return-type operands `DedupStore` / `DedupStoreConfig` are already imported in `dispatch.py`
  (used by `_dedup_context()`'s and `configure_dedup()`'s annotations), so no import changes.

## Design decisions

- Purity by construction (Plan Design decision 1): the accessor body is the single expression
  `return _dedup_store, _dedup_config` — no `global`, no branch on `_dedup_disabled`, no logger
  call — so a `/health` read structurally cannot mutate audit state. Keeping the two accessors
  distinct (mutating `_dedup_context()` for the dispatch path, pure `dedup_store_and_config()` for
  monitoring) is the point; merging them would pollute `/health` polls with state transitions or
  remove the dispatch path's deliberate audit diagnostic.
- Call-time reads, no caching (Plan Design decision 2): the return expression reads the live
  module globals, so the existing monkeypatch injections (`test_health_response.py:131-132`,
  shell-preview direct reads) keep working with zero test edits.
- Public name `dedup_store_and_config` (Plan Assumptions Q1 / Design decision 4): a cross-module
  consumer must not import a private name; `dispatch.py` already names its bootstrap seam publicly
  (`configure_dedup`).

## Alternatives considered

- Reusing `_dedup_context()` from `/health`: rejected — its lazy `not_configured` initialization
  plus warning would turn a monitoring poll into a state transition and fill logs, violating the
  D-6 contract (Plan Problem).
- A private underscore-prefixed accessor name (the Issue's Question 1 alternative): rejected —
  recreates the cross-module private-name coupling the batch exists to remove (Plan Assumptions Q1).

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
1. Immediately after `_dedup_context()` (token anchor: its closing `return None, None`, HEAD
   `:248`) and before `def _purge_once(`, add exactly:

   ```python
   def dedup_store_and_config() -> tuple[DedupStore | None, DedupStoreConfig | None]:
       """Return the (store, config) pair for read-only consumers, touching no dispatcher state.

       Used by `health_response.dedup_health_details` to publish the `/health` dedup block under
       D-6. Unlike `_dedup_context()` — the dispatch path's read seam, which records the
       "not_configured" audit start state and warns when nothing is configured — this accessor
       never initializes, mutates, or logs.
       """
       return _dedup_store, _dedup_config
   ```

   (The docstring must name the `/health` consumer under D-6 and contrast with `_dedup_context()`;
   the body is the fixed return expression — the Issue's Implementation Intent bullet 1 shape.)
2. Append one consumer sentence to `_dedup_context()`'s existing one-line docstring (for example
   "Consumers: the dispatch path and the purge cycle, which need the audit start-state
   recording.") — docstring-only edit; the function body stays byte-identical (AC-2).
3. Change nothing else: the six globals, `configure_dedup()`, and `_purge_once()` stay
   byte-identical. Run `rg -n "def dedup_store_and_config|def _dedup_context"
   scripts/mcp_servers/dispatch.py` (both defs) and confirm no `global` statement appears inside
   `dedup_store_and_config()`'s body (AC-1).
### Method
Token-anchored function insertion between two existing defs plus a docstring-only sentence append;
no existing body changes.
### Details

- The declared return type `tuple[DedupStore | None, DedupStoreConfig | None]` makes the values
  flowing into `collect_dedup_metrics` (`shared/mcp_dedup_metrics.py:85`) type-checked instead of
  `Any`-flowing from `getattr` (Plan Background mypy claim).
- Both accessors now carry docstrings naming which consumers use them (REQ-001), so the next
  reader picks the right seam instead of re-deriving the side-effect analysis (Plan Design
  decision 5).

## Compatibility considerations

- `dispatch.py` is the shared dispatcher for all eight MCP servers; the change is a new function
  only — every existing body is byte-identical, so no server's dispatch behavior changes
  (Affected areas table).
- Module size: 28736 B + the ~500 B accessor stays well under the 32768 B
  `check_module_size.py` gate (REQ-006); the module keeps its `check_docstrings_baseline.txt:121`
  grandfathered row unchanged.
- `deploy/deploy.sh` rsyncs `scripts/`; MCP servers must restart after deploy to load the new
  accessor, with no behavior change (Plan Operational dependency inspection).

## Security considerations

- N/A for auth/audit code paths: the audit start-state mechanism (`_dedup_start_state`) is
  untouched; the new accessor deliberately cannot write it.

## Rollback considerations

- N/A: revert the single 010 commit; a partial revert (accessor without the call-site swap or test)
  leaves the plan's release unit inconsistent by design (Plan Release units).

## Validation plan

- Scoped, after all three release-unit edits are in the working tree: `rg -n
  "def dedup_store_and_config|def _dedup_context" scripts/mcp_servers/dispatch.py` reports both
  defs; the new body contains no `global`/`logger` call; `uv run mypy scripts` clean; `uv run
  python tools/check_module_size.py` ALL OK; `uv run python tools/check_docstrings.py` clean with
  the dispatch baseline row intact (AC-1, AC-5).
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers`, the full marker-filtered suite, `uv run ruff check scripts tests`, and
  `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `dedup_store_and_config()` exists between `_dedup_context()` and `_purge_once()` with the pure
  body, and both accessors' docstrings name their consumers (REQ-001, AC-1).
- `_dedup_context()`, `configure_dedup()`, the six globals, and `_purge_once()` show empty diffs
  beyond the one docstring sentence on `_dedup_context()` (AC-2).
- `git diff --stat` for the commit lists exactly the three Scope paths (AC-5).

## Out of Scope

- The `health_response.py` call-site swap and docstring reword (document seq 02) and the new
  purity test (document seq 03).
- Consolidating the six dedup globals into a state object; renaming `_dedup_store`/`_dedup_config`;
  changing `_dedup_context()`'s lazy initialization or warning (Plan Out-of-Scope).
- `server.py:378` `getattr(module, "_enforce_posture_gate", None)` (owned by landed Plan 001) and
  the self-lazy-init getattrs in `rag_pipeline_service.py:126` and `shared/mcp_dedup_ledger.py:359`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-190851 | 20261217-190851 | Added dedup_store_and_config between _dedup_context and _purge_once with the pure return expression; appended the consumer sentence to _dedup_context's docstring (body byte-identical) |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: the new purity test is Plan row 3 (document seq 03) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-190851 | 20261217-190851 | Scoped validation 2026-12-17: both defs present and new body has no global or logger call, dispatch regression 225 passed, mypy clean, check_module_size ALL OK, check_docstrings clean with the baseline row intact |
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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261214-174010_mcpsrvrev010_replace-dedup-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-082334_mcpsrvrev010_replace-dedup-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-181400
- **Related target files**: `scripts/mcp_servers/dispatch.py`
