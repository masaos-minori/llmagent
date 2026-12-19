## Goal

Replace the RAG capacity dormancy statement with the activated behavior (interim values, revision trigger) and correct the `session.sqlite` readiness claim to what the code actually does (`REQ-013`, docs reflect the wired behavior).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the capacity bullets for `rag.sqlite` (line 47) and the `session.sqlite` `Capacity behavior` readiness claim (lines 57-58) in `docs/41_db/db_08_active_databases.md`.
- Out of scope: store tables, counts, and all other sections of the file.

## Assumptions
- The revision trigger (revise against measured corpus growth when the ingest completes) is the Plan's recorded trigger (`UNK-03`), stated as docs text.

## Design decisions

- State the activated behavior as: the owning processes (Agent, ingester, MDQ server) measure their stores from the configured interim pairs and feed the write gates and readiness reporting, with the interim label and the revision trigger (revise against measured corpus growth when the ingest completes) recorded (Plan `UNK-02`, `UNK-03`).
- Correct the Agent-readiness claim per Decision D4: capacity levels are reported in the Agent startup display (`scripts/agent/startup_reporter.py`), not by `scripts/agent/http_lifecycle_health_checker.py` (that module polls launched MCP servers and holds no capacity code — the Plan's Step 2 disconfirmed the old claim).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
1. Rewrite the `rag.sqlite` capacity bullet (`docs/41_db/db_08_active_databases.md:47`): the ingester entry point now supplies a tracker whose level is measured at startup; the pairs are interim with the revision trigger stated.
2. Rewrite the `session.sqlite` readiness sentence (`docs/41_db/db_08_active_databases.md:57-58`): the Agent startup report carries the recorded `session`/`workflow` levels; remove the http_lifecycle attribution.

### Method
Intent and operational notes only (Plan Documentation Impact): no key tables or implementation-location mapping; keep the file's existing bullet voice and the store-count invariants `tools/check_docs_consistency.py` derives (the `*_db_path` pattern is untouched).

### Details
N/A: two bullets of text; no other section of the file changes.

## Compatibility considerations
N/A: additive or text-only change; the re-runs in the Validation plan cover existing behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` (docs gate, includes `check_docs_consistency.py`) — no finding.

## Completion criteria

- The file describes the wired behavior with the interim status and revision trigger, and no claim names a module that holds no capacity code (`AC-3` docs half).

## Out of Scope

- The `workflow`/`eventbus`/`audit` bullets; the governance register (row 29); the ADR text (rows 30, 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the two capacity bullets (`REQ-013`) | Completed | 2026-12-19 | 2026-12-19 | `rag.sqlite` bullet: dormancy replaced with the wired entry point, interim status, and the revision trigger (`UNK-02`, `UNK-03`); `session.sqlite` bullet: readiness attribution moved to the startup display (`startup_reporter.py`) per Decision D4, with the launched-server poll named as holding no capacity code. Scope adjustment (noted per Completion criteria): the adjacent `workflow.sqlite` bullet carried the same "makes readiness false" claim via "the same Agent readiness path"; after the session rewrite that reference dangled, so its first clause was rewritten to the same startup-monitor wording; the bullet's refusal claim is unchanged |
| 2 | Run the docs gates (`rules/tool-gates.md`) | Completed | 2026-12-19 | 2026-12-19 | `tools/run_validation_gates.py` after the rewrite: see row 31 completion run (the gates cover all docs changes of rows 27-31 in one pass) |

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
- **Requirement ID**: `REQ-013` (db_08 capacity statements reflect the activated behavior)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `docs/41_db/db_08_active_databases.md`
