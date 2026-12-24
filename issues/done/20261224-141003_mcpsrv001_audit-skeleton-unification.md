# Unify the duplicated audit-emission skeleton across the MCP server modules into one shared path

## Priority
Medium

## Summary
The `call_tool` audit skeleton (mutable `outcome`/`error_code`/`latency_ms` variables plus a try/except/finally emission block) is duplicated across 8 server modules, and the per-server `_emit_audit_event`/`emit_file_audit_event` wrapper exists in 4 near-identical copies. Extract one shared emission helper so the audit exactly-once rule is owned by a single implementation; each server then provides only its target/details builder and its exception-to-error_code classification.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, produced at HEAD `d33c7f0b6` on 2026-12-24), findings F-1 and F-3. This issue merges both because they modify the same emission path and the same files.
- `grep -ln 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/*/*.py` lists exactly 8 modules carrying the mutable-outcome skeleton (`Explicit in code`): `cicd/cicd_server.py`, `file/delete_server.py`, `file/write_server.py`, `git/git_server.py`, `github/github_server.py`, `mdq/mdq_server.py`, `rag_pipeline/rag_pipeline_server.py`, `web_search/web_search_server.py`.
- `grep -c "time.perf_counter() - t0" scripts/mcp_servers/web_search/web_search_server.py` returns 7: the latency computation is repeated per branch in that one module (`Explicit in code`).
- `grep -n "def _emit_audit_event\|def emit_file_audit_event" scripts/mcp_servers/git/git_server.py scripts/mcp_servers/file/delete_server.py scripts/mcp_servers/file/write_server.py scripts/mcp_servers/file/common.py` shows 4 wrapper copies (`Explicit in code`): `scripts/mcp_servers/git/git_server.py:244`, `scripts/mcp_servers/file/delete_server.py:162`, `scripts/mcp_servers/file/write_server.py:158`, `scripts/mcp_servers/file/common.py:187`.
- The `delete_server` and `write_server` 26-line wrapper blocks differ only in docstring/comment text: `diff` of `sed -n '162,187p' scripts/mcp_servers/file/delete_server.py` against `sed -n '158,183p' scripts/mcp_servers/file/write_server.py` shows docstring lines only (`Explicit in code`).
- `AuditEmission` is already shared: `scripts/mcp_servers/audit.py:223` (`Explicit in code`). `scripts/mcp_servers/shell/shell_server.py` already builds an `AuditEmission` at call entry and emits through one local `emit(outcome, error_code)` closure (`scripts/mcp_servers/shell/shell_server.py:389-422`, `Explicit in code`) — a reference shape the helper should match rather than a tenth duplicated skeleton.
- `scripts/mcp_servers/file/read_server.py` intentionally emits no audit record (reads are audited by the agent-side `tool_exec` event; its `call_tool` docstring says so) and is therefore out of the skeleton scope (`Explicit in code`).
- All 10 server `call_tool` handlers are `async def` (`grep -l "async def call_tool" scripts/mcp_servers/*/*.py` covers all 10 server files; the only other `def call_tool` match is the `call_tool_details` helper in `scripts/mcp_servers/file/common.py:174`) (`Explicit in code`).

## Problem
The audit emission rule lives in 8 skeleton copies plus 4 wrapper copies. Any change to the emission behavior (field normalization, append-failure reporting, latency measurement) must be replicated by hand in every copy, and nothing detects drift. The exactly-once guarantee for audit records is currently a copy-paste discipline, not a property of one implementation.

## Reason for Change
The duplication is confirmed and grows with every new server module (~80-150 lines of skeleton re-implemented each time). The audit trail is a security-critical mechanism; its exactly-once rule should be owned by one implementation. Not time-critical: no wrong or missing audit record has been observed today (`N/A: no observed defect` — the risk is latent drift, `Strongly implied by code`).

## Implementation Intent
- Add one shared emission helper near `scripts/mcp_servers/audit.py` (a context manager or a decorator — see Unresolved Questions) that owns: guard construction, latency measurement, outcome/error_code recording, the single `finally` emission, and the best-effort `count_and_report` on `AuditUnavailableError`. Match the reference shape already visible in `scripts/mcp_servers/shell/shell_server.py` (entry-built `AuditEmission` + one emit path).
- Migrate the 8 skeleton modules so each handler keeps only (a) a target/details builder and (b) its exception-to-error_code classification; the mutable `outcome`/`error_code`/`latency_ms` variables and the per-branch latency computations disappear.
- Replace the 4 wrapper copies with one shared implementation parameterized by target type and record-shape defaults; `scripts/mcp_servers/file/common.py`'s public `emit_file_audit_event` stays as a thin delegate for its callers.
- Preserve: audit exactly-once semantics (one record per call, including rejected calls), `AuditEmission`'s public behavior, response text, and HTTP status. This is a behavior-preserving refactor; the existing per-package tests under `tests/mcp_servers/` are the behavior lock.
- Do not change dedup, dispatch, or write-protection semantics, and do not change the `AuditEvent` contract.

## Target Files or Areas
- `scripts/mcp_servers/audit.py` (helper home; or a new sibling module — see Unresolved Questions)
- `scripts/mcp_servers/cicd/cicd_server.py`
- `scripts/mcp_servers/file/delete_server.py`
- `scripts/mcp_servers/file/write_server.py`
- `scripts/mcp_servers/file/common.py`
- `scripts/mcp_servers/git/git_server.py`
- `scripts/mcp_servers/github/github_server.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- `scripts/mcp_servers/web_search/web_search_server.py`
- `tests/mcp_servers/` (per-package tests as behavior lock)

## Required Changes
- Add the shared emission helper owning the skeleton: guard construction, latency measurement, outcome/error_code recording, single `finally` emission, append-failure counting.
- Migrate the 8 modules' `call_tool` handlers onto it; remove the duplicated mutable `outcome`/`error_code`/`latency_ms` variables and repeated latency computations.
- Collapse the 4 `_emit_audit_event`/`emit_file_audit_event` wrappers into the single shared implementation; keep `scripts/mcp_servers/file/common.py`'s public function as a delegate.
- Keep each module's exception-to-error_code classification behavior identical; move it, do not redesign it.

## Constraints
- Behavior-preserving: audit record fields and values, exactly-once emission, response text, and HTTP status MUST NOT change.
- Import-layer contract preserved: the helper lives under `scripts/mcp_servers/` and MUST NOT introduce a dependency from `shared`/`db` into `mcp_servers` (`uv run lint-imports` passes).
- The helper MUST work with `async def` handlers (all 10 `call_tool` handlers are async; `Explicit in code`).
- Prefer composition over changing `AuditEmission`'s public API.

## Acceptance Criteria
- `grep -ln 'outcome, error_code = "rejected"\|outcome = "rejected"' scripts/mcp_servers/*/*.py` returns no match (the skeleton no longer lives in server modules).
- Exactly one shared emission-skeleton implementation exists; the 4 wrappers are delegates to it (`grep -n "def _emit_audit_event\|def emit_file_audit_event"` shows at most one implementation plus delegates).
- Audit record content for the same inputs is unchanged except measurement fields (`latency_ms`, timestamps); existing audit tests pass unmodified.
- `uv run pytest tests/mcp_servers/ -q` passes, and `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Existing per-package tests under `tests/mcp_servers/` pass without modification (behavior lock for the refactor).
- If a rejection-branch exactly-once emission is not already pinned by an existing test for a given server, add one contract test for that server (coverage check per server: `Needs confirmation` — see Unresolved Questions).
- `uv run mypy scripts/mcp_servers/` and ruff pass; `uv run python tools/run_validation_gates.py` passes.

## Documentation Impact
- No `docs/*.md` update required: this is an internal refactor. The helper's contract (what it owns, what a server provides) belongs in its docstring. Do not add implementation-location mappings or file trees to `docs/` (`skills/DESIGN.md` "Docs content policy — remove").

## Out of Scope
- Dedup gate, dispatch, and write-protection semantics.
- The `AuditEvent` contract and `scripts/mcp_servers/audit.py`'s `build_event` field set.
- The rejection-block deduplication inside `scripts/mcp_servers/git/git_server.py`'s `call_tool` (tracked by the `mcpsrv002` issue of this batch).
- `scripts/mcp_servers/file/read_server.py` (emits no audit record by design) and new servers or tools.

## Dependencies
N/A: none — sibling check on 2026-12-24 (`uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "mcp_servers|audited_call|health_response|dispatch_tool|parse_markdown|shell_service_static|run_http"`) found no open issue or in-flight plan touching these files; the in-flight plan `plans/20261224-132455_mcphealth001_health-contract-member-pins.md` targets `scripts/shared/mcp_health_contract.py`, not these files.

## Unresolved Questions
- Context manager vs decorator for the shared helper: the report proposed "context manager (or decorator)"; choose the shape that fits the 8 handlers with the minimal diff (`Needs confirmation`).
- Helper home: extend `scripts/mcp_servers/audit.py` or add a new sibling module; both satisfy the import contract — pick the smaller diff (`Needs confirmation`).
- Whether every server's rejection-branch exactly-once emission is already pinned by an existing test, or whether new contract tests are needed per server (check during implementation).

## AI Implementation Instruction
- This is a behavior-preserving refactor: do not change audit record fields, response text, or HTTP behavior; do not redesign the exception-to-error_code classifications.
- Migrate one server module at a time and run `uv run pytest tests/mcp_servers/<package>/` after each migration; stop and report if a handler does not fit the helper without a behavior change.
- Do not touch dedup, dispatch, write-protection semantics, the `AuditEvent` contract, or `scripts/mcp_servers/file/read_server.py`.
- Keep changes minimal; do not rewrite unrelated files and do not add `docs/` content.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-141003
- **Related target files**: `scripts/mcp_servers/audit.py`; `scripts/mcp_servers/cicd/cicd_server.py`; `scripts/mcp_servers/file/delete_server.py`; `scripts/mcp_servers/file/write_server.py`; `scripts/mcp_servers/file/common.py`; `scripts/mcp_servers/git/git_server.py`; `scripts/mcp_servers/github/github_server.py`; `scripts/mcp_servers/mdq/mdq_server.py`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`; `scripts/mcp_servers/web_search/web_search_server.py`; `tests/mcp_servers/`