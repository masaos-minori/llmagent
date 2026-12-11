## Goal
Reject malformed EventBus configuration without coercion in `scripts/eventbus/config.py`: `bool` in numeric keys on both the loader type loop and `EventBusConfig.__post_init__` (`REQ-001`), NaN/Infinity for every numeric field via `math.isfinite` (`REQ-002`), while keeping the existing nested `consumer_authorization` rejection byte-identical (`REQ-003` behavior) and every currently valid setting loadable.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Recommended landing order (not a forced unit): this document first, then `tests/eventbus/test_eventbus_config.py` (own document `implementations/20261211-092313_02_tests_eventbus_test_eventbus_config.py.md`, the pinning tests) and the configuration-page bullet (`implementations/20261211-092313_03_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md`). Each phase passes validation alone: the guards reject only values no valid config or existing test uses.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported every cited file unchanged (only the archived source-issue path moved, content-identical), so the cited line anchors are current.
- `tools/check_evidence_freshness.py check` reported no unrecorded citation for the Plan's `:48-49` row-3 anchor (`config/eventbus.toml` context lines); the seq 03 document anchors its edit to the verified "Operational constraints:" list text instead of that range.
- The nested `consumer_authorization` guards already exist in `__post_init__` (`config.py:184-198`: key `str`, value `list`, element `str`); the Plan confirms the review's "needs validation" claim as a test gap, so this document changes no mapping-validation code (`REQ-003`).
- `bool` is a subclass of `int`, so the existing loader type loop (`config.py:394-401`, `isinstance` against `_CONFIG_KEY_TYPES`) and `int(...)`/`float(...)` wrapping in the constructor call (`config.py:419-455`) accept `True`/`False` for int-typed keys; `bool` for float-typed keys already fails the loop (`isinstance(True, float)` is false), but the `__post_init__` guard covers it for direct construction.
- The `int(...)`/`float(...)` wrapping at the constructor call stays: after the loader guard no `bool` reaches it, and the `__post_init__` finiteness gate is the final backstop for any coerced value (AC-1).
- Adversarial verification (2026-12-11): the constructor-call wrapping anchor drifted — the `int(...)`/`float(...)` call arguments are `config.py:415-469`, not `:419-455`; the loader type loop (`:394-401`, message `eventbus config key '<key>' has type <type>, expected <expected>.`) and the `consumer_authorization` block (`:184-199`) are current. Verified pre-guard behavior: `max_retry=True` and `publish_rate=float("nan")` currently construct successfully (silent coercion / NaN passing all `<`/`>` checks), and a TOML `nan` or `inf` under an int-typed key is already rejected by the loader type loop with `has type float, expected int` because `isinstance(nan, int)` is false — the finiteness guard therefore only reports `must be finite` for float-typed keys.

## Design decisions
- Two-layer strictness (Plan Design): guard at the loader type loop so the TOML path fails with the existing message shape naming the key and types, and guard in `__post_init__` so direct `EventBusConfig(...)` construction (the path tests and embedders use) fails too; no new exception type (`ValueError`), no `toml`-layer schema rewrite.
- Place the `bool` and `math.isfinite` guards ahead of the existing range and cross-field checks in `__post_init__` (Plan row 1): a NaN would otherwise pass `<`/`>` comparisons misleadingly (all false), producing confusing range errors instead of a finiteness error.
- Error messages carry key names, type names, and numeric reprs only — never token material (AC-4); the finiteness message shape is `<field> must be finite, got nan` (Plan REQ-002).

## Alternatives considered
- Coerce instead of reject (`int(True) -> 1`): rejected in the Plan — coercion hides the operator error the review flagged (TTL seconds `true`).
- Add TOML schema-level validation: rejected — the Plan freezes `ValueError`-path validation in `config.py`; the shipped TOML schema of configs is out of scope.
- Guard only `__post_init__`: rejected — the loader type loop would still report the confusing post-conversion failure and the `int()`/`float()` wrapping would run first; the Plan freezes guards on both paths.

## Implementation
### Target file
`scripts/eventbus/config.py`

### Procedure
1. `REQ-001` loader path: in the type loop (`config.py:394-401`, `for key, expected_type in _CONFIG_KEY_TYPES.items(): ... if not isinstance(value, expected_type): raise ValueError(f"eventbus config key '{key}' has type {type(value).__name__}, expected {expected_type.__name__}.")`), reject `bool` explicitly for every key whose expected type is `int` or `float` (`isinstance(value, bool)` check inside the loop), so `port = true` raises the same-shaped message with `got bool` before any `int(...)`/`float(...)` conversion runs.
2. `REQ-001`/`REQ-002` construction path: at the top of `EventBusConfig.__post_init__` (`config.py:119`, before the existing range and cross-field checks), add for every numeric dataclass field (the `int`- and `float`-typed fields declared at `config.py:63-116`: `port`, `max_retry`, `replay_batch_size`, `subscriber_count`, `publish_rate`, `sse_heartbeat_interval`, `sse_idle_timeout`, `slow_consumer_threshold`, `subscriber_queue_maxsize`, `backlog_health_threshold`, `authz_max_ttl_seconds`, `authz_sweep_interval_seconds`, `outbox_max_attempts`, `outbox_backoff_base_seconds`, `outbox_backoff_max_seconds`, `retention_interval_seconds`, the six retention MB thresholds, and the two retention purge-lag seconds): reject `bool` with a field-specific message, and — for `float` fields — reject non-finite values with `math.isfinite(value)` and the message `<field> must be finite, got <repr>` (an `int` can never be non-finite; a NaN/Infinity arriving through TOML reaches a `float` field or is coerced to one by the constructor call).
3. `REQ-003`: change nothing in the existing `consumer_authorization` validation block (`config.py:184-198`); it is pinned by the companion tests (seq 02 document) with its existing messages.
4. Import `math` at the module top (add to the existing import block) if not already present; no other import, signature, or call-graph change.

### Method
Additive guards only: one `isinstance(value, bool)` branch in the loader loop, one guard sequence at the head of `__post_init__`, one `math` import. Prefer a compact guard sequence driven by a module-level tuple of numeric field names (the dataclass declares ~24 numeric fields) over per-field `if` blocks, provided the error messages stay field-specific (Plan row 1 Implementation steps).

### Details
- The loader loop guard must keep the existing message shape exactly (`eventbus config key '<key>' has type bool, expected int.`); tests assert this shape (seq 02 document).
- Landed refinement (2026-12-11): the finiteness guard also covers int-typed fields when the supplied value is a `float` (`isinstance(_value, float) and not math.isfinite(_value)`), so direct `EventBusConfig(port=float("nan"))` raises `port must be finite, got nan` instead of the range message `port must be 1024-65535, got nan` that a NaN silently passes. This makes `REQ-002` literal ("every numeric field") while leaving non-numeric values (for example a string under `port`) on their existing, unchanged path. Two module-level tuples, `_NUMERIC_INT_FIELDS` (17 fields) and `_NUMERIC_FLOAT_FIELDS` (7 fields), drive the guard sequence; `retention_enabled` is deliberately excluded as a bool-typed field.
- `__post_init__` order: bool guard, finiteness guard, then the untouched range checks (`port` 1024-65535, `sse_idle_timeout > sse_heartbeat_interval`, retention warning/critical pairs) — boundary-valid values (AC-3) must still pass.
- Environment token resolution (`"${ENV:VAR}"`, `config.py` token-resolution path) and the deny-all empty-mapping behavior are outside the touched code paths.
- Module size and the `Imported by 13 modules` contract line (C4 B(10)) are unchanged in nature; the guards are local logic, no new cross-layer imports (`lint-imports` contract unaffected).

## Compatibility considerations
- Every currently valid setting keeps loading: the shipped `config/eventbus.toml` and the existing passing tests (including the positive mapping tests at `tests/eventbus/test_eventbus_config.py:697`, `:714`) are the compatibility proofs (AC-3, Plan Phase 4).
- No exported symbol changes (`load_config`, `EventBusConfig` signatures unchanged): the generated reference and `registry/manifests/eventbus_api.yaml` stay untouched.
- `tools/check_compat_shims.py --check-removed-names`: no removals, passes unchanged.
- The strictness applies only to EventBus config loading (`scripts/eventbus/config.py` is imported by 13 modules; all importers gain the stricter gate — startup behavior, not API shape).

## Security considerations
- AC-4: the new error messages must contain key names, type names, and numeric reprs only — never token material or configured secret values (token fields stay outside numeric validation entirely).
- Fail-fast startup is a security posture gain: a mis-typed TTL or a NaN threshold can no longer silently relax a limit (e.g. `authz_max_ttl_seconds = true` would have meant 1 s; a NaN `retention_interval_seconds` would have produced misleading retention scheduling).
- Deny-all default and environment token reference resolution are behavior-unchanged; the companion tests pin both.

## Rollback considerations
- Single-commit revert restores coercion behavior; revert in reverse plan order (the seq 02 tests and seq 03 page bullet first) so no test or page documents guarantees the reverted code no longer enforces.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_config.py -q` | New negative tests pass with field-specific messages; existing tests pass unchanged |
| `uv run pytest tests/eventbus -q` | Green; startup call sites (`scripts/eventbus/app.py`, read-only) still load valid configs |
| `uv run ruff format --check scripts/eventbus/config.py`, `uv run ruff check` (same file) | Exit 0 |
| `uv run mypy scripts/eventbus/config.py` | Exit 0 |
| `uv run bandit -c pyproject.toml -r scripts/eventbus/config.py` | Exit 0 |
| `uv run lint-imports` | Contracts kept |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1`: every `bool`, NaN, or Infinity supplied to a numeric key — TOML path or direct construction — fails with a field-specific `ValueError` before service startup, and no coerced value reaches an `EventBusConfig` instance.
- `AC-2`: the existing `consumer_authorization` rejection (`config.py:184-198`) is behavior- and byte-unchanged.
- `AC-3`/`AC-4`: previously valid configurations load unchanged and no error message carries token material.

## Out of Scope
- The negative/positive test additions (seq 02 document) and the configuration-page bullet (seq 03 document).
- New configuration keys, changes to shipped TOML schemas, admin-endpoint TTL validation (already endpoint-side), and retention/DLQ/authorization-policy changes (Plan Out-of-Scope).
- `scripts/eventbus/app.py`, `tests/eventbus/eventbus_helpers.py`, `tests/eventbus/test_admin_topics_authorization.py`, `config/eventbus.toml`, `docs/10_adr/adr_02_06_006_eventbus-broker-topology-and-scaling.md` (read-only Reference Files).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the loader bool guard and the `__post_init__` bool + `math.isfinite` guards (Procedure 1-2, 4) | Completed | 20261211-111900 | 20261211-111900 | `REQ-003` block stays byte-identical loader bool guard + __post_init__ bool/isfinite guards + math import; consumer_authorization block untouched; refinement recorded in Details (isfinite also covers float values supplied to int-typed fields) |
| 2 | Run the Validation plan batteries | Completed | 20261211-111900 | 20261211-111917 | tests/eventbus/test_eventbus_config.py 60 passed; tests/eventbus 649 passed; ruff format/check, mypy, bandit, lint-imports (10 kept) exit 0; run_validation_gates Pass; git diff hunks touch only the math import, the field tuples, __post_init__ head, and the loader loop (AC-2 byte-identical); full suite at plan-batch end |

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
- **Requirement ID**: `REQ-001` (bool rejection, both paths) and `REQ-002` (NaN/Infinity rejection)
- **Source issue**: `issues/20261209-110030_evbc003_config-strict-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080816_evbc003_config-strict-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092313
- **Related target files**: `scripts/eventbus/config.py`
