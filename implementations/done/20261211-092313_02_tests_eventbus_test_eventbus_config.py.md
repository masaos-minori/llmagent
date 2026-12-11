## Goal
Pin strict EventBus configuration validation in `tests/eventbus/test_eventbus_config.py`: parameterized negative tests for `bool` in numeric keys and NaN/Infinity on both the TOML load path and direct `EventBusConfig` construction (`REQ-001`, `REQ-002`), negative tests for malformed `consumer_authorization` mappings that pin the existing `__post_init__` rejection (`REQ-003`), and positive tests proving boundary-valid values, environment token references, and empty-mapping deny-all still work (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Execute after `implementations/20261211-092313_01_scripts_eventbus_config.py.md` lands: the bool/nan/inf negatives fail against the pre-guard code, so this file pins the guards in Plan step order (Phase 2 after Phase 1). This file is the Plan's frozen companion test row (row 2) carrying its own procedure document.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (only the archived source-issue path moved, content-identical).
- Established patterns in this file: direct-construction negatives with `pytest.raises(ValueError, match="<field> ...")` (`tests/eventbus/test_eventbus_config.py:15-40`), TOML-file negatives via `tmp_path` `write_text` + `load_config` (the mapping positives at `:693-720` show the TOML fixture shape), and `current_principals` imported from `tests/eventbus/eventbus_helpers.py` (`:11`) for authorization-state assertions.
- The `consumer_authorization` guards being pinned already exist (`scripts/eventbus/config.py:184-198`); these tests are behavior pins, not expectations of new code (Plan: test gap, not validation-code gap).
- A TOML `nan`/`inf` literal parses as float (`tomllib` accepts them) and must fail via the `__post_init__` finiteness guard added by the seq 01 document.
- Adversarial verification (2026-12-11) corrections to the landing expectations:
  - Loader bool message shape: the loop raises `eventbus config key '<key>' has type bool, expected int.` (verified at `scripts/eventbus/config.py:394-401`); it does not contain the literal `got bool`. Assert the existing shape (`has type bool, expected int`), matching the seq 01 document's byte-shape requirement, and only use `got bool` for the direct-construction messages.
  - A TOML `nan`/`inf` under an int-typed key never reaches the finiteness guard: `isinstance(nan, int)` is false, so the existing loader type loop rejects it with `has type float, expected int`. Expect `must be finite` only for float-typed TOML keys and for direct construction; parameterize the loader-path finiteness cases over float-typed keys and add explicit cases asserting the type-loop message for `max_retry = nan` and `max_retry = inf`.
  - Full-matrix coverage test (Plan row 2, `REQ-001`/`REQ-002`): add one parameterized test that derives every `int`- and `float`-annotated field of `EventBusConfig` from `dataclasses.fields()` and asserts direct construction rejects a `bool` for each int-typed field and a non-finite value for each float-typed field, so AC-1 is pinned across all 24 numeric fields instead of a representative subset.

## Design decisions
- One parameterized negative battery (Plan Design): `@pytest.mark.parametrize` over (field, bad value, expected message fragment) for `bool` and NaN/Infinity across representative int-typed and float-typed keys, run through both paths (TOML fixture and direct construction) — one test function per path rather than per field, so the matrix stays readable and `pytest -n logical` parallel-safe.
- Malformed-mapping negatives use the exact TOML shapes the Plan freezes (`{ "svc-a" = "orders/*" }`, `{ "svc-a" = 7 }`, `{ "svc-a" = { nested = ["x"] } }`, `{ "svc-a" = ["ok", 3] }`) plus direct construction with a non-string key (`{1: ["orders/*"]}`, reachable only directly since TOML keys are strings); each asserts the existing field-specific message (`consumer_authorization key must be string...`, `value must be list...`, `topic must be string...`).
- Positive proofs extend the file without touching existing tests (`:697`, `:714` unchanged, AC-3): boundary values `port=1024`/`port=65535`, `sse_heartbeat_interval=1.0`, a `"${ENV:VAR}"` token reference resolving via `monkeypatch.setenv`, and `consumer_authorization = {}` loading and resolving to deny-all through the existing generation path (`current_principals`).
- Error-message hygiene assertion (AC-4): at least one negative test asserts the raised message contains no token material — e.g. build a config whose `auth_token` is a distinctive value and assert that value is absent from the `ValueError` text of a numeric failure.

## Alternatives considered
- One test per (field, value) pair: rejected — 15 numeric fields x 2 bad-value classes x 2 paths explodes the file; the Plan freezes a parameterized battery.
- Duplicating TTL-shape negatives from `tests/eventbus/test_admin_topics_authorization.py`: rejected — endpoint-side TTL validation stays there (Plan Reference Files: must not be duplicated by config-side tests).

## Implementation
### Target file
`tests/eventbus/test_eventbus_config.py`

### Procedure
1. Add a parameterized negative test (loader path): build a minimal valid TOML fixture (the `:693-700` required-key shape) with one numeric key replaced by `true`, `nan`, or `inf` per parameter (int-typed keys: `port`, `max_retry`, `replay_batch_size`, `subscriber_count`; float-typed keys: `publish_rate`, `sse_heartbeat_interval`, `authz_sweep_interval_seconds`, `retention_interval_seconds`, the retention purge-lag seconds), call `load_config`, and assert `ValueError` whose message names the field (`got bool` for the bool cases via the loader message shape; `must be finite` for the NaN/Infinity cases via `__post_init__`).
2. Add a parameterized negative test (direct construction): the `:15-40` direct-`EventBusConfig(...)` pattern with `port=True`, `max_retry=True`, `sse_idle_timeout=float("nan")`, `publish_rate=float("inf")` and similar parameters; assert the field-specific messages the seq 01 document adds (`<field> ... bool`, `<field> must be finite, got nan`).
3. Add the malformed-mapping negatives (TOML path) with the four Plan-frozen shapes and the direct-construction non-string-key case; assert the existing `:184-198` messages unchanged (`match="consumer_authorization value must be list"`, `match="consumer_authorization topic must be string"`, `match="consumer_authorization key must be string"`).
4. Add the positive proofs: boundary-valid numerics (`port=1024`, `port=65535`, `sse_heartbeat_interval=1.0` with a valid `sse_idle_timeout` pair) load; a `"${ENV:VAR}"` token reference resolves when the variable is set (`monkeypatch.setenv`) and the unset-variable failure message names it (extend the existing env-token coverage only if a case is missing); `consumer_authorization = {}` loads and `current_principals()` shows the deny-all baseline.
5. Add the no-secret-in-message assertion: construct a config with a distinctive `auth_token` value, trigger a numeric-type failure, and assert the distinctive value does not appear in `str(exc_info.value)` (AC-4).

### Method
Additive tests only; existing tests unchanged. TOML fixtures use `tmp_path` per test (no shared state); no sleeps or timing assumptions; parameter ids name the field for failure readability.

### Details
- Negative TOML fixtures keep every other required key valid so the failure under test is the one being pinned (a stray unknown-key failure would mask it).
- `load_config` accepts `Path` and `str` (existing tests use both); use `Path` fixtures like `:693-720`.
- Direct construction requires the mandatory fields (`db_path`, `storage_dir`, `deadletter_dir`, `max_retry`, `auth_token`) as in `:16-22`.
- The finiteness tests must not depend on platform TOML spellings beyond `nan`/`inf` (lowercase, the `tomllib` forms).

## Compatibility considerations
- Existing passing tests in this file stay untouched (AC-3); the shipped `config/eventbus.toml` load path is exercised indirectly through `scripts/eventbus/app.py` startup tests (read-only reference).
- Test-only change: no exported symbols; the generated reference and manifests are unaffected.

## Security considerations
- Pins deny-all and environment-token behavior alongside the new strictness, and directly asserts AC-4 (error messages carry key names, type names, and numeric reprs only — never secrets).
- A future loosening of the guards (e.g. re-accepting `bool`) fails the negative battery in CI rather than in production startup.

## Rollback considerations
- Revert the commit removes the added tests entirely; no existing test is modified, so no partial-state risk. If the seq 01 code change reverts and these tests remain, the bool/nan negatives fail — revert in reverse plan order.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_config.py -q` | Negative battery passes with field-specific messages; mapping pins pass with existing messages; positive proofs pass |
| `uv run pytest tests/eventbus -q` | Green; `tests/eventbus/test_admin_topics_authorization.py` untouched |
| `uv run ruff format --check tests/eventbus/test_eventbus_config.py` and `uv run ruff check` (same file) | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1`/`AC-2`: every Plan-frozen malformed value or mapping shape fails through its path with the field-specific message; `AC-3`: all previously valid configurations and the empty-mapping deny-all still pass; `AC-4`: a test asserts no secret value appears in a rejection message.

## Out of Scope
- The `scripts/eventbus/config.py` guards themselves (seq 01 document) and the configuration-page wording (seq 03 document).
- Endpoint-side TTL/authorization validation in `tests/eventbus/test_admin_topics_authorization.py` (read-only, no duplication).
- Any change to `tests/eventbus/eventbus_helpers.py` (read-only helper source).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the negative battery, mapping pins, positive proofs, and message-hygiene assertion (Procedure 1-5) | Completed | 20261211-112501 | 20261211-112501 | Requires the seq 01 guards to land first negative battery (loader + direct), full-matrix coverage test, mapping pins, positive proofs, AC-4 message-hygiene assertion added; verification corrections applied (loader message shape 'has type bool', TOML nan/inf under int keys rejected by the type loop); literal repr computed manually instead of math.repr (3.13 target) |
| 2 | Run the Validation plan batteries | Completed | 20261211-112501 | 20261211-112501 | test_eventbus_config.py 144 passed; tests/eventbus -n logical 733 passed; ruff format/check + mypy exit 0; run_validation_gates Pass; full suite at plan-batch end |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` (test pins and positive proofs)
- **Source issue**: `issues/20261209-110030_evbc003_config-strict-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080816_evbc003_config-strict-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092313
- **Related target files**: `tests/eventbus/test_eventbus_config.py`
