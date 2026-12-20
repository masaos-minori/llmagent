## Goal

Record in the rag pipeline documentation that the server's LLM endpoint is shared infrastructure with the Agent and the two config files must resolve to the same host (REQ-004: intent-level shared-endpoint note).

## Scope
**Release unit**: N/A: not part of a release unit (Plan Phase 2 validates alone)

- In scope: one note appended to the Configuration-notes locator statement at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:39`.
- Out of scope: host addresses, port numbers, config snippets, and any other document.

## Assumptions

- The note stays intent-level per the Issue's Documentation Impact: the rule and its failure behavior, no literal endpoints.

## Design decisions

- Extend the existing locator sentence in place rather than adding a new bullet or section: the sentence already names `llm_url` as a service locator, so ownership attaches where a reader already looks.
- Name the agreement test by path in plain text (created by this Plan's seq-02 document), matching the document's existing no-Markdown-link style for test references.

## Alternatives considered

- N/A: docs-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
### Procedure
Append to the Configuration-notes bullet at line 39: the LLM endpoint is shared infrastructure with the Agent's own LLM client, the two config files must resolve to the same base URL, and the contract test tests/mcp_servers/test_llm_endpoint_agreement.py fails in CI when the two files drift.
### Method
One appended sentence group inside the existing bullet; do not restate the surrounding stage-flag or credential bullets.
### Details
- No host literals, ports, or config snippets (Issue Documentation Impact).

## Compatibility considerations

- N/A: no other section of this document repeats the locator statement, and the plain-text test path adds no Markdown link for `tools/check_docs_links.py` to resolve.

## Security considerations

- N/A: documentation-only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Documentation gates | `uv run python tools/run_validation_gates.py` (documentation checkers per `rules/tool-gates.md`) | No stale-claim or link failure |

## Completion criteria

- A reader of this document can state that the rag server's LLM endpoint must resolve identically to the Agent's and that CI fails when the pair drifts; the documentation gates pass.

## Out of Scope

- Any change to the config files or tests (this Plan's seq-01 to seq-03 documents) and to other `docs/*.md` files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | Sentence group appended to the first Configuration-notes bullet (heading anchor used; the test path in plain text, no host literals or snippets) |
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
- **Requirement ID**: REQ-004 (document the shared-endpoint ownership rule)
- **Source issue**: issues/20261220-094200_ragcfg001_rag-pipeline-llm-host.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-105735_ragcfg001_rag-pipeline-llm-host.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-111109
- **Related target files**: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
