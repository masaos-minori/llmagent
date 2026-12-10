## Goal
- Make `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` state the four health states with their dispatch permission instead of a fifth unreachable one, and add a canonical-source pointer to the page that owns the dedup store contract, without adding any symbol list.

## Scope
**Release unit**: N/A: not part of a release unit

- The health-state correction received as a handoff from the shared execution-contract plan (`REQ-009`), the canonical-source pointer and the reported implementation-versus-design conflict about which page owns the dedup statement (`REQ-009`, `REQ-010`).

## Assumptions
- The page has no dedup content: the word does not occur in it, so there is no stale dedup statement to correct, and the design statement the source issue describes already exists in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, which the Step 3a note confirms is accurate at HEAD (`AC-08`).
- The four-state correction must match the statements the shared003 rows write in `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` and `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` and the enum docstring in `scripts/shared/mcp_health.py`, because the shared-domain consistency check compares them.
- The pointer is one bullet in the existing Reference Notes section; no new section is added.

## Design decisions
- The state sentence states four states, each with one meaning and its dispatch permission: `HEALTHY` admits, `DEGRADED` admits as an observation below the failure threshold, `UNAVAILABLE` blocks until the cooldown, `HALF_OPEN` admits at most one trial. The unreachable fifth name and its parenthetical explanation are removed rather than annotated, because a named state the code cannot produce is vocabulary drift (`REQ-009`).
- The unregistered-key sentence keeps the default fact and loses the removed name: an unregistered key reports `HEALTHY` through the registry default and is never blocked by health, and the registry gates admission only — it never routes, authorizes or retries. This is the handoff the shared003 plan recorded for this page.
- The canonical-source pointer states ownership in one sentence and links to the owner page: the durable dedup store's lifecycle, state vocabularies and module family are described there, and this page describes no dedup detail. Ownership is stated as a pointer, not as a summary, so the fact has one home (Plan Design, `AC-08`).
- The implementation-versus-design conflict is reported in the cycle's report rather than fixed by moving content: the source issue names this page while the dedup statement lives in the db area, and `config/documentation_canonical_sources.toml` registers no dedup entry. Registering it is the documentation owner's decision (`UNK-05`).

## Alternatives considered
- Add a dedup section to this page so the issue's expectation is met literally: rejected because the contract already has an owner page that states it accurately, and a second statement in the shared area would fork it and would have to name modules and names to be useful — exactly what the content policy forbids.
- Keep the fifth state with a note that it is never observed: rejected because the enum member is removed in the shared003 plan, which would leave this page describing a state the code no longer has.
- Duplicate the health-state transition list here as the shared summary: rejected because the page already states the transitions once at `:25` and the Reference Notes already point at that section at `:49`.
- Add a `Needs confirmation` marker for the registry ownership: rejected because no owner decision is open for this page's statements; the open registry-entry decision is recorded in the Plan's `Unknowns` and reported to the documentation owner.

## Implementation
### Target file
`docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`

### Procedure
- Rewrite the state sentence so it names the four states with one meaning and one dispatch permission each, and delete the fifth name and its clause.
- Rewrite the unregistered-key sentence so it states the contractual `HEALTHY` default, that an unregistered key is never blocked by health, and that the registry gates admission only and never routes, authorizes or retries; keep the existing statement that the registry stores no degraded reason.
- Keep the threshold, cooldown, success-reset and state-transition paragraphs unchanged: they already match the implementation.
- Add one Reference Notes bullet pointing to the db-area page that owns the dedup store contract, in the same relative-link style the shared pages already use for cross-area links, and stating that this page describes no dedup detail.
- Edit no other file: the pages this row reads for agreement and the canonical-sources registry belong to their owners (`REQ-010`).

### Method
- Two sentence rewrites and one added bullet in an existing section. No heading, frontmatter or existing link changes.

### Details
- The four-state wording is taken from the same contract statement the shared003 rows write, so the two shared pages and the enum docstring state one contract with the same permission for each state.
- The pointer bullet names the owner page rather than the modules, so the page gains a canonical-source pointer and not an implementation-location mapping (`AC-08`).
- The page's cross-links and its `related` frontmatter entries are unchanged, which is what the four documents that link here depend on.

## Compatibility considerations
- The page is read by the shared-domain consistency check and by `check_docs_structure.py` and `check_docs_content_policy.py`; the added link uses the cross-area relative-link shape the shared group already uses, and no existing link target changes.
- The `UNKNOWN` statements appear in two other documents outside this Plan's ownership — `docs/22_mcp/mcp_01_system_overview.md` and `docs/01_overview/overview_02_files.md` — and are recorded as handoffs, so a reader following those pages sees a stale name until their owners act (`UNK-05`).

## Security considerations
- Removing a state the code cannot produce keeps an operator from reasoning about a dispatch permission that does not exist, which matters because the same four states decide when a server is dispatched to.
- The pointer to the owner page directs a reader to the durability and archive rules instead of leaving the impression that the shared caching page describes them.

## Rollback considerations
- Text-only page edits: restoring the previous two sentences and removing the added bullet restores the page, and the page changes no behavior.

## Validation plan
- `uv run python tools/run_validation_gates.py` — no finding on this page; the pre-existing size finding on the store-separation ADR is reported separately as outside these rows.
- `uv run python tools/check_docs_structure.py` and `uv run python tools/check_docs_content_policy.py` — no finding; the added bullet carries no symbol list, file tree or configuration dump.
- `uv run python tools/check_docs_consistency.py --domain shared --domain agent --domain overview` — no finding; the four-state statement matches the corrected statements on the two sibling shared pages.
- Manual cross-check: each state's dispatch permission on this page matches the enum docstring written by the shared003 health row and the pins in the shared003 test rows.

## Completion criteria
- AC-08: the implementation-versus-design conflict about which page owns the dedup design statement is reported separately, and this page gains a pointer and no symbol list.
- AC-10: the documentation gates pass for this page, and every file outside this Plan's ownership — the two remaining documents that list the removed state, the db-area owner page and the canonical-sources registry — is recorded as a handoff.

## Out of Scope
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, the page that owns the dedup contract: read, never edited.
- `docs/22_mcp/mcp_01_system_overview.md` and `docs/01_overview/overview_02_files.md`, which also list the removed state and are handoffs (`UNK-05`).
- `config/documentation_canonical_sources.toml`, whose missing dedup entry is a handoff to the documentation owner (`UNK-05`).
- `docs/23_agent/agent_08_03_configuration-tools-memory.md` and `docs/22_mcp/mcp_03_02_tool-registry.md`, read as the canonical statements and never edited here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-035508 | 20261211-035508 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-035508 | 20261211-035508 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-035508 | 20261211-035508 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-035508 | 20261211-035508 |  |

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
- **Requirement ID**: `REQ-009`, `REQ-010`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`
