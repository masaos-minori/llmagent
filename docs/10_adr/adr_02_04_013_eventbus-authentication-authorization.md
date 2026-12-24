---
title: "ADR-013: EventBus Authentication and Authorization"
area: governance
tags:
  - eventbus
  - authentication
  - authorization
related:
  - adr_02_01_002_platform-config-isolation.md
  - adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md
  - eventbus_01_system-overview.md
  - eventbus_06_persistence_schema_and_replay.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - security_01_architecture-and-trust-boundaries.md
  - governance_03_issue-and-uncertainty-management.md
  - governance_01_documentation-policy.md
---

# ADR-013: EventBus Authentication and Authorization

## Keywords

- eventbus
- authentication
- authorization
- bearer-token
- security-boundary
- five-role-model

## Status

Accepted

## Summary

EventBus API establishes a fail-closed security boundary by adding Bearer-token authentication resolved by per-route dependencies, a five-role authorization model (publisher/consumer/operator/monitoring/admin) bound to caller identity, Consumer routes limited to Consumer-scoped principals bound to explicit `consumer_id` and topic authorizations (the shared `auth_token` and `admin_token` hold no Consumer role and have no Consumer bypass), structured audit logging of authorization failures and privileged actions, and fail-closed configuration-key validation — while leaving the already-strict loopback-only bind enforcement untouched.

## Context

### Problem

EventBus routes in `scripts/eventbus/` are intended to authenticate callers by Bearer token and authorize them by role. Roles are resolved by per-route dependencies and the HTTP middleware only assigns a request ID. Startup rejects a `consumer_token` configured without `consumer_authorization`. The accepted design admits to Consumer routes only a principal that holds the Consumer role and explicit `consumer_id` and topic authorizations; the shared `auth_token` and `admin_token` hold no Consumer role. `require_consumer_identity` rejects any principal without the Consumer role or without explicit bindings, and an empty `consumer_authorization` mapping resolves to deny-all. `load_config()` enforces fail-closed validation for unknown keys, missing required keys, and wrong-type keys, implemented locally, not via `ConfigLoader`.

### Current State

`attach_request_id_middleware(app)` (request-ID assignment only) is attached in `scripts/eventbus/app.py`. Each route is registered once, by its route module's router, with `Depends(require_role(...))` on that handler. Consumer routes (/subscribe, /ack, /nack) also authorize the `(consumer_id, topic)` pair: /subscribe in a dependency, /ack and /nack in the handler.

### Constraints

- The `.importlinter` `eventbus-is-isolated` contract forbids importing `agent`/`mcp_servers`/`rag`/`db` from `eventbus` — confirmed via `PYTHONPATH=scripts uv run lint-imports`, contract `KEPT`.
- The existing `scripts/mcp_servers/server.py::attach_auth_middleware()` and `scripts/audit_store/events.py::AuditEvent` patterns must be mirrored conceptually but reimplemented locally, not imported.
- EventBus configuration loading uses `scripts/shared/config_loader.py`'s `ConfigLoader` without `restrict_to()` (ADR-002 already documented and accepted this local-invariant exception); validating keys through a `ConfigLoader`-based schema is not adopted here.
- Loopback-only binding (`EventBusConfig.__post_init__`, `_LoopbackVerifyingServer`) is already implemented; this ADR does not re-implement or weaken it.

### Caller model status

The EventBus is intentionally kept in service (keep decision recorded in `adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, repository owner instruction 2026-11-09); its producers and consumers are not yet defined, and the component that will define them together with the integration timing are a marked pending item — "maintainer decision (pending)" — registered through `governance_03_issue-and-uncertainty-management.md` (NC-003). Until that item is resolved, no producer or consumer is named, and any first publisher or consumer client of any kind activates `Review Triggers` item 1 and must authenticate and authorize under this ADR's contract.

## Assumptions

- "Privileged replay" means all `/replay` calls require operator permission (all replay is treated as an operator action).
- The token is stored in config as a `${ENV:VAR_NAME}` reference resolved at configuration load time, before any token value is validated (`scripts/shared/config_utils.py` `resolve_env_ref()`), following the existing `auth_token = "${ENV:...}"` convention used by every `*_mcp_server.toml` file; the MCP token convention is recorded in ADR-017 (`adr_02_03_017_mcp-authentication.md`).
- Empty/missing `auth_token` must fail closed at startup.

## Decision

### Decision Details

1. **Authentication mechanism**: Bearer token, resolved per route by FastAPI dependencies (`resolve_principal`, `require_role(...)`, `require_consumer_identity`): a missing or unknown token is rejected with 401, and a valid token that lacks the route's role or binding is rejected with 403. The HTTP middleware attached by `attach_request_id_middleware()` only assigns `X-Request-Id`. Two kinds of token are accepted: the shared `auth_token` and `admin_token`, which hold only the control-plane roles Operator, Monitoring, and Admin (no Publisher role and no Consumer role), and per-role tokens (`publisher_token`/`consumer_token`/`operator_token`/`monitoring_token`, each granting exactly one role). Consumer credentials are per consumer: `consumer_tokens` maps a `consumer_id` to its own token, whose principal holds only that consumer's topic grants. The single `consumer_token` is accepted only while `consumer_authorization` names at most one `consumer_id`. A caller's roles are resolved from *which* configured token it presented (the token→principal map of the published generation snapshot in `scripts/eventbus/auth.py`, read via `current_generation()`), not merely from having presented *a* valid token. Server-side authorization does not depend on how tokens are distributed.
2. **Authorization model**: Five roles — publisher, consumer, operator, monitoring, admin — each granted a fixed subset of routes:
   - Publisher: POST `/publish`
   - Consumer: GET `/subscribe`, POST `/events/{event_id}/ack`, POST `/nack`
   - Operator: GET `/dlq`, POST `/dlq/{event_id}/requeue`, GET `/replay`
   - Monitoring: GET `/health`, GET `/metrics`
   - Admin: POST `/admin/topics/authorization`, POST `/admin/consumers/{consumer_id}/decommission`

   Admin Role is not a superset of the Consumer Role: each role grants only its own routes. A principal that holds several roles can reach Consumer routes only if it also has explicit `consumer_id` and topic bindings.
3. Only a Consumer principal bound to explicit `consumer_id` and topic authorizations may access Consumer routes (`GET /subscribe`, `POST /events/{event_id}/ack`, `POST /nack`, and any route that operates on consumer delivery state). The shared `auth_token` and the `admin_token` do not grant the Consumer role and cannot be used for Subscribe, ACK, or NACK. No principal bypasses consumer identity or topic authorization. A request is admitted only when the principal has the Consumer role, a consumer authorization, and a topic authorization (a non-empty list, or an empty mapping that denies all), and the requested `consumer_id` and topics are authorized.
   - 401: the token is missing or unknown.
   - 403: the token is valid but lacks the Consumer role, lacks a consumer or topic authorization, or the requested `consumer_id` or topic is not authorized.
4. DLQ administration (`/dlq`, `/dlq/{event_id}/requeue`) and privileged replay (`/replay`) require operator permission.
5. Audit logging of authorization failures and privileged actions, with no secret/token values recorded.
6. Fail-closed rejection of unknown, missing, and incorrectly-typed EventBus configuration keys in `load_config()` — implemented locally, not via `ConfigLoader`. The same fail-closed posture rejects duplicate credentials: building the authorization principal map fails at startup when distinct token fields share one non-empty token value, so distinct token roles never resolve to the same bearer token; every `consumer_tokens` entry counts as a distinct token field. It also fails when `consumer_token` or `consumer_tokens` is set without `consumer_authorization`, or when `consumer_token` is set and the mapping names more than one `consumer_id`; an admin update that would cause the latter is rejected with 422 and the generation in force is kept. Consumer principals take their `consumer_id` and topic authorizations only from the TOML `consumer_authorization` mapping and admin updates built on top of it.
7. A missing or empty `auth_token` in `config/eventbus.toml` must fail closed at startup, not silently start unauthenticated.
8. EventBus configuration is not loaded through `ConfigLoader` for key validation (ADR-002 documents the local-invariant exception).

### Authorization generation

9. **One-generation invariant.** Config and the token→principal map are published as one immutable `AuthzGeneration` snapshot — config, principals mapping, generation number, effective time, and baseline hash — built in full before publication and published by a single module-level assignment (`publish_generation()`). Concurrent readers never observe an empty-map window. If building raises (e.g. `consumer_token` without `consumer_authorization`), nothing is published: the previous generation — its snapshot, generation number, and baseline hash — remains in force. The startup publication is the baseline generation (`generation` 0); every later effective update publishes `generation + 1`.

### Persistence semantics

10. **Runtime-only default.** The admin endpoint (`POST /admin/topics/authorization`) updates `consumer_authorization` at runtime only — no config file write. The response includes `persistent: false` and `changed: <bool>` indicating whether the config actually changed. A restart loses the runtime change unless made in `config/eventbus.toml`.

    Optimistic concurrency: every request MUST carry `expected_generation` equal to the generation number in force. A mismatch is rejected with HTTP 409 `{"error": "generation_conflict", "expected_generation": <n>, "current_generation": <m>}` before any state is touched — no config replacement, no publication, no audit record. A missing or non-integer `expected_generation` is rejected with HTTP 422, so callers that omit the field are rejected. An accepted update publishes `generation + 1` and its response carries the additive fields `previous_generation`, `new_generation`, `changed_count`, `effective_at`, and `baseline_hash`.

### Audit record

11. **Privileged-action audit.** Every effective change to topics authorization emits a redacted `log_authorization_change` record with `target="topics_authorization"`, a `detail` of the form `detail="<name>:<changed_count>[;<name>:<changed_count>];persistent:false"`, and the required fields `previous_generation` and `new_generation` (the record keeps the `privileged_action` event type). A no-op emits none. No token values are included in the audit record (INV-05); generation numbers and baseline hashes obey the same rule — a hash is an opaque fingerprint, not config content.

### Empty / no-op update

12. **Empty-body rejection; no-op reports unchanged.** An empty body `{}` is rejected with HTTP 422 (not reported as a successful change). A well-formed body that produces no actual change is not rejected: the request returns HTTP 200 with `changed: false`, publishes no new generation (`previous_generation` equals `new_generation`), and emits no audit record (per Decision Detail #11). A body that omits `consumer_authorization` — carrying only `expected_generation` and/or `ttl_seconds` — MUST also be rejected with HTTP 422 and changes nothing; an explicitly present but unchanged `consumer_authorization` remains a no-op under the rule above.

### Authorization TTL and expiry

13. **TTL semantics.** An admin update may carry an optional `ttl_seconds`, valid only for pairs the accepted update newly grants; it must satisfy `0 < ttl_seconds <= authz_max_ttl_seconds` (`authz_max_ttl_seconds` is configured in `config/eventbus.toml`), otherwise the request is rejected with HTTP 422 before any state is touched. Carried-over pairs keep their previous expiry. A request whose `ttl_seconds` is invalid is rejected before the `expected_generation` comparison is acted on.

14. **Expiry sweep.** A periodic lifespan task removes expired grants by building and publishing an atomic removal generation under the same one-generation invariant (compare-and-swap: a concurrent admin update that bumps the generation aborts the cycle, retried on the next interval) and emits a `log_authorization_change` audit record with `target="ttl_expiry"` and both generation fields. The sweep interval is configured by `authz_sweep_interval_seconds` in `config/eventbus.toml`.

### Restart semantics

15. **Restart baseline.** Runtime overrides are never persisted. On startup, `build_and_publish_generation()` publishes the baseline generation from `config/eventbus.toml` (generation 0; generation numbering restarts from the baseline — numbers are not persisted across restarts) and emits one `log_privileged_action` audit record with `consumer_id="system"`, `target="authz_baseline"`, and a `detail` carrying the loaded baseline hash and `runtime_overrides:removed`. Audit records correlate across restarts through that baseline hash (INV-05: the hash is an opaque fingerprint, not config content).

16. **Ownership of runtime authorization state.** The EventBus authorization subsystem (`AuthzGeneration` publication in `scripts/eventbus/auth.py`) owns the runtime authorization state. The runtime overrides applied by `POST /admin/topics/authorization` live in process memory only and are never written to `eventbus.sqlite` or any file. The baseline source is `config/eventbus.toml`. A restart discards every runtime override and reconstructs generation 0 from that baseline.
17. **Audit records are evidence, not state.** Audit records of authorization changes (`log_authorization_change`, `log_privileged_action`) are evidence that a change occurred. They are not the source of truth for authorization state, are never replayed to rebuild it, and the only reconstruction source after a restart is the baseline in `config/eventbus.toml`.
18. **TTL expiry is not decommission.** Expiry of an authorization TTL (Decision Details #13 and #14) removes a grant from the in-force generation only. It is not a retention-participant decommission under ADR-006: it does not remove a consumer from the retention participant set, and it neither releases nor acknowledges any Event or consumer delivery state.

### Expiry sweep failure

19. **Sweep failure leaves the previous generation in force.** The expiry sweep (Decision Detail #14) is the only removal mechanism for expired grants. A failed sweep cycle or an aborted compare-and-swap race leaves the previous generation in force: an expired grant remains effective only until the next successful sweep cycle or a restart. Grant lifetime stays bounded by `authz_max_ttl_seconds` plus the failure window, and the retry bound is `authz_sweep_interval_seconds` (both defined in `config/eventbus.toml` and `scripts/eventbus/config.py`). A failed cycle adds `authz_sweep_failing` to the `/health` degraded reasons (HTTP 503) and does not change `liveness` or `readiness`; a stopped sweep task fails `liveness` and the deployment gate. Sustained `authz_sweep_failing` is an actionable monitoring condition.

### Scope

- **Components**: `scripts/eventbus/auth.py`, `scripts/eventbus/app.py`, `scripts/eventbus/subscribe_route.py`, `scripts/eventbus/ack_route.py`, `scripts/eventbus/dlq_route.py`, `scripts/eventbus/replay_route.py`, `scripts/eventbus/config.py`, `scripts/eventbus/audit.py`, `scripts/eventbus/admin_route.py`, `scripts/eventbus/authz_ttl.py`
- **Tests**: `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_eventbus_consumer_authorization.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_authz_generation_ttl.py`
- **Documentation**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`

### Out of Scope

- Re-implementing or weakening loopback-only binding (`EventBusConfig.__post_init__`, `_LoopbackVerifyingServer`) — already implemented; a regression test confirms it.
- Transactional ACK/offset redesign, backpressure handling, and DLQ requeue redesign — each outside this ADR's scope.
- Migrating EventBus configuration loading to `scripts/shared/config_loader.py`'s `ConfigLoader` for key validation — not adopted (ADR-002 documents a local-invariant exception).
- Choosing between static bearer token / rotatable service token / mutual TLS / reverse-proxy authentication — static bearer token is adopted.

## Rationale

### 1. Correctness / Security

An HTTP API with no authentication or authorization is exposed to unrestricted access regardless of loopback-only binding. Adding authentication identifies the caller; adding authorization limits what they can do. Fail-closed configuration validation prevents silent misconfiguration.

### 2. Defense in Depth

Loopback-only binding remains the first layer; authentication/authorization is the second. They are independent controls — neither replaces the other.

### 3. Auditability

A security boundary with this risk profile requires an audit trail that identifies which caller performed which action and whether it was authorized.

### 4. Consistency with Existing Patterns

The Bearer-token scheme follows the convention of `scripts/mcp_servers/server.py::attach_auth_middleware()` (EventBus resolves roles through dependencies rather than in the middleware), and the audit record structure mirrors `scripts/audit_store/events.py::AuditEvent` — both reimplemented locally per the isolation contract.

## Alternatives Considered

### Alternative A: Rely entirely on loopback-only binding and leave EventBus without authentication/authorization

- **Advantages:** Less code; simpler deployment; no token management overhead.
- **Disadvantages:** No protection if loopback binding is bypassed (e.g., misconfiguration, container network changes); no accountability for who performs which action; no separation of concerns between roles.
- **Reason for Rejection:** Violates the fail-closed security boundary principle adopted for other high-risk components; loopback-only binding alone is insufficient as the security boundary even for the single-operator deployment model this project targets.

### Alternative B: Use mutual TLS instead of Bearer tokens

- **Advantages:** Stronger cryptographic guarantees; no token storage or rotation concerns.
- **Disadvantages:** Overkill for loopback-only deployment; adds operational complexity (certificate management); no benefit over static token for single-operator use case.
- **Reason for Rejection:** Static Bearer token sufficient for loopback-only deployment; mTLS would add unnecessary complexity without security benefit for this threat model.

### Alternative C: Migrate to `ConfigLoader` for configuration validation

- **Advantages:** Consistent configuration validation across the project; centralized schema management.
- **Disadvantages:** Key validation through a `ConfigLoader`-based schema conflicts with the local-invariant exception ADR-002 documents (EventBus loads its configuration through `ConfigLoader` without `restrict_to()`).
- **Reason for Rejection:** ADR-002 documents the exception. Equivalent fail-closed validation is implemented locally in `load_config()` instead.

## Consequences

### Positive Consequences

- EventBus API has a fail-closed security boundary with authentication and authorization.
- Clear separation of concerns between roles (publisher/consumer/operator/monitoring/admin).
- Audit trail for security events without recording secrets.
- Configuration typos and unknown keys are rejected rather than silently accepted.
- Consumer identity binding is an exception-free contract, so a token distribution mistake does not lead directly to Consumer state changes.
- ACK, NACK, offset, and DLQ delivery integrity is strengthened, and no manual-review ban on distributing superuser tokens is needed.

### Negative Consequences

- Reimplementation of Bearer-token and audit patterns locally (cannot import from `mcp_servers` per isolation contract); risk of silent behavioral drift between implementations over time.
- Requires `auth_token` to be populated in `config/eventbus.toml` before deployment.
- Added complexity in route handlers for identity binding checks.
- A deployment that uses a shared token alone on Consumer routes is no longer compatible; every Consumer process needs a dedicated Consumer credential with an explicit mapping, and an administrator who operates on Consumer state also needs a separate Consumer-scoped credential.

### Ongoing Risks

- Token storage in TOML config requires careful handling (never commit to version control).
- Consumer identity binding depends on the configured token-to-principal mapping and the explicit `consumer_authorization` mapping. The bearer token itself does not encode the consumer identity.
- Audit log format evolution must remain compatible with log aggregation tools.

### Operational Consequences

- Operators must populate `auth_token` in `config/eventbus.toml` before starting; an empty/missing token causes startup failure (see Failure Policy).
- Operators configure a per-role token for each caller (see Decision Details #1); each Consumer process uses its own `consumer_tokens` entry (or `consumer_token` when there is only one consumer) with an explicit `consumer_authorization` mapping, and a Publisher process uses a `publisher_token`.

### Security Consequences

- Closes the authentication gap on all EventBus routes.
- Authorization boundaries prevent role escalation.
- Audit records identify the affected caller and action without exposing secrets.

## Invariants

- INV-01: All EventBus routes MUST reject unauthenticated requests with HTTP 401.
- INV-02: A caller MUST NOT act as another `consumer_id` or access an unauthorized topic. Every principal admitted to a Consumer route is bound to explicit `consumer_id` and topic authorizations; no superuser bypass exists.
- INV-03: DLQ administration and privileged replay MUST require operator authorization.
- INV-04: Unknown, missing, or incorrectly-typed configuration keys MUST be rejected by `load_config()`.
- INV-05: Audit records MUST never include secret/token values.
- INV-06: Loopback-only binding enforcement MUST remain unchanged.
- INV-07: A token without explicit `consumer_id` and topic authorizations MUST NOT access Consumer routes, even when it has Admin, Operator, or other privileged roles.

## Failure Policy

### Fail-Fast Conditions

- Missing or empty `auth_token` in `config/eventbus.toml` causes startup failure.
- Unauthenticated request to any protected route returns 401.
- Unauthorized role attempting a restricted route returns 403.
- A Consumer route called without the Consumer role, without a consumer or topic authorization, or with an unauthorized `consumer_id` or topic returns 403, for the shared `auth_token` and `admin_token` as well.
- A rejected Subscribe, ACK, or NACK changes no delivery state, offset, failure count, DLQ state, replay position, or active Consumer connection.
- Unknown or wrong-type configuration key raises `ValueError`.

### Fail-Open or Degraded Conditions

- None. `/health` and `/metrics` require the Monitoring role.

### Retry Policy

Not applicable for authentication failures.

### Fallback Policy

Not applicable — a rejected request MUST be reported as rejected, not silently downgraded to a no-op, a fallback, or a warning-and-continue. An authorization failure is a runtime fail-closed Authorization failure, not an availability failure.

## Data Ownership and Persistence

There is no persistent authorization database: this ADR governs a control-flow and validation boundary, not persisted state. `config/eventbus.toml` is the baseline system of record. The EventBus authorization subsystem owns the effective `AuthzGeneration` in process memory. Runtime overrides are not persisted and are discarded on expiry or restart; restart reconstruction uses only the baseline configuration. Audit records are evidence, not a reconstruction source; the full lifecycle is described in `Restart semantics`. In the current implementation each audit record is one structured JSON line emitted per call through the EventBus process logger (`scripts/eventbus/audit.py`); it is an operational log record, not EventBus data (ADR-006 INV-18), and INV-05's requirement for no secret logging covers it. The Audit Writer of ADR-018 is implemented, but EventBus does not write through it.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Unauthenticated requests to protected routes return 401 (`test_publish_without_token`, `test_subscribe_without_token`, etc.) | INV-01 | Integration | Yes (the fixture-app tests are complemented by `TestProductionRouteWiring`, which checks the production app's route dependencies and the 401/403/200 behavior of `/health` and `/publish`) | `tests/eventbus/test_eventbus_auth.py::TestPublishAuth::test_publish_without_token`, `tests/eventbus/test_eventbus_auth.py::TestSubscribeAuth::test_subscribe_without_token`, `tests/eventbus/test_eventbus_auth.py::TestProductionRouteWiring` |
| Wrong-role caller rejected on restricted routes (`test_subscribe_as_wrong_role`, `test_nack_with_publisher_token_is_rejected`, `test_dlq_list_with_publisher_token_is_rejected`, `test_dlq_requeue_with_publisher_token_is_rejected`, `test_replay_with_publisher_token_is_rejected`) | INV-03 (operator-gated routes) | Integration | Yes | `tests/eventbus/test_eventbus_auth.py::TestSubscribeAuth::test_subscribe_as_wrong_role`, `tests/eventbus/test_eventbus_auth.py::TestNackAuth::test_nack_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_auth.py::TestDlqListAuth::test_dlq_list_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_auth.py::TestDlqRequeueAuth::test_dlq_requeue_with_publisher_token_is_rejected`, `tests/eventbus/test_eventbus_auth.py::TestReplayAuth::test_replay_with_publisher_token_is_rejected` |
| consumer topic restriction is enforced and returned by `require_consumer_identity` (`test_non_empty_topic_restriction_is_enforced_and_returned`) | INV-02 (topic access) | Unit | Yes | `tests/eventbus/test_eventbus_auth.py::TestRequireConsumerIdentityTopicSemantics::test_non_empty_topic_restriction_is_enforced_and_returned` |
| empty `consumer_authorization` mapping resolves to deny-all and reject every `consumer_id` (`test_empty_mappings_deny_all_consumers`) | INV-02 empty-mapping case | Unit | Yes | `tests/eventbus/test_eventbus_auth.py::TestFailClosedConsumerAuthorization::test_empty_mappings_deny_all_consumers` |
| `load_config()` rejects an empty `auth_token` (`test_load_config_rejects_empty_auth_token`) | Decision Details #7 | Unit | Yes | `tests/eventbus/test_eventbus_config.py::test_load_config_rejects_empty_auth_token` |
| `load_config()` rejects unknown TOML keys (`test_load_config_rejects_unknown_key`) | INV-04 | Unit | Yes | `tests/eventbus/test_eventbus_config.py::test_load_config_rejects_unknown_key` |
| `load_config()` rejects wrong-type keys (`test_load_config_rejects_wrong_type`) | INV-04 | Unit | Yes | `tests/eventbus/test_eventbus_config.py::test_load_config_rejects_wrong_type` |
| `EventBusConfig(host="0.0.0.0", ...)` raises ValueError (`test_non_loopback_host_raises_value_error`) | INV-06 | Regression | Yes | `tests/eventbus/test_eventbus_config.py::test_non_loopback_host_raises_value_error` |
| audit records do not include token values (`test_no_credential_leakage_in_audit_records`) | INV-05 | Unit | Yes | `tests/eventbus/test_eventbus_auth.py::TestAuditRecordValidation::test_no_credential_leakage_in_audit_records` |
| `auth_token` and `admin_token` receive 403 on Subscribe, ACK, and NACK, and hold no Consumer or Publisher role (`TestSharedAndAdminTokensHaveNoConsumerBypass::test_subscribe_ack_and_nack_return_403`, `test_shared_and_admin_tokens_have_no_consumer_bypass`) | INV-02, INV-07 | Integration | Yes | `tests/eventbus/test_eventbus_consumer_authorization.py::TestSharedAndAdminTokensHaveNoConsumerBypass::test_subscribe_ack_and_nack_return_403`, `tests/eventbus/test_eventbus_auth.py::TestFailClosedConsumerAuthorization::test_shared_and_admin_tokens_have_no_consumer_bypass` |
| a Consumer token with an authorized `consumer_id` succeeds; an unauthorized `consumer_id` or topic returns 403; an empty `consumer_authorization` mapping denies every `consumer_id`; a principal without a topic binding is rejected (`TestConsumerPrincipalBinding`, `test_principal_without_topic_binding_is_rejected`) | INV-02, INV-07 | Integration | Yes | `tests/eventbus/test_eventbus_consumer_authorization.py::TestConsumerPrincipalBinding`, `tests/eventbus/test_eventbus_auth.py::TestRequireConsumerIdentityTopicSemantics::test_principal_without_topic_binding_is_rejected` |
| a rejected ACK or NACK leaves delivery state, offset, failure count, and DLQ state unchanged (`TestSharedAndAdminTokensHaveNoConsumerBypass::test_rejected_ack_and_nack_change_no_delivery_state`) | INV-02, INV-07 | Integration | Yes | `tests/eventbus/test_eventbus_consumer_authorization.py::TestSharedAndAdminTokensHaveNoConsumerBypass::test_rejected_ack_and_nack_change_no_delivery_state` |
| One-generation publish: no empty-map window during principal map rebuild | Decision Details #9 (one-generation invariant) | Unit | Yes | `tests/eventbus/test_eventbus_auth.py::TestAtomicPublishAndFailedRebuild::test_atomic_publish_no_empty_map_window` |
| Failed rebuild preserves previous generation's principals | Decision Details #9 (failed rebuild keeps the previous generation) | Unit | Yes | `tests/eventbus/test_eventbus_auth.py::TestAtomicPublishAndFailedRebuild::test_failed_rebuild_preserves_previous_generation` |
| Every operator and consumer route rejects a missing or unknown token with 401 and a wrong role with 403 | INV-01, INV-03 | Integration | Yes | `tests/eventbus/test_eventbus_route_registry.py::test_operator_route_rejects_missing_unknown_and_wrong_role`, `tests/eventbus/test_eventbus_route_registry.py::test_consumer_route_rejects_missing_token_and_wrong_role` |
| Stale `expected_generation` with an invalid `ttl_seconds` returns 422, not 409 | Decision Details #13 (validation precedes the conflict check) | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestTTLValidation::test_invalid_ttl_precedes_generation_conflict` |
| Admin and sweep writers publish one generation under compare-and-swap; a lost race leaves the in-force generation self-consistent | Decision Details #9, #14 | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestPublishOrder::test_generation_published_during_build_loses_the_race`, `tests/eventbus/test_authz_generation_ttl.py::TestAdminSweepRace::test_admin_update_during_sweep_build_aborts_the_cycle`, `tests/eventbus/test_authz_generation_ttl.py::TestAdminSweepRace::test_sweep_during_admin_build_returns_conflict`, `tests/eventbus/test_authz_generation_ttl.py::TestMixedGenerationConsistency::test_in_force_generation_matches_its_own_config` |
| Runtime-only persistence: `persistent: false` in admin response | Decision Details #10 (runtime-only persistence) | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_response_includes_persistent_and_changed` |
| Empty body rejected with 422 | Decision Details #12 (empty body case) | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_empty_body_rejected` |
| No-op detected: `changed: false` when config unchanged | Decision Details #12 (no-op case) | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_response_changed_false_when_noop` |
| Audit emitted on effective change | INV-05 | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_audit_emitted_on_effective_change` |
| Audit not emitted on no-op | INV-05 | Integration | Yes | `tests/eventbus/test_admin_topics_authorization.py::TestAdminGating::test_audit_not_emitted_on_noop` |
| An expired grant is still honored while the sweep cycle fails, revoked by the next successful cycle, and the sweep-failure health tiers hold | Decision Details #19 | Integration | Yes | `tests/eventbus/test_authz_generation_ttl.py::TestExpiredGrantUnderSweepFailure`, `tests/eventbus/test_eventbus_health.py::TestAuthzSweepHealth::test_health_503_when_sweep_cycle_failed` |

## Implementation Notes

See Implementation References for the current file/symbol list.

A Consumer principal holds explicit (consumer_id, topic) grants built from `consumer_authorization`; a pair that is not listed is rejected with HTTP 403. A subscribe request without `topic` is narrowed to the topics granted to its `consumer_id`.

TTL behavior is pinned by `tests/eventbus/test_authz_generation_ttl.py`. The baseline hash covers only the `(consumer_id, topic)` pairs, so expiries never change it. Expiries live only in the in-force generation, so a restart publishes the baseline with none. An update keeps the expiry of a pair it carries over, and `ttl_seconds` applies only to pairs it newly grants. The sweep changes runtime state only: a pair that `config/eventbus.toml` lists, removed and re-granted with a TTL, is removed at expiry and returns on restart.

## Known Deviations

Not applicable

## Review Triggers

- A first publisher or consumer client of any kind is added to the EventBus.
- A legitimate operational need for token rotation is identified (triggers revisiting the static bearer-token mechanism in Decision Details #1).
- The `.importlinter` `eventbus-is-isolated` contract is relaxed to allow importing from `mcp_servers`.
- The Consumer token model, or the consumer or topic authorization model, changes.
- An administrator needs to repair Consumer state, short-lived credentials, delegation, or OAuth scopes are introduced, or several Consumers must share one credential.

## Approval

### Required Reviewers

- Architecture Owner
- Security Reviewer

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-15, including the Consumer-route admission rule and the removal of the superuser bypass; individual reviewer names are not recorded.
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) of 2026-11-09 (keep the EventBus) and 2026-11-10 covers the caller-model status added here; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-06)**: Decision Details 9 to 15 (the one-generation invariant, the runtime-only admin update with optimistic concurrency, the privileged-action audit record, empty-body and no-op handling, authorization TTL, the expiry sweep, and the restart baseline) and Decision Details 16 to 18 (ownership of runtime authorization state, audit records as evidence rather than state, and TTL expiry as not a decommission) are approved as written. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (addition, 2026-12-11)**: Decision Detail 19 (sweep failure leaves the previous generation in force, with bounded fail-open visibility through `authz_sweep_failing`) is approved as written. Approved by the repository owner (individual reviewer names are not recorded); reference: task-level batch instruction for the EventBus review issue set (session of 2026-12-11), `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard.
- **Current Decision Approval (amendment, 2026-12-24)**: the per-consumer credential rule added to Decision Details 1 and 6 (`consumer_tokens`, and `consumer_token` limited to a single consumer) is approved. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-002: Per-Process Configuration Ownership and Config Isolation
- ADR-006: EventBus SQLite Persistence and SSE Delivery

## Implementation References

- `scripts/eventbus/auth.py` — `attach_request_id_middleware()`, `require_role()`, `require_consumer_identity()`, `publish_generation_if_current()`
- `scripts/eventbus/audit.py` — `AuditRecord`, `AuthzChangeRecord`, `log_auth_failure()`, `log_privileged_action()`, `log_authorization_change()`
- `scripts/eventbus/admin_route.py` — `update_topics_authorization()`
- `scripts/eventbus/authz_ttl.py` — `sweep_expired_authorizations()`, `authz_sweep_loop()`
- `scripts/mcp_servers/server.py` — `attach_auth_middleware()` (precedent pattern)
- `scripts/mcp_servers/audit.py` — `AuditRecord` (precedent pattern)
- `scripts/eventbus/app.py` — request-ID middleware registration and route dependencies
- `scripts/eventbus/config.py` — fail-closed validation
- Tests — `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_config.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_authz_generation_ttl.py`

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
- [x] Each Invariant has a corresponding Verification
- [x] Automatable verification does not rely only on Manual Review
- [x] Discrepancies with the current implementation are registered as Known Issues
- [x] The Owner and required Reviewers are defined (the task-level approval decision defined by `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard is used as acceptance evidence; no individual Approval Record [approver, approval date, approval reference] has been created)
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
