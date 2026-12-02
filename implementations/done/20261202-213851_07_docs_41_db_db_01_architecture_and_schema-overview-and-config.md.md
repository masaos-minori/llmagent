## Goal

State the audit store's `DbConfig` boundary and its configuration ownership in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`: `audit.sqlite` is a platform-domain store without a `DbConfig` path key, and its configuration belongs to the Audit Writer's own configuration file (REQ-007, REQ-008; row 7).

## Scope
**Release unit**: N/A: not part of a release unit (Phase 2 validates alone)

## Assumptions

- The scoped-count risk recorded in the Plan (contradiction between a seven-store inventory count and the `platform database` scope defined as the four path-key stores) is resolved here: the audit store is named as a platform-domain store without a `DbConfig` path key in the same sentence that qualifies the count.
- `registry/manifests/config_ownership.yaml` and `config/agent.toml` were read in Step 2; no configuration file exists for the Audit Writer yet, so ownership is recorded as documentation only and the manifest row is later implementation work.

## Design decisions

- No new configuration key is invented and no path key is added to `DbConfig`; the statement reserves ownership for the writer's own configuration file, consistent with the process boundary that row 3's ADR owns (clients reach the writer by IPC, not by a shared `DbConfig` key).

## Alternatives considered

N/A: giving `audit.sqlite` a `DbConfig` path key would place the store under the agent-side DB layer, which contradicts the single-writer process boundary recorded in the Plan (Decision 1).

## Implementation
### Target file
`docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Procedure
- In the overview/config section that defines the `DbConfig` path keys and the scoped platform-database count, qualify the count sentence so the audit store is named as a platform-domain store without a `DbConfig` path key.
- State the configuration ownership sentence: the audit store's configuration is owned by the Audit Writer's own configuration file; `config/agent.toml` and the `DbConfig` path keys do not own it, and the `config_ownership.yaml` manifest row is added by the later implementation issue when the file exists.

### Method
Two-sentence change in the existing config section; no key names or counts elsewhere are altered.

### Details
- The wording must keep `tools/check_docs_consistency.py --domain db` passable: the count claim stays in its stated scope (the four path-key stores) while the system-wide inventory count of seven is owned by row 4's document.
- Keep the prospective state consistent with NC-004 being open; do not name a concrete config filename that does not exist.

## Compatibility considerations

N/A: documentation only; `DbConfig` field count is unchanged, so the checker comparison stays consistent.

## Security considerations

N/A: no permission or authentication decision is stated here; permission wording is row 3's ADR (UNK-01 option b).

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Docs consistency for the db domain, count claim versus `DbConfig` field count | `uv run python tools/check_docs_consistency.py --domain db` | No finding |
| Canonical source registry | `uv run python tools/check_canonical_source_registry.py` | No finding |
| Docs structure, quality, Japanese-language gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_japanese.py` | No finding |
| DB separation rule | `uv run pytest tests/tools/test_check_db_separation.py` | Pass; the checker's six-store scope is unchanged by this Plan |

## Completion criteria

The count sentence qualifies the audit store as a platform-domain store without a `DbConfig` path key, the configuration ownership sentence names the writer's own file as the owner with the manifest row deferred, and the validation plan reports no findings.

## Out of Scope

- Adding a configuration file, a `config_ownership.yaml` row, or a `DbConfig` key; changing `tools/check_db_separation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-234130 | 20261202-234140 | Files: docs/41_db/db_01_architecture_and_schema-overview-and-config.md (section 2, the path-key paragraph). The count sentence is qualified as the four path-key stores, audit.sqlite is named as a platform-domain store without a DbConfig path key, and the system-wide count of seven is attributed to db_08. The configuration-ownership sentence names the Audit Writer's own configuration file, which does not exist yet, and defers the config_ownership.yaml row to the later implementation issue. No key name was invented. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the db-domain checkers | Completed | 20261202-234145 | 20261202-234155 | Validation plan passes: check_docs_consistency --domain db, check_canonical_source_registry, check_docs_structure (docs/41_db glob), check_docs_quality, check_docs_japanese, and tests/tools/test_check_db_separation.py (22 passed). run_validation_gates.py passes. Coverage gate N/A: documentation-only change; replaced by run_validation_gates.py (no Step 4 row in this procedure). Order deviation: executed after rows 1, 3, 4, and 6 so the ownership statement matches the recorded boundary and the links resolve. |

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
- **Requirement ID**: `REQ-007` (no `DbConfig` path key), `REQ-008` (configuration ownership)
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-213851
- **Related target files**: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
