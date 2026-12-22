# Define and enforce one connection owner per SQLite store

## Priority
Medium

## Summary
State, for each of the seven SQLite stores, which modules may open a connection
(`sqlite3.connect()`) and set connection-policy PRAGMAs. Record it as a store attribute,
point to it from the coding rules, and add a static check that fails when a connection is
opened outside the allowed modules. Re-confirm, by reference only, the existing single-DDL
rule and the existing SQL text rules.

## Background
- ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) separates the
  seven stores by owner; INV-09 gives each store its own lifecycle policies, and INV-19
  forbids shared paths and cross-store access (`Documentation only`).
- `SQLiteHelper` serves only `rag`, `session`, and `workflow` (`scripts/db/helper.py`
  `DbTarget`, `Explicit in code`). The other stores open their own connections by design:
  - `eventbus.sqlite`: Event Bus service (`docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4).
  - `mcp_dedup.sqlite`: shared MCP dispatcher, "not backed up or served by `SQLiteHelper`"
    (`db_01` section 2, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`).
  - `audit.sqlite`: Audit Writer process, the only writer (`docs/41_db/db_10_audit_store.md`, ADR-018).
  - `mdq.sqlite`: MDQ MCP server (`db_01` section 2).
- Current `sqlite3.connect()` call sites under `scripts/` (`Explicit in code`, Confidence:
  High, `rg -n "sqlite3\.connect\(" scripts` on 2026-12-22):
  - rag / session / workflow: `scripts/db/helper.py` (connection owner);
    `scripts/db/rotation.py` (backup API copy); `scripts/db/recovery_drill.py`
    (`mode=ro` on an isolated copy); `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`
    (`mode=ro` on `rag.sqlite`).
  - eventbus: `scripts/eventbus/db_conn.py` (`open_db()`); `scripts/eventbus/db_tools.py`
    (integrity check and backup copy).
  - audit: `scripts/audit_store/store.py`, `scripts/audit_store/maintenance_store.py`,
    `scripts/audit_store/maintenance_backup.py`.
  - mcp_dedup: `scripts/shared/mcp_dedup.py` (its module docstring already states "Every
    `sqlite3.connect()` stays here").
  - mdq: `scripts/mcp_servers/mdq/mdq_service.py`, `scripts/mcp_servers/mdq/health_check.py`.
  - In-memory only: `scripts/shared/schema_fingerprint.py`, and the scratch connection in
    `scripts/mcp_servers/mdq/health_check.py`.
- Connection-policy PRAGMA assignments (`journal_mode`, `synchronous`, `busy_timeout`,
  `foreign_keys`) occur in `scripts/db/helper.py`, `scripts/eventbus/schema.py`
  (`_apply_eventbus_pragmas`, called from `scripts/eventbus/db_conn.py`),
  `scripts/shared/mcp_dedup.py`, `scripts/audit_store/store.py`,
  `scripts/audit_store/maintenance_store.py`, and the canonical DDL text of
  `scripts/db/schema_sql.py` (`Explicit in code`). The values differ by store on purpose,
  for example `synchronous=FULL` for the audit store.
- What is enforced today (`Explicit in code`):
  - `tools/check_db_separation.py` checks table ownership, cross-DB `REFERENCES`, store path
    separation, sqlite-vec scope, `ATTACH` and schema-qualified access, and table-name
    overlap. It does not check where a connection is opened.
  - `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (with
    `tests/mcp_servers/mdq/_boundary_ast.py`) resolves `sqlite3.connect` and `SQLiteHelper`
    call sites through the parsed tree and checks them for `mcp_servers/mdq`,
    `mcp_servers/rag_pipeline`, `agent`, and `shared` only, with exception records (rule,
    module, reason, owner, expiry). It does not scan `db`, `eventbus`, `audit_store`, or `rag`.
- No document in `rules/`, `skills/DESIGN.md`, or `docs/41_db/` states which modules may
  open a connection to a store (checked on 2026-12-22).
- `docs/41_db/db_08_active_databases.md` maintains the store inventory with "five per-store
  attributes: Owner, Config source, Schema authority, Lifecycle, and recovery
  classification" (`Documentation only`). Schema authority already names one canonical DDL
  source per store.
- Existing SQL text rules: `rules/coding.md` Bandit priority findings (B608, parameterized
  queries) and Suppression governance (`# nosec` needs an inline justification).

## Problem
The ownership of a store is decided in the ADR, but the modules allowed to open a connection
to it are not written down and are checked only for four layers. A new module can open any
store with `sqlite3.connect()`, with its own PRAGMAs, and bypass the owner's policies (for
example the write gate of `SQLiteHelper`, or the audit store's single-writer rule) without
any check failing.

## Reason for Change
The survey of SQLite access under `scripts/` on 2026-12-22 found the call sites consistent
with ADR-008 today, but the rule exists only as an implicit pattern. Writing it down and
checking it now is cheap while every call site is known and conforming. No incident makes
this time-sensitive.

## Implementation Intent
- Treat the store's owner (ADR-008, `db_08`) as the source of the rule: one connection-owner
  module set per store. Do not move any existing connection into `SQLiteHelper`: the
  separate connections of eventbus, audit, mcp_dedup, and mdq are intended.
- Record the connection-owner module set as a store attribute in `db_08`, next to Schema
  authority, so the inventory remains the single place for per-store facts.
- Keep the rule statement short in `rules/coding.md` and point to `db_08` for the per-store
  list.
- Enforce R1 (where a connection is opened) with a static check over all of `scripts/`.
  Reuse the existing AST approach and exception-record shape of the boundary test where
  practical, instead of matching text. Where the check lives (a new check in
  `tools/check_db_separation.py`, or a widened boundary test) is decided in the Plan; avoid
  two checks that enforce the same rule with different allowlists.
- Allowed non-owner call sites are explicit exceptions with a reason: in-memory connections,
  backup-API copies, and read-only (`mode=ro`) diagnostic connections.
- R2 (connection-policy PRAGMAs set only in the store's connection-owner module set) is
  stated in the rule. Whether it is also checked statically is decided in the Plan.
- R4 (one canonical DDL source per store) and R6 (parameterized SQL, justified `# nosec`)
  are re-confirmed by reference to `db_08` Schema authority and `rules/coding.md`; no new
  wording that restates them.

## Target Files or Areas
- `docs/41_db/db_08_active_databases.md` (store inventory, new attribute)
- `rules/coding.md` (one rule row pointing to `db_08`)
- `tools/check_db_separation.py` and `tests/tools/test_check_db_separation.py`, or
  `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` and `tests/mcp_servers/mdq/_boundary_ast.py`
  (Unknown: decided in the Plan)
- `tools/TOOL_DESCRIPTIONS.md` (only if `tools/check_db_separation.py` changes)
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` and
  `docs/10_adr/adr_01_index.md` verification text (only if the new check is cited as INV
  evidence; Unknown)

## Required Changes
- Add a connection-owner attribute to every store entry in `db_08` (seven stores), listing
  the modules allowed to open a connection and to set connection-policy PRAGMAs, and update
  the attribute count sentence.
- List the allowed exceptions per store with a one-line reason each (in-memory, backup copy,
  read-only diagnostic).
- Add one row to `rules/coding.md` Mandatory conventions: a SQLite connection is opened and
  its connection-policy PRAGMAs are set only in the store's connection-owner modules listed
  in `db_08`; the canonical DDL and SQL text rules stay as `db_08` Schema authority and the
  Bandit rules state them.
- Add a static check that reports every `sqlite3.connect` call site under `scripts/` that is
  not in the allowed set, resolved through imports and aliases, not by text matching.
- Record the decision on `rag_pipeline_health_probe.py` (see Unresolved Questions) in the
  allowed set or in the code, whichever the decision selects.

## Constraints
- No change to connection behavior, PRAGMA values, transaction handling, or the write gate.
- Documentation under `docs/` and `rules/` changes is written in English
  (`rules/skill-runtime.md` Output language).
- `db_08` MUST NOT gain an implementation-location mapping beyond the module names the rule
  needs; apply `skills/DESIGN.md` "Docs content policy — remove" and "Avoid
  implementation-reference duplication". If listing module paths in `db_08` conflicts with
  that policy, keep the list in the checker and state only the owner in `db_08` (decide in
  the Plan).
- The check must pass on the current tree without code changes, except for the
  `rag_pipeline_health_probe.py` decision.
- Adding the check MUST NOT change ADR-008 Decision or Invariant text. If the Plan concludes
  the rule must become an ADR decision, that needs a maintainer approval record per
  `docs/00_governance/governance_01_documentation-policy.md` ADR Change Protocol.

## Acceptance Criteria
- Every store entry in `db_08` (rag, session, workflow, eventbus, audit, mcp_dedup, mdq)
  names its connection owner and its allowed exceptions, and the attribute count sentence
  matches the number of attributes.
- `rules/coding.md` has one row stating the connection-owner rule and linking to `db_08`.
- The static check passes on the current tree.
- The static check fails on a fixture module that calls `sqlite3.connect()` outside the
  allowed set, including through an import alias and a `from sqlite3 import connect` binding.
- The check does not report text inside comments or docstrings.
- The `rag_pipeline_health_probe.py` decision is recorded with its reason.
- `uv run python tools/run_validation_gates.py` passes for all changed files.

## Testing Expectations
- Unit tests for the new check: allowed call site passes, disallowed call site fails, alias
  and `from` import resolution, comment/docstring text ignored, exception record without a
  reason fails.
- A repository-scan test that runs the check over `scripts/` (marked `repo_scan`, per
  `rules/toolchain.md`), and a local `-m repo_scan` run because the change touches
  `tools/check_db_separation.py` or the boundary test.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, and the
  documentation gates selected by `tools/run_validation_gates.py`.

## Documentation Impact
Yes.
- `db_08`: new per-store attribute (boundary: who may open a connection and set its
  policy).
- `rules/coding.md`: one rule row.
- `tools/TOOL_DESCRIPTIONS.md`: the new check, if it is added to
  `tools/check_db_separation.py`.
- ADR-008 / `adr_01_index.md`: only if the check is cited as evidence for an invariant.

## Out of Scope
- File naming conventions for SQL-bearing modules (`*_repo`, `*_ops`, `*_store`,
  `*_queries`) and any file rename.
- A transaction-boundary rule (which module commits).
- Moving or unifying DDL sources (`scripts/db/schema_sql.py`, `scripts/eventbus/schema.sql`,
  `scripts/audit_store/ddl.py`, `scripts/shared/mdq_schema.py`,
  `scripts/shared/mcp_dedup_schema.py`).
- Changing PRAGMA values or connection options of any store.
- Routing any existing connection through `SQLiteHelper`.
- The ADR-008 `SQLiteHelper` target-count correction (companion issue).

## Dependencies
- Related: `issues/20261222-092911_dbaccess001_adr008-helper-target-count.md` corrects the
  ADR text this issue cites for the helper target set. Preferred order: that issue first; no
  hard dependency.
- Prior work that this issue must not duplicate:
  `plans/done/20261127-192529_mdqmcp009_mdq-rag-boundary-rules.md` (the boundary test and its
  exception records).

## Unresolved Questions
- Decision needed: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` opens
  `rag.sqlite` directly with `mode=ro` instead of through `SQLiteHelper`. Its docstring gives
  the reason: the helper logs the extension path on a load failure, and the probe must not
  log the database or extension path (`Explicit in code`). Options: (a) keep it as a
  recorded read-only exception with that reason; (b) route it through `SQLiteHelper`
  `read_only` mode, which first needs a helper change so that no path is logged. Option (b)
  changes `scripts/db/helper.py` and is larger than this issue's scope.
- Needs confirmation: where the check lives (`tools/check_db_separation.py` versus the
  widened boundary test), and whether `tools/` code may reuse `tests/mcp_servers/mdq/_boundary_ast.py`
  or needs its own resolver.
- Needs confirmation: whether listing module paths in `db_08` is allowed under
  `skills/DESIGN.md` "Docs content policy — remove" (implementation-location mapping), or
  whether the module list stays only in the checker.
- Needs confirmation: whether R2 (PRAGMA placement) gets a static check or stays a written
  rule. Its current sites include a helper function in `scripts/eventbus/schema.py` and PRAGMA
  lines inside the canonical DDL text of `scripts/db/schema_sql.py`, so a check needs a
  precise definition of "connection-owner module set".

## AI Implementation Instruction
- Do not change runtime behavior of any `scripts/` module, except as the recorded
  `rag_pipeline_health_probe.py` decision requires.
- Do not rename files and do not move DDL.
- Build the allowed set from the call sites that exist at implementation time; if a call
  site exists that is not listed in this issue, stop and report it instead of allowing it
  silently.
- Do not restate DDL, PRAGMA values, or the Bandit rules in the new documentation; link to
  their sources.
- Stop and ask if the Plan's answer to an Unresolved Question is not recorded.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-092952
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `rules/coding.md`, `tools/check_db_separation.py`, `tests/tools/test_check_db_separation.py`, `tests/mcp_servers/mdq/test_mdq_rag_boundary.py`, `tests/mcp_servers/mdq/_boundary_ast.py`, `tools/TOOL_DESCRIPTIONS.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`
