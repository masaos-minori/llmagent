## Goal

Remove the `log_method_name` parameter from `MemoryInjectionService._snippet_text` and render both warning labels as literals owned by the method, keeping the redaction rule, the size rule, the warning conditions, and the counted values unchanged (Plan REQ-001 single-text signature, REQ-002 method-owned labels, REQ-003 docstring states the current rule).

## Scope
**Release unit**: behavior lock and change

- In scope: the `_snippet_text` signature, its two warning calls, its docstring, and its single call site in `scripts/agent/memory/injection.py`.
- Out of this document: the label-source test (row 1, covered as the companion below), `filter_pii` and `truncate_snippet` behavior (`scripts/agent/memory/snippet_filter.py`, read-only reference), the `MemorySnippet.source` removal (tracked by the memrev012 Plan).

## Assumptions

- Overlap with `plans/20261220-122256_memrev012_snippet-source-field-unused.md` on this file (reported by `tools/check_plan_target_overlaps.py`): memrev012 edits `_build_snippets_from_hits` (`:149-172`, `:203-206`) and memrev011 edits `_snippet_text` (`:125-147`) plus the call-site argument inside the same block (`:162-167`). The designs are compatible, not a conflict: a sequencing dependency. Implement this document before the memrev012 procedures of the same file (`tools/compute_plan_dependency_order.py` recommends memrev011 first).
- `Unknowns` UNK-01 (non-blocking): the label keeps the full `MemoryInjectionService.<method>` shape as a literal (the Plan's recorded recommended option); the owner may override later, and no target row depends on the answer.

## Design decisions

- The label is a plain literal in the message string, `MemoryInjectionService._snippet_text`, matching the convention in `scripts/agent/memory/embedding_client.py` (`EmbeddingClient._fetch_embedding ...`, `:97`).
- The multi-line call indent stays: the 68-char redaction message literal exceeds the `rules/coding.md` 88-char limit on a single line at the current indent.

## Alternatives considered

- Dropping the `MemoryInjectionService.` prefix and logging only the method text (UNK-01 alternative); rejected per the Plan's Design — the full shape preserves the operator-facing log convention.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
1. Remove the `log_method_name` parameter from the `_snippet_text` signature (`:125`).
2. Rewrite the docstring (`:126-131`) to state the current rule (bounded content; warning on redaction or truncation) without the caller-preservation rationale (REQ-003).
3. Change the two warning calls (`:136-147`) so each message carries the literal label instead of the `"MemoryInjectionService.%s"` format with `log_method_name`; keep the conditions and the counted values identical (REQ-002).
4. Remove the `"_build_snippets_from_hits"` literal argument from the single call site (`:162-167`) so only the text is passed (REQ-001).

### Method
Private-method edit only: `_snippet_text` has exactly one caller (verified 2026-12-20: `rg -n "_snippet_text" scripts/` shows `:125` and `:162`), so no import, signature, or public-surface change propagates beyond this file and the companion test.

### Details
- Redaction warning becomes `logger.warning("MemoryInjectionService._snippet_text: redacted PII from 1 snippet")`.
- Truncation warning becomes `logger.warning("MemoryInjectionService._snippet_text: truncated snippet from %d chars to %d chars", truncated.original_length, self._policy.max_snippet_length)`.
- No change to `filter_pii`, `truncate_snippet`, `label_as_past_observation`, or the return value.

### Companion test files
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: add the Phase-1 behavior lock in `TestCanonicalInjectionPath` before the code change: T-1 asserts `inspect.signature(MemoryInjectionService._snippet_text).parameters` names exactly `self` and `text`; T-2 uses the `_service` helper (`:428-445`) and `caplog` to assert both warning labels render `MemoryInjectionService._snippet_text` when redaction and truncation fire. The file currently has no `caplog` assertion (verified 2026-12-20).
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`; T-1 stays red until step 1-4 land (the release unit ships both phases together).

## Compatibility considerations

- Operator-facing log text changes only in the trailing method name (from each caller's name to `_snippet_text`); no repository code consumes these strings (verified: no `caplog` or log-text assertions reference the old labels).

## Security considerations

- N/A: log label wording only; the PII redaction and truncation behavior is untouched (REQ-002 keeps it byte-identical in effect).

## Rollback considerations

- N/A: revert the commit (single-commit, single-file change plus its companion test).

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`
2. `uv run pytest tests/agent/memory/ -q`
3. `uv run ruff check scripts/agent/memory/injection.py` and `uv run mypy scripts/agent/memory/injection.py`
4. `uv run python tools/run_validation_gates.py` after staging (AC-5)
5. `diff-cover` reaches `--fail-under=90` on the implementation diff (`rules/toolchain.md` section 7)

## Completion criteria

- `_snippet_text` accepts only `text`; the call site passes only the text; both warnings render the literal `MemoryInjectionService._snippet_text` label with unchanged conditions and counted values; the docstring states the current rule; T-1 and T-2 pass and the memory test set is green.

## Out of Scope

- Redaction, truncation, and budget behavior; `MemorySnippet.source` (memrev012); any memory-package file merge (gated by `ADR-019`); the production deploy handoff (user's decision per the Plan's Phase 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the T-1/T-2 behavior lock in the companion test file (Phase 1) | Completed | 20261220-172123 | 20261220-172219 | Runs before step 2; T-1 is red until step 2 lands T-1/T-2 added to companion test; confirmed red pre-change (signature TypeError) |
| 2 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-172219 | 20261220-173022 | Files: scripts/agent/memory/injection.py, tests/agent/memory/test_memory_injection_security.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-172920 | 20261220-172920 | ruff/mypy(target)/lint-imports 10 KEPT/bandit Pass; gates exit 0; select_cycle_tests escalated to full filtered suite 20200 passed 1 skipped; mypy 20 pre-existing findings in the security test file recorded not fixed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261220-173022 | 20261220-173022 | N/A: no docs/00_index.md task-scope mapping for injection.py; log labels not quoted in docs; Step 6 content checks skipped |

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
- **Requirement ID**: `REQ-001` (single-text signature), `REQ-002` (method-owned labels, unchanged conditions), `REQ-003` (docstring states the current rule)
- **Source issue**: `issues/20261220-114219_memrev011_snippet-text-compat-param.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-121459_memrev011_snippet-text-compat-param.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-162833
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`
