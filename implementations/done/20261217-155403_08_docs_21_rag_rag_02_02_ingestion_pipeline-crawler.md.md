## Goal
- Make the request-boundary sentence cover both request types and name the single definition by symbol, and add one sentence separating the request-side language preference from language detection (`REQ-005`, `REQ-007`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the last sentence of the Address Policy At The Request Boundary bullet (`Requests carry the recorded crawler User-Agent ...`) and one new sentence. The three read-back docs (`rag_05_01`, `rag_05_04`, `rag_01`) are confirmed, not edited.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- Wording rules: no canonical-source wording and no file-location claim (docs content policy); the quoted identity stays in the text so the docs pin of document 06 keeps working.

## Design decisions
- Name the symbols CRAWLER_USER_AGENT and CRAWLER_REQUEST_HEADERS in `crawler_utils` and say that page requests and `robots.txt` requests present the same identity; the `Accept-Language` preference is a request-side hint, separate from the language detection and the hint-language rules.

## Alternatives considered
- N/A: documentation-only edit.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
1. Edit the sentence and add the new one. 2. Run the docs gates. 3. Re-run the docs pin.

### Method
- Replace `Requests carry the recorded crawler User-Agent <value>, and the request rate ...` by a sentence stating that both page requests and `robots.txt` requests carry the recorded crawler User-Agent (the same value, in its backticks) defined once in `crawler_utils`, keeping the `crawl_delay` clause unchanged.
- Add one sentence: the `Accept-Language` request header is a request-side preference and is separate from language detection, which acts on the fetched content.
- Docs are written in English.

### Details
- Run `uv run python tools/check_canonical_document_prose.py`; no new warning on the edited line.
- The edit names the definition by symbol, which is the accepted style on this page because the same bullet already names the resolver function; the quoted value stays inside backticks so the docs pin keeps a copy to compare, and the pin is the only executable check for it.
- Confirmed at execution time: the three read-back docs make no request-identity or request-header claim, so nothing outside this page needed the same wording. The config reference is touched only under the rejected config-key option.
- Gate results at execution time: docs quality, structure, content policy, consistency for the rag domain and the canonical-prose scan are green, and the docs pin is green against the edited sentence.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`; `check_docs_structure.py`; `check_docs_content_policy.py`; `check_docs_consistency.py --domain rag`; `uv run pytest tests/rag/ingestion/test_crawler_request_identity.py -q`.

## Completion criteria
- The sentence covers both request types, names the definition by symbol, states the language-preference separation, and the docs pin still passes (`REQ-005`, `REQ-007`).

## Out of Scope
- Config reference docs; error-handling reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the request-boundary sentence and add the language-preference sentence | Completed | 20261218-100027 | 20261218-100027 | The request-boundary sentence now covers both request types and names the definition by symbol while keeping the crawl_delay clause, and one sentence separates the request-side language preference from language detection. The quoted identity stays inside backticks so the docs pin keeps a copy to compare. Commit 42a6f0c33. |
| 2 | Run the docs gates and the docs pin (`tools/run_validation_gates.py`) | Completed | 20261218-100027 | 20261218-100027 | Docs gates green: quality, structure, content policy, consistency for the rag domain, and check_canonical_document_prose reports no warning. The docs pin is green against the edited sentence. The three read-back docs confirmed, not edited, and no canonical-status claim was added, so no registry entry is needed. |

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
- **Requirement ID**: `REQ-005`, `REQ-007`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
