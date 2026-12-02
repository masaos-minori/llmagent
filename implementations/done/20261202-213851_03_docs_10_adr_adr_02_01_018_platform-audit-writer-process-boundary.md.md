## Goal

Create the canonical decision document for the Audit Writer process boundary: process ownership, startup and shutdown ordering, the IPC contract, caller authentication, permission separation, availability and failure behavior, and logging separation (REQ-002 single write owner, REQ-003 process-boundary decisions, REQ-004 availability and failure behavior, REQ-009 logging separation).

## Scope
**Release unit**: ADR decision set

## Assumptions

- The file is created by this procedure; the filename uses the group registry word `platform` for group `01 platform` per `docs/10_adr/adr_00_document-guide.md`, and `ADR-018` is the next free number.
- Decision text is written in the Pending Amendment Form state until the maintainer records the approval; `## Status` is `Proposed` for this new ADR (owner decision, 2026-12-02), and the pending bullet cites `AAL-043` (new) created by row 9's procedure. `governance_01_documentation-policy.md`'s Pending Amendment Form rule that Status stays `Accepted` applies to an already-`Accepted` ADR carrying pending text, not to a new ADR that has never been accepted; `tools/check_adr_structure.py` accepts `Proposed`.
- Permission wording follows UNK-01 as resolved 2026-12-02 (option b): convention plus the enforced no-SQL API, no OS-level prevention claim, because the measured deployment runs all services under one OS user.
- Availability wording follows UNK-02 as resolved 2026-12-02 (fail closed): the Audit Writer meets ADR-004 Decision Group 3 item 9 through auditability, so read-only start is not stated; READ calls are rejected Fail-Closed per Group 5 item 15. The classification row in `registry/component_mandatoriness.yaml` belongs to the later implementation issue.
- Startup and shutdown ordering is stated against the real lifecycle modules (`scripts/agent/http_lifecycle.py`, `scripts/agent/resource_shutdown_coordinator.py`), which cite ADR-008; the two memo-named paths do not exist.

## Design decisions

- The ADR is the canonical owner of the process boundary; the store-level separation and recovery policy stay in ADR-008 (row 1) and are referenced by link, not restated.
- Caller identity comes from kernel-supplied socket peer credentials (SO_PEERCRED) checked against a configured allow-list; no caller-supplied identity is trusted. The transport is a Unix domain stream socket with length-prefixed frames, since no Unix domain socket server or client exists in `scripts/` (verified 2026-12-02), so this is a new design.

## Alternatives considered

- Local HTTP transport: rejected in the Plan (Decision 3) — it duplicates the EventBus transport without kernel-supplied caller identity.
- Extending ADR-008 with an IPC section: rejected in the Plan (Decision 1) — an `Accepted` ADR carries no amendment section and the process-boundary authority is a different owner.
- Adding ADR-018 to the authority model `config/adr_authority.toml`: rejected for this change set (owner decision, 2026-12-02) — that file is not a row of the Plan's frozen Implementation Target Files table, and a `Proposed` ADR cannot claim primary authority (`tools/check_adr_authority.py` reports `ADR_STATUS_INVALID`). The model row is later work recorded as a later implementation issue.

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` (new)

### Procedure
- Create the file with the ADR sections required by `docs/10_adr/adr_00_document-guide.md` and front matter whose `related` list names no other `adr_02_*` body file, because this ADR has no row in `config/adr_authority.toml` (owner decision, 2026-12-02; recorded by row 2).
- State: single write owner; Agent and MCP processes are IPC clients only with no SQL access; Writer starts before the Agent and every MCP server and stops after them.
- State the IPC contract: length-prefixed frames with a hard maximum frame size, one request and one commit acknowledgment per event, per-request timeout, bounded server queue with a typed `queue_full` (new) reply instead of a silent drop.
- State caller authentication from kernel-supplied socket peer credentials (SO_PEERCRED) against a configured allow-list.
- State permission separation in the convention form (UNK-01 option b) and state the fail-closed availability rule with the health reporting vocabulary `degraded`/`unavailable` (UNK-02).
- State the failure behavior for missing database, refused identity stamp, schema drift, corruption, and Writer outage, each in one unambiguous sentence, and prohibit automatic migration, automatic empty recreation, and JSON Lines fallback.
- State the logging separation: `shared/logger.py` carries application logging only and no audit evidence.

### Method
Documentation writing only; no code, no schema, no configuration. Every decision sentence names its canonical owner here and other documents link to it.

### Details
- Do not claim OS-level prevention; write `0700`/`0600` as the recorded convention and the no-SQL API as the enforced boundary.
- Do not assert a mandatory classification as approved registry fact; state that the Writer meets the ADR-004 criteria and that the registry row is later work.
- The identity states referenced (`lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`) are the recorded `mcp_dedup` states owned by `scripts/shared/mcp_dedup.py`; the audit store's behavior is stated by link to row 5's document, not restated.
- `### Approval Record` keeps `Approved By`, `Approval Date`, and `Approval Reference` as `pending`, which is truthful while acceptance evidence is outstanding, plus the pending bullet citing `AAL-043`; do not fabricate a reviewer, date, or reference.
- Declare no test-file evidence: no test exists for this decision set, so the index gains no invariant-matrix row for it (row 2).

## Compatibility considerations

- No runtime behavior changes, so no test pins this document; the existing `AuditUnavailableError` fail-closed path for mandatory operation types already matches the stated rule.

## Security considerations

- The authentication statement is a decision, not an implementation: kernel-supplied caller identity only, allow-list checked at the Writer, no trusted caller-supplied identity.
- The permission statement must not overstate enforcement; the weakened acceptance criterion is the recorded decision form.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| ADR structure and pending bullet cites an existing ledger entry | `uv run python tools/check_adr_structure.py` | No finding |
| Authority model and references | `uv run python tools/check_adr_authority.py`, `uv run python tools/check_adr_reference.py` | No `DUP_PRIMARY`, `DANGLING_ADR`, `AUTHORITY_CYCLE`, `ASSUMPTION_DRIFT`, or front-matter divergence; no edge is expected for ADR-018 because it has no model row |
| New-file structure and metadata | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_metadata_field_policy.py` | Front matter complete, no unsanctioned Metadata or Status field |

## Completion criteria

Every decision area in REQ-002, REQ-003, REQ-004, and REQ-009 has exactly one canonical statement in this file, `## Status` reads `Proposed`, the pending bullet cites `AAL-043` which exists, the permission and availability wording matches the resolved UNK-01 and UNK-02 forms, and the validation plan reports no findings.

## Out of Scope

- The IPC implementation, DDL, client code, configuration files, service-unit files, and the `registry/component_mandatoriness.yaml` row (later implementation issues).
- Removal of legacy JSON Lines code or data.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-230000 | 20261202-231600 | Files: docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md (new). Executed as one change set with row 5 ahead of the recorded order (owner decision 2026-12-02) so the mutual links resolve at validation time. Pending-form wording; no front matter ADR edge because this ADR has no row in config/adr_authority.toml. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the ADR and docs gates | Completed | 20261202-230600 | 20261202-231600 | check_adr_structure, check_adr_authority, check_adr_reference, check_docs_structure, check_metadata_field_policy pass. Coverage gate N/A: documentation-only change; replaced by run_validation_gates.py. Order deviation: row 2 runs last, so the pending bullet cites AAL-043 (already created by row 9) and no invariant-matrix row is claimed here; the deferred index row does not affect this row's checks. Follow-up during the full-suite run: the real-repository file-count assertions in tests/tools/test_check_docs_structure.py (16 -> 17) and tests/tools/test_check_adr_structure.py (16 -> 17 adr files, 18 -> 19 docs) were updated because this row created the 17th adr_02_*.md file; tests/agent/test_config_effective_snapshot.py::test_effective_config_snapshot_inventory fails at HEAD independently of this batch (24 equal fields against the recorded 23) and was left unfixed as out of scope. |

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
- **Requirement ID**: `REQ-002` (single write owner), `REQ-003` (process-boundary decisions), `REQ-004` (availability and failure behavior), `REQ-009` (logging separation)
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-213851
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
