## Goal

Document the crawler network policy in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the policy applies to the initial URL and every hop, the connection is pinned, content types are restricted, the body is bounded, and a malformed `robots.txt` fails closed (REQ-004, REQ-006, REQ-007, AC-4).

## Scope
**Release unit**: recorded robots default with its documentation

- Documentation only; the behavior itself is implemented by the code rows of this Plan.

## Assumptions

- `docs/00_index.md` already maps crawler changes to this document, so no new task row is needed.
- The document is written in English per `rules/skill-runtime.md` Output language.

## Design decisions

- At most 2 bullets: state the policy at the request boundary in the Detailed Behavior section, and add the malformed row to the existing `robots.txt` outcome table rather than creating a second policy paragraph.

## Alternatives considered

- Recording the policy only in the configuration reference — rejected, the outcome table and hop coverage live in this document, and the config reference points here for full detail.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- In the Detailed Behavior section, state that the address policy runs for the initial URL and for every redirect hop including a same-host hop, that the connection is pinned to the validated address with the `Host` header and TLS server name preserved, and that environment proxies are not used on the pinned path.
- Add the content-type rule (`text/html`, `application/xhtml+xml`) and the bounded body read before parsing, naming the `max_body_bytes` (new) default.
- Extend the existing `robots.txt` outcome paragraph with the malformed-body row (fail-closed disallow-all) and state that the `robots.txt` request is not followed by automatic redirects but is subject to the same hop policy.
- Record the User-Agent string as-is and state the host-level request-rate policy as the existing `crawl_delay` semantics.

### Method
- Keep the paragraph style of the section; no code samples and no implementation-detail lists beyond what the document already carries.

### Details

- The wording must match the implementation rows, because `tools/check_docs_consistency.py --domain rag` compares doc claims against `config/` and `scripts/`.
- No line numbers in the document body; reference behavior by function name.

## Compatibility considerations

- N/A: one documentation change, no consumer besides the docs checkers.

## Security considerations

- This document is the recorded statement of the security contract; it must not overstate the pinning guarantee beyond what the code rows implement.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py`, which selects `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, and `tools/check_docs_consistency.py --domain rag` for a `docs/` change.
- Expected outcome: pass, and the claims match the implementation once the code rows land.

## Completion criteria

- The document states hop coverage for the initial URL and same-host hops, the pinned connection, the accepted content types, the body bound, and the malformed `robots.txt` outcome.
- The User-Agent and the rate-policy statement are present and consistent with `config/crawler.toml`.

## Out of Scope

- `docs/91_security/security_01_architecture-and-trust-boundaries.md` is not modified by this Plan; its crawler rows stay as they are.
- The configuration key list is the other documentation row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the claims listed in Implementation > Procedure | Completed | 20261209-184511 | 20261209-184511 | hop coverage (initial URL and every hop including same-host), pinned connection with Host and TLS server name preserved, no environment proxies on the pinned path, HTML content types, bounded body read naming `max_body_bytes` default 2097152, malformed-robots fail-closed row, robots request not followed by automatic redirects |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261209-184511 | 20261209-184511 | `check_docs_quality.py`, `check_docs_content_policy.py`, `check_docs_structure.py` report no findings for this file |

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
- **Requirement ID**: REQ-004 (rate policy and User-Agent documented, malformed robots), REQ-006, REQ-007 (documentation update); AC-4
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
