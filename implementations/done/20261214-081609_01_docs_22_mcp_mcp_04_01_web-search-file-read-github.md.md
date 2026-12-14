## Goal
- Reword the `**Audit layers:**` line of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` to the sibling server-entry form: Layer2 `mcp_tool_exec` as one shared audit record per dispatched call appended through the audit client with `service` stamped as `github`, Layer3 none, no dedicated audit log, and one clause naming the application log as not audit evidence with its owners cited (`REQ-001`: store destination and audit client; `REQ-002`: `service` stamped `github`; `REQ-003`: not-audit-evidence clause without the counted-failure wording; `REQ-004`: layer vocabulary kept; `REQ-005`: neighbor lines unchanged; `REQ-006`: owners cited, nothing copied).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target lines 120-131 and the sibling form immediately before editing: the sibling Plans doc001 and doc003 edit other passages of the same chapter (Plan Assumptions); doc001's three passages are in other files, so no overlap finding applies to this target.
- Plan `UNK-01` (recommended, proceeded per memo2's owner-confirmation policy): keep the Layer1/Layer2/Layer3 vocabulary and restate only what each layer carries, because four documents already use it. The MCP chapter owner confirms.
- Plan `UNK-02` (recommended): leave the counted-failure warning wording to `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 288 and state only that the application log is not audit evidence.
- Plan `UNK-03` (out of scope here): the file-read entry at line 83 ("file-read-mcp writes no audit log (no shared or dedicated layer)", re-verified 2026-12-14) is reported as a follow-up Issue decision for the owner in the Plan's verification phase; no wording change is made in this cycle.
- Plan `UNK-04` (recommended): keep "Layer3 none" plain as the siblings do and carry the "appended through the audit client" wording in the Layer2 clause.
- AC-1's chapter-wide phrase search must be run case-insensitively (`rg -n -i -F`): the boundary statement at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 287 begins `Per-server`, so the case-sensitive form hits only the target line 130 today. The rewritten line must not reuse the phrase in any case.

## Design decisions
- Match the sibling wording measured 2026-12-14 at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48 and 71 and `docs/22_mcp/mcp_04_04_mdq.md` line 48 (Plan Design Ownership boundary), and keep the line as one line in the file's existing style (Plan Implementation Intent).
- Name the stamped value as `github`, not `github-mcp`: `server_key = "github"` (`scripts/mcp_servers/github/github_server.py` line 383) is what `build_audit_client(self.server_key)` (`scripts/mcp_servers/server.py` line 485) stamps as `service`; the `"service": "github-mcp"` value at `github_server.py` line 222 is the `/health` payload's own field (Plan Risk 2).
- Cite owners by relative link only, in the form the document already uses (`[mcp_02_03_audit-logging-and-errors.md](mcp_02_03_audit-logging-and-errors.md)` at line 63); no module is named as the place a behavior lives (`skills/DESIGN.md` "Docs content policy — remove").

## Alternatives considered
N/A: the rewrite target is the sibling form fixed by the Plan; naming the counted-failure warning here (`UNK-02`'s rejected option) was rejected because another document owns that wording.

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Procedure
- Replace line 130 (`**Audit layers:**` line) with the sibling-form line below; do not touch line 122 (`**Audit:**` bullet), line 129 (`**Logs:**` line), the `**Health:**` line, or the file-read entry at line 83.

### Method
- One Edit of one line. Recommended replacement text (one line):

  **Audit layers:** Layer1 `tool_exec`, Layer2 `mcp_tool_exec` (one shared audit record per dispatched tool call, appended through the audit client, which stamps `service` as `github` for this server and writes to the single audit store), Layer3 none. There is no dedicated audit log file: this server's application log is not audit evidence ([mcp_06_10](mcp_06_10_health-reasons-and-error-kinds.md)); the record shape and how to read these records are owned by [mcp_02_03](mcp_02_03_audit-logging-and-errors.md) and [mcp_06_05](mcp_06_05_reading-audit-logs.md).

### Details
- Anchor (line 130, measured 2026-12-14): "**Audit layers:** Layer1 (Agent/MCP shared): `tool_exec` / Layer2 (per-server application log): `mcp_tool_exec` / Layer3 none (the intent and completion records are appended through the audit client)".
- The recommended line does not reuse the phrase "per-server application log" in any case, which is what makes AC-1's chapter-wide search non-vacuous.
- The intent-and-completion wording of the current parenthetical is dropped from Layer3 (siblings state "Layer3 none" plainly) and the audit-client wording moves into the Layer2 clause (`UNK-04`); the facts about the two GitHub records stay stated by the `**Audit:**` bullet at line 122, which this edit must not change (`REQ-005`).
- Verification results for this cycle, measured before the edit at head 17ffba811. `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`:130 read as recorded in the Anchor, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`:122 names the audit store, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`:129 holds the log path, and `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`:83 states no audit layer for that server.
- Sibling form re-read before the edit at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`:48 and `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`:71, `docs/22_mcp/mcp_04_04_mdq.md`:48, and the boundary rule at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`:279-289.
- Code facts re-read before the edit at `scripts/mcp_servers/github/github_server.py`:383, `scripts/mcp_servers/server.py`:485, and `scripts/mcp_servers/github/github_server.py`:222.
- Verification results after the edit. The case-sensitive phrase search reports no hit in the chapter, the case-insensitive search over docs hits only `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`:287, and the log-path search hits only `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`:129. The counted-failure phrase is absent from the target and the diff is one line.
- UNK-03 report for the owner, unchanged in this cycle. `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`:83 states that file-read-mcp writes no audit log with no shared or dedicated layer, which reads against the chapter rule at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`:279-289 that every dispatched call appends one record through the audit client. The Plan keeps this as an owner decision for a follow-up Issue, so no wording change was made here.

## Compatibility considerations
- Four documents carry the layer vocabulary: the target's `**Audit layers:**` line, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48 and 71, and `docs/22_mcp/mcp_04_04_mdq.md` line 48. The edit aligns one of them with the other three and changes no other document (`AC-5`).
- The line must stay consistent with the chapter rule at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289 and with the `**Audit:**` bullet at line 122 of the same entry, which already names the audit store.

## Security considerations
N/A: documentation-only wording change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n -F "Layer2 (per-server application log)" docs/22_mcp/` — no hit (AC-1, Validation plan row 1).
- `rg -n -i -F "per-server application log" docs/` — only `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 287 (AC-1, Validation plan row 2).
- `rg -n -F "github-mcp.log" docs/22_mcp/` — only the `**Logs:**` line of the target document (AC-3, Validation plan row 3).
- `rg -n "counted-failure" docs/22_mcp/mcp_04_01_web-search-file-read-github.md` — no hit (AC-4, Validation plan row 4).
- `git diff --stat` and `git diff docs/22_mcp/mcp_04_01_web-search-file-read-github.md` — only line 130 changed; line 122, line 129, the `**Health:**` line, and line 83 unchanged; nothing under `scripts/`, `tools/`, `config/`, or a generated reference table (AC-5, Validation plan row 5).
- Read the rewritten line against the sibling form and the boundary rule, and against `server_key = "github"` with `build_audit_client(self.server_key)` (Plan Tests rows 1 and 2; AC-2).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` — all exit 0 (AC-6).
- Report the `UNK-03` finding (the file-read entry at line 83) so the owner decides whether it becomes a follow-up Issue (Plan Implementation steps phase 2, third item).

## Completion criteria
- Line 130 names the audit store as the Layer2 destination with the audit client and `service` stamped `github`, keeps Layer1/Layer2/Layer3, states the application log is not audit evidence in one clause with the owners cited, reuses neither "per-server application log" nor "counted-failure", and the diff touches no other line or file.

## Out of Scope
- Line 122, line 129, the `**Health:**` line, the write-retry policy, guard, postcondition, error-mapping, and health lines of the same entry; the file-read entry at line 83 (`UNK-03` follow-up); the audit-layer lines of `mcp_04_03` and `mcp_04_04` (already in the target form); the counted-failure warning wording (`mcp_06_10` owns it); field-name wording (doc001 owns it); any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace line 130 with the sibling-form line per Procedure/Method/Details | Completed | 20261214-145000 | 20261214-145000 | one line; re-read lines 120-131 and the sibling form first Line 130 replaced with the sibling-form line. Neighbour lines 122, 129, the health line, and the file-read entry at line 83 were left untouched. |
| 2 | Run the searches, the diff-scope check, and the documentation gates in the Validation plan | Completed | 20261214-145000 | 20261214-145000 | docs-only row: no test changes (the Plan adds none) Searches read clean, the diff is one line in the target file, and content policy, docs quality, domain consistency, reference table, and validation gates all exit 0. The UNK-03 finding is reported in Details for the owner and no wording change was made for it. |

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
- **Requirement ID**: `REQ-001` (store destination and audit client), `REQ-002` (`service` stamped `github`), `REQ-003` (not-audit-evidence clause), `REQ-004` (layer vocabulary kept), `REQ-005` (neighbor lines unchanged), `REQ-006` (owners cited, nothing copied)
- **Source issue**: `issues/done/20261213-134937_doc002_mcp-audit-layers-contradiction.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-214513_doc002_mcp-audit-layers-contradiction.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-081609
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
