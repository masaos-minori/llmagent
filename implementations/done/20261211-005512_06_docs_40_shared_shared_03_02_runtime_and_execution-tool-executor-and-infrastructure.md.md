## Goal
- Make `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` state the concurrency-admission decision table and the error taxonomy once as operator interpretation, correct the gate order to match the implementation, and remove duplicate internal-flow narration.

## Scope
**Release unit**: N/A: not part of a release unit

- The owned page's statements for `REQ-001`, `REQ-007`, `REQ-012` (`AC-01`, `AC-08`, `AC-09`, `AC-10`).

## Assumptions
- The page is 79 lines and already carries section 4 on `ToolExecutor`; the edits restate and correct statements in place rather than adding a new top-level structure.
- The canonical statement of the five admission cases stays in `docs/23_agent/agent_08_03_configuration-tools-memory.md`, which this Plan does not own, so the shared page states the shared-layer rule and points to it (Plan Design D1).

## Design decisions
- The gate order statement is corrected to the implementation's order — health gate, disabled-server gate, lifecycle readiness, transport resolution, per-server semaphore (`scripts/shared/tool_transport_invoker.py:320-385`) — and states that in-call transport retries do not re-evaluate these gates. The current sentence (`:19`) lists concurrency before health, which the code does not follow (`UNK-07`).
- The admission decision table is stated once on this page as a five-case table with the shared-layer meaning of each case, plus the operator caution that a zero or negative limit removes concurrency protection and that the unlimited mode's approval is pending an owner decision (`UNK-01`), kept as a `Needs confirmation` item per `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
- The error taxonomy is stated as an operator interpretation aid — five failure classes (routing, pre-dispatch gate, lifecycle, transport, tool outcome) each with what it means for health recording, dispatch stage and retry interpretation — not as a mechanical enumeration of codes; the retry statements name the deciding layer (cooldown and trial window at the health gate, the in-call transport loop, the agent loop guard) so the shared layer is never read as a retry decider (`REQ-007`).
- Duplicate internal-flow narration is removed by keeping exactly one statement per rule: section 4 keeps the corrected order and points to the other statements instead of repeating semaphore and health mechanics already stated elsewhere on the page.

## Alternatives considered
- Moving the whole contract to the agent configuration page: rejected because the admission rule is enforced at the shared execution boundary and the Plan row owns this page; the shared page states the rule and points to the canonical config page instead of duplicating it.
- Adding a full `error_type` code table: rejected because `AC-09` forbids mechanical lists; the taxonomy is written as interpretation of each failure class, with the closed code vocabulary named once.
- Deleting section 4's flow sentence entirely: rejected because operators need the order to reason about which rejection produced which result; the fix is one corrected sentence, not removal of the ordering fact.

## Implementation
### Target file
`docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`

### Procedure
- Rewrite the sentence at `:19` to state the gate order as health check, disabled-server gate, lifecycle readiness, transport resolution, per-server semaphore execution, with the note that retries inside the transport do not re-run the gates.
- Add the five admission cases as one compact table in section 4 (configured positive, no entry, zero, negative, unknown key), each with its one meaning, and a caution line: a zero or negative value removes the per-server concurrency protection, and its unlimited meaning awaits owner approval (registered `Needs confirmation`).
- Add the operator interpretation of the five failure classes with health effect, dispatch stage and the retry-decision layer for each, including that the availability hint on the two health-gate rejections is advisory and never gates, reroutes or retries.
- Remove duplicate internal-flow narration from the surrounding paragraphs so each of the semaphore, health-gate and retry facts appears exactly once on the page; keep the existing cross-links to the llm-and-mcp-clients page and the pointer to the agent configuration page for the canonical admission statement.

### Method
- In-place statement edits on one page: one corrected sentence, one table, one interpretation block, and deletions of duplicated narration. No heading restructuring beyond what the duplicates require.

### Details
- The page keeps its documentation-gate compliance: no issue names, dates, resolved alternatives, file trees, configuration-key dumps or port numbers (`skills/DESIGN.md` Docs content policy), no change to the `check_docs_structure.py` cross-link targets from the four documents that link to this page.
- The `error_type` wording on this page must agree with the corrected statement in `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` (routing, gate rejections keeping `tool`, lifecycle normalized to `transport`, transport failures carrying the reported stage).

## Compatibility considerations
- The page is read by `check_docs_consistency.py --domain shared` and cross-linked from 4 documents (Plan Affected areas); link targets are unchanged.
- The pre-existing `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` size finding from the documentation gates is outside this row and is not addressed here.

## Security considerations
- The operator caution states that unlimited concurrency is unapproved, so a reader is not led to treat the opt-out as sanctioned behavior.

## Rollback considerations
- Text-only page edits; restoring the previous page content restores the state. The corrected statements pair with the code pins but do not change behavior.

## Validation plan
- `uv run python tools/run_validation_gates.py` — no finding on this page (the adr_02_05_008 size finding is reported separately as pre-existing and outside these rows).
- `uv run python tools/check_docs_consistency.py --domain shared --domain agent --domain overview` — no finding.
- Manual cross-check: every statement on the page matches `scripts/shared/tool_transport_invoker.py` and the new pins in the test rows.

## Completion criteria
- AC-01: the five admission cases are stated once with one meaning each and the open approval is registered, not asserted.
- AC-08: the error taxonomy on the page states each class's health effect, dispatch stage and retry layer.
- AC-09: no obsolete issue names, dates, resolved alternatives or mechanical lists; one statement per rule.
- AC-10: the reported gate-order conflict is corrected on the owned page only, and the correction is reported separately from silent change.

## Out of Scope
- `docs/23_agent/agent_08_03_configuration-tools-memory.md` and `docs/22_mcp/mcp_03_02_tool-registry.md` — read, never edited.
- `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` — owned by the shared documentation-cleanup issue; handoff only.
- Any code or test change.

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
- **Requirement ID**: `REQ-001`, `REQ-007`, `REQ-012`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
