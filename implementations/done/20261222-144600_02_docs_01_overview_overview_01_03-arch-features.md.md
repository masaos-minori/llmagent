## Goal
- Rewrite the "WAL Checkpoint" step of the shutdown list in `docs/01_overview/overview_01_03-arch-features.md` to state ordering, bounded time, failure visibility, and an operator caution without constants or a "no data loss" claim, and delete the `memories_vec` legacy-name sentence (`REQ-002`: ordering, bound, visibility; `REQ-003`: operator caution; `REQ-004`: retired name; `REQ-005`: other statements preserved).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: list item 4 "WAL Checkpoint" (`:70` at generation time) and one sentence of "Scope of sqlite-vec Extension Application" (`:61`).
- Out of scope: see the Out of Scope section.

## Assumptions
- Step 3a re-verification: `scripts/agent/repl.py` persists diagnostics then memory from one snapshot before the checkpoint; the operations document (`agent_10_01_operations-and-observability-startup-and-health.md`, "Resource Cleanup on Shutdown") orders `persist_snapshot`, `checkpoint` (PASSIVE to TRUNCATE fallback, retried only while the deadline allows), `backup` (published atomically), and `report`; `_backup_step` in `scripts/agent/wal_checkpoint_manager.py` copies only the `-wal` file to a `.partial` path, fsyncs, compares the copied size with the source size, and publishes under the final name only on a match. No content hash and no copy of the main database file exist. The Plan claims hold.
- `UNK-01` (Plan) resolved by recommendation: the attempt count and the backup naming rule get no documentation owner; the Overview drops them and points to the operations document and the code. The owner may ask for a short statement in the operations document in a separate Issue.
- `UNK-02` (Plan): the same retired-name sentences in `db_03_architecture_and_schema-migration-and-scaling.md:66` and `db_05_api_and_operations-protocol-and-backend.md:26` `:32` are outside this Plan; propose a separate Issue to the owner. The removed-name check is run at implementation (the Validation plan).
- Overlap judgment (Step 2): the overview003 Plan edits other Overview pages and the open procedure for `overview_01_02` edits another page; this page has no other open edit. No conflict.
- Steps 1 to 3 of the shutdown list and the sentences before the list stay unchanged.

## Design decisions
- Say what the step is (a checkpoint with a bounded retry fallback and a conditional backup) and where the detail lives; state the caution as a fact about the backup, not as a recovery procedure.
- Keep the trailing evidence label `(Explicit in code — ...)` unchanged.

## Alternatives considered
- Keep the constants and add the caution: rejected because the constants have no documentation owner and drift from the code (Plan Reason for Change).

## Implementation
### Target file
`docs/01_overview/overview_01_03-arch-features.md`

### Procedure
1. Replace the body of list item `4. **WAL Checkpoint** — ...` (from `Executes a WAL checkpoint` up to, not including, the trailing `(Explicit in code — `agent/wal_checkpoint_manager.py`, `agent/repl.py`)`) with: `Runs after diagnostics and memory persistence, inside the same shutdown deadline, and checkpoints the WAL of `session.sqlite` before the connection closes (a PASSIVE checkpoint with a TRUNCATE fallback, retried only while the deadline allows). A checkpoint that does not complete, or a retry that runs out of time, is recorded on the step record and reported at the end of shutdown; no exception is raised and the process terminates normally. When the checkpoint does not succeed, a defensive backup of the WAL file is attempted and published only after a size check. Caution: a failed checkpoint needs attention (check the shutdown report and watch WAL file growth), and the published backup is a size-checked copy of the WAL file alone, so it is not proof of full recovery. Step detail: [agent_10_01_operations-and-observability-startup-and-health.md](../23_agent/agent_10_01_operations-and-observability-startup-and-health.md).`
2. In "Scope of sqlite-vec Extension Application", delete the sentence ` `memories_vec` is the legacy name of the session vector table and `db/schema_sql.py` declares no such table.` (with its leading space), so the paragraph ends with the sentence `This intentional separation restricts vector operations to the two databases that own vector tables.` followed by the unchanged `(Explicit in code — `db/helper.py`)`.

### Method
- Use `Edit` with exact old text, one Edit per numbered item. After the edit run `rg -n "no data loss|memories_vec|3 attempts" docs/01_overview/overview_01_03-arch-features.md` (expect no match).

### Details
- Do not add a retry count, a backup file naming rule, a function list, or recovery commands (`REQ-005`).
- Do not edit steps 1 to 3 of the list, the `/stats` sentence, or the FTS-only fallback and replay statements elsewhere on the page.

## Compatibility considerations
- The removed-name check (`tools/check_docs_consistency.py`, `removedfiles`) only exempts historical lines; it does not require the deleted sentence (Plan Step 3). Run it to confirm.
- The link target `agent_10_01_...md` exists and is the owner of the shutdown detail.

## Security considerations
- N/A: documentation only. The caution reduces the risk that an operator skips a failed checkpoint.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_session_persister.py tests/agent/memory -q` (evidence run; no code change).
- `uv run python tools/check_docs_consistency.py` and `uv run python tools/run_validation_gates.py` report no new finding.
- The `rg` check in Method returns no match.

## Completion criteria
- The WAL step names the order and the shared deadline, states failure visibility, and carries the operator caution, with no "no data loss" claim, attempt count, or backup naming rule (`REQ-002`, `REQ-003`).
- No `memories_vec` narrative remains on this page (`REQ-004`).
- The FTS-only fallback and replay statements are unchanged (`REQ-005`) and the checks report no new finding (`REQ-006`).

## Out of Scope
- The operations document, `db_03` and `db_05` retired-name sentences, the `MemoryLayer` docstring in code, and every other page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the "WAL Checkpoint" list item | Completed | 20261222-155011 | 20261222-155027 | Caveat: `UNK-01` resolved by recommendation; see Assumptions Files: docs/01_overview/overview_01_03-arch-features.md |
| 2 | Delete the `memories_vec` sentence | Completed | — | 20261222-155027 |  |
| 3 | Run the evidence tests, the consistency check, and the validation gates (`rules/tool-gates.md`) | Completed | 20261222-155027 | 20261222-155027 | test_session_persister 46 pass; tests/agent/memory 370 pass; check_docs_consistency --domain overview,db pass (bare call now needs --domain); gates pass; rg no match; documentation-only |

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
- **Requirement ID**: `REQ-002` (ordering and bounded shutdown), `REQ-003` (operator caution), `REQ-004` (retired name), `REQ-005` (preserved statements), `REQ-006` (checks)
- **Source issue**: issues/20261222-113439_overview004_overview-memory-wal-accuracy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-130024_overview004_overview-memory-wal-accuracy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144600
- **Related target files**: `docs/01_overview/overview_01_03-arch-features.md`
