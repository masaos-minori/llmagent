## Goal

Record in the capability naming convention which production servers currently declare a capability block and which keep the legacy-body reading rule, so a future server author knows the pairing is enforced and cannot assume a prerequisite-only body is enough (REQ-006: status note, intent-level).

## Scope
**Release unit**: reason-and-tripwire

- In scope: one status note in `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` after the reading-rule paragraph (`docs/22_mcp/mcp_08_tool_capability_naming_convention.md:89-92`).
- Out of scope: capability tables, payload examples, per-file mappings, and any other document.

## Assumptions

- The note states the shipped state after plan rows 1-2 land (Phase 3 follows Phase 1): publishers are shell (`shell.execution`), mdq (`mdq.corpus`), and github (`github.operations`, with the optional `github.api`); the remaining seven servers keep the `ready`-flag reading.

## Design decisions

- A short prose note pointing at the contract test as the enforcement point (tests/mcp_servers/test_catalog_capability_agreement.py), not a table of names: keeps the document intent-level per the Issue's Documentation Impact.

## Alternatives considered

- N/A: docs-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_08_tool_capability_naming_convention.md`
### Procedure
After the paragraph ending "its `ready` flag is the proof of readiness." (line 92), add a short paragraph stating: the servers whose catalog `required_capability` must be proven publish that exact name in their health capability block; the servers that publish no capability block today are legacy-read; a new server must either publish its catalog name or be recorded as exempt in the contract test that pairs the catalog with the server modules.
### Method
One inserted paragraph; do not restate the rule that already sits above it.
### Details
- Name the servers and their identifiers in prose (the identifiers already appear in `config/tool_catalog.toml`); do not copy catalog blocks into the document.

## Compatibility considerations

- N/A: no other section of this document quotes the server split today, and `tools/check_docs_links.py` sees no new links unless the note links the test path — reference the test by path in plain text, not as a Markdown link, matching the document's existing style.

## Security considerations

- N/A: documentation-only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Documentation gates | `uv run python tools/run_validation_gates.py` (documentation checkers per `rules/tool-gates.md`) | No stale-claim or link failure |

## Completion criteria

- A reader of this document can state, without reading code, which production servers publish a capability block, which are legacy-read, and what a new server must do; the documentation gates pass.

## Out of Scope

- The startup document (plan row 10) and any change to the rule text above the note.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | One status paragraph inserted after the reading-rule paragraph in `docs/22_mcp/mcp_08_tool_capability_naming_convention.md`; test path referenced in plain text |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-20 | 2026-12-20 | `detect_stale_references` on the doc: not stale; `run_validation_gates.py`: all Pass |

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
- **Requirement ID**: REQ-006 (document the current publisher/legacy split)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `docs/22_mcp/mcp_08_tool_capability_naming_convention.md`
