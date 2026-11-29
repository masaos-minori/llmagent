## Goal
- Remove the post-commit `events.jsonl` append and the `eventbus_jsonl_append_failure_total` counter from `scripts/eventbus/publish_route.py` so `eventbus.sqlite` is the only EventBus event store, as ADR-006 INV-18 requires (REQ-001: remove append and metric; REQ-002: every other publish behavior unchanged).

## Scope
**Release unit**: jsonl-removal
- Covers this row's deletion plus the companion test rewrite (`tests/eventbus/test_eventbus_publish.py`); the Plan's Release unit `jsonl-removal` lands them in one commit.

## Assumptions
- The `publish()` handler docstring first line must stay byte-identical: `tools/generate_reference_table.py --check` pins the generated summary carried by `registry/manifests/eventbus_api.yaml` (Plan Reference Files row 3).
- The `storage_dir` config key and its startup `mkdir` (`scripts/eventbus/app.py:92`) stay: the directory still holds other EventBus artifacts (Plan Assumptions).
- No in-repo consumer of the removed metric exists (`scripts/`, `tests/`, `deploy/`, `tools/`, `config/` scan, Plan Background); external monitoring is tracked by the Plan's UNK-01.

## Design decisions
- Pure deletion: no replacement behavior; commit-decides-success, conflict 409, and broker notification semantics stay (REQ-002).
- Remove the imports that become unused in the same edit rather than lint-suppressing them.

## Alternatives considered
- Keep the append behind a config flag: rejected — INV-18 (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:214`) forbids the replica outright; a flag keeps the forbidden path.

## Compatibility considerations
- `eventbus_jsonl_append_failure_total` disappears from the Prometheus surface; the only in-repo references are the tests removed by the companion and the governance text updated by procedure 06.
- The router import surface is unchanged (`scripts/eventbus/app.py:47`, `scripts/eventbus/app.py:241`).

## Security considerations
- N/A: deletion-only change; no auth, path-handling, or input-validation behavior changes.

## Rollback considerations
- N/A: revert the commit (this row and its companion land as one commit).

## Implementation
### Target file
`scripts/eventbus/publish_route.py`
### Procedure
1. Delete the `_jsonl_append_failure_counter` definition at `:26-29`.
2. Rewrite the comment at `:80` to `# Handle conflict` and keep the 409 conflict path (`:81-82`).
3. Delete the whole JSONL append block at `:84-98` (`if inserted:`, the `try`/`os.fsync` write, and the `except OSError` branch with the counter increment and warning).
4. Delete the imports that become unused: `import os` (`:5`), `from pathlib import Path` (`:6`), and `get_config` from the `eventbus.route_helpers` import (`:19`). Keep `json_dumps` (still used at `:59`) and `Counter` (still used by `_broker_notify_failure_counter` `:31-34`).
### Method
- Direct deletion edits; `uv run ruff check` then confirms no unused import or unused variable remains.
### Details
- Keep the handler docstring first line `"""Publish an event after validating its envelope against the configured schema."""` (`:48`) unchanged; `generate_reference_table.py --check` compares against `registry/manifests/eventbus_api.yaml`.
- The broker-notification block (`:100-114`), the conflict path (`:81-82`), and the security audit log (`scripts/eventbus/audit.py`, Plan Reference Files) stay untouched (REQ-002).

### Companion test files
- `tests/eventbus/test_eventbus_publish.py`
  - Procedure: rewrite `test_publish_inserts_event` — replace the JSONL assertions at `:70-71` with an assertion that `(tmp_path / "storage" / "events.jsonl")` does not exist; delete `test_publish_succeeds_if_jsonl_append_fails` (`:88-115`); simplify the failure-path JSONL assertion at `:173-174` to `assert not jsonl_path.exists()`; drop `_jsonl_append_failure_counter` from the counter tuple at `:307-310`; delete `test_jsonl_append_failure_increments_metric` (`:324-357`) and `test_duplicate_publish_after_jsonl_failure_returns_same_seq_and_does_not_backfill` (`:450-485`, its retry semantics stay covered by `test_identical_content_retry_returns_same_seq` `:178-189`); add `test_publish_creates_no_events_jsonl` (new) asserting 200 plus file absence after a successful publish (REQ-003); amend the docstring of `test_publish_sqlite_write_failure_reports_failure_without_side_effects` — the sentence at `:149` "Verifies HTTP response, SQLite state, JSONL append and broker notification together." claims the removed append and must become "Verifies HTTP response, SQLite state and broker notification together." (adversarial verification 2026-11-29; not in the original text of this row's spec).
  - Validation: `uv run pytest tests/eventbus/test_eventbus_publish.py -q` passes and no `events.jsonl` patch or read remains in the file.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Publish integration | `uv run pytest tests/eventbus/test_eventbus_publish.py tests/eventbus/test_eventbus_publish_contract.py tests/eventbus/test_eventbus_phase1.py tests/eventbus/test_eventbus_auth.py -q` | All pass, including the new no-file test |
| Whole EventBus suite (audit regression) | `uv run pytest tests/eventbus -q` | All pass; `scripts/eventbus/audit.py` untouched |
| Lint/type/security | `uv run ruff format scripts/eventbus/publish_route.py && uv run ruff check scripts/eventbus/publish_route.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && uv run bandit -c pyproject.toml scripts/eventbus/publish_route.py` | Clean |
| Generated-summary parity | `uv run python tools/generate_reference_table.py --check` | No drift |

## Completion criteria
- After a successful test publish no `events.jsonl` exists under `storage_dir`; `_jsonl_append_failure_counter` and the append block no longer exist in the file (AC-1).
- Conflict, identical-retry, commit-failure, broker-notification, and audit regression tests pass unchanged (AC-2).

## Out of Scope
- The other three test files, the governance closure, the ADR/manifest evidence rows, and the five EventBus doc citations: procedures 03-15.
- The `storage_dir` config key and the `scripts/eventbus/app.py` startup `mkdir` (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-11-29 | 2026-11-29 | Lands with the companion tests as one commit (Release unit jsonl-removal) |
| 2 | Apply the companion test rewrite in `tests/eventbus/test_eventbus_publish.py` | Completed | 2026-11-29 | 2026-11-29 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-001` (remove the append and the metric), `REQ-002` (keep every other publish behavior)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `scripts/eventbus/publish_route.py`, `tests/eventbus/test_eventbus_publish.py`