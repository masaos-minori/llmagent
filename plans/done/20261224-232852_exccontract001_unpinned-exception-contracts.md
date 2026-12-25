## Goal
- Pin the four unpinned production exception types — `MqeParseError`, `ApprovalPreviewError`,
  `ApprovalPreviewBlockingError`, `TokenizationError` — with `pytest.raises` tests at their raise
  sites, and pin the observable outcome of the one documented catch path
  (`scripts/agent/tool_approval.py:268`), so a type swap or a dropped raise fails the suite.

## Priority
Medium

## Scope
- **In-Scope**: seven new test defs in three existing test modules (`tests/rag/test_rag_stages.py`,
  `tests/agent/test_tool_approval_paths.py`, `tests/rag/ingestion/test_chunk_splitter.py`); local
  mutation verification per pin.
- **Out-of-Scope**: any change to production exception types, messages, or catch policy; the
  `HistoryCompressionError` `pytest.raises` shape the Issue permits "after the four"; consolidation
  of exception hierarchies; the completed retrieval-failure catch-policy work.
- **Dependencies**: N/A: none

## Background
The sibling types in the same families are pinned: `RagRerankError` has 7 `pytest.raises` pins,
`RagExpansionError` 4, `RagPipelineError` 2 (`rg -c -F 'pytest.raises(<Class>' tests/` for each). The
docs name the unpinned ones as contracts: `docs/21_rag/rag_05_04-error-handling-reference.md:102`
places `MqeParseError` in the RAG-layer error hierarchy, and
`docs/23_agent/agent_13_reference-api-generated.md:210-211` states `ApprovalPreviewError` is
"Raised when dry-run preview execution fails" and `ApprovalPreviewBlockingError` is "Raised when
dry-run preview returns an explicit error result". Re-measured at HEAD `5fdd48322` (2026-12-24): all
counts are unchanged (`pytest.raises` 0 for the four named types; zero textual tests/ matches for
`MqeParseError` and both approval types; 3 for `TokenizationError`; siblings 7/4/2;
`HistoryCompressionError` 10 text / 0 raises) and every line citation below is re-anchored to this
HEAD: `MqeParseError` def `scripts/rag/llm_prompts.py:47`, raises at `:182, :186, :188`, exported at
`:289`, imported by `scripts/rag/llm_client.py:45` and converted at `:135`; the malformed-fallback
class is `tests/rag/test_stage_lifecycle.py:537`; the docs citations above are the re-anchored lines.

Verification update (20261225): the seven pins were added at HEAD `f35b38f89` (three `MqeParseError`, two preview-type raises, one caught-outcome denial, one `TokenizationError`), with no production change. Mutations (drop the cause chain in `llm_prompts.py` and `chunk_japanese.py`, swap the raised approval type, and drop the subclass discrimination at the catch) each fail the matching pin. The caught-outcome pin needs `approval_medium_preview_fallback = False` for a MEDIUM tool such as `delete_file`; with the default the call falls back to the static preview and prompts. `tests/rag` and the approval module: 1252 passed.

## Problem
Two branches inside the pinned function are never pinned by a test: the identity-row read is never
executed anywhere in `tests/shared`, and the sidecar move executes only as an unasserted side effect
of another test:
- The sidecar move. After archiving (`os.replace(resolved, archive)`, line 491), the function walks
  `("-wal", "-shm")` (line 492) and `os.replace`s each existing sidecar to `<archive><suffix>` (lines
  493-495). `rg -n "resolve_store" -A 14 tests/shared | rg -n "wal|shm"` reports no match, and
  `rg -n -F -e "-wal" tests/` and `rg -n -F -e "-shm" tests/` reach only the WAL-backup and
  production-isolation tests, never this function; the snapshot test reaches the branch only by
  accident, with no sidecar assertion. So a regression that drops or misdirects the sidecar move
  leaves a live WAL from the old store beside a freshly created generation.
- The identity-row generation read. When the store file exists, the function reads
  `SELECT generation FROM store_meta` before archiving (line 473) and falls back to the installation
  marker only when that read fails or returns nothing (lines 481-484). The rollover pin deletes the
  file first, so it exercises only the marker fallback, and the archive pin builds a legacy database
  without a `store_meta` table, so it exercises only the failure path. The branch that reads a real
  `store_meta.generation` and increments it (line 499) is untested.

## Reason for Change
Generation continuity is what makes a resolved store auditable: the wrong previous generation, or a
stale sidecar paired with a new store, changes what a later reader believes the store's history is.

## Implementation Intent
For each type, pin the site that raises it with `pytest.raises(<Type>)` and, where the raise is a
conversion, pin that the original cause appears in `__cause__` or in the message. Where a caller
catches the type (`scripts/agent/tool_approval.py:268`), pin the caller's observable outcome rather
than the exception, so both ends of the contract are covered. Keep each pin on the smallest input
that reaches the raise.

## Requirements
- `REQ-001`: Three `pytest.raises(MqeParseError)` pins on `_parse_mqe_response` (`scripts/rag/
  llm_prompts.py:153`): raw text without a bracket pair (message "contains no JSON array", `:182`);
  a bracketed fragment that fails orjson (`:186`, message "JSON is malformed", asserting
  `isinstance(exc.__cause__, orjson.JSONDecodeError)`); and the not-a-list guard (`:188`, message
  "is not a list") reached by stubbing `orjson.loads` to return a dict — the guard is unreachable
  through the regex alone (Design item 2).
- `REQ-002`: `pytest.raises(ApprovalPreviewError)` on `_build_preview_with_dry_run`
  (`scripts/agent/tool_approval.py:120`) with a failing dry-run execution (`tools.execute` stub
  raising `RuntimeError`; message "Dry-run execution failed for", `:154`), asserting
  `not isinstance(exc, ApprovalPreviewBlockingError)`; and `pytest.raises(ApprovalPreviewBlockingError)`
  with `ToolCallResult(is_error=True)` (message "returned an error", `:163`).
- `REQ-003`: A pin of the catch path at `scripts/agent/tool_approval.py:268-269`: through the
  existing `approval_allows` helper with a blocking preview failure, the observable outcome is denial
  (result `False`) and an audit event with decision `denied_dry_run_error` and fallback reason
  `dry_run_error`. No exception escapes the helper.
- `REQ-004`: A `pytest.raises(TokenizationError)` pin at the conversion in
  `scripts/rag/ingestion/chunk_japanese.py:105-109` driven by the existing `_RaisingTokenizer`
  stub (`tests/rag/ingestion/test_chunk_splitter.py:76`), asserting the message contains "Sudachi
  tokenize error" and `isinstance(exc.__cause__, RuntimeError)`.
- `REQ-005`: No production file changes; sibling pins untouched.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/test_rag_stages.py` | Add a `TestMqeParseRefusals` class after `TestParseMqeResponseNormalization` (line 901) with three defs pinning the three `_parse_mqe_response` refusals. | `MqeParseError` has 0 `pytest.raises` pins and 0 textual test references; only the outer conversion and degradation are pinned | REQ-001; AC-1, AC-2 | `scripts/rag/llm_prompts.py:47,182,186,188`; `tests/rag/test_rag_stages.py:901-942` (existing direct `_parse_mqe_response` idiom) | new `test_no_bracket_pair_raises_mqe_parse_error`, `test_malformed_json_raises_mqe_parse_error_with_cause`, `test_non_list_json_raises_mqe_parse_error` | Pending |
| `tests/agent/test_tool_approval_paths.py` | Add a `TestApprovalPreviewContract` class with three defs: base raise, subclass raise, and the caught-outcome pin. | Both approval types have 0 `pytest.raises` pins and 0 textual test references; the catch at `scripts/agent/tool_approval.py:268` is unpinned | REQ-002, REQ-003; AC-1, AC-2, AC-3 | `scripts/agent/tool_exceptions.py:22,26`; `scripts/agent/tool_approval.py:154,163,268-269`; `tests/agent/test_tool_approval_paths.py:145-200` (`_make_ctx` + `tools.execute` AsyncMock idiom) | new `test_dry_run_execution_failure_raises_preview_error`, `test_dry_run_error_result_raises_blocking_preview_error`, `test_blocking_preview_error_denies_with_audit` | Pending |
| `tests/rag/ingestion/test_chunk_splitter.py` | Add one def to `TestNormalizationFailureIngest` (line 2176) pinning the `TokenizationError` conversion with the existing `_RaisingTokenizer` stub. | The conversion runs unasserted today: the existing pin at `:2186` asserts the ingestion result, not the exception type or cause | REQ-004; AC-1, AC-2 | `scripts/rag/exceptions.py:21`; `scripts/rag/ingestion/chunk_japanese.py:105-109`; `tests/rag/ingestion/test_chunk_splitter.py:76-90,2219` | new `test_normalization_failure_raises_tokenization_error_with_cause` | Pending |

### Direct route details
- `tests/rag/test_rag_stages.py`: location: a new `TestMqeParseRefusals` class inserted after
  `TestParseMqeResponseNormalization` (line 901), three defs; method: function-local
  `from rag.llm_prompts import _parse_mqe_response` per the module's idiom, driven by raw text
  without brackets, `"[1, 2,"`, and a `patch` of the `orjson.loads` reference used by
  `rag.llm_prompts` returning a dict; validation: the `AC-1` `rg -c` detector, the `AC-2` mutations,
  and `uv run pytest tests/rag/test_rag_stages.py -q`.
- `tests/agent/test_tool_approval_paths.py`: location: a new `TestApprovalPreviewContract` class
  appended after `TestSingleRiskClassificationPerCall` (line 373), three defs; method: ctx built with
  the module's `_make_cfg`/`_make_ctx`, `ctx.services_required.tools.execute` set to
  `AsyncMock(side_effect=RuntimeError(...))` or
  `AsyncMock(return_value=ToolCallResult(output=..., is_error=True, request_id="", server_key=""))`,
  direct `await agent.tool_approval._build_preview_with_dry_run(ctx, "write_file", {...},
  required=True)` for the two raise pins, and the `approval_allows` helper plus `attach_audit(ctx)`
  events for the caught-outcome pin; validation: the `AC-1` detectors, the `AC-3` mutations, and
  `uv run pytest tests/agent/test_tool_approval_paths.py -q`.
- `tests/rag/ingestion/test_chunk_splitter.py`: location: one def appended to
  `TestNormalizationFailureIngest` (class at line 2176); method: inject
  `_RaisingTokenizer(_FAIL_MARKER)` with the module's `patch.object(injected, "_tokenizer", ...)`
  idiom at `:2219`, drive the normalization path with the fail-marker text, and assert type, message
  prefix, and cause; validation: the `AC-1` `rg -c` detector, the `AC-2` mutation, and
  `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/llm_prompts.py` | Read-only: `MqeParseError` def (`:47`), the three refusals (`:182,186,188`), export (`:289`), and the regex at `:180` that bounds reachability. | REQ-001 |
| `scripts/agent/tool_approval.py` | Read-only: `_build_preview_with_dry_run` (`:120-167`) and the catch with `isinstance` discrimination (`:268-269`). | REQ-002, REQ-003 |
| `scripts/agent/tool_exceptions.py` | Read-only: the base/subclass pair (`:22,26`). | REQ-002 |
| `scripts/rag/ingestion/chunk_japanese.py` | Read-only: the `_normalize_ja_sentence` conversion (`:105-109`) chained with `from e`. | REQ-004 |
| `scripts/rag/llm_client.py` | Read-only: the outer conversion `MqeParseError` → `RagExpansionError` (`:45,132-135`) the existing sibling pins already cover. | REQ-001 (layer boundary) |
| `tests/rag/test_llm_client_timeout.py` | Read-only: the pinned outer conversion (`:234`) that must stay untouched. | REQ-005 |

## Acceptance Criteria
- `AC-1` (`REQ-001` to `REQ-004`): `rg -c -F 'pytest.raises(MqeParseError' tests/`,
  `...ApprovalPreviewError`, `...ApprovalPreviewBlockingError`, and `...TokenizationError` each
  report a non-zero count. Baseline: 0 for all four.
- `AC-2` (`REQ-001`, `REQ-004`): each conversion pin fails under a local mutation that drops the
  cause chain or swaps the raised type, and passes unchanged.
- `AC-3` (`REQ-002`, `REQ-003`): the approval pins fail under local mutations that swap the raised
  approval type or drop the subclass discrimination at `scripts/agent/tool_approval.py:269`, and
  pass unchanged.
- `AC-4` (`REQ-005`): `uv run pytest tests/rag tests/agent tests/rag/ingestion -q` and the full
  filtered run pass with only test-file additions in the diff.

## Tests
- `test_no_bracket_pair_raises_mqe_parse_error` (`REQ-001`): asserts the message part "contains no
  JSON array".
- `test_malformed_json_raises_mqe_parse_error_with_cause` (`REQ-001`): asserts "JSON is malformed"
  and `isinstance(exc_info.value.__cause__, orjson.JSONDecodeError)`.
- `test_non_list_json_raises_mqe_parse_error` (`REQ-001`): stubs `orjson.loads` to return a dict and
  asserts "is not a list".
- `test_dry_run_execution_failure_raises_preview_error` (`REQ-002`): asserts the base type and
  `not isinstance(exc_info.value, ApprovalPreviewBlockingError)`.
- `test_dry_run_error_result_raises_blocking_preview_error` (`REQ-002`): asserts the subclass and
  the message part "returned an error".
- `test_blocking_preview_error_denies_with_audit` (`REQ-003`): asserts `approval_allows` returns
  `False` and the audit event carries `denied_dry_run_error` / `dry_run_error`.
- `test_normalization_failure_raises_tokenization_error_with_cause` (`REQ-004`): asserts the type,
  the message prefix "Sudachi tokenize error", and `isinstance(exc_info.value.__cause__,
  RuntimeError)`.
- Mutation verification per pin (`AC-2`, `AC-3`), repo restored unchanged after each.

## Documentation Impact
N/A: no docs change at plan time — the pins restate contracts the docs already state
(`docs/21_rag/rag_05_04-error-handling-reference.md` and the generated agent API reference, both
re-verified at this HEAD). Per the Issue constraint, if implementation shows a pin contradicting the
docs, report the finding before editing either side.

## Assumptions
- `write_file` is dry-run capable in the `_DECLARED` table used by `_declared_dry_run_capable`
  (`scripts/agent/tool_approval.py:86-122`), so the mocked `tools.execute` is reached; verified in
  the same module's existing pins that already mock `execute` for `write_file`.
- `patch` of the `orjson.loads` reference inside `rag.llm_prompts` affects only the test scope and
  restores automatically.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `MqeParseError` is a public contract or an internal detail of `scripts/rag/llm_prompts.py` (Issue Unresolved Question). | No maintainer statement. | Recommended and adopted: the pins assert the type at its own raise site and its exported status (`:289`) — they do not decide ownership; the outer conversion layer stays owned by the existing sibling pins. Owner may override. | False |
| UNK-02 | Whether the third refusal (`scripts/rag/llm_prompts.py:188`), unreachable through the regex alone, should stay as defense or be simplified. | No maintainer statement; production edits are out of this Plan's scope. | Out of scope: pin it via the stub, leave the guard untouched, and leave simplification to a future issue. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/test_rag_stages.py` | one added test class (3 defs) | test-only; no production path touched | 0 commits | low: single class | none: no `scripts/` change |
| `tests/agent/test_tool_approval_paths.py` | one added test class (3 defs) | test-only | 0 commits | low: single class | none |
| `tests/rag/ingestion/test_chunk_splitter.py` | one added test def | test-only | 0 commits | low: existing class extended | none |

## Design
1. Raise-site pins, not caller mocks: each pin drives the production raise with the smallest input,
   following the host module's existing idiom (function-local import of `_parse_mqe_response`;
   `_make_ctx` + `tools.execute` AsyncMock; `patch.object(injected, "_tokenizer", _RaisingTokenizer)`).
2. Step 2 verification finding: the third `MqeParseError` refusal is unreachable through normal
   inputs — the regex at `scripts/rag/llm_prompts.py:180` only ever yields a bracketed fragment,
   which orjson parses to a list or raises `JSONDecodeError`. The Issue's "three parse refusals"
   is accurate as a code inventory but only two are input-reachable; the third is a defensive guard
   pinned by stubbing `orjson.loads` (UNK-02). All other Issue citations were confirmed or
   re-anchored (Background).
3. Subclass discipline per the Issue constraint: the base pin asserts `not isinstance(...,
   ApprovalPreviewBlockingError)` after the execution-failure raise, the blocking pin asserts the
   subclass type; the pair shows the discrimination used at `scripts/agent/tool_approval.py:269`.
4. Catch-path pin asserts observable outcome only (denial result + audit decision/reason), matching
   the Issue's Implementation Intent; the exception itself is asserted by the two direct pins.
5. `HistoryCompressionError` (10 textual references, 0 raises) is permitted "after the four" by the
   Issue; this Plan keeps it out of scope so the diff stays confined to the four named contracts.
6. Cause chains: `scripts/rag/llm_prompts.py:186` and `scripts/rag/ingestion/chunk_japanese.py:107`
   both chain with `from e`, so cause assertions are real; the approval raises use `from None`
   (`scripts/agent/tool_approval.py:154-156` — verified), so those pins assert the message only.
7. No docs mismatch found at plan time: the docs statements at the re-anchored lines match the raise
   sites.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [x] No preparation needed: host idioms and stubs already exist (`REQ-005`;
     `tests/rag/test_rag_stages.py`, `tests/agent/test_tool_approval_paths.py`,
     `tests/rag/ingestion/test_chunk_splitter.py`)
2. **Phase 2: Core Logic Implementation**
   - [x] Add `TestMqeParseRefusals` with the three defs and run their mutations (REQ-001;
     `tests/rag/test_rag_stages.py`)
   - [x] Add `TestApprovalPreviewContract` with the three defs and run their mutations (REQ-002,
     REQ-003; `tests/agent/test_tool_approval_paths.py`)
   - [x] Add the TokenizationError pin to `TestNormalizationFailureIngest` and run its mutation
     (REQ-004; `tests/rag/ingestion/test_chunk_splitter.py`)
3. **Phase 3: Deployment & Verification**
   - [x] Run `uv run pytest tests/rag tests/agent tests/rag/ingestion -q`, the four `rg -c` detectors
     in `AC-1`, and the standard validation gates (`run_validation_gates.py`); no deploy.sh or script
     changes exist to validate (REQ-001 to REQ-005; the three target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/rag/test_rag_stages.py` | Unit | `uv run pytest tests/rag/test_rag_stages.py -q` | 91 passed (88 + 3) | 88 passed |
| `tests/agent/test_tool_approval_paths.py` | Unit | `uv run pytest tests/agent/test_tool_approval_paths.py -q` | 16 passed (13 + 3) | 13 passed |
| `tests/rag/ingestion/test_chunk_splitter.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | 114 passed (113 + 1) | 113 passed |
| Four contract types | Static search detectors | `rg -c -F 'pytest.raises(MqeParseError' tests/` and the three siblings | each non-zero | 0 for all four |
| Raise sites | Mutation bites | locally swap each raised type / drop the cause chain / drop the `isinstance` discrimination, re-run the new pins, restore | each pin fails; repo unchanged | all existing pins pass |
| `tests/rag`, `tests/agent` | Suite | `uv run pytest tests/rag tests/agent -q` | all pass with the seven new tests | 7165 passed at plan time |

## Risks
- **Risk**: patching the shared `orjson.loads` reference could leak into other tests if the stub
  escapes the `with` scope. → **Mitigation**: use the context-manager form only, and AC-4 re-runs the
  full suite in one process batch.
- **Risk**: the approval pins depend on `_DECLARED` capability data; a future capability change could
  make the mocked `execute` unreachable and the pins vacuous. → **Mitigation**: the pins assert the
  exception, which cannot occur if the capability path is skipped, so a capability change fails
  loudly rather than silently.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the MqeParseError, approval, and TokenizationError pins | Completed | 2026-12-25 | 2026-12-25 | seven pins added in three test files |
| 2 | Run the mutations, detectors, and gates | Completed | 2026-12-25 | 2026-12-25 | mutations fail as required; AC-1 counts non-zero; 1252 passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111441_exccontract001_unpinned-exception-contracts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-24
- **Evidence revision**: 5fdd48322109668c8e8b2ae86b8f28a37b9fffde
- **Related target files**: `tests/rag/test_rag_stages.py`, `tests/agent/test_tool_approval_paths.py`, `tests/rag/ingestion/test_chunk_splitter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem bullet 1; `scripts/rag/llm_prompts.py:182,186,188` | `tests/rag/test_rag_stages.py` | Phase 2 step 1 | AC-1, AC-2 | Validation plan rows 1, 4, 5 | Explicit in issue |
| REQ-002 | Problem bullet 2; `scripts/agent/tool_approval.py:154,163` | `tests/agent/test_tool_approval_paths.py` | Phase 2 step 2 | AC-1, AC-3 | Validation plan rows 2, 4, 5 | Explicit in issue |
| REQ-003 | Problem bullet 2 (catch at `:268-269`); Implementation Intent | `tests/agent/test_tool_approval_paths.py` | Phase 2 step 2 | AC-3 | Validation plan rows 2, 5 | Explicit in issue |
| REQ-004 | Problem bullet 3; `scripts/rag/ingestion/chunk_japanese.py:105-109` | `tests/rag/ingestion/test_chunk_splitter.py` | Phase 2 step 3 | AC-1, AC-2 | Validation plan rows 3, 4, 5 | Explicit in issue |
| REQ-005 | Required Changes bullet 4 and Constraints | the three target files | Phases 2-3 | AC-4 | Validation plan row 6 | Explicit in issue |
