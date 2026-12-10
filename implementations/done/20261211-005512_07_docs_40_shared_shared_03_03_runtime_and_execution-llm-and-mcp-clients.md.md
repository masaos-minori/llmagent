## Goal
- Make `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` state each health state's meaning and dispatch permission, remove `UNKNOWN` from the state list, correct the incomplete `error_type` statement and the wrong module attribution, and remove duplicate narration.

## Scope
**Release unit**: N/A: not part of a release unit

- The owned page's statements for `REQ-004`, `REQ-005`, `REQ-008`, `REQ-012` (`AC-04`, `AC-08`, `AC-09`, `AC-10`).

## Assumptions
- The three stale statements are at the verified positions: the `error_type` sentence at `:27`, the module attribution at `:61`, and the state list containing `UNKNOWN` at `:63` (Plan Step 3a verification).
- The page already carries the execution-flow paragraph; the health-state meanings extend the existing section rather than adding a new one.

## Design decisions
- The `error_type` statement is completed in place: the classes are `routing`, the pre-dispatch gate rejections keeping `tool`, the server-reported codes from the closed vocabulary, and `transport` for transport failures and normalized lifecycle failures; health failures are recorded by transport failures and lifecycle failures — the sentence's current "only transport failures count toward health" is incomplete (`UNK-07`).
- Each health state gets one meaning and one dispatch permission statement on this page, matching the enum docstring written in the `scripts/shared/mcp_health.py` row: `HEALTHY` admits, `DEGRADED` admits as an observation below the failure threshold, `UNAVAILABLE` blocks until the cooldown, `HALF_OPEN` admits at most one trial, and an unregistered key reports `HEALTHY` through the registry default (`REQ-004`).
- `UNKNOWN` is removed from the state list because the enum member is removed as non-contractual (`REQ-005`); the page lists exactly the four ADR-guarded names.
- The module attribution is corrected to name the health module (`scripts/shared/mcp_health.py`) instead of the config module, keeping the page's existing shorthand style for module references.

## Alternatives considered
- Keeping `UNKNOWN` in the list with an "unused" note: rejected because the member is removed from the enum in this Plan, so the page would then contradict the code it documents.
- Duplicating the full error taxonomy from the tool-executor page: rejected because one statement per rule (`AC-09`); this page keeps the `error_type` result-contract statement and links to the tool-executor page for the operator taxonomy.
- Adding a state-transition diagram: rejected as a mechanical restatement of the cooldown and trial mechanics already stated in the flow paragraph; the added text is the meaning and permission of each state only.

## Implementation
### Target file
`docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`

### Procedure
- Rewrite the `error_type` clause at `:27` so the classes named are `transport`, `tool`, `routing` and the server-reported codes from the closed vocabulary, and the health-record clause names transport failures and lifecycle failures, with a tool error result recorded as a health success.
- In the execution-flow paragraph, keep the existing gate statements and make them agree with the corrected order stated on the tool-executor page (health, disabled, lifecycle, transport resolution, semaphore), without restating the admission table.
- At `:61`, attribute `McpServerHealthRegistry` to its owning module (`scripts/shared/mcp_health.py`) instead of `shared/mcp_config.py`.
- At `:63`, replace the five-name state list with the four states and state each one's meaning and dispatch permission per Design decisions, including the unregistered-key default and the rule that the registry gates admission only — it never routes, authorizes or retries (`REQ-004`, `REQ-008`).
- Remove duplicate narration where the same health or semaphore fact currently appears both in the flow paragraph and in the registry section, keeping one home per fact.

### Method
- In-place statement edits on one page: two sentence rewrites, one list replacement with the four-state statement, and deletion of duplicated sentences. No heading or link restructuring.

### Details
- The four-state statement on this page must match the enum docstring written in the `scripts/shared/mcp_health.py` row and the pins in the two test rows, since `check_docs_consistency.py --domain shared --domain agent` compares the shared-domain statements.
- The advisory availability hint is stated as never gating, rerouting or retrying (`REQ-008`), consistent with the taxonomy statement on the tool-executor page.

## Compatibility considerations
- The page is cross-linked from 5 documents and read by the shared and agent consistency checks (Plan Affected areas); link targets are unchanged.
- Documents outside this Plan's ownership that also list `UNKNOWN` — `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`, `docs/22_mcp/mcp_01_system_overview.md`, `docs/01_overview/overview_02_files.md` — are recorded as handoffs and not edited (`UNK-05`).

## Security considerations
- Correct module attribution prevents an operator or future contributor from editing the wrong module when a health-gate change is needed.

## Rollback considerations
- Text-only page edits; restoring the previous page content restores the state.

## Validation plan
- `uv run python tools/run_validation_gates.py` — no finding on this page.
- `uv run python tools/check_docs_consistency.py --domain shared --domain agent --domain overview` — no finding; the four-state list matches the enum after the removal.
- Manual cross-check: each corrected statement matches `scripts/shared/mcp_health.py` and the taxonomy asserted by `tests/shared/test_tool_executor_routing.py`.

## Completion criteria
- AC-04: the page states the four-state vocabulary and the unregistered-key default, with no `UNKNOWN`.
- AC-08: the `error_type` statement names every class and the lifecycle health record.
- AC-09: one statement per rule, no history or mechanical lists.
- AC-10: the three documentation-to-source conflicts are corrected on the owned page only and reported separately.

## Out of Scope
- The three documents outside this Plan's ownership that list the removed enum member (`UNK-05`).
- Any code or test change, and `scripts/shared/transport_dto.py` (`REQ-011`).
- The operator error taxonomy table, which lives on the tool-executor page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-034035 | 20261211-034035 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-034035 | 20261211-034035 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-034035 | 20261211-034035 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-034035 | 20261211-034035 |  |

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
- **Requirement ID**: `REQ-004`, `REQ-005`, `REQ-008`, `REQ-012`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`
