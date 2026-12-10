## Goal
- Create `tests/shared/test_llm_stream_exit_contract.py` as the contract module that states each `LLMClient.stream()` / `LlmReconnectHandler.stream()` exit's guarantee as one assertion case — normal completion, completion after a reconnect, exhaustion without partial text, exhaustion with partial text, a non-retryable kind with partial text, and cancellation at both the handler and the client level — with the requirement citation the taxonomy rule requires.

## Scope
**Release unit**: return-shape change

- The exit-by-exit contract assertions (`REQ-001`, `AC-01`), the ownership statement of partial output (`REQ-002`, `AC-02`), the cancellation pin of current behavior (`REQ-007`), and the contract-module placement with the requirement citation (`REQ-008`).

## Assumptions
- The module is created after the Plan is archived, so its requirement-source line cites `plans/done/20261210-173606_shared005_llm-streaming-partial-contract.md` — the archived path the Plan's Design records (`REQ-008`).
- The four-element tuple from the reconnect row is in place when the module's validation runs; the module asserts against the post-removal surface, which is why its phases are grouped into the release unit.
- The module builds its own minimal harness (module-local client-builder helper (new) and a `respx` route helper (new)), rather than importing fixtures from `tests/agent/test_llm_client.py` or `tests/shared/test_llm_reconnect.py`, so it stays independent and its patch targets reach the code under test.

## Design decisions
- One class per level, one test per exit: `TestHandlerStreamExits` (new) drives `LlmReconnectHandler.stream()` directly, and `TestClientStreamExits` (new) drives `LLMClient.stream()`. The failure message then names the level that regressed (`AC-01`).
- Cancellation is pinned as no survival guarantee, exactly as the code behaves today: the handler case streams one content delta and then raises `asyncio.CancelledError` from the transport, and asserts `pytest.raises(asyncio.CancelledError)`, that no `LLMTransportError` was raised, and that the exception carries no `partial_text` attribute; the client case repeats the shape through `LLMClient.stream()` and asserts the client's instance counters stay at zero because no accumulation ran. No preservation is implemented and no behavior is changed (`REQ-007`, UNK-01).
- Exhaustion cases assert the ownership statement, not just the type: the with-partial case asserts `exc_info.value.partial_text` equals the content that arrived, and the without-partial case asserts `partial_text` is empty — together with the normal-completion case (a returned `LLMResponse`) this pins that partial output exists only on the exception channel (`REQ-002`, `AC-02`).
- The non-retryable-with-partial case streams content and then fails with a fatal-kind HTTP status path so the reconnect is blocked by the retry decision, asserting exactly one HTTP call; it complements — not duplicates — the `has_partial` pin the reconnect module owns, because this case is stated as the contract (what the caller may rely on) rather than as the internal guard (`REQ-008`).
- The docstring carries the requirement citation in the `Requirement source:` shape of `tests/shared/test_error_codes.py:1-8`, and `pytestmark = pytest.mark.characterization` is deliberately absent: the module is classified `contract` by its citation, and adding a characterization marker would contradict the taxonomy rule (`REQ-008`).

## Alternatives considered
- Placing the assertions in `tests/agent/test_llm_client.py` or `tests/shared/test_llm_client_characterization.py`: rejected because the first is an unclassified baseline entry and the second is a `characterization` module that asserts no stream behavior; adding normative assertions there would either force a baseline change or mix classification units (`REQ-008`, UNK-04).
- Importing the existing `_make_client` helper from `tests/agent/test_llm_client.py`: rejected because a contract module that imports another test module's fixtures couples two classification units and breaks when the other module is refactored.
- Pinning cancellation with partial-text preservation: rejected for this Plan; that is the owner's open decision (UNK-01), and the Plan pins only current behavior.
- One parametrized exit table: rejected because each exit needs a different transport failure shape (mid-stream error, status code, connect error, cancellation), and a table would hide which shape broke.

## Implementation
### Target file
`tests/shared/test_llm_stream_exit_contract.py` (new)

### Procedure
- Create the module with a module docstring stating the contract it pins, one line per exit, and the `Requirement source:` paragraph citing `REQ-001`, `REQ-002`, `REQ-007`, `REQ-008` from `plans/done/20261210-173606_shared005_llm-streaming-partial-contract.md`, in the shape of `tests/shared/test_error_codes.py:1-8`.
- Add `pytestmark = pytest.mark.contract` and a module-local `_make_client()` (new) helper that builds `LLMClient` with `retry_base_delay=0.0`, `sse_heartbeat_timeout=0.0` and explicit reconnect flags, mirroring the constructor arguments rather than another test module's helper.
- Add `TestHandlerStreamExits` (new), each test using `respx.mock` and `patch("asyncio.sleep", new_callable=AsyncMock)` where a delay can occur:
  - Normal completion: happy SSE body; assert the returned response is an `LLMResponse` whose content equals the streamed deltas, and the three counters are zero.
  - Completion after a reconnect: first call raises `httpx.ConnectError`, second streams `reconnected`; assert the content is only the second attempt's text and `reconnect_count == 1` on the four-element tuple.
  - Exhaustion without partial text: every call raises `httpx.ConnectError` with a bounded `reconnect_max`; assert `pytest.raises(LLMTransportError)` and `partial_text == ""`.
  - Exhaustion with partial text: one response streams a content delta then raises `httpx.RemoteProtocolError`; assert `pytest.raises(LLMTransportError)`, `partial_text` equals the delta, and the call count is 1.
  - Non-retryable kind with partial text: one response with a fatal status (HTTP 500) after a delta-then-fail body; assert the call count is 1 and the raised `LLMTransportError` is the fatal kind, proving no reconnect followed content.
  - Cancellation at the handler level: a body that streams a delta then raises `asyncio.CancelledError`; assert `pytest.raises(asyncio.CancelledError)`, that no `LLMTransportError` was raised, and `not hasattr(exc, "partial_text")` on the caught error.
- Add `TestClientStreamExits` (new): the successful case asserts `LLMClient.stream()` returns only an `LLMResponse` and accumulates the instance counters (reconnects after a one-reconnect sequence) with no partial-completion counter on the client; the cancellation case asserts `asyncio.CancelledError` propagates untranslated through the client and `stat_reconnects`, `stat_heartbeat_timeouts` and `stat_parse_errors` all stay 0.

### Method
- New file only: two classes, seven to eight test functions, module-local helpers; `respx` routes and `AsyncMock` sleep patches follow the shapes the two existing streaming modules already use.

### Details
- The delta-then-raise body is a small `httpx.AsyncByteStream`-style helper (new) that yields one SSE delta line and then raises, shared by the exhaustion-with-partial, non-retryable and cancellation cases so all three exercise the same mid-stream failure shape the handler sees.
- The cancellation guarantees are negative assertions (no translation, no `partial_text`, no counter movement) because the guarantee being pinned is the absence of a survival path — this is the executable form of the Plan's "no survival guarantee on cancellation" statement (UNK-01).
- Counter assertions in the client cases are the `REQ-006` half of the module: statistics exist on the client and accumulate across attempts, and no partial-completion counter appears on the client.

## Compatibility considerations
- The module reads only the post-removal four-element surface; it must not unpack a fifth value, so it cannot be validated before the reconnect and client rows land — the declared release unit (`AC-03`).
- The module adds a new test module with a valid contract classification; the existing baseline entries at `tools/test_taxonomy_baseline.txt:97`, `:199` and `:201` stay valid because no existing module changes classification (`AC-06`).
- No production code is imported for modification here; the module imports `LLMClient`, `LlmReconnectHandler`, `LLMResponse` and `LLMTransportError` as the contract surface.

## Security considerations
- The module pins that a completed answer never carries partial output: content from failed attempts appears only on the exception channel, which is what keeps diagnostics from being shown or retried as answers (`AC-02`).
- Cancellation is pinned as a clean, untranslated propagation with no partial survival, so a future change that silently swallows cancellation or invents a partial channel fails this pin.

## Rollback considerations
- The file is self-contained and deletes cleanly; its pairing is with the reconnect and client rows, whose rollback would require the module's removal in the same commit because the module asserts the post-removal surface.

## Validation plan
- `uv run pytest tests/shared/test_llm_stream_exit_contract.py -q` — all exit cases pass (`AC-01`, `AC-02`).
- `uv run pytest tests/shared tests/agent/test_llm_client.py tests/agent/test_llm_partial_completion.py tests/agent/test_orchestrator.py -q` — the whole named set passes; existing pins are unchanged (`REQ-010`).
- `uv run python tools/check_test_taxonomy.py` — the module is classified `contract` and names its requirement source; the three baseline entries stay valid (`AC-06`).
- `uv run python tools/check_mock_patch_targets.py` — clean; the patch targets reach the code under test and no quoted patch target string is added.
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean.
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the module's lines are executed test code, and the only changed production lines are executed by the pins named in the two script rows.

## Completion criteria
- AC-01: each exit — normal, reconnect then success, exhaustion without and with partial text, non-retryable with partial text, cancellation at both levels — has one passing case whose stated guarantee matches the code.
- AC-02: the partial-output ownership statement is asserted: partial text exists only on `LLMTransportError.partial_text` and a completed answer is the `LLMResponse`.
- AC-06: the module carries the requirement citation, no existing module changes classification, and no reference file drifts.
- AC-07: the run results of the named command set are reported with exact numbers, and the cancellation guarantee is reported as pinned current behavior with the open decision recorded (UNK-01).

## Out of Scope
- The handler and client changes themselves (rows 1 and 2).
- The pin updates and the `has_partial` pin in `tests/shared/test_llm_reconnect.py` (row 3).
- Any change to cancellation behavior or to the `has_partial` reduction: this module pins today's behavior only (`REQ-007`, `UNK-01`, `UNK-03`).
- The design page `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`, which receives the findings as a handoff (`REQ-009`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-040416 | 20261211-040416 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-040416 | 20261211-040416 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-040416 | 20261211-040416 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-040416 | 20261211-040416 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-007`, `REQ-008`
- **Source issue**: `issues/done/20261204-102137_shared005_llm-streaming-partial-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-173606_shared005_llm-streaming-partial-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-013616
- **Related target files**: `tests/shared/test_llm_stream_exit_contract.py`
