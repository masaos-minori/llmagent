## Goal
- Remove the caller-name parameter from `MemoryInjectionService._snippet_text` so each warning renders its own label, while the redaction rule, the size rule, the warning conditions, and the counted values stay unchanged.

## Priority
Medium

## Scope
- **In-Scope**: the signature of `MemoryInjectionService._snippet_text`, its single call site, the two warning labels, the method docstring, and one new test that locks the label source.
- **Out-of-Scope**: redaction, truncation, and budget behavior; `MemorySnippet.source` and the snippet label text, tracked by a separate memory review finding; any file merge in the memory package, which is gated by `ADR-019`'s per-candidate approval.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs merge decisions for this package; this Plan requests none. N/A: no ordering dependency on another Plan or Issue.

## Background
- `scripts/agent/memory/injection.py:125` defines `_snippet_text(self, text: str, log_method_name: str)`. Its docstring states that `log_method_name` is embedded in warning logs to preserve the exact message text previously emitted by each of this method's two callers (checked in Step 2).
- The single remaining caller is `MemoryInjectionService._build_snippets_from_hits` (`scripts/agent/memory/injection.py:149-172`), which passes the literal `"_build_snippets_from_hits"` at `:166`. `rg "_snippet_text" scripts/ tests/ tools/` at HEAD `7a1e0d968` finds no other caller (checked in Step 2).
- `scripts/agent/memory/injection.py` is 8105 B, so it is outside `ADR-019`'s 2 KB candidate rule and this Plan changes no file placement.

## Problem
The parameter preserves a message text whose second subject no longer exists. Because the surviving caller passes its own name as a string literal, the value can never differ from the label the method owns, so the argument is noise in the signature and in the call site, and the docstring documents a historical reason with no live case.

Correction to the Issue's claim: the Issue states that the warning path is exercised by `tests/agent/memory/test_memory_injection_security.py`. Verified false at HEAD `7a1e0d968`: that file calls `filter_pii` and `truncate_snippet` directly (`:34-128`) and contains no `caplog` assertion, so no test exercises the warning path of `_snippet_text` at all. The label test is therefore new coverage, not an adjustment of existing coverage.

## Reason for Change
The compatibility reason recorded in the docstring has expired. Keeping the parameter means every future caller must invent and pass a log label, and the "preserve the previous message" justification stays in the source as a rule with no case. `rules/coding.md` Deprecation policy removes such surface the next time a Plan touches the file, which this Plan is.

## Implementation Intent
Drop the parameter, write each warning label as a literal owned by the method, and replace the docstring's historical rationale with the current rule. Lock the behavior with a test before removing the parameter, so the caller-passed label cannot return.

## Requirements
- `REQ-001`: `_snippet_text` takes only `text`; the single call site passes only the text.
- `REQ-002`: both warnings render their label from the method that performs the redaction and size rule, and the warning conditions and counted values stay identical (one redacted snippet; before/after lengths on truncation).
- `REQ-003`: the docstring states the current rule (bounded content, warning on redaction or truncation) and no longer states the caller-preservation rationale.
- `REQ-004`: a test locks the label source, so a caller-passed label string cannot return.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Add the label-source test before the parameter is removed, using the `TestCanonicalInjectionPath._service` helper and `caplog`. | `REQ-004` | `tests/agent/memory/test_memory_injection_security.py:428-445` builds `MemoryInjectionService` with a controlled retriever; the file has no `caplog` assertion (checked in Step 3). | itself | Verified |
| `scripts/agent/memory/injection.py` | Modify | Remove `log_method_name` from `_snippet_text`, update the single call site, render both labels as literals owned by the method, and rewrite the docstring. | `REQ-001`, `REQ-002`, `REQ-003` | `scripts/agent/memory/injection.py:125` signature, `:126-131` docstring, `:136-147` warnings, `:162-167` single call site passing the literal, 8105 B (checked in Step 2/3). | `tests/agent/memory/test_memory_injection_security.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | Owns `filter_pii` and `truncate_snippet`; `REQ-002` must not change their behavior. | `scripts/agent/memory/injection.py`, `REQ-002` |
| `rules/coding.md` | 88-char line limit and English log output bound the label rewrite. | `scripts/agent/memory/injection.py`, `REQ-002` |
| `tests/agent/memory/test_memory_layer.py` | Confirms that the existing `caplog` assertions cover other memory log lines, not these warnings (`:744-764`, `:887-897`). | `tests/agent/memory/test_memory_injection_security.py`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg "log_method_name" scripts/ tests/` is empty and the call site passes only the text.
- `AC-2` (`REQ-002`): both warnings still fire on redaction and on truncation with the same counted values, and the rendered label is the method's own name.
- `AC-3` (`REQ-003`): the docstring contains no caller-preservation statement.
- `AC-4` (`REQ-004`): the new test asserts the label source and the parameter shape, and passes.
- `AC-5` (`REQ-001`..`REQ-004`): `tests/agent/memory/` and `uv run python tools/run_validation_gates.py` pass with no new ruff or mypy findings in `scripts/agent/memory/injection.py`.

## Tests
- `T-1` (`REQ-004`): unit test in `tests/agent/memory/test_memory_injection_security.py` asserting `inspect.signature(MemoryInjectionService._snippet_text)` accepts only `self` and `text`, and that `caplog` shows both warnings labeled `MemoryInjectionService._snippet_text` with the counted values.
- `T-2` (`REQ-002`): the redaction and truncation conditions are exercised in the same test through the service's policy, so the warning path is covered rather than the `snippet_filter` functions alone.
- `T-3` (`AC-5`): regression run of `tests/agent/memory/` plus the validation gates.

## Documentation Impact
No `docs/*.md` update is required: no document quotes these warning strings (`rg "redacted PII|truncated snippet" docs/ tests/ tools/ config/` at HEAD `7a1e0d968` finds only the source lines) (checked in Step 2). The module docstring of `scripts/agent/memory/injection.py` already describes the redaction and size rules rather than the caller history.

## Assumptions
- No log-format consumer parses the memory warning labels; `rg` over `docs/`, `tests/`, `tools/`, and `config/` found no citation of these messages at HEAD `7a1e0d968`.
- `tests/agent/memory/test_memory_injection_security.py` may use `caplog` with the existing helper without new fixtures.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the label must keep the `MemoryInjectionService.<method>` shape for existing operator log tooling, or whether the method name can be dropped entirely. | No repository evidence of a log consumer; the decision is an owner preference for the operator-facing surface. | Recommended option recorded in Design: keep the full shape as a literal. Owner confirms or overrides; the change is text-only, so no target row depends on the answer. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/injection.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Path A classification: 2 target files, no public or runtime-facing interface change (`_snippet_text` is private with one internal caller), no schema change.
- Validation quality baseline at HEAD `7a1e0d968`: `radon cc scripts/agent/memory/injection.py -s` reports `MemoryInjectionService._snippet_text` at complexity A (4); `vulture scripts/agent/memory/injection.py --min-confidence 80` reports no findings; `bandit -r scripts/agent/memory/injection.py -c pyproject.toml` reports 0 issues. `diff-cover` has no changed `scripts/` lines to measure at HEAD, so the Plan's implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.
- Label rendering: write the label as a plain literal in the message, `MemoryInjectionService._snippet_text`, matching the convention already used by `scripts/agent/memory/embedding_client.py` (`EmbeddingClient._fetch_embedding ...`, `:97`). The redaction message literal is 68 chars and fits `rules/coding.md`'s 88-char limit at the existing multi-line call indent; a single-line call would exceed it, so the multi-line form stays.
- The behavior lock uses `inspect.signature` on the method, so the removed parameter cannot return without a test failure.

## Implementation steps
1. **Phase 1: Behavior lock**
   - [ ] Add `T-1` and `T-2` to `tests/agent/memory/test_memory_injection_security.py` asserting the parameter shape and the label source (`REQ-004`; `tests/agent/memory/test_memory_injection_security.py`).
2. **Phase 2: Core change**
   - [ ] Remove `log_method_name` from `_snippet_text` and update the single call site (`REQ-001`; `scripts/agent/memory/injection.py`).
   - [ ] Render both warning labels as literals owned by the method, keeping the conditions and counted values identical (`REQ-002`; `scripts/agent/memory/injection.py`).
   - [ ] Rewrite the docstring to state the current rule (`REQ-003`; `scripts/agent/memory/injection.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted test, `tests/agent/memory/`, ruff, mypy, and `uv run python tools/run_validation_gates.py` (`AC-5`; `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/memory/injection.py` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-5`; `scripts/agent/memory/injection.py`).

### Release units
**Unit**: behavior lock and change | **Phases**: 1, 2 | **Reason**: the `inspect.signature` assertion added in Phase 1 fails until Phase 2 removes the parameter, so Phase 1 alone leaves the suite red and cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/memory/test_memory_injection_security.py` | Unit, `caplog` plus signature assertion | `uv run pytest tests/agent/memory/test_memory_injection_security.py -k label` | Both warnings render `MemoryInjectionService._snippet_text`; signature has only `self` and `text`. |
| `scripts/agent/memory/injection.py` | Regression, memory package suite | `uv run pytest tests/agent/memory/` | Suite green; warning conditions and counted values unchanged. |
| `scripts/agent/memory/injection.py` | Static checks | `uv run ruff check scripts/agent/memory/injection.py`, `uv run mypy --no-namespace-packages scripts/` | No new findings. |
| `scripts/agent/memory/injection.py` | Diff-scoped coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | New test covers the changed label lines; reaches 90%. |

## Risks
- **Risk**: the warning text changes, which an operator log tool could match on → **Mitigation**: keep the `MemoryInjectionService.<method>` shape and the counted values; only the source of the label changes, and the commit message states it.
- **Risk**: no existing test covers the warning path, so a change to the conditions could pass unnoticed → **Mitigation**: `T-2` exercises the redaction and truncation branches through the service policy, not only through `scripts/agent/memory/snippet_filter.py`.
- **Risk**: the label literal drifts out of sync with the method name if the method is renamed → **Mitigation**: the same test asserts the label text, so a rename must update both.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the label-source and signature test (`REQ-004`) | Completed | — | 20261220-173048 | `tests/agent/memory/test_memory_injection_security.py` |
| 2 | Remove the parameter, render the labels as literals, rewrite the docstring (`REQ-001`, `REQ-002`, `REQ-003`) | Completed | — | 20261220-173048 | `scripts/agent/memory/injection.py` |
| 3 | Run targeted, package, static, and coverage checks; hand off deploy (`AC-5`) | Pending | — | — | `scripts/agent/memory/injection.py` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-162833_2_scripts_agent_memory_injection.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114219_memrev011_snippet-text-compat-param.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-121459
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem and Required Changes; `scripts/agent/memory/injection.py:125`, `:162-167` (checked in Step 2) | `scripts/agent/memory/injection.py` | Phase 2 | AC-1 | T-1 | Confirmed by repository evidence |
| REQ-002 | Constraints; `scripts/agent/memory/injection.py:136-147` (checked in Step 2) | `scripts/agent/memory/injection.py` | Phase 2 | AC-2 | T-2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/memory/injection.py:126-131` (checked in Step 2) | `scripts/agent/memory/injection.py` | Phase 2 | AC-3 | T-1 | Confirmed by repository evidence |
| REQ-004 | Required Changes and Testing Expectations; no `caplog` assertion found in `tests/agent/memory/test_memory_injection_security.py` (checked in Step 3) | `tests/agent/memory/test_memory_injection_security.py` | Phase 1 | AC-4 | T-1, T-2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-162833 -->
