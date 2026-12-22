## Goal
- Define one connection-owner module set per SQLite store as a per-store attribute in `docs/41_db/db_08_active_databases.md`, state the rule once in `rules/coding.md`, and enforce it with a static AST check in `tools/check_db_separation.py` that reports every `sqlite3.connect` call site in `scripts/` outside the allowed set.

## Priority
Medium

## Scope
- **In-Scope**: A new `Connection owner` attribute on every store entry in `db_08` (seven stores) naming the modules allowed to open a connection and to set connection-policy PRAGMAs, plus the exception categories with one-line reasons; the attribute count sentence updated from five to six; one rule row in `rules/coding.md` pointing to `db_08`; a static connection-owner check in `tools/check_db_separation.py` with unit tests, a `repo_scan` test, and a consistency test against the boundary test's exception records; the `tools/TOOL_DESCRIPTIONS.md` row for the tool.
- **Out-of-Scope**: File naming conventions and renames; a transaction-boundary rule; moving or unifying DDL sources; changing PRAGMA values or connection options; routing any existing connection through `SQLiteHelper`; the ADR-008 helper target-count correction (companion issue `dbaccess001`, closed); any change to ADR-008 or `adr_01_index.md` text (see Design decision D5); a static check for R2 (PRAGMA placement, see D4).
- **Dependencies**: Related to the companion issue `dbaccess001` (preferred order, now satisfied: its plan is frozen and the issue is archived); `N/A: no open plan-to-plan ordering dependency.` Prior work not to duplicate: the boundary test and its exception records (plan `mdqmcp009`, closed).
  - No `Depends on` bullet: both related items are closed; this Plan does not have to wait for them.

## Background
- ADR-008 separates the seven stores by owner; INV-09 gives each store its own lifecycle policies; INV-19 forbids shared paths and cross-store access (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:284`).
- `SQLiteHelper` serves only `rag`, `session`, `workflow` (`scripts/db/helper.py` `DbTarget` `:59-64`); the other stores open their own connections by design. `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:50` states the Event Bus service owns `eventbus.sqlite` through `open_db()` (`scripts/eventbus/db_conn.py:83`).
- Verified `sqlite3.connect()` call sites under `scripts/` (checked in Step 2): owner modules — `scripts/db/helper.py` (`:244`, `:274`), `scripts/eventbus/db_conn.py` (`:92`), `scripts/audit_store/store.py` (`:193`), `scripts/audit_store/maintenance_store.py` (`:112`), `scripts/audit_store/maintenance_backup.py` (`:124`), `scripts/shared/mcp_dedup.py` (`:155`, `:472` operator-resolution read of its own store, docstring `:26`), `scripts/mcp_servers/mdq/mdq_service.py` (`:191`, `:204`), `scripts/mcp_servers/mdq/health_check.py` (`:374`, in-memory scratch `:197`). Exceptions — `scripts/db/rotation.py` (`:105-106`, backup API copy), `scripts/db/recovery_drill.py` (`:90`, read-only diagnostic), `scripts/eventbus/db_tools.py` (`:75` read-only integrity check, `:112-113` backup copy), `scripts/shared/mcp_dedup.py` (`:401` read-only), `scripts/shared/schema_fingerprint.py` (`:274`, in-memory), `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` (`:108`, read-only, see D3). `scripts/agent/services/workflow_schema.py:69` is a comment mention, not a call site.
- Connection-policy PRAGMA sites: `scripts/db/helper.py` (`:52-56`), `scripts/eventbus/schema.py` (`_apply_eventbus_pragmas` `:16`, called from `scripts/eventbus/db_conn.py:94`), `scripts/shared/mcp_dedup.py` (`:165-173`), `scripts/audit_store/store.py`, `scripts/audit_store/maintenance_store.py`, and the canonical DDL text of `scripts/db/schema_sql.py` (`:215-216`). Values differ by store on purpose.
- Enforced today: `tools/check_db_separation.py` checks table ownership, cross-DB `REFERENCES`, path separation, sqlite-vec scope, `ATTACH` and schema-qualified access, table-name overlap — not where a connection is opened. `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (with `tests/mcp_servers/mdq/_boundary_ast.py`, `analyze()` `:54`) resolves `sqlite3.connect` and `SQLiteHelper` call sites through the parsed tree for four layers only (`mcp_servers/mdq`, `mcp_servers/rag_pipeline`, `agent`, `shared`, `:54-56`), with exception records carrying rule, module, reason, owner, expiry (`RECORD_FIELDS` `:86` area, `EXCEPTIONS` `:80`); it does not scan `db`, `eventbus`, `audit_store`, or `rag`.
- No document in `rules/`, `skills/DESIGN.md`, or `docs/41_db/` states which modules may open a connection to a store (checked in Step 2); `rules/coding.md` has no connection rule row.
- `docs/41_db/db_08_active_databases.md:23` lists the five per-store attributes (Owner, Config source, Schema authority, Lifecycle, and recovery classification); Schema authority already names one canonical DDL source per store (precedent for naming a boundary-authority module in the inventory document).

## Problem
Store ownership is decided in the ADR, but the modules allowed to open a connection are not written down and are checked only for four layers. A new module can open any store with `sqlite3.connect()`, with its own PRAGMAs, and bypass the owner's policies without any check failing.

## Reason for Change
The survey of SQLite access under `scripts/` on 2026-12-22 found every call site conforming; the rule exists only as an implicit pattern. Writing it down and checking it now is cheap while every call site is known and conforming. No incident makes this time-sensitive.

## Implementation Intent
- Treat the store's owner (`db_08`) as the source of the rule: one connection-owner module set per store; do not move any existing connection into `SQLiteHelper`.
- Record the rule as a `Connection owner` attribute in `db_08` next to Schema authority; keep the rule statement short in `rules/coding.md` and point to `db_08`.
- Enforce R1 (where a connection is opened) with a static AST check over all of `scripts/`, resolving imports and aliases, not text matching. The check lives in `tools/check_db_separation.py` (D1); it must not create a second allowlist that contradicts the boundary test's exception records (D1 consistency test).
- Allowed non-owner call sites are explicit exceptions with a reason: in-memory, backup-API copy, read-only diagnostic.
- R2 is stated in the rule, not statically checked (D4). R4 and R6 are re-confirmed by reference only.

## Requirements
- `REQ-001`: `db_08` gains a `Connection owner` attribute on every store entry (seven stores) naming the allowed modules and exception categories, and the attribute count sentence matches six attributes.
- `REQ-002`: `rules/coding.md` has one Mandatory conventions row stating the connection-owner rule and linking to `db_08`, without restating DDL, PRAGMA values, or Bandit rules.
- `REQ-003`: `tools/check_db_separation.py` reports every `sqlite3.connect` call site in `scripts/` that is outside the allowed module set, resolved through imports and aliases (not text matching), and ignores text inside comments and docstrings.
- `REQ-004`: The check passes on the current tree without code changes, with `rag_pipeline_health_probe.py` recorded as a read-only exception (D3).
- `REQ-005`: Unit tests cover: allowed call site passes, disallowed call site fails, import alias and `from sqlite3 import connect` resolution, comment/docstring text ignored, exception record without a reason fails; plus a `repo_scan` test running the check over `scripts/` and a consistency test that the checker allowlist covers the boundary test's exception modules and that every module the checker names for a store appears in that store's `Connection owner` line in `db_08` (D2).
- `REQ-006`: `tools/TOOL_DESCRIPTIONS.md` describes the new check for `tools/check_db_separation.py`.

## Implementation Target Files
**Freeze status**: Frozen.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Add the `Connection owner` attribute to the seven store entries; update the attribute count sentence | `db_08` is the single place for per-store facts; the rule needs a canonical statement | REQ-001, REQ-002; AC-1 | `docs/41_db/db_08_active_databases.md:23` (`five per-store attributes`); Schema authority precedent (rag store entry, `docs/41_db/db_08_active_databases.md:41`) | `uv run python tools/check_docs_consistency.py --domain db` | Verified |
| `rules/coding.md` | Add one Mandatory conventions row for the connection-owner rule, pointing to `db_08` | The rule needs a canonical short statement in the enforced conventions; no rule exists today | REQ-002; AC-2 | `rules/coding.md:3` (Mandatory conventions table); no connection rule found (checked in Step 2) | `tools/check_skills_references.py` via documentation gates | Verified |
| `tools/check_db_separation.py` | Add the connection-owner check: allowed module sets per store, exception records with reason, AST call-site resolution | The tool is the only static check over all of `scripts/` for store boundaries; it currently does not check where a connection is opened | REQ-003, REQ-004, REQ-005; AC-3, AC-4, AC-5, AC-6 | Call-site inventory in Background (checked in Step 2); tool already scans `scripts/` and imports `ast` (module size 21,317 B, under the 32,768 B tools gate) | `tests/tools/test_check_db_separation.py` | Verified |
| `tests/tools/test_check_db_separation.py` | Add unit tests for the new check and the boundary-exception consistency test | The new rule needs failing/passing fixtures and cross-check against the boundary test's exception records | REQ-005; AC-4, AC-5, AC-6 | `tests/tools/test_check_db_separation.py:31` (`repo_scan` mark, `test_live_repository_has_no_violations` `:32`); imports `tools.check_db_separation` (`:11`) | Self; existing test functions must keep passing | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the `check_db_separation.py` row to include the connection-owner check | Tool-description drift gate: the tool's checked scope changes | REQ-006; AC-7 | `tools/TOOL_DESCRIPTIONS.md:217` (current row lists six checked areas, no connection check) | Documentation gate (`tool-gates.md` row) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Exception records (`EXCEPTIONS` `:80`), record shape (`RECORD_FIELDS` `:77`); the consistency test must read them; the file itself is not modified | REQ-005; D1 |
| `tests/mcp_servers/mdq/_boundary_ast.py` | AST decision model to mirror (not import; `tools/` must not import `tests/`), so policy and parsing stay consistent | REQ-003; D1 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Docstring records why the probe opens `rag.sqlite` read-only directly; the recorded exception reason for D3 | REQ-004 |
| `scripts/shared/mcp_dedup.py` | Docstring `:26` states every connect stays in the module; exception record already exists in the boundary test | REQ-003, REQ-005 |
| `scripts/db/helper.py` | The helper serves three stores and is their connection owner; the write gate must not be bypassed | REQ-003 |
| `scripts/eventbus/db_conn.py` + `scripts/eventbus/schema.py` | Owner module and its PRAGMA helper (`scripts/eventbus/schema.py:16` (`_apply_eventbus_pragmas`), called at `scripts/eventbus/db_conn.py:94`) — the R2 definitional case in D4 | REQ-002; D4 |
| `scripts/db/schema_sql.py` | PRAGMA lines inside canonical DDL text (`:215-216`) — the R2 definitional case in D4 | REQ-002; D4 |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | `:50` states Event Bus store ownership; wording the `db_08` attribute must not contradict | REQ-001 |
| `skills/DESIGN.md` | Docs content policy (implementation-location mapping) applied by D2 | REQ-001 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` and `docs/10_adr/adr_01_index.md` | Consumer scan candidates; read to confirm they stay unchanged under D5 (no new invariant citation, existing test-name rows keep passing) | D5 |

## Acceptance Criteria
- AC-1 (REQ-001): Every store entry in `db_08` (rag, session, workflow, eventbus, audit, mcp_dedup, mdq) names its connection owner and allowed exceptions, and the attribute count sentence matches six attributes.
- AC-2 (REQ-002): `rules/coding.md` has one row stating the connection-owner rule and linking to `db_08`.
- AC-3 (REQ-003, REQ-004): The static check passes on the current tree.
- AC-4 (REQ-005): The check fails on a fixture module that calls `sqlite3.connect()` outside the allowed set, including through an import alias and a `from sqlite3 import connect` binding.
- AC-5 (REQ-003): The check does not report text inside comments or docstrings.
- AC-6 (REQ-004, REQ-005): The `rag_pipeline_health_probe.py` decision is recorded with its reason; an exception record without a reason fails.
- AC-7 (REQ-001, REQ-002, REQ-003, REQ-006): `uv run python tools/run_validation_gates.py` passes for all changed files.

## Tests
- Unit tests for the new check (REQ-005, AC-4, AC-5, AC-6): allowed call site passes, disallowed call site fails, alias and `from` import resolution, comment/docstring text ignored, exception record without a reason fails, and the boundary-exception consistency test.
- Repository-scan test: extend `tests/tools/test_check_db_separation.py` (the existing `repo_scan`-marked live-repository test at `:31` covers the new check once the checker runs it); local `-m repo_scan` run required because the change touches `tools/check_db_separation.py` (`rules/toolchain.md`).
- Boundary test `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` is not modified; it must keep passing unchanged.
- Documentation gates for `docs/41_db/db_08_active_databases.md` and `rules/coding.md` selected by `uv run python tools/run_validation_gates.py`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`; this Plan changes no `scripts/` file).

## Documentation Impact
- Yes. `db_08`: new per-store attribute (boundary: who may open a connection and set its policy). `rules/coding.md`: one rule row. `tools/TOOL_DESCRIPTIONS.md`: the new check (drift gate). ADR-008 / `adr_01_index.md`: unchanged under D5 (no new invariant citation; the rule is a documented convention plus a checker, not an invariant).

## Assumptions
- The checker's allowed module set is built from the call sites that exist at implementation time; if a call site exists that is not in the inventory above, stop and report it instead of allowing it silently (Issue AI Implementation Instruction).
- No runtime behavior changes: connection handling, PRAGMA values, transaction handling, and the write gate stay untouched; the checker is a static gate only.
- `tools/` must not import `tests/`; the checker reimplements the minimal AST resolution itself (mirroring `_boundary_ast.py`'s decision shape), while the boundary test keeps its own policy records.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False unless stated) |
|---|---|---|---|---|
| UNK-01 | Where the check lives (tool versus widened boundary test) and whether `tools/` may reuse `tests/mcp_servers/mdq/_boundary_ast.py` | None left | Resolved as Design decision D1: `tools/check_db_separation.py` with its own resolver | False |
| UNK-02 | Whether listing module paths in `db_08` is allowed under `skills/DESIGN.md` implementation-location policy | None left | Resolved as Design decision D2 | False |
| UNK-03 | Whether R2 (PRAGMA placement) gets a static check | None left | Resolved as Design decision D4: written rule only | False |
| UNK-04 | `rag_pipeline_health_probe.py` decision | None left | Resolved as Design decision D3: option (a), recorded read-only exception | False |
| UNK-05 | Whether ADR-008 / `adr_01_index.md` must change | None left | Resolved as Design decision D5: no change; no new invariant citation | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_db_separation.py` | Modify | Medium | 10 | High (100% single author) | not rsynced; runs in the CI `lint` job and the deploy pre-deploy check |
| `tests/tools/test_check_db_separation.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Medium | 21 | High (100% single author) | not applicable (rsynced) |
| `rules/coding.md` | Modify | Low | 2 | High (96% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 140 | High (100% single author) | not applicable (not rsynced) |

## Design
**Path B classification**: five implementation target rows (> 3 files), a new enforced static-check behavior consumed by CI — Path B. No runtime-facing interface change and no schema change; Path B was triggered by the file count and the CI-facing checker scope.

**Architecture analysis** (checked in Step 3): `tools/check_db_separation.py` is a standalone checker (imports `ast`, `argparse`, `dataclasses`, `re`, `sys`, `tomllib`, `orjson`; adds `scripts/` to `sys.path`); the new check adds no new dependency and no new import direction. `.importlinter` contracts cover `scripts/` layers only; `tests/tools/test_check_db_separation.py` already imports `tools.check_db_separation`, the allowed test-to-tools direction. Reusing `tests/mcp_servers/mdq/_boundary_ast.py` from `tools/` would invert that direction, so the checker reimplements its minimal resolver (D1).

**Dependency graphing / consumer scan** (`uv run python tools/scan_change_consumers.py --seed tools/check_db_separation.py`, testmon state: used; candidates only): 14 candidates, all ADR citation rows (`docs/10_adr/adr_01_index.md:228-230` (`test_live_repository_has_no_violations`), `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:331-332` (`test_live_repository_has_no_violations`)) naming existing test functions of `tests/tools/test_check_db_separation.py`. No cited function is renamed or removed, so those rows stay valid; recorded as `not affected` and routed to D5 (no ADR change). No other consumer imports the checker's constants. Predictable fallout check: module size — `tools/check_db_separation.py` at 21,317 B against the 32,768 B tools gate; the new resolver and inventory fit under the gate but are recorded in Risks. Tool registry — the tool already has a `TOOL_DESCRIPTIONS.md` row (`:217`), which is a target row. Inventory change — `db_08` attribute count sentence (`:23`) is a target row. No new tool is added.

**Historical analysis** (churn 30d, via `fill_affected_areas.py`): values recorded in Affected areas; `tools/TOOL_DESCRIPTIONS.md` is high-churn (140) — risk noted there. No regression to localize.

**Operational dependency inspection**: no runtime process is affected (static check only); no database lock check applies because no `scripts/` module changes and no persisted schema is touched; `pip-audit` N/A: no dependency upgrade.

**Design decisions** (alternatives, compatibility impact):
- **D1 — check location**: `tools/check_db_separation.py`. It is the only static store-boundary check, runs in CI `lint` and the deploy pre-deploy check, already scans all of `scripts/`, already parses Python with `ast`, and has its own test file with the `repo_scan` convention. The boundary test is a test, not a check, and `tools/` cannot import `tests/mcp_servers/mdq/_boundary_ast.py` (import direction and contract, D1 architecture). Alternative (widened boundary test) rejected: no tool-registry entry, tests cannot host an enforcement check consumed by CI. Compatibility: the checker allowlist must cover the boundary test's exception modules (`scripts/shared/schema_fingerprint.py`, `scripts/shared/mcp_dedup.py`) and the four scanned layers' passing modules, or the two checks would enforce the same rule with different allowlists — prevented by the REQ-005 consistency test; the boundary test stays unchanged.
- **D2 — `db_08` content**: the `Connection owner` attribute names, per store, the owner module set and the exception categories with one-line reasons. This is the rule itself (a boundary-authority statement), consistent with the existing Schema authority precedent that already names one canonical module per store; it is not a behavior-location mapping comment prohibited by `skills/DESIGN.md` "Docs content policy — remove". The full machine-readable exception inventory (per-module records) stays in the checker; `db_08` keeps one line per store so the inventory remains the single statement of the rule, and the REQ-005 consistency test binds the checker constants to the `db_08` attribute values. Alternative rejected: keeping the whole module list only in the checker would leave the documented rule without its canonical statement in `db_08` and make the coding-rules pointer dangling.
- **D3 — `rag_pipeline_health_probe.py`**: option (a), keep it as a recorded read-only exception with the reason from its docstring (the helper logs the extension path on a load failure; the probe must not log the database or extension path). Option (b) changes `scripts/db/helper.py` behavior (logging), is larger than this issue's scope, and violates the no-runtime-change constraint. Recorded in the checker exception records and in `db_08`.
- **D4 — R2 (PRAGMA placement)**: written rule only, no static check. PRAGMA assignments occur inside the canonical DDL text strings of `scripts/db/schema_sql.py` (`:215-216`) and in a helper function in `scripts/eventbus/schema.py` (`:16`, `_apply_eventbus_pragmas`) that runs from within the eventbus owner module (`scripts/eventbus/db_conn.py:94`); a static check would need a call-graph definition of "connection-owner module set" beyond single-module AST resolution. `db_08` and `rules/coding.md` state R2 as part of the rule; only R1 is machine-enforced (consistent with AC-3/AC-4, which specify the connection-call check).
- **D5 — ADR citations**: no change to ADR-008 or `adr_01_index.md`. The connection-owner rule is a documented convention enforced by a checker; it does not become an ADR decision or invariant, so no approval record is needed (`docs/00_governance/governance_01_documentation-policy.md` ADR Change Protocol), and the existing verification rows are unaffected because no cited test is renamed (consumer scan recorded above).

**Rule shape** (module-based, not path-resolution): the checker decides by module membership — every `sqlite3.connect` call site in `scripts/` must be inside a store's allowed module set or inside an exception record; in-memory connections are exception records (`:memory:` cannot be resolved to a store statically and needs no runtime path). Exceptions carry a reason; a record without a reason fails (AC-6). Exception categories: in-memory, backup-API copy, read-only diagnostic (`mode=ro` URI). Call names counted: `sqlite3.connect` resolved through import bindings and aliases, mirroring `_boundary_ast.py`'s decision shape. Comment and docstring text is ignored (AC-5).

## Implementation steps
Work order: the documentation rows come first because the consistency test (step 3) reads the `db_08` attribute; the checker needs the documented rule to bind to.

1. **Phase 1: Documentation (rule statement)**
   - [ ] Add the `Connection owner` attribute to the seven store entries of `docs/41_db/db_08_active_databases.md` (owner module set plus exception categories with one-line reasons), update the attribute count sentence from five to six, following D2 and `skills/DESIGN.md` policy (REQ-001; AC-1). Add one Mandatory conventions row to `rules/coding.md` stating the rule and linking to `db_08`, without restating DDL, PRAGMA values, or Bandit rules (REQ-002; AC-2).
2. **Phase 2: Checker**
   - [ ] Implement the connection-owner check in `tools/check_db_separation.py`: per-store allowed module sets from the call-site inventory at implementation time (stop and report any call site not in the Background inventory), exception records with reason and category, AST resolution of `sqlite3.connect` through aliases and `from` imports, comment/docstring text ignored (REQ-003, REQ-004; AC-3, AC-5). Add the D3 probe exception as a recorded read-only exception with its docstring reason. Keep the existing checks and output shape unchanged.
3. **Phase 3: Tests**
   - [ ] Add unit tests in `tests/tools/test_check_db_separation.py` (REQ-005; AC-4, AC-6): allowed call site passes, disallowed fixture module fails, import alias and `from sqlite3 import connect` resolution, comment/docstring ignored, exception record without a reason fails; the `repo_scan`-marked live-tree run covers the new check (AC-3); add the consistency tests binding the checker allowlist to the boundary test's exception modules (D1) and to the `db_08` `Connection owner` lines (D2).
4. **Phase 4: Tool description**
   - [ ] Update the `check_db_separation.py` row in `tools/TOOL_DESCRIPTIONS.md` (REQ-006).
5. **Phase 5: Verification**
   - [ ] Run `uv run pytest tests/tools/test_check_db_separation.py tests/mcp_servers/mdq/`, local `-m repo_scan` run (the change touches the checker tool), `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, and `uv run python tools/run_validation_gates.py` for all changed files (AC-3, AC-7). N/A: no deploy step — no `scripts/` or `config/` change; `tools/` and docs are rsynced by deploy.sh.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_db_separation.py` | Unit tests for the new check + fixture modules (allowed, disallowed, alias, `from` import, comment/docstring, reason-less exception) | `uv run pytest tests/tools/test_check_db_separation.py` | Pass; new tests pass; existing test functions keep passing |
| `tools/check_db_separation.py` | Repository scan over `scripts/` (`repo_scan` mark) | `uv run pytest tests/tools/test_check_db_separation.py -m repo_scan` | Pass on the current tree (all call sites conforming; probe covered by its exception record) |
| `tests/tools/test_check_db_separation.py` | Consistency test against `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` exception records | `uv run pytest tests/tools/test_check_db_separation.py tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Pass; checker allowlist covers the boundary test's exception modules; boundary test unchanged and passing |
| `tools/check_db_separation.py` | Static quality gates | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `ruff check` | Pass; module stays under the 32,768 B tools size gate |
| `docs/41_db/db_08_active_databases.md`, `rules/coding.md`, `tools/TOOL_DESCRIPTIONS.md` | Documentation gates for the changed files | `uv run python tools/run_validation_gates.py` | Pass, including the `tools/`↔`TOOL_DESCRIPTIONS.md` drift row |

## Risks
- **Risk**: The `db_08` attribute (human rule) and the checker allowlist (machine copy) can drift. → **Mitigation**: the REQ-005 consistency test binds them; `run_validation_gates.py` covers `db_08` references; the documentation-drift checker reports `db_08` path references.
- **Risk**: The new checker overlaps with `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` on the four scanned layers; two checks with different allowlists would disagree. → **Mitigation**: the checker allowlist includes every module the boundary test already passes under its exception records and store rules; the consistency test fails on divergence; the boundary test is not modified.
- **Risk**: `tools/check_db_separation.py` grows (resolver plus inventory); gate headroom is 11,451 B. → **Mitigation**: the resolver is the minimal subset of the boundary AST shape (no call-graph analysis per D4); keep records compact; re-run the module-size check at implementation.
- **Risk**: A call site existing at implementation time that is not in the issue inventory would fail the new check. → **Mitigation**: the AI Implementation Instruction requires stopping and reporting instead of silently allowing it; the `repo_scan` test is the detector.
- **Risk**: The checker runs in the deploy pre-deploy check and the CI `lint` job, so a false positive blocks deployment. → **Mitigation**: it must pass on the current tree (AC-3); exceptions are explicit records with reasons, not silent allows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Documentation: `db_08` attribute and `rules/coding.md` row | Completed | — | 20261222-1815 |  |
| 2 | Implement the connection-owner check in `tools/check_db_separation.py` | Completed | — | 20261222-1815 |  |
| 3 | Add unit and `repo_scan` and consistency tests | Completed | — | 20261222-1815 |  |
| 4 | Documentation: `TOOL_DESCRIPTIONS.md` row | Completed | — | 20261222-1815 |  |
| 5 | Verification: targeted tests, local `repo_scan` run, mypy, ruff, documentation gates | Completed | — | 20261222-1815 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blockers identified | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-175557_01_docs_41_db_db_08_active_databases.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-175557_02_rules_coding.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-175557_03_tools_check_db_separation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-175557_05_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261222-092952_dbaccess002_sqlite-connection-owner-rule.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-170208
- **Evidence revision**: becd373bf5795aab8d1b3f910dd41fdf5da2b7d8
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `rules/coding.md`, `tools/check_db_separation.py`, `tests/tools/test_check_db_separation.py`, `tools/TOOL_DESCRIPTIONS.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Required Changes item 4; Background call-site inventory (checked in Step 2) | `tools/check_db_separation.py` | 2, 5 | AC-3, AC-4, AC-5, AC-6 | Validation plan rows 1, 4 | Confirmed by repository evidence |
| REQ-004 | Constraints; AC-3; Design decision D3 | `tools/check_db_separation.py` | 2, 5 | AC-3 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; Design decision D1 (consistency test) | `tools/check_db_separation.py` | 3, 5 | AC-4, AC-5, AC-6 | Validation plan rows 1, 2, 3 | Explicit in issue |
| REQ-005 | Testing Expectations | `tests/tools/test_check_db_separation.py` | 3 | AC-4, AC-5, AC-6 | Validation plan rows 1, 2, 3 | Explicit in issue |
| REQ-001 | Required Changes item 1; `docs/41_db/db_08_active_databases.md:23` (`five per-store attributes`) | `docs/41_db/db_08_active_databases.md` | 1 | AC-1 | Validation plan row 4 | Explicit in issue |
| REQ-002 | Required Changes item 3; `rules/coding.md:3` (no rule row found, checked in Step 2) | `docs/41_db/db_08_active_databases.md` | 1 | AC-1 | Validation plan row 4 | Explicit in issue |
| REQ-002 | Required Changes item 3 | `rules/coding.md` | 1 | AC-2 | Validation plan row 4 | Explicit in issue |
| REQ-006 | Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:217` | `tools/TOOL_DESCRIPTIONS.md` | 4 | AC-7 | Validation plan row 4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-175557 -->
