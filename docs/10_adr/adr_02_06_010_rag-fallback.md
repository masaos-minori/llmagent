---
title: "ADR-010: In-Process Fallback When External RAG Execution Fails"
area: governance
tags:
  - rag
  - fallback
  - in-process
related:
  - rag_03_01_query_pipeline-overview.md
  - rag_03_05_query_pipeline-augment-stages.md
  - rag_05_04-error-handling-reference.md
  - rag_05_01-configuration-reference.md
  - db_02_architecture_and_schema-schema-reference.md
  - governance_01_documentation-policy.md
---

# ADR-010: In-Process Fallback When External RAG Execution Fails

## Keywords

- rag
- fallback
- http service
- in-process

## Status

Withdrawn

ADR-010 contributes no authority target and no edge in `config/adr_authority.toml`, so it intentionally has no node in the generated graph sections of `adr_01_index.md` (ADR-016 status rules: a Withdrawn ADR owns no decision target or non-`Reference` edge).

RAG is reached only through the rag-pipeline MCP server over the common MCP transport, and no remote delegation or fallback to another execution path exists. The text below remains as the record of the withdrawn decision. The corpus-identity passages (Decision Details 11 and 14, the two identity rows of the failure-outcome table, INV-09, one Negative Consequence, and one Review Trigger) are marked as withdrawn history and written in the past tense. The whole text below this section is that record: it carries no normative authority and states no current rule, obligation, or applicability.

## Summary

Canonicalized the automatic fallback to the in-process local RAG when the RAG pipeline's external service failed (see Decision).

## Context

### Problem

The RAG pipeline depended heavily on the external RAG service, so a network failure or a service outage stopped the whole search function. In addition, because the distinction between an empty result and a technical failure was unclear, appropriate recovery was difficult.

This problem applied only to a process that delegated over HTTP. No production process delegated: the rag-pipeline MCP server always ran in-process, and no configuration file set `rag_query_service_url` (renamed from `rag_service_url`). This ADR therefore governed the delegation code path as a capability that was not exercised in production.

### Constraints

- Execution on a single host with multiple processes was assumed
- The RAG pipeline had two execution modes, selected only by whether `rag_query_service_url` was configured
- The external RAG service was reached through `POST /v1/call_tool` with the `rag_run_pipeline` tool, and the call carried an authentication token when one was configured
- The in-process mode needed the local `rag.sqlite` and the sqlite-vec extension in the calling process
- The RAG pipeline served by the external RAG service was required never to delegate over HTTP (its own `rag_query_service_url` was empty)

## Assumptions

- Target environment: a single host, multiple processes
- The HTTP delegation mode had no production caller; the decisions below applied when a process was configured with a non-empty `rag_query_service_url`
- Expected scale: limited concurrency
- Trust boundary: the external RAG service authenticated callers with a token; the local mode needed no network access
- External dependencies: the external RAG service was reachable over HTTP; it was the dependency whose failure triggered the fallback
- The external and the in-process mode were expected to read one canonical `rag.sqlite`: every configuration file set the same `rag_db_path`. This sharing was a deployment arrangement by convention; it was not enforced and the repository record contained no requirement for it
- Items recorded for re-evaluation if the assumptions no longer held: multi-host configuration, distributed execution, the external RAG service using a corpus other than the local one

## Decision

### Decision Details

1. Withdrawn: when `rag_query_service_url` was set, an HTTP POST was sent to the external RAG service.
2. Withdrawn: when `rag_query_service_url` was not set, the in-process local RAG was executed.
3. Withdrawn: the HTTP call to the external RAG service was bounded per attempt by a configured timeout.
4. Withdrawn: HTTP errors (401, 403, 4xx, 5xx) were distinguished from empty results (`""`).
5. Withdrawn: an empty result was treated as a valid result and did not trigger fallback.
6. Withdrawn: only technical failures were fallback conditions: timeouts and connection errors, HTTP 5xx after the bounded retries were exhausted, HTTP 4xx other than 401/403, and an HTTP 200 response carrying `is_error=true`. Authentication errors (401/403) did not fall back.
7. Withdrawn: on fallback, the whole pipeline MQE → KNN/BM25 → RRF → Rerank → Augment was re-executed.
8. Withdrawn: the result source (Remote/Local/Fallback) was tracked and recorded in metrics and logs.
9. Withdrawn: parse errors (an unparsable body or a non-string `result`) were logged and treated as empty results without fallback; the caller could tell this from a valid empty answer only through the log.
10. Withdrawn: local DB access used only `rag.sqlite`.
11. Withdrawn (identity gate removed): before the withdrawal, result consistency between the external RAG and the local RAG was detected on every fallback: the remote and local corpus identities were compared before a fallback result was accepted (`rag_05_07-rag-index-consistency-checks.md`), a mismatch between two present identities was enforced per `rag_identity_mismatch_policy` (`rag_05_01-configuration-reference.md`, `reject` default), and an unverifiable identity (either side absent) proceeded and was recorded. This detected a divergence; it was not corpus synchronization. Equal identities meant the same corpus identity, not identical search results. The two modes still read from their own configured database paths, and the availability-first fallback was unchanged. The identity contract, the comparison gate, and the policy key no longer exist.
12. Withdrawn: the result vocabulary was `remote_nonempty`, `remote_empty`, `in_process_fallback`, `auth_error` (internal to `HttpAugment`), and the public enums `ResultSource` and `HttpResultKind` (`SUCCESS`, `EMPTY`, `ERROR`, `NOT_USED`, `AUTH_ERROR`).
13. Withdrawn: the failure outcomes of the HTTP delegation path were fixed by the table below; each cause had exactly one outcome.

    | Cause | Outcome |
    | --- | --- |
    | Valid empty result (HTTP 200, `result` absent or `""`) | Empty result `""`; no fallback was applied |
    | HTTP 401 or 403 | `auth_error`; failed closed with `RagPipelineError`; no fallback was applied |
    | HTTP 4xx other than 401/403 | `transient_failure` without retry; fell back |
    | HTTP 5xx or transport error after the bounded retries | `transient_failure`; fell back |
    | HTTP 200 with `is_error=true` | `transient_failure`; fell back |
    | Unparsable body or non-string `result` | Empty result; no fallback was applied |
    | Withdrawn: identity mismatch (both identities present and unequal) | Withdrawn: fallback was rejected under the default `reject` policy and was tolerated and marked degraded under `degraded` |
    | Withdrawn: identity unverifiable (either identity absent) | Withdrawn: fallback proceeded and the unverifiable state was recorded |
    | Local `rag.sqlite` could not be opened during fallback | `RagPipelineError`; no further fallback was applied |

14. Withdrawn (identity gate removed): the remote identity was parsed from the `corpus_identity` object of a successful response and was absent after a failed call, so it was always absent on the fallback path; the local identity was read from the local corpus metadata at fallback time. Both were evaluated per request, never cached, and the remote value was self-reported by the authenticated service and not independently verified.

### Scope

- **Target components**: `RagPipeline`, `AugmentRefiner`, `AugmentStage`, and the removed HTTP augment and remote call components
- **Target processes**: any process that constructs `RagPipeline` with a non-empty `rag_query_service_url`. The rag-pipeline MCP server always constructs it with an empty `rag_query_service_url`, so it never delegates; no other production caller of the HTTP mode exists (Explicit in code — `RagPipeline` is constructed only in the rag-pipeline MCP service). The Agent REPL does not call `RagPipeline` directly, and the ingester does not use `augment_run()`.
- **Target data**: `rag.sqlite`
- **Target Environment Profile**: production (the only supported execution mode; ADR-004 applies one failure-handling policy to every environment)
- **Target APIs or processing paths**: `RagPipeline.augment_run()`, `AugmentStage.run()`, and the removed remote call path

### Out of Scope

- Detailed handling of individual HTTP status codes
- Detailed parameters of the retry policy
- How metrics are collected
- Log output format
- Corpus synchronization protocol

## Rationale

### 1. Primary Reason for Adoption — Availability

The adoption reasoned that if the search function stopped when the external RAG service failed, the user experience would suffer greatly, and that in-process fallback maintained availability.

### 2. Second Reason for Adoption — Error Classification

The adoption reasoned that distinguishing empty results from technical failures prevented unnecessary fallback: an empty result meant "searched but nothing matched", a technical failure "could not search".

### 3. Third Reason for Adoption — Observability

The adoption reasoned that tracking the result source showed which path produced the result, which helped debugging and operations.

## Alternatives Considered

### Alternative A: No Fallback

- **Advantages:** simple implementation; result consistency was ensured
- **Disadvantages:** availability decreased; the user experience deteriorated
- **Reason for Rejection:** Rejected to prioritize Availability and keep the search function working even when the external service failed.
- **Reconsideration Conditions:** result consistency becoming mandatory; fallback causing confusion

### Alternative B: Fallback Only on Specific Errors

- **Advantages:** prevented unintended fallback; improved result consistency
- **Disadvantages:** could not handle other errors such as network failures; required complex rules
- **Reason for Rejection:** Rejected to prioritize Availability and handle every technical failure.
- **Reconsideration Conditions:** it becoming necessary to make only specific errors fallback conditions; result consistency becoming important

### Alternative C: Separate Corpus for Local

- **Advantages:** result consistency was ensured; corpus independence improved
- **Disadvantages:** corpus synchronization became complex; data redundancy increased
- **Reason for Rejection:** Rejected to prioritize Availability and avoid the cost of corpus synchronization.
- **Reconsideration Conditions:** result consistency becoming mandatory; the cost of corpus synchronization becoming acceptable

## Consequences

### Positive Consequences

- The search function continued even when the external RAG service failed
- Empty results could be distinguished from technical failures
- The result source could be tracked
- Debugging and operations became easier

### Negative Consequences

- Performance could degrade during fallback
- Search-result equivalence between the two modes was not guaranteed
- Both modes were expected to use the same `rag_db_path` by convention; a divergence was not prevented (Withdrawn: it was detected only at fallback time, by the corpus identity comparison, which was removed)
- Error classification was complex

### Operational Consequences

- A fallback was visible through `ResultSource`, `HttpResultKind`, and the fallback reason in the pipeline diagnostics and logs
- A recurring fallback pointed to a failing or misconfigured external RAG service, to be repaired outside the process

### Security Consequences

- Trust boundary: the external RAG service was authenticated by a token; an authentication failure was a configuration error and was not masked by the local fallback
- Secret handling: the recorded principle was minimal exposure

## Invariants

The `INV-01` to `INV-10` statements below are verbatim statements of the withdrawn design, kept here as a historical record; they are not current requirements.

- INV-01: The execution mode is switched by whether `rag_query_service_url` is set.
- INV-02: Each HTTP call attempt is bounded by a configured timeout.
- INV-03: An empty result is treated as a valid result and does not trigger fallback.
- INV-04: Only technical failures (timeouts, connection errors, HTTP 5xx after retries, HTTP 4xx other than 401/403, and an HTTP 200 response carrying `is_error=true`) are fallback conditions; authentication errors 401/403 do not fall back.
- INV-05: On fallback, the whole pipeline MQE → KNN/BM25 → RRF → Rerank → Augment is re-executed.
- INV-06: The result source (Remote/Local/Fallback) is tracked and recorded in metrics and logs.
- INV-07: Parse errors (an unparsable body or a non-string `result`) are logged and treated as empty results.
- INV-08: Local DB access uses only `rag.sqlite`.
- INV-09: Search-result equivalence between the external RAG and the local RAG is not guaranteed. Database sharing is a deployment convention that is not enforced (Withdrawn: a corpus divergence was detected only by the identity comparison at fallback (Decision Details item 11), which was a detection and not a synchronization, and which no longer exists).
- INV-10: The result vocabulary is `remote_nonempty`, `remote_empty`, `in_process_fallback`, `auth_error`, `ResultSource`, and `HttpResultKind` (including `AUTH_ERROR`).

## Failure Policy

### Fail-Fast Conditions

- When the `rag.sqlite` connection could not be opened in the in-process mode, `RagPipeline.augment_run()` raised `RagPipelineError` and no further fallback existed (Explicit in code — `scripts/rag/pipeline.py`)

### Fail-Open or Degraded Conditions

- None: ADR-004 defines a single common failure-handling policy, and no environment-specific downgrade to warnings existed for this decision

### Retry Policy

- Retry target: HTTP 5xx and transport errors (timeouts, connection errors) of the external RAG call
- Retry count: bounded; the fallback started after the last attempt failed
- Backoff: increasing delay between attempts
- Errors not retried: HTTP 4xx and response parse errors (recorded when the remote call path existed)

### Fallback Policy

- Fallback targets: a technical failure of the external RAG HTTP call (see Decision Details item 6 and the item 13 decision table)
- Fallback destination: the in-process local RAG (the whole pipeline was re-executed)
- Conditions that prohibited Fallback: an empty result (`""`) from the external RAG, a response parse error (an unparsable body or a non-string `result`, treated as an empty result), authentication errors 401/403, and any safety or integrity failure (ADR-004: a safety/integrity failure must not trigger an availability Fallback)
- Where Fallback reasons were recorded: the fallback reason in the stage result and search diagnostics (`ResultSource.FALLBACK`, `HttpResultKind`) and the application log

## Data Ownership and Persistence

- **System of Record**: `rag.sqlite` (expected to be shared by both the local and remote RAG modes by convention; the sharing was not enforced)
- **Derived Data**: the FTS5 and Vector indexes of `rag.sqlite` (defined by ADR-005)
- **Ownership**: RAG layer (owner of the canonical data)
- **Persistence**: file system (the configured DB directory); the fallback itself persisted nothing
- **Transaction Boundary**: not applicable (the fallback only read `rag.sqlite`)
- **Recovery Source**: not applicable (see ADR-005 and ADR-008 for `rag.sqlite`)
- **Deletion Rule**: not applicable

## Verification

### Automated Tests

Withdrawn: the integration and unit tests that verified this decision exercised the remote delegation path and its fallback; they were deleted together with that code path, so no automated test remains for this ADR.

### Startup Validation

- None: the decision is withdrawn and no fallback state exists

### Deployment Validation

- Confirm that no deployed configuration file carries the removed keys `rag_query_service_url`, `rag_auth_token`, or `rag_identity_mismatch_policy` (configuration loading rejects them)

### Runtime Monitoring

- None: the withdrawn decision's diagnostics (result source, HTTP result kind, remote status and latency) no longer exist

### Manual Review

The gaps below describe the withdrawn design and are not current review obligations.

- INV-02, INV-08, INV-09, INV-10 had no dedicated automated test; INV-05 was verified for stage order only

## Implementation Notes

- Withdrawn: the remote delegation code (the HTTP augment stage, the remote call function, and the result source and HTTP result kind diagnostics) and the fallback identity gate were removed. `RagPipeline.augment_run()` now runs the in-process pipeline only, and the rag_pipeline MCP server is the only access path to RAG. The corpus identity contract introduced by the RAGCORPUS001 amendment was also removed under Option B: the single-row `rag_corpus_meta` table, the identity reader module, the rag_pipeline MCP `corpus_identity` wire field, and the `SearchDiagnostics.corpus_generation` field are no longer part of this design.

See Implementation References for the current file/symbol list.

## Known Deviations

Not applicable

## Review Triggers

This ADR's recorded review triggers were the following conditions.

- The operational scale or concurrency changed significantly
- The deployment changed from a single host to multiple hosts or a distributed configuration
- Security or audit requirements changed
- Performance targets or resource constraints changed
- An external protocol or adopted library was changed or discontinued
- Failure history showed that the assumptions or the Failure Policy were no longer valid
- The reasons for rejecting an alternative no longer held
- The external RAG service and the in-process RAG were required to return consistent results
- Withdrawn (identity gate removed; no longer applicable): the `rag_identity_mismatch_policy` was changed below `reject`, or the remote/local identity-comparison gate (`rag_05_07-rag-index-consistency-checks.md`) was extended to a fallback path other than the HTTP delegation path
- The set of failures that triggered the fallback (including the 401/403 handling) changed
- Fallback to a destination other than the in-process RAG was proposed

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when there is a security impact
- Operations Reviewer: when operations, monitoring, or recovery are affected
- Data Owner: when data ownership, schema, or retention are affected

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard

### Withdrawal Approval Record

- **Withdrawn By**: Task-level approval decision by the repository owner acting as `@lead` (individual reviewer names are not recorded)
- **Withdrawal Date**: Not recorded (the task context gives no date)
- **Withdrawal Reference**: Task `memo-issue.md` (Part 1, AAL-013), following the approval of ADR-004 Decision Group 10 (Fallback prohibited without exception; AAL-002)

The `Withdrawn` status is approved by this record. This ADR is kept only as a withdrawn historical decision record; it owns no current decision target and no normative authority edge.

This ADR's former `Accepted` status used the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-002: Per-Process Configuration Ownership and Config Isolation
- ADR-005: Relationship Between RAG Canonical Data and Derived Indexes
- ADR-004: Failure Handling Policy Across Environments

## Implementation References

- `scripts/rag/pipeline.py` — `RagPipeline.augment_run()` (in-process pipeline only after the withdrawal)
- `scripts/rag/stage_lifecycle.py` — `AugmentStage.run()`, `_format_chunks()`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Each Invariant has a corresponding Verification (gaps: Verification > Manual Review)
- [x] Automatable verification does not rely only on Manual Review
- [x] The relationship with existing ADRs is recorded
- [x] The ADR does not contradict related Specifications
- [x] Discrepancies with the current implementation are registered as Known Issues (no confirmed deviations)
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
