# Resolve the stale production mdq.sqlite store

## Priority
High

## Summary
The deployed mdq store at `/opt/llm/db/mdq.sqlite` still has the `chunks` shape it was created
with in October 2026 and lacks the three columns the canonical mdq DDL now declares, so
`mdq-mcp` refuses to start against it and one environment gate fails on the development
machine. Resolve the store state with the documented archive-and-recreate procedure, then
decide whether the repository should detect this state.

## Background
Confirmed by repository and runtime evidence (2026-11-30):

- Canonical shape: `scripts/shared/mdq_schema.py` `_CHUNKS_DDL` declares 19 columns, including
  `original_char_count`, `is_truncated`, and `section_content_hash`.
- Deployed shape: `PRAGMA table_info(chunks)` on `/opt/llm/db/mdq.sqlite` returns 16 columns
  and none of those three. The file is 11182080 bytes, last modified 2026-10-20 18:27,
  `PRAGMA user_version` is 0, and it holds 172 `documents` rows and 2403 `chunks` rows.
- Startup behavior: the store identity check raises with
  `scripts/shared/schema_fingerprint.py:65` `REFUSAL_MESSAGE` — stop the service, archive the
  database if required, remove or rename it, and create a new one from the current schema.
  ADR-008 records this as the operator action; nothing is migrated, stamped, or repaired
  automatically.
- Documented rebuild for this store: the `mdq.sqlite` section of `docs/41_db/db_08_active_databases.md`
  — stop the server, delete the `db_path` file for a clean index, start the server so it
  recreates the tables, re-run `index_paths` over the `allowed_dirs` roots, confirm with `stats`.
- Deploy coverage: `deploy/init_db.sh` creates and fingerprint-verifies `workflow.sqlite`,
  `rag.sqlite`, and `session.sqlite` and initializes the dedup store; it never resolves,
  creates, or verifies `mdq.sqlite`. `deploy/deploy.sh` installs the `mcp_mdq` binary and
  copies `config/mdq_mcp_server.toml`, and no deploy step checks the mdq store's shape.
- Test coupling: `config/mdq_mcp_server.toml:16` sets `db_path = "/opt/llm/db/mdq.sqlite"`
  with no environment indirection, and `tests/agent/test_http_lifecycle_env_allowlist_integration.py:38`
  reads the repository `config/` directory, so the startup gate measures the shape of the
  machine's deployed store. CI run `46394306552` has no such file and passes that test; locally
  it is the 17th failure in the same suite run.
- Process state: no `mdq-mcp` process is running on this host (`ps`, 2026-11-30), and the
  production configuration's `allowed_dirs` is `["/opt/llm/docs"]` (`/opt/llm/config/mdq_mcp_server.toml:13`),
  which exists.
- Stale record: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md:52` records the same
  path as 57344 bytes with 0 documents at its evidence revision, which does not match the
  measured file today. Needs confirmation.

## Problem
`mdq-mcp` cannot open the deployed store: the identity check raises before any read or write.
Two consequences follow. The mdq store, one of the six ADR-008 stores, is unusable in
production. And
`TestMinimalEnvironmentStartsEveryServer::test_each_subprocess_server_starts_under_filtered_env`
fails on the development machine, so every local full-suite run carries a red test that reads
like a credential-isolation regression.

## Reason for Change
`plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` documents the production-readiness
criteria for this server, and a store that cannot start satisfies none of them. At the same
time the failing gate cannot distinguish a real environment-allowlist regression from this
store-state drift, which removes the signal the gate exists to produce.

## Implementation Intent
Two separable parts, in this order.

- Operational resolution (maintainer action, not repository automation): bring the deployed
  store to the canonical shape through the documented archive-and-recreate procedure, re-index
  the `allowed_dirs` roots, and confirm with `stats`. Repository code performs no archive,
  delete, or migration.
- Repository-side decision, taken only after the operational step is settled: either extend the
  deploy-side verification so the mdq store's identity is checked the way the `workflow`, `rag`,
  and `session` stores are, or remove the gate's dependence on the deployed store so it measures
  the environment filter alone. Choose one; do not build both.

## Target Files or Areas
- `/opt/llm/db/mdq.sqlite` (deployed store; operational)
- `deploy/init_db.sh` and `deploy/deploy.sh` (if the deploy-side verification is chosen)
- `tests/agent/test_http_lifecycle_env_allowlist_integration.py` and `config/mdq_mcp_server.toml`
  (if gate isolation is chosen)
- `scripts/shared/mdq_schema.py` and `scripts/mcp_servers/mdq/db_schema.py` (read only: the
  canonical shape and the table creator)

## Required Changes
- Take the measured delta in Background as the starting state of the resolution.
- Decide which resolution path is taken and record the decision.
- If the store is recreated: stop `mdq-mcp`, rename the `db_path` file, start the server so it
  recreates the tables, re-run `index_paths` over the production `allowed_dirs` roots, and
  confirm with `stats` against the pre-resolution counts of 172 documents and 2403 chunks.
- If the deploy-side check is chosen: add the mdq store's identity verification to the deploy
  verification sequence with the same fail-closed posture the existing fingerprint gate uses.
- If gate isolation is chosen: give the started child a sandbox `db_path` so the gate no longer
  depends on the deployed store, keeping the credential-filter assertions unchanged.
- Re-verify the failing node after the store state is resolved.

## Constraints
- ADR-008 and `REFUSAL_MESSAGE`: no automatic migration, version stamping, or repair. A
  mismatch stays fail-closed; the identity check must not be weakened, bypassed, or made
  permissive.
- `deploy/init_db.sh` posture: the script never mutates, archives, or deletes a database. Any
  added check keeps that posture.
- Production file operations (stop the service, rename the file, re-index) are maintainer
  actions that need explicit confirmation, not repository automation.
- `mdq.sqlite` is a derived store rebuildable from the Markdown sources, but re-indexing needs
  the `allowed_dirs` roots present and the server token in the environment.
- The gate must keep starting real child processes; replacing it with an in-process mock is out
  of bounds.

## Acceptance Criteria
- AC-1: `PRAGMA table_info(chunks)` on the file at the configured `db_path` reports the
  canonical 19-column shape, or the maintainer records that the stale file is retired out of
  service and a canonical-shape store stands at `db_path`.
- AC-2: `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q` exits 0.
- AC-3: `mdq-mcp stats` reports the re-indexed document and chunk counts, or the decision to
  keep the index empty is recorded with its reason.
- AC-4: `bash deploy/init_db.sh` still exits 0, and if a mdq check was added it reports the
  store state instead of repairing it.
- AC-5: no repository code archives, renames, deletes, or migrates a production database.

## Testing Expectations
- Manual verification: the `PRAGMA table_info` comparison against `scripts/shared/mdq_schema.py`,
  and `mdq-mcp stats` after re-indexing.
- Targeted: `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q`.
- Related modules if gate isolation is chosen: the mdq startup and config-discovery modules under
  `tests/mcp_servers/mdq/` that pin `db_path` resolution.
- Deployment: `bash deploy/init_db.sh` in the sandboxed deployment test path
  (`tests/deploy/`) when a deploy-side check is added.
- Gate: `uv run python tools/check_docs_structure.py` and `tools/check_docs_content_policy.py`
  if a document is touched.

## Documentation Impact
The current mdq column contract in `docs/22_mcp/mcp_04_04_mdq.md` and the rebuild procedure in
`docs/41_db/db_08_active_databases.md` already state the intended shape and the operator action,
so neither needs a change for the operational step alone. If a deploy-side check or a sandboxed
gate path is added, document in the affected sub-document what the check verifies and what a
mismatch means operationally, following the fail-closed wording the four domains already use.
Do not record a measured production state (file size, row counts, dates) in a document: those
are the issue's evidence, not stable claims.

## Out of Scope
- Any automatic migration, `ALTER TABLE` path, or schema-version stamping mechanism.
- `tests/integration/test_call_state_*_across_processes.py` and their `args_hash` fixture gap:
  tracked by `issues/20261130-204215_mcpdl007_fix-call-state-tests.md`.
- The `rag`, `session`, `workflow`, and dedup stores, which already pass the fingerprint gate.
- The `Governance Docs Consistency` job failure, which has an unrelated cause.

## Dependencies
- `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` (open) — records this server's
  production-readiness criteria; blocks its performance and recovery criteria, which cannot be
  measured while the store cannot start.
- `docs/41_db/db_08_active_databases.md` — the procedure this issue executes.
- `issues/20261130-204215_mcpdl007_fix-call-state-tests.md` — independent. Neither depends on the other, but master's CI test job
  turns green only after both are resolved; either order is safe.

## Unresolved Questions
- Which resolution the maintainer wants: recreate the deployed store, or keep it and isolate the
  gate. Needs confirmation before any production file operation.
- Whether a deploy-side mdq identity check is wanted at all, or the mdq store is deliberately
  left outside the deploy verification because it is a derived store. Needs confirmation.
- Why the mdqmcp010 plan's recorded store state (57344 bytes, 0 documents) differs from the
  measured file (11182080 bytes, 172 documents, 2403 chunks): a different path, a re-index
  between the two measurements, or a stale claim. Needs confirmation.
- Whether the 172 documents and 2403 chunks can be reproduced from the current `allowed_dirs`
  roots, or whether the source set changed since 2026-10-20 and the rebuild yields a different
  index. Needs confirmation.

## AI Implementation Instruction
Do not run any production file operation, service stop, or database rename on your own: propose
the exact operator steps and wait for confirmation. Repository-side changes stay on one of the
two chosen paths only; never weaken `scripts/shared/schema_fingerprint.py`'s refusal, never add
a migration, and never delete or archive a database from code. If the deploy-side path is
chosen, extend the existing fail-closed verification instead of writing a new gate mechanism. If
the isolation path is chosen, keep every credential-filter assertion of the gate intact and
change only how the child resolves its mdq store path. Report the store-state evidence you
measured before proposing any change.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan (filed from a `code-implementation` end-of-batch
  validation run)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-204216
- **Related target files**: `/opt/llm/db/mdq.sqlite`, `deploy/init_db.sh`, `deploy/deploy.sh`,
  `tests/agent/test_http_lifecycle_env_allowlist_integration.py`, `config/mdq_mcp_server.toml`,
  `scripts/shared/mdq_schema.py`, `scripts/mcp_servers/mdq/db_schema.py`
