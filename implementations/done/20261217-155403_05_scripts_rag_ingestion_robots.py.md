## Goal
- Make the `robots.txt` request send the identity the `can_fetch` decision answers for, in the request itself, and record which headers it controls and which it inherits (`REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the `headers=` argument of the request in `RobotsCache._request` and one comment. `RobotsCache.__init__` keeps its positional `user_agent`; the `Host` + `sni_hostname` pair is unchanged. This is the only wire change of the Plan (observable to third-party hosts); it lands in its own commit with document 06's robots pin flipped.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- The request sends `{"Host": host_header, "User-Agent": self._user_agent}`: the cache sends the identity it answers for, so decision and request cannot disagree.

## Design decisions
- Use `self._user_agent` (the constructed agent) rather than the shared constant: the cache answers for whatever agent it was constructed with, and the composition root constructs it with CRAWLER_USER_AGENT.

## Alternatives considered
- Send the shared constant directly: rejected, it would let the request and the decision diverge when a test constructs the cache with another agent.

## Implementation
### Target file
`scripts/rag/ingestion/robots.py`

### Procedure
1. Add the header. 2. Add the comment. 3. Flip the pin and run the robots tests.

### Method
- In `RobotsCache._request` change `headers={"Host": host_header}` to include `"User-Agent": self._user_agent` (merge order: `Host` and `User-Agent` set explicitly; everything else, such as `Accept-Language`, comes from the caller's client).
- Comment: the request controls `Host` and `User-Agent`; the remaining headers are inherited from the caller's client through httpx's merge.
- The recorded experiment output (`python-httpx/0.28.1` on a header-less client before the change) goes in the commit message.

### Details
- `RobotsCache("agent")` one-argument call sites in `tests/rag/ingestion/test_robots.py` keep working.
- Finding at execution time: the module is covered, but the added header entry is an argument line of a statement that coverage measures at its first line, so `diff-cover` could not measure it separately; the batch run reported the one measurable changed line, the orchestrator client construction, at 100 percent, and the module's own coverage stayed 100 percent.
- Mutation check recorded at the end state: removing the identity entry from the request headers fails the flipped robots pin. The header set of the sent request is unchanged apart from the identity entry, and the sent identity value is the cache's own agent.
- Finding at execution time: the header-origin note is written as sentences of the request method's docstring rather than as a separate comment, because the docstring already states what this call controls and a second comment would restate it.

## Compatibility considerations
- Third-party servers now see the crawler identity on `robots.txt` requests made through any client (previously only when the caller's client carried it); the deploy hand-off names this delta.

## Security considerations
- N/A: no secret is sent; the identity is already public on page requests.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py tests/rag/ingestion/test_crawler_request_identity.py -q`; `ruff`; `mypy`; `uv run python tools/check_docstrings.py`.

## Completion criteria
- The robots request carries the agent the cache answers for and the pin asserts equality with `cache._user_agent` (`REQ-003`, `REQ-004`).

## Out of Scope
- How the cache is passed around (crawlrev008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `User-Agent` to the robots request headers and the header-origin comment | Completed | 20261218-100027 | 20261218-100027 | The request sends the identity alongside Host using the cache's own agent, so decision and request cannot disagree, and the docstring records which headers this call controls and which it inherits through httpx's merge. The Host plus sni_hostname pair is unchanged and the one-argument construction sites still work. |
| 2 | Flip the robots wire pin to assert equality with the cache's agent and run the robots tests (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | The gap pin is flipped to equality in this commit and is green. Mutation check at the end state: removing the identity entry from the request headers fails the flipped pin. test_robots 32 passed, network policy 24, identity pins 5, module coverage 100 percent; the added entry is an argument line of a statement measured at its first line, so diff-cover could not measure it separately. Commit 35b459c15, its own commit because it is the observable wire change. |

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
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `scripts/rag/ingestion/robots.py`
