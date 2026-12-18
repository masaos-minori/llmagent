## Goal
- Add the single definition of the crawler request identity: CRAWLER_USER_AGENT and CRAWLER_REQUEST_HEADERS as an immutable mapping with the four entries and values unchanged (`REQ-001`).

## Scope
**Release unit**: N/A: no release unit

- In scope: two module-level names placed after crawlrev010's hop vocabulary in the same module. The module is coverage-omitted, so document 06 is the coverage.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- The four entries (read them from the current class-level dict in `orchestrator.py` and copy the values verbatim): `User-Agent`, `Accept-Language` (`ja,en;q=0.9`), `Accept-Encoding` (`gzip, deflate`), `Connection` (`keep-alive`). The User-Agent value is `Mozilla/5.0 (compatible; RAG-bot/1.0; +local)` and must not change.

## Design decisions
- Immutable mapping via `types.MappingProxyType` (the precedent exists in `scripts/`), so a consumer cannot mutate the shared set; httpx accepts any `Mapping` for `headers=`.
- Public names without underscore because three modules import them.

## Alternatives considered
- Option B (new configuration keys for the identity and the language preference): rejected in the Plan; no key exists and the documentation presents the value as the recorded identity.

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
1. Add the import. 2. Add the two names after the hop vocabulary. 3. Run the new pins.

### Method
- Import `MappingProxyType` from `types` in the existing import block (sorted by `ruff`).
- Add CRAWLER_USER_AGENT (new) as a `str` constant with the value above, and CRAWLER_REQUEST_HEADERS (new) as `MappingProxyType` over a dict holding the four entries (the `User-Agent` entry reads CRAWLER_USER_AGENT), typed `Mapping[str, str]`.
- Comment above them: the identity the crawler presents on every outbound request; the page client and the robots request both read it.

### Details
- After the change `rg -c "RAG-bot" scripts` reports 1 once documents 02, 03 and 04 are done.
- Finding at execution time: the two names did not exist yet, so procedure 06's pins were written against recorded literals and were repointed to these names after this commit; the definition pin is what makes that repoint observable.
- The hop vocabulary was in place, so the two names were added after it, with `MappingProxyType` imported from `types` in the existing block in ruff sort order.
- The four values were read from the orchestrator's class-level dict and copied verbatim, so the sent header set is unchanged by this commit.

## Compatibility considerations
- Additive until the copies are deleted; the values are unchanged.

## Security considerations
- N/A: no secret; the identity is already public in the request.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion -q`; `ruff`; `uv run mypy scripts`; `uv run python tools/check_docstrings.py` (the module docstring keeps its separator); `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shared definition exists, is immutable, and has the four recorded values (`REQ-001`).

## Out of Scope
- The hop vocabulary (crawlrev010); config keys.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the MappingProxyType import and the two shared names after the hop vocabulary | Completed | 20261218-100027 | 20261218-100027 | MappingProxyType imported from types in the existing block and the two names added after the hop vocabulary, typed Mapping[str, str] over the four recorded entries, so the mapping is immutable. Values copied verbatim from the orchestrator's class-level dict, so the sent header set does not change at this commit. Commit dfdabe087. |
| 2 | Run the identity pins and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | Identity pins 5 passed against the definition, the pins repointed to the names this commit created. Ruff format and check, mypy, bandit green on the module. The module is on the coverage omit list, so diff-cover measures no line of it; the batch run at the close reported one measurable changed line, the orchestrator construction, at 100 percent. check_module_size green. |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
