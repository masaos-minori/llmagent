# Retention, verified archives, WAL checkpoints, and replay-health boundaries

## Priority
High

## Summary
Complete only the approved storage lifecycle guarantees: always preserve the last verified recovery candidate, apply approved archive, WAL checkpoint, and capacity rules, and prove the replay, subscribe, and health-versus-readiness boundary behavior with tests. Covers EVB-H04 and EVB-M03 as `EVB-C04` of the consolidated EventBus review (memo-issue.md).

## Background
- Retention participant protection, legal holds, replay-floor updates, schema verification, and verified archive creation already exist; `rotate()` writes a verified, WAL-consistent archive (`scripts/eventbus/db_tools.py:96-118`) (Evidence: Explicit in code).
- The review states that archive generation, age, and size pruning, protection of the last verified recovery candidate, WAL checkpoints around retention and shutdown, a DLQ artifact capacity policy, and oldest-retained-event-age observability remain unverified or incomplete; no pruning or checkpoint logic was found in `scripts/eventbus/db_tools.py` (Evidence: Needs confirmation for the rest).
- Replay and subscribe use different HTTP 410 floor comparisons and 412 for an invalid future `Last-Event-ID`; existing tests cover concurrent replay and crash-before-ACK but not every boundary (Evidence: the review's claim, Needs confirmation).
- The health HTTP status can differ from readiness, and the TTL part depends on `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`.

## Problem
Implementing arbitrary archive or capacity limits could delete the only recoverable copy, while missing checkpoint, capacity, and boundary tests leave the replay, subscribe, and health semantics unproven.

## Reason for Change
The storage lifecycle, replay boundaries, and health meaning are operationally coupled and should be verified as one package without reimplementing working retention logic.

## Implementation Intent
Preserve the last verified recovery candidate, implement only approved capacity and checkpoint rules, and prove the replay, subscribe, and health boundary semantics; register missing decisions instead of inventing thresholds.

## Target Files or Areas
- `scripts/eventbus/retention.py`
- `scripts/eventbus/db_tools.py`
- `scripts/eventbus/app.py`
- `scripts/eventbus/replay_route.py`
- `scripts/eventbus/subscribe_route.py`
- `tests/eventbus/test_eventbus_crash_ack.py`
- `docs/24_eventbus/eventbus_11_replay_endpoint.md`
- `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`

## Required Changes
- EVB-H04: identify the approved archive limits and WAL checkpoint timing and register missing decisions; verify an archive before considering pruning and always keep the required verified recovery candidate; implement and test checkpoint behavior without disrupting active transactions or the replay floor; define and test the DLQ artifact disk policy and the oldest retained event age if approved; add retention, archive, and shutdown fault injection and update operator guidance.
- EVB-M03: verify floor equal, below, and above behavior for replay and the actual subscribe start position; verify `Last-Event-ID` precedence, a future ID returning 412, monotonic offsets, and replay not mutating offsets; verify HTTP status versus readiness for the warning, critical, broker, outbox, and approved TTL states; remove duplicate mechanical endpoint explanations while keeping operational decisions.

## Constraints
- Never delete the only verified recovery candidate; thresholds come from approved ADR-006 and ADR-008 decisions only.
- Replay and subscribe keep their approved distinct floor semantics.
- Active transactions and the replay floor must not be disturbed by checkpoints.

## Acceptance Criteria
- AC-1: Recovery candidate protection holds under pruning and failure.
- AC-2: WAL and artifact capacity behavior follows the approved policy with tested health signals.
- AC-3: Boundary status codes and offset behavior match ADR-006.
- AC-4: Operators can distinguish the health HTTP response from readiness and deployment gating.
- All requirements above have evidence-backed outcomes, and no approved ADR invariant or safety guarantee was changed silently.
- Implementation, tests, and current-spec documentation agree.
- Blocked decisions and missing inputs are listed by repository-relative path.

## Testing Expectations
- `uv run pytest tests/eventbus -q` including `test_eventbus_crash_ack.py`, `test_eventbus_retention.py`, `test_eventbus_replay_floor.py`, and `test_eventbus_health.py`; add retention, archive, shutdown, and boundary fault-injection cases.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Update the replay endpoint and persistence/replay pages with the approved lifecycle, boundary, and health-versus-readiness decisions; remove duplicate mechanical endpoint explanations.

## Out of Scope
- New retention or archive thresholds that are not approved.
- Reimplementing existing retention protection, legal holds, or verified archive creation.

## Dependencies
- Depends on approved ADR-006 and ADR-008 retention thresholds (paths: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, the ADR-008 EventBus status document).
- Depends on `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md` for the TTL-specific health behavior.
- Blocks `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`.

## Unresolved Questions
- 不明: the approved archive limits (generation, age, size) and the WAL checkpoint timing; none were found in the cited files and none may be invented.
- 不明: whether a DLQ artifact capacity policy and an oldest-retained-event-age signal are approved.
- Needs confirmation: the claimed replay/subscribe boundary test gaps; read `tests/eventbus/test_eventbus_replay_floor.py` and `test_eventbus_subscribe.py` before adding cases.

## AI Implementation Instruction
- Keep the change minimal and limited to the files named under Target Files or Areas; every other repository file is a read-only dependency.
- Do not invent authorization fail-open or fail-closed behavior, archive limits, retention thresholds, or migration rules: where an approval is missing, record the decision as pending and stop.
- Preserve approved ADR decisions and the current safety guarantees; never mark an unapproved change as complete.
- Do not hand-edit guarded generated reference sections; change the manifest or generator and regenerate.
- Record the exact commands run, their exit codes, the changed files, the pending approvals, and the missing evidence in the implementation report (root cause, change rationale, files edited, tests run, documentation changes, compatibility deletions, unresolved items).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-110031
- **Related target files**: scripts/eventbus/retention.py, scripts/eventbus/db_tools.py, scripts/eventbus/app.py, scripts/eventbus/replay_route.py, scripts/eventbus/subscribe_route.py, tests/eventbus/test_eventbus_crash_ack.py, docs/24_eventbus/eventbus_11_replay_endpoint.md, docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md
