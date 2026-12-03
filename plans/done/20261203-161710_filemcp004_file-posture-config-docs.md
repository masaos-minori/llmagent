## Goal
- Make the File MCP operational documentation match the implementation: the startup security posture checks the File servers actually apply, the configuration ownership of the File server keys, the startup-only nature of the posture, and executable authenticated verification examples.

## Priority
Medium

## Scope
- **In-Scope**: five documentation rows — the File server documents (`mcp_04_01`, `mcp_04_02`), the configuration inventory (`mcp_06_01`), the verification guide (`mcp_06_04`), and the startup/health document (`mcp_02_02`); the heading-case defect in the verification guide; the Bearer header on every authenticated route example.
- **Out-of-Scope**: regenerating or modifying the combined `22_mcp_all` document; runtime posture behavior changes; the write dedicated-audit policy owned by the pending filemcp005 issue; copying concrete configuration values into documents.
- **Dependencies**: no runtime dependency; may run after or in parallel with the filemcp001 plan. Edits documents also targeted by the frozen filemcp001 plan (`mcp_04_01`, `mcp_04_02`), the already-resolved filemcp002 issue, and the pending filemcp005 issue — serialize by section: this Plan writes posture/operational/verification sections, filemcp001 writes its validation/schema sections, filemcp005 writes the write-audit policy section.
  - **Depends on**: N/A: none blocking; section serialization with the filemcp001 and filemcp005 plans is recorded in the line above (both named by id, not path).

## Background
Filed from the local note `memo-issue.md` (Issue 4). Re-verified against current source on 2026-12-03:
- Confirmed: the three File servers build a startup posture (`_build_security_posture` in `scripts/mcp_servers/file/delete_server.py:85`, and the read and write servers with the same failure log lines at `read_server.py:237`, `write_server.py:288`, `delete_server.py:309`). The shared base checks are `server.allowed_dirs_configured` and `server.allowed_dirs_exist` (`scripts/mcp_servers/file/common.py:137`); the write server adds its own checks, `server.max_write_bytes` and `server.write_dirs_writable` (`scripts/mcp_servers/file/write_security_validation.py:32-87`).
- Corrected by adversarial verification (2026-12-03): the note's claim that read and delete run the base checks only is disconfirmed. The read server adds `server.max_read_bytes` (`scripts/mcp_servers/file/read_security.py:95`, check appended at `:106`); the delete server adds `server.allowed_root_protected` (`scripts/mcp_servers/file/delete_service.py:352`, check at `:387`) and `server.audit_log_writable` (`:418`). Each server runs the shared base checks plus its own checks, and the documents must name each server's real set.
- Confirmed: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:108,126` already describes the `security` block and includes posture in the 503 causes.
- Confirmed: `docs/22_mcp/mcp_06_04_verification-methods.md:31` attributes 503 only to dependency failures, and its `/v1/tools` example at line 42 sends no Bearer header although every route is authenticated (line 26).
- Confirmed: `mcp_04_01` and `mcp_04_02` do not describe the File servers' posture checks — `mcp_04_02:88` covers only shell-mcp's posture enforcement; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` has no File server key ownership entries.
- Confirmed as stated: the verification guide has a case-differing heading pair, `## Health Probes` (line 15) and `### Health probes` (line 17); no other duplicate heading was found.
- Not reproduced: the note's malformed-command-block claim. All four fenced blocks in the guide (lines 19-22, 41-43, 47-49, 62-64) are well-formed pairs; the only defect is the missing Bearer header. This is recorded rather than fixed.
- Resolved (the issue's `不明`): the File delete server's canonical configuration source exists as a separate TOML, `config/file_delete_mcp_server.toml`, named by `FILE_DELETE_OWN_CONFIG_FILE` (`scripts/mcp_servers/file/delete_server.py:67`).

## Problem
Operators cannot learn from the File MCP documents which posture checks the File servers apply, who owns and validates each File configuration key, or how to run the authenticated verification commands, and the verification guide describes 503 more narrowly than the implementation behaves.

## Reason for Change
Documentation/operational mismatch that affects operator usability and verification; there is no runtime defect. Priority Medium: non-critical documentation/code mismatch.

## Implementation Intent
Describe the startup posture as a snapshot taken at startup, not continuous runtime monitoring; separate security posture from dependency health and details; keep the configuration models and TOML files as the value authorities and do not duplicate defaults; provide executable, authenticated verification commands. Link to `mcp_02_02` and ADR-004 rather than restating posture handling.

## Requirements
- `REQ-001`: Document the common File posture checks and each server's own checks (read: `server.max_read_bytes`; write: `server.max_write_bytes`, `server.write_dirs_writable`; delete: `server.allowed_root_protected`, `server.audit_log_writable`) in the File server documents, naming the check ids and the shared code source.
- `REQ-002`: State the failure behavior in the File server documents by reference: `ready=false`, HTTP 503, and pre-bind refusal for an unvalidated posture, linking to `mcp_02_02` and ADR-004 instead of restating them.
- `REQ-003`: Record the startup-only limitation in `mcp_02_02`: the posture is a startup snapshot; later permission or directory changes do not change a published posture.
- `REQ-004`: Add File server configuration key ownership, validation, and restart behavior to the configuration inventory, pointing to the owning TOML and code model without copying values.
- `REQ-005`: Correct the verification guide's 503 description to include posture, and fix the heading-case defect; record the command-block claim as not reproduced.
- `REQ-006`: Add the Bearer header to every authenticated route example in the verification guide.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b, 2026-12-03: all 5 rows `Verified`; `finalize_plan.py` pre-freeze checks passed; every row exists, requires modification, carries evidence from Step 2/3, and links to a Plan requirement).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify: add the startup-only snapshot limitation sentence to the `security` block section; no restatement of posture handling | The security block section already carries the posture facts (AC-2 depends on it), so the missing fact is the startup-only boundary | REQ-003; AC-2 | Lines 108-126: `security` block and 503-with-posture already present; no startup-only limitation statement | `tests/shared/test_security_posture_contract.py` | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify: add a File-read posture section naming the two shared base checks and the read-specific `server.max_read_bytes`, linking to `mcp_02_02` and ADR-004 for handling | File read runs the base checks plus its own `server.max_read_bytes` check; the document has no posture description | REQ-001, REQ-002; AC-1 | Line 104 covers only the GitHub search boundary; no File-read posture text; checks at `scripts/mcp_servers/file/common.py:137`, used at `read_security.py:95`, own check at `read_security.py:106` | `tests/mcp_servers/file/test_file_read_health_posture.py` | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify: add the File-write and File-delete posture sections — base checks for all three, the two write-specific checks for write, the two delete-specific checks for delete, pre-bind refusal by reference | Only shell-mcp's posture enforcement is described today | REQ-001, REQ-002; AC-1 | Line 88 covers shell-mcp only; write-specific checks at `scripts/mcp_servers/file/write_security_validation.py:32-87`, delete-specific checks at `scripts/mcp_servers/file/delete_service.py:387` (`server.allowed_root_protected`) and `:418` (`server.audit_log_writable`), refusal log at `write_server.py:288`, `delete_server.py:309` | `tests/mcp_servers/file/test_file_write_health_posture.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py` | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify: add File server key ownership entries (`allowed_dirs`, `max_write_bytes`, and the other keys the File config models define), with the owning TOML, validation rules, and restart behavior; no copied values | The inventory names no File keys and no File server ownership entries | REQ-004; AC-3 | Lines 72-76: file list is the `config/` directory itself; no File key section; owning models read, no modification | `tests/mcp_servers/file/test_file_security_validation.py` | Verified |
| `docs/22_mcp/mcp_06_04_verification-methods.md` | Modify: broaden the 503 description to include posture, normalize the case-differing heading pair, add the Bearer header to the `/v1/tools` example, and record that the malformed-command-block claim was not reproduced | 503 is attributed only to dependencies; the heading pair differs in case; the example omits the required header | REQ-005, REQ-006; AC-2, AC-4 | Lines 31, 15/17, 42; command blocks at lines 19-22, 41-43, 47-49, 62-64 are well-formed pairs | `tests/shared/test_security_posture_contract.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/file/common.py` | Defines the shared base checks and the startup-time view wording that REQ-001 and REQ-003 must match | REQ-001, REQ-003 |
| `scripts/mcp_servers/file/write_security_validation.py` | Defines the write-specific check ids to name in the write document | REQ-001 |
| `scripts/mcp_servers/file/read_security.py` | Shows File read applies the base checks plus its own `server.max_read_bytes` | REQ-001 |
| `scripts/mcp_servers/file/delete_service.py` | Shows File delete applies the base checks plus its own `server.allowed_root_protected` and `server.audit_log_writable` | REQ-001 |
| `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py` | Startup posture build and pre-bind refusal log lines; the server facts REQ-002 references | REQ-002 |
| `config/file_read_mcp_server.toml`, `config/file_write_mcp_server.toml`, `config/file_delete_mcp_server.toml` | The value authorities REQ-004 points to; values must not be copied into the document | REQ-004 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | The single normative authority for FAILED posture handling that the File documents must link to rather than restate | REQ-002 |
| `tests/mcp_servers/file/test_file_health_posture.py` | Confirms the three servers' posture behavior the documents must describe | REQ-001, AC-1 |
| `tests/mcp_servers/file/test_read_security.py` | Confirms the read check facts | REQ-001 |

## Acceptance Criteria
- AC-1: each File server document lists its real posture checks (base checks for all three, plus the server's own checks: `server.max_read_bytes` for read, `server.max_write_bytes` and `server.write_dirs_writable` for write, `server.allowed_root_protected` and `server.audit_log_writable` for delete).
- AC-2: the verification guide describes the `security` block and posture-based 503 behavior, and the File documents state `ready=false`, 503, and pre-bind refusal by reference to `mcp_02_02` and ADR-004.
- AC-3: File configuration keys have clear owners and validation rules without duplicated defaults.
- AC-4: every authenticated route example includes the required Bearer header.
- AC-5: Markdown lint and internal-link checks pass.

## Tests
- Documentation-only Plan; no behavior tests are added. Verification runs the cited posture and health tests: `tests/mcp_servers/file/test_file_health_posture.py`, `test_file_read_health_posture.py`, `test_file_write_health_posture.py`, `test_file_delete_health_posture.py`, `tests/mcp_servers/file/test_file_security_validation.py`, `tests/shared/test_security_posture_contract.py`.
- Markdown lint, internal-link checks, any command-example checker, and `uv run python tools/check_docs_consistency.py --domain mcp` (AC-5).

## Documentation Impact
This is a documentation-only Plan; every `Implementation Target Files` row is the documentation impact, driven by REQ-001..REQ-006 (AC-1..AC-5). The target documents are the File server documents, the configuration inventory, the verification guide, and the startup/health document named in `docs/00_index.md`'s task mapping. Record intent, boundaries, constraints, failure behavior, and operational notes; link to `mcp_02_02` and ADR-004 instead of restating posture handling; record the unproven command-block claim instead of inventing a fix.

## Assumptions
- The File config models (not the TOML files) define the key set REQ-004 documents; the inventory keeps values in the TOML as the authority.
- Section serialization is sufficient for the documents shared with the filemcp001 plan and the pending filemcp005 issue: posture/operational/verification sections versus validation/schema and write-audit sections.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a command-example checker exists in the toolchain beyond Markdown lint and internal-link checks | No `tools/` entry found for a command-block checker | Run `tools/run_validation_gates.py` for the changed docs; if no command-example checker exists, record AC-5 as lint plus link checks only | False |
| UNK-02 | The exact File key set for REQ-004 ownership entries beyond `allowed_dirs` and `max_write_bytes` | The File config model field list must be enumerated from the models during implementation | Read the three File config models before writing the inventory entries | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify | Low (docs-only) | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low (docs-only; section serialization with the filemcp001 plan) | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low (docs-only; section serialization with the filemcp001 plan and the pending filemcp005 wording) | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Low (docs-only) | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_04_verification-methods.md` | Modify | Low (docs-only) | 0 | High (100% single author) | not applicable (rsynced) |

## Design
Documentation-only Plan, Path A (no code change; Step 3 classified it docs-only). Design decisions:

- Authority separation: `mcp_02_02` and ADR-004 remain the single sources for posture handling and health semantics; the File server documents add only the check names and the boundary that the posture is a startup snapshot (`common.py` calls it the "startup-time view"), so no handling rules are restated.
- Value authority: the configuration inventory keeps the TOML files as the value source; REQ-004 documents ownership, validation rules, and restart behavior, not concrete values, per the issue constraint and `skills/DESIGN.md` Docs content policy.
- Claim discipline: the malformed-command-block claim is recorded as not reproduced (`mcp_06_04` blocks are well-formed pairs); only the heading-case pair is normalized, so a nonexistent defect is not "fixed".
- Section serialization: `mcp_04_01` and `mcp_04_02` are also targeted by the frozen filemcp001 plan; this Plan's rows write posture/operational sections, which do not contradict filemcp001's validation/schema sections, and `mcp_04_02`'s write-audit wording is finalized after the pending filemcp005 plan per that Plan's serialization order.

## Implementation steps

1. **Phase 1: Startup/health authority addition**
   - [ ] Add the startup-only snapshot limitation statement to the `security` block section (REQ-003; `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`)
2. **Phase 2: File server posture sections**
   - [ ] Add the File-read posture section: base checks, link to `mcp_02_02` and ADR-004 (REQ-001, REQ-002; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
   - [ ] Add the File-write and File-delete posture sections: base checks for all three, write-specific checks for write, pre-bind refusal by reference (REQ-001, REQ-002; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`)
3. **Phase 3: Configuration inventory**
   - [ ] Add File server key ownership, validation, and restart behavior entries without copying values (REQ-004; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`)
4. **Phase 4: Verification guide**
   - [ ] Broaden the 503 description to include posture, normalize the heading pair, add the Bearer header to the `/v1/tools` example, record the not-reproduced command-block claim (REQ-005, REQ-006; `docs/22_mcp/mcp_06_04_verification-methods.md`)
5. **Phase 5: Verification**
   - [ ] Run the cited posture and health tests, Markdown lint, internal-link checks, and `uv run python tools/check_docs_consistency.py --domain mcp`; deploy impact is `docs/` rsync only (AC-5; all rows)

### Release units
N/A: no release unit — documentation-only phases validate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Consistency against the posture contract tests | `uv run pytest tests/shared/test_security_posture_contract.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Cited behavior facts match; no findings |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Cited posture tests exist and pass | `uv run pytest tests/mcp_servers/file/test_file_read_health_posture.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Check ids named in the document match the code and tests |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Cited posture tests exist and pass | `uv run pytest tests/mcp_servers/file/test_file_write_health_posture.py tests/mcp_servers/file/test_file_delete_health_posture.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Write-specific check ids match `write_security_validation.py` |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Key ownership statements against the config models | `uv run pytest tests/mcp_servers/file/test_file_security_validation.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | No copied values; owners and validation rules named |
| `docs/22_mcp/mcp_06_04_verification-methods.md` | Markdown lint, internal links, Bearer header presence | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | No findings; every authenticated example carries the header |
| All rows | Docs gate | `uv run python tools/run_validation_gates.py` | No findings on the changed docs |

## Risks
- **Risk**: the shared documents `mcp_04_01` and `mcp_04_02` may conflict with the frozen filemcp001 plan's rows → **Mitigation**: section serialization is stated in Scope; the post-freeze overlap check re-checks the rows; this Plan's sections are posture/operational, filemcp001's are validation/schema.
- **Risk**: the filemcp005 wording finalization will restate the write-audit policy in `mcp_04_02`, adjacent to this Plan's write posture section → **Mitigation**: this Plan writes only the posture section; the write-audit policy section is explicitly out of scope.
- **Risk**: enumeration of the File key set for REQ-004 depends on reading the config models during implementation (UNK-02) → **Mitigation**: read the models first; report any key not proven rather than guessing.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Startup/health authority addition | Completed | — | 20261203-231139 | procedure documents generated this cycle |
| 2 | Phase 2: File server posture sections | Completed | — | 20261203-231612 | procedure documents generated this cycle |
| 3 | Phase 3: Configuration inventory | Completed | — | 20261203-231826 | procedure documents generated this cycle |
| 4 | Phase 4: Verification guide | Completed | — | 20261203-232021 | procedure documents generated this cycle |
| 5 | Phase 5: Verification | Completed | 20261203-234452 | 20261203-234452 | documentation checkers run per procedure: run_validation_gates fast Pass, check_docs_consistency --domain mcp Pass; fact-check test tests/shared/test_security_posture_contract.py 60 passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261203-222718_01_docs_22_mcp_mcp_02_02_startup-modes-and-health.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261203-222718_02_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-222718_03_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-222718_04_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-222718_05_docs_22_mcp_mcp_06_04_verification-methods.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261130-093456_filemcp004_file-posture-config-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-161710
- **Evidence revision**: 9da3d8c910c83d6aaca4397c1f83e20eff14c2a4 — recorded with `tools/check_evidence_freshness.py record` at 2026-12-03
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_06_04_verification-methods.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background (posture checks claim) + `scripts/mcp_servers/file/common.py:137`, `read_security.py:95` | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 2 | AC-1 | `tests/mcp_servers/file/test_file_read_health_posture.py` | Confirmed by repository evidence |
| REQ-001 | Background + `scripts/mcp_servers/file/write_security_validation.py:32-87`, `delete_service.py:352` | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 2 | AC-1 | `tests/mcp_servers/file/test_file_write_health_posture.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure behavior by reference) + refusal log lines `read_server.py:237`, `write_server.py:288`, `delete_server.py:309` | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 2 | AC-2 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-002 | Required Changes + refusal log lines; `mcp_02_02:126` | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 2 | AC-2 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent + `common.py` startup-time view; `mcp_02_02:108-126` has no limitation statement | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | 1 | AC-2 | `tests/shared/test_security_posture_contract.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes + `mcp_06_01:72-76` no File key entries; TOMLs exist (`delete_server.py:67`) | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 3 | AC-3 | `tests/mcp_servers/file/test_file_security_validation.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes + `mcp_06_04:31` narrow 503; heading pair at lines 15/17; command blocks well-formed (claim not reproduced) | `docs/22_mcp/mcp_06_04_verification-methods.md` | 4 | AC-2, AC-5 | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-006 | Required Changes + `mcp_06_04:26,42` authenticated routes, missing header | `docs/22_mcp/mcp_06_04_verification-methods.md` | 4 | AC-4 | `uv run python tools/check_docs_quality.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-222718 -->
