# Remove the caller-name parameter kept on MemoryInjectionService._snippet_text for log compatibility

## Priority
Medium

## Summary
`MemoryInjectionService._snippet_text` still takes a `log_method_name` argument whose only purpose
is to reproduce the warning text one of its former callers emitted. With a single remaining caller,
the argument carries no information: the label is always that caller's own name. Remove the
parameter, render the warning label from the method itself, and keep the redaction and truncation
warning behavior unchanged apart from the label.

## Background
- The review scope is the memory package's remaining backward-compatibility surface. `ADR-019` governs
  small-file merge candidates; `scripts/agent/memory/injection.py` is 8105 B, so it is outside the
  candidate rule and this issue changes no file placement.
- `scripts/agent/memory/injection.py:125` defines
  `_snippet_text(self, text: str, log_method_name: str)`. Its docstring (`:126-131`) states that
  `log_method_name` is embedded in warning logs to preserve the exact message text previously emitted
  by each of this method's two callers. (Explicit in code)
- The only caller is `_build_snippets_from_hits` (`:149-172`), which passes the literal
  `"_build_snippets_from_hits"` at `:166`. No other production or test caller exists. (Confirmed by
  repository evidence)
- The two warnings (`:136-141`, `:142-147`) format `MemoryInjectionService.%s` with the passed value,
  so the rendered label is always the same string as the caller name.
- No test asserts these warning strings; the only `caplog` assertions in `tests/agent/memory/` cover
  other memory log lines (`tests/agent/memory/test_memory_layer.py:744-764`, `:887-897`). No
  documentation quotes them. (Confirmed by repository evidence)

## Problem
The parameter is a compatibility artifact: it exists only to keep an obsolete message text stable.
Because the surviving caller passes its own name as a string literal, the value cannot differ from
what the method could derive from itself, so the argument is pure noise in the call site and in the
method signature, and the docstring documents intent that no longer has a second subject.

## Reason for Change
The compatibility reason the docstring records has expired: the second caller is gone, so the only
thing the parameter preserves is a label that already matches the caller name. Keeping it means every
future caller must invent and pass a log label, and the "preserve the previous message" justification
stays in the code as a rule with no live case.

## Implementation Intent
Drop `log_method_name` from `_snippet_text` and emit the warning label from the method that performs
the redaction and size rule, so the message reads `MemoryInjectionService.<owner>: ...` without a
passed-in string. The redaction rule (`filter_pii`), the size rule (`truncate_snippet`), the policy
field `max_snippet_length`, and the warning conditions stay unchanged. This is a signature change on a
private method with one caller, so no public contract is affected.

## Target Files or Areas
- `scripts/agent/memory/injection.py` (`_snippet_text`, `:125-153`, and its caller at `:162-167`)
- `tests/agent/memory/` coverage of the redaction and truncation warnings (the warning path is
  exercised by `tests/agent/memory/test_memory_injection_security.py`; no test pins the label text)

## Required Changes
- Remove the `log_method_name` parameter from `_snippet_text` and update the single call site to pass
  only the text.
- Render the two warning labels without a passed-in name, using the label the method owns.
- Update the docstring so it states the current rule (bounded content, warning on redaction or
  truncation) instead of the historical caller-preservation reason.
- Add or adjust a test that asserts the warning label is produced by the method itself, so the passed
  label cannot return.

## Constraints
- The warning conditions and the counted values in the messages must not change: the messages still
  report one redacted snippet and the before/after lengths on truncation.
- Log output is an operator-facing surface; the label change is the only intended difference, and the
  issue must state that in the commit so a log-format consumer is not surprised.
- Do not move `InjectionPolicy` fields or the redaction/size rules into another module; those are
  owned by `scripts/agent/memory/snippet_filter.py` and the policy dataclass.
- `scripts/agent/memory/injection.py` is not an `ADR-019` merge candidate (8105 B, above the 2 KB
  limit), so no merge is proposed here.

## Acceptance Criteria
- `_snippet_text` has no `log_method_name` parameter and the call site passes only the text.
- Both warnings still fire on redaction and on truncation with the same counted values.
- A test locks the label source, so the removed parameter does not return.
- The memory test suite and the validation gates pass unchanged otherwise.

## Testing Expectations
- Targeted test: the redaction and truncation warning path (`tests/agent/memory/test_memory_injection_security.py`), extended with an assertion on the label the method renders.
- Regression: the label must not come from a caller-passed string, verified by the new assertion.
- Full memory suite `tests/agent/memory/` stays green; no new lint or type-check findings in `scripts/agent/memory/injection.py`.

## Documentation Impact
No documentation change is required: no document quotes these warning strings, and the module docstring
of `scripts/agent/memory/injection.py` already describes the redaction and size rules rather than the
caller history. The issue only removes a stale docstring rationale from the source.

## Out of Scope
- Any change to the redaction, truncation, or budget behavior.
- `MemorySnippet.source` and the snippet label text, tracked separately.
- File merges in the memory package, governed by `ADR-019`'s per-candidate approval gate.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) is the governing policy
  for any merge decision touching this package; this issue does not request one.

## Unresolved Questions
- Whether the label must keep the `MemoryInjectionService.<method>` shape for existing log consumers,
  or whether the method name can be dropped entirely. (Needs confirmation; the implementation choice
  depends on the answer)

## AI Implementation Instruction
Change only `_snippet_text` and its single caller. Keep the warning conditions and counted values
identical; remove the parameter and the historical rationale from the docstring. Add the label-source
assertion before removing the parameter so the behavior is locked first. Do not touch the policy
dataclass, the redaction module, or any other memory module.

## Traceability
- **Workflow phase**: `python-code-review` (memory package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114219
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/`
