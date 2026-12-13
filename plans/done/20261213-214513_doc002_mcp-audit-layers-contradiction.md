## Goal
- State the audit-layer line of the GitHub MCP document the way the sibling server entries state it: Layer2 is one shared audit record appended through the audit client with `service` stamped for this server, and the per-server application log is a different evidence class rather than an audit layer.

## Priority
Medium

## Scope
- **In-Scope**: the `**Audit layers:**` line (line 130) of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, including its Layer2 clause, its Layer3 parenthetical, and the owner links the rewritten line cites.
- **Out-of-Scope**: the `**Audit:**` bullet at line 122 and the write-retry policy, guard, postcondition, error-mapping, and health lines of the same entry; the `**Logs:**` line at line 129; the file-read entry's audit statement at line 83 (`UNK-03`); the audit-layer lines of `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` and `docs/22_mcp/mcp_04_04_mdq.md`, which already state the store; the counted-failure warning wording, owned by `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`; field-name wording, which the sibling Issue doc001 owns; any code change.
- **Dependencies**: `N/A: none`. Sequencing-only note: the sibling Issues doc001 and doc003 edit other passages of the same chapter, so each target file is re-read immediately before editing. No Plan in `plans/` currently targets a file this Plan targets (Step 8b report).

## Background
`implementations/done/20261213-014353_03_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md` corrected the `**Audit:**` bullet's first clause only, and its Step 2 note recorded the line below it as an unfixed finding. That line is the target of this Plan.

Evidence read at the current revision (Step 2):

- (Documentation only — `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` lines 122, 129, 130) line 122 states that `call_tool` "appends one `mcp_tool_exec` record through the audit client to the audit store per dispatched call (`server_key` `github` …)"; line 129 names `<log_dir>/github-mcp.log`; line 130 reads "Layer1 (Agent/MCP shared): `tool_exec` / Layer2 (per-server application log): `mcp_tool_exec` / Layer3 none (the intent and completion records are appended through the audit client)", so the same entry names the store one line above the line that names an application log as the `mcp_tool_exec` layer.
- (Explicit in code — `scripts/mcp_servers/audit.py` lines 3-17, 175) the MCP-side boundary "defines no record shape", reaches the record "through this module" for all ten MCP servers, defaults `event_type` to `mcp_tool_exec`, and states that `server_key` "has no contract field: it is the `service` value the client stamps, so the client is built per process with the server key".
- (Explicit in code — `scripts/mcp_servers/github/github_server.py` lines 380-383 and `scripts/mcp_servers/server.py` lines 253-270, 485) the GitHub server declares `server_key = "github"`, and the lifespan builds the audit client from `self.server_key`, so the stamped `service` value for this server is `github`. The `"service": "github-mcp"` value at `scripts/mcp_servers/github/github_server.py` line 222 is the `/health` payload's own field, not the audit stamp.
- (Explicit in code — `scripts/mcp_servers/github/github_server.py` line 92) `github-mcp.log` is built as the application logger's path, which is what line 129 states.
- (Documentation only — `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 277-289) "Audit Boundary And Query Delegation": "no process writes an audit log file, and an application log line is never an audit record"; "Per-server application logs are not audit evidence. Only the store carries audit records; a server's own application log is a different evidence class and carries the counted-failure warning line a consumer reports, not a record."
- (Documentation only — `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48 and 71, `docs/22_mcp/mcp_04_04_mdq.md` line 48) the sibling form: "Audit: Layer1 `tool_exec`, Layer2 `mcp_tool_exec` (one shared audit record per dispatched tool call, appended through the audit client, which stamps `service` as `rag_pipeline` / `cicd` / `mdq` for this server and writes to the single audit store), Layer3 none." `docs/22_mcp/mcp_04_04_mdq.md` line 48 adds "There is no dedicated audit log file."
- (Explicit in code — `scripts/mcp_servers/file/read_server.py` lines 177-178) the file-read server "emits no `_audit_log()` record: reads are audited only by the agent-side `tool_exec` event", which is the substance of line 83 of the target document (`UNK-03`).

## Problem
One line contradicts the line above it and the chapter's rule. `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` line 130 labels Layer2, the `mcp_tool_exec` layer, as a "per-server application log", while line 122 of the same entry states that those records are appended through the audit client to the audit store, and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289 state that no process writes an audit log file and that an application log line is never an audit record.

Step 2 verification narrowed two points the Issue states imprecisely:

- The Issue's Acceptance criterion "a search for `github-mcp.log` over `docs/22_mcp` reports only the `Logs:` line" is already true at the current revision: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` line 129 is the only hit, and line 130 names the layer, not the file. The gate that actually distinguishes the corrected state from the current one is a search for the layer phrase `Layer2 (per-server application log)`, which today hits only line 130. This Plan keeps the Issue's search as a regression gate and adds the non-vacuous one (AC-1, AC-3).
- The Issue's Unresolved Question 1 says five documents cite the layer vocabulary. Step 2 counted four documents and four lines that carry it: line 130 of this document, lines 48 and 71 of `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, and line 48 of `docs/22_mcp/mcp_04_04_mdq.md`. The recommended answer is unchanged: keep the vocabulary, because the sibling server entries already use it and a rename would move four documents for no gain (`UNK-01`).

The consequence for a reader is a search for GitHub audit evidence in `github-mcp.log`, where no record exists.

## Reason for Change
The chapter's audit-boundary rule is already stated in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` and applied in the two sibling server documents, so this line is the last statement in `docs/22_mcp` that names an application log as an audit layer: `rg -n -i -F "per-server application log"` over `docs/` reports only `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` line 130 and the rule statement in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 287 (the boundary line begins `Per-server`, so the case-insensitive flag is what matches it; the case-sensitive search reports line 130 alone). Leaving it splits one rule across two states in one chapter.

## Implementation Intent
Reword line 130 to the sibling server-entry form already used at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48 and 71 and `docs/22_mcp/mcp_04_04_mdq.md` line 48: Layer1 `tool_exec`, Layer2 `mcp_tool_exec` as one shared audit record per dispatched call appended through the audit client, `service` stamped as `github` for this server, Layer3 none, and no dedicated audit log. Move the "appended through the audit client" wording from the Layer3 parenthetical into the Layer2 clause, so the clause describes the record rather than explaining why Layer3 is absent (`UNK-04`). Add one clause naming the per-server application log as not audit evidence, citing `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` for what that log carries instead of restating the counted-failure warning here (`UNK-02`, recommended option). Keep the line as one line, matching the file's style, and keep the existing relative-link form for owners (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is already linked at line 63). Do not name a module as the place a behavior lives: `skills/DESIGN.md` "Docs content policy — remove" forbids implementation-location mapping in `docs/*.md`.

## Requirements
- `REQ-001`: The `**Audit layers:**` line names the audit store as the destination of the Layer2 record and states that the record is appended through the audit client.
- `REQ-002`: The line names the stamped `service` value for this server as `github`.
- `REQ-003`: The line states that this server's per-server application log is not audit evidence, in one clause, and does not restate the counted-failure warning wording the boundary document owns.
- `REQ-004`: The line keeps the Layer1, Layer2, Layer3 vocabulary and introduces no new layer name.
- `REQ-005`: The `**Audit:**` bullet, the `**Logs:**` line, and the `**Health:**` line are unchanged.
- `REQ-006`: The rewritten line references the owner documents — `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` for the record shape and `docs/22_mcp/mcp_06_05_reading-audit-logs.md` for reading the records — and copies no field table or rule text from them.

## Implementation Target Files
**Freeze status**: Frozen (the row is `Verified` per `rules/workflow-lifecycle.md` "Implementation Target Files Validation (Plan Freeze)"; `tools/finalize_plan.py` pre-freeze checks passed and the post-freeze overlap report lists no other `Frozen` Plan)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Reword the audit-layers line to the sibling audit-boundary form | Line 130 names Layer2 as a per-server application log while line 122 names the audit store, and the chapter rule states an application log line is never an audit record | REQ-001 to REQ-006; AC-1 to AC-5 | Lines 122, 129, 130; `server_key = "github"` at `scripts/mcp_servers/github/github_server.py` line 383 with `build_audit_client(self.server_key)` at `scripts/mcp_servers/server.py` line 485; sibling form at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` line 48 and `docs/22_mcp/mcp_04_04_mdq.md` line 48 (checked in Step 2) | N/A: documentation-only; checkers in Validation plan | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Owner of "Audit Boundary And Query Delegation", including the rule that an application log line is never an audit record and the counted-failure warning wording the rewritten line must not restate | REQ-001, REQ-003 |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Lines 48 and 71 hold the sibling Layer1/Layer2/Layer3 wording the rewritten line must match | REQ-001, REQ-002, REQ-004 |
| `docs/22_mcp/mcp_04_04_mdq.md` | Line 48 holds the sibling form including the "no dedicated audit log file" clause | REQ-001, REQ-004 |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Owner of the record shape the rewritten line cites rather than restates | REQ-006 |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Owner of reading the records, and of the statement that a server's application log is an operational log | REQ-003, REQ-006 |
| `scripts/mcp_servers/audit.py` | Source of the "no record shape", `mcp_tool_exec` default, and the `service`-stamp rule the wording describes | REQ-001, REQ-002 |
| `scripts/mcp_servers/github/github_server.py` | Source of `server_key = "github"`, the application-log path, and the `/health` payload's separate `service` value | REQ-002, REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-004): `rg -n -F "Layer2 (per-server application log)" docs/22_mcp/` reports no hit, and `rg -n -i -F "per-server application log" docs/` reports only `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 287 (the rewritten line must not reuse the phrase; the boundary line begins `Per-server`, so the search is case-insensitive).
- `AC-2` (REQ-001, REQ-002, REQ-004): the rewritten line names Layer1 `tool_exec`, Layer2 `mcp_tool_exec` as one shared audit record per dispatched call appended through the audit client with `service` stamped as `github`, and Layer3 none, matching the sibling form at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` line 48 and `docs/22_mcp/mcp_04_04_mdq.md` line 48; no clause of it names an audit log file this server writes.
- `AC-3` (REQ-001, REQ-005): `rg -n -F "github-mcp.log" docs/22_mcp/` reports only the `**Logs:**` line of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (the Issue's gate, already true today, kept as a regression gate).
- `AC-4` (REQ-003, REQ-006): the rewritten line states that the per-server application log is not audit evidence and cites `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, or `docs/22_mcp/mcp_06_05_reading-audit-logs.md` by relative link; the words "counted-failure" appear in the line zero times.
- `AC-5` (REQ-005): `git diff` for the change touches only line 130 of the target document; the `**Audit:**` bullet at line 122, the `**Logs:**` line at line 129, the `**Health:**` line, and the file-read entry at line 83 are unchanged, and no file under `scripts/`, `tools/`, `config/`, or a generated reference table changes.
- `AC-6`: `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001` to `REQ-004`: read the rewritten line against the sibling form at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48 and 71 and `docs/22_mcp/mcp_04_04_mdq.md` line 48, and against the boundary rule at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289; a layer described as a log the server writes is a finding.
- `REQ-002`: read the stamped value against `server_key = "github"` at `scripts/mcp_servers/github/github_server.py` line 383 and `build_audit_client(self.server_key)` at `scripts/mcp_servers/server.py` line 485.
- `REQ-005`, `REQ-006`: the searches and the `git diff` scope of `AC-1`, `AC-3`, and `AC-5`, with commands and hit lists recorded.
- `AC-6`: the documentation gates.
- No test change: the change is documentation-only, so no behavior or test file is affected (`REQ-001` to `REQ-006`).

## Documentation Impact
One document changes: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, located through `docs/00_index.md` "Document References by Task" (MCP server spec row). The kind of information affected is where a reader expects to find this server's audit evidence, plus the ownership reference for what the application log carries. `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` stays the owner of the record shape, `docs/22_mcp/mcp_06_05_reading-audit-logs.md` of reading the records, and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` of the audit boundary; none is edited. No Known Issue or Needs Confirmation entry is added, and no change history is recorded.

## Assumptions
- The Layer1/Layer2/Layer3 vocabulary stays, restated only by what each layer carries (recommended answer to the Issue's first Unresolved Question, `UNK-01`). Falsifiable by the owner of the MCP chapter deciding to drop the layer names in all four documents.
- The stamped `service` value for a server is its `server_key`, per `scripts/mcp_servers/audit.py` lines 14-15 and `scripts/mcp_servers/server.py` line 485. Falsifiable by a server whose client is built with a different value.
- The target document is re-read immediately before editing: the sibling Issues doc001 and doc003 edit other passages of the same chapter, and doc001 is already `Frozen` on three passages of it.
- Step 8b overlap report: no other `Frozen` Plan in `plans/` targets this file (checked after the freeze).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the Layer1/Layer2/Layer3 vocabulary should remain now that no consumer writes an audit file | No document states whether the layer names are a permanent vocabulary or a historical one; the Issue's "five documents" count is wrong (four documents, four lines, Step 2) | Recommended: keep the vocabulary and restate only what each layer carries, because four documents already use it and the sibling server entries state it in the target form. Owner of the MCP chapter confirms | False |
| UNK-02 | Whether the application-log clause names the counted-failure warning line in this document or leaves it to `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | No repository statement decides which document may carry that wording | Recommended: leave it to `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 288, which already carries it, and state only that the application log is not audit evidence; this also keeps the line from duplicating a rule another document owns | False |
| UNK-03 | Whether the file-read entry's audit statement at line 83 ("file-read-mcp writes no audit log (no shared or dedicated layer)") should be restated in the sibling layer form | No document decides the wording for a server that writes no server-side record; `scripts/mcp_servers/file/read_server.py` lines 177-178 confirm the substance is correct | Out of scope here, per the Issue's instruction to edit only the audit-layers line. Recommended: report it as a follow-up Issue so the owner decides the wording for a Layer2-less server | False |
| UNK-04 | Whether the Layer3 parenthetical "the intent and completion records are appended through the audit client" is kept, moved into Layer2, or dropped | The sibling lines state "Layer3 none" with no parenthetical, and no document states where intent and completion records sit | Recommended: keep "Layer3 none" plain as the siblings do, and carry the "appended through the audit client" wording in the Layer2 clause, which is where it belongs | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low: documentation, one line of one server entry | 13 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (1 target file; documentation-only). The Step 3 direct verification and the validation quality baseline:

- Verification: every claim of the Issue was re-read at the current revision (Background). Two claims needed correction: the layer-vocabulary citation count (four documents, not five) and the `github-mcp.log` search gate, which is already satisfied today and therefore replaced by the layer-phrase gate as the discriminating check (AC-1), with the original kept as a regression gate (AC-3).
- Ownership boundary: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` owns the record shape, `docs/22_mcp/mcp_06_05_reading-audit-logs.md` owns reading the records, and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` owns the audit boundary and the counted-failure warning wording. The rewrite cites them and copies nothing, which is also what `skills/DESIGN.md` "Docs content policy — remove" requires of `docs/*.md`.
- Dependency check: `rg -rn "Audit layers:" docs/` shows only the target line; `rg -rn "Layer1" docs/` shows the target line plus the two sibling lines, so no other document restates this entry's layer line and no generated surface is built from this prose (`tools/generate_reference_table.py` builds generated tables from manifests and docstrings).
- Operational dependency inspection: `N/A` — no process, port, or database file is involved; the document is rsynced by `deploy.sh`, so no `cp` line changes.
- Validation quality baseline: `N/A: no Python target` (`workflow.md` Step 5). No `radon`, `vulture`, `bandit`, or diff-cover run applies, and no coverage threshold is raised by this Plan.

## Implementation steps
1. **Phase 1: rewrite the audit-layers line**
   - [ ] Re-read `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` lines 120-131 and the sibling form at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` line 48 and `docs/22_mcp/mcp_04_04_mdq.md` line 48 immediately before editing (REQ-001, REQ-004; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
   - [ ] Rewrite line 130 to the sibling form, naming the audit store, the audit client, `service` stamped as `github`, and Layer3 none (REQ-001, REQ-002, REQ-004; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
   - [ ] Add the one-clause statement that the per-server application log is not audit evidence, citing the boundary owner, without the counted-failure wording (REQ-003, REQ-006; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
2. **Phase 2: verification**
   - [ ] Run the searches of AC-1 and AC-3 and the diff-scope check of AC-5, recording commands and hit lists (REQ-005; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
   - [ ] Run the documentation gates of AC-6 and `tools/run_validation_gates.py`; no `scripts/` or `config/` file changes, so no deploy step applies (REQ-006; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
   - [ ] Report the `UNK-03` finding so the owner decides whether the file-read entry becomes a follow-up Issue (UNK-03; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Documentation review against the sibling form and the boundary rule | `rg -n -F "Layer2 (per-server application log)" docs/22_mcp/` | No hit |
| `docs/` | Chapter-consistency gate | `rg -n -i -F "per-server application log" docs/` | Only `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 287 |
| `docs/22_mcp/` | Regression gate on the retired destination | `rg -n -F "github-mcp.log" docs/22_mcp/` | Only the `**Logs:**` line of the target document |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Duplication gate on the boundary wording | `rg -n "counted-failure" docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | No hit: the wording is cited, not copied |
| Whole change | Diff-scope gate | `git diff --stat` and `git diff docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Only line 130 changed; the `**Audit:**` bullet, `**Logs:**` line, `**Health:**` line, and line 83 unchanged |
| Documentation gates | Tool gate | `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/generate_reference_table.py --check` | All exit 0, no new finding |
| Whole change | Gate | `uv run python tools/run_validation_gates.py` | Every selected gate passes |

## Risks
- **Risk**: the rewritten line duplicates the boundary document's rule text, which `skills/DESIGN.md` and the documentation checkers treat as stale-prone duplication → **Mitigation**: `REQ-003` and `AC-4` allow one clause plus a link and gate the copied phrase "counted-failure" out of the file.
- **Risk**: the stamped value is written as `github-mcp`, the `/health` payload's field at `scripts/mcp_servers/github/github_server.py` line 222, instead of the audit stamp `github` → **Mitigation**: `REQ-002` and the Tests row read the value against `server_key = "github"` (`github_server.py` line 383) and `build_audit_client(self.server_key)` (`server.py` line 485).
- **Risk**: the edit drifts into the Audit bullet, the `Logs:` line, or the file-read entry, expanding one Issue into a chapter rewrite → **Mitigation**: `REQ-005` and `AC-5` gate the diff to line 130, and `UNK-03` records the line 83 finding as a follow-up decision for the owner.
- **Risk**: a passage another Plan edits at the same time produces a stale edit or a merge conflict, since doc001 and doc003 touch the same chapter → **Mitigation**: re-read each target immediately before editing (Assumptions) and the Step 8b overlap report confirmed no other `Frozen` Plan targets this file.
- **Risk**: the Issue's vacuous `github-mcp.log` gate is used alone and passes while the layer line stays wrong → **Mitigation**: `AC-1` is the discriminating gate and `AC-3` keeps the original as a regression check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the target lines and the sibling form | In Progress | — | — |  |
| 2 | Rewrite the audit-layers line to the sibling audit-boundary form | In Progress | — | — |  |
| 3 | Add the not-audit-evidence clause with the owner link | In Progress | — | — |  |
| 4 | Run the searches, the diff-scope check, and the documentation gates | Pending | — | — | |
| 5 | Report the UNK-03 finding for the owner's decision | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-081609_01_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 1,2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261213-134937_doc002_mcp-audit-layers-contradiction.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-214513
- **Evidence revision**: 7e42ef3bef895ee1f5d83519c660e26752c60807
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` lines 122 and 130 (Step 2) | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | Validation plan rows 1 and 2; AC-1, AC-2 | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent; `scripts/mcp_servers/github/github_server.py` line 383 and `scripts/mcp_servers/server.py` line 485 (Step 2) | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | Tests row 2; Validation plan row 5 | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes; `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289; UNK-02 | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | Validation plan row 4; AC-4 | Confirmed by repository evidence |
| REQ-004 | Issue Constraints and Unresolved Questions; sibling form at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48, 71 and `docs/22_mcp/mcp_04_04_mdq.md` line 48; UNK-01 | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | Tests row 1; AC-1, AC-2 | Needs confirmation |
| REQ-005 | Issue Required Changes and Out of Scope; target lines 122, 129, 130 (Step 2) | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | Validation plan rows 3 and 5; AC-3, AC-5 | Explicit in issue |
| REQ-006 | Issue Implementation Intent and Constraints; `skills/DESIGN.md` "Docs content policy - remove" | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | Validation plan row 4; AC-4, AC-6 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-081609 -->
