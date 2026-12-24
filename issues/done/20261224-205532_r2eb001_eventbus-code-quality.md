# Refactor scripts/eventbus: long functions, idiom, and error handling

## Priority
Medium

## Summary
Refactor scripts/eventbus without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/eventbus/ack_route.py`: 143 C901, 143 (nack, 92 lines)
- `scripts/eventbus/admin_route.py`: 101 C901, 101 (update_topics_authorization, 163 lines)
- `scripts/eventbus/auth.py`: 108 C901, 108 PLR0912, 108 (_build_principal_map, 97 lines)
- `scripts/eventbus/config.py`: 154 C901, 154 PLR0912, 154 PLR0915, 418 C901, 154 (__post_init__, 156 lines)
- `scripts/eventbus/delivery_repo.py`: 37 (nack_event, 84 lines), 144 (ack_event_for_consumer, 92 lines)
- `scripts/eventbus/health_route.py`: 142 C901, 142 PLR0912, 142 PLR0915, 142 (health_check, 228 lines)
- `scripts/eventbus/subscribe_route.py`: 65 C901, 65 PLR0915, 166 C901, 166 PLR0912, 166 PLR0915, 65 (subscribe, 240 lines), 166 (_sse_gen, 137 lines)

Error handling that drops the cause or swallows an exception:
- `scripts/eventbus/publish_route.py`: 52 B904
- `scripts/eventbus/subscribe_route.py`: 162 B904, 164 B904

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/eventbus/ack_route.py`: 109 SIM105
- `scripts/eventbus/app.py`: 307 SIM105
- `scripts/eventbus/broker.py`: 85 SIM105, 122 SIM105
- `scripts/eventbus/dlq.py`: 347 PTH105, 349 SIM105, 350 PTH108
- `scripts/eventbus/health_route.py`: 111 PTH202, 239 PTH120

Magic numbers to name:
- `scripts/eventbus/config.py`: 175 PLR2004, 175 PLR2004
- `scripts/eventbus/health_route.py`: 201 PLR2004, 203 PLR2004
- `scripts/eventbus/route_helpers.py`: 181 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/eventbus/ack_route.py`: 40 ANN401, 59 ANN401, 60 ANN401
- `scripts/eventbus/admin_route.py`: 33 ANN401, 62 ANN401, 92 ANN401, 288 ANN401
- `scripts/eventbus/auth.py`: 108 ANN401, 216 ANN401, 446 ANN401
- `scripts/eventbus/authz_ttl.py`: 38 ANN401, 38 ANN401, 129 ANN401
- `scripts/eventbus/health_route.py`: 39 ANN401
- `scripts/eventbus/replay_route.py`: 23 ANN401, 39 ANN401
- `scripts/eventbus/retention.py`: 286 ANN401
- `scripts/eventbus/route_helpers.py`: 117 ANN401, 117 ANN401, 128 ANN401, 133 ANN401, 146 ANN401, 146 ANN401, 151 ANN401, 151 ANN401, 163 ANN401, 163 ANN401, 170 ANN401, 209 ANN401
- `scripts/eventbus/subscribe_route.py`: 72 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/eventbus/ack_route.py`
- `scripts/eventbus/admin_route.py`
- `scripts/eventbus/app.py`
- `scripts/eventbus/auth.py`
- `scripts/eventbus/authz_ttl.py`
- `scripts/eventbus/broker.py`
- `scripts/eventbus/config.py`
- `scripts/eventbus/delivery_repo.py`
- `scripts/eventbus/dlq.py`
- `scripts/eventbus/health_route.py`
- `scripts/eventbus/publish_route.py`
- `scripts/eventbus/replay_route.py`
- `scripts/eventbus/retention.py`
- `scripts/eventbus/route_helpers.py`
- `scripts/eventbus/subscribe_route.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205532
- **Related target files**: `scripts/eventbus/ack_route.py`, `scripts/eventbus/admin_route.py`, `scripts/eventbus/app.py`, `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/broker.py`, `scripts/eventbus/config.py`, `scripts/eventbus/delivery_repo.py`, `scripts/eventbus/dlq.py`, `scripts/eventbus/health_route.py`, `scripts/eventbus/publish_route.py`, `scripts/eventbus/replay_route.py`, `scripts/eventbus/retention.py`, `scripts/eventbus/route_helpers.py`, `scripts/eventbus/subscribe_route.py`
