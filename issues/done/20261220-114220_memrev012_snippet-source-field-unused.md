# Resolve MemorySnippet.source and the retired-layer values in its docstring

## Priority
Medium

## Summary
`MemorySnippet` keeps a `source` field that no production code reads, a documented value set that
still names the retired semantic layer, and a `text` comment that names a prefix the current code no
longer produces. Decide whether the field has an owner; if it has none, remove it and align the
docstring, the documentation description, and the test that locks the field set.

## Background
- The review scope is the memory package's remaining backward-compatibility surface. `ADR-019` governs
  small-file merges; `scripts/agent/memory/models.py` is 3978 B, so it is outside the candidate rule
  and this issue changes no file placement.
- `scripts/agent/memory/models.py:112-13` documents `text` as a formatted string "includes prefix like
  \"[Semantic memory]\"" and `source: str = ""` as `"semantic" or "episodic"`. (Explicit in code)
- The label the injection path actually applies is `PAST_OBSERVATION_LABEL = "[Past observation]"`
  (`scripts/agent/memory/snippet_filter.py:79`, applied at `:89`). No memory code produces a
  `[Semantic memory]` prefix. (Explicit in code)
- Production writes `source` only, with the single value `"episodic"` (`scripts/agent/memory/injection.py:203-206`, carried at `:169`). No production reader of `snippet.source` exists. (Confirmed by repository evidence)
- `source` is read only by tests: `tests/agent/memory/test_memory_layer.py:127`,
  `tests/agent/memory/test_memory_injection_security.py:493`, and
  `tests/agent/memory/test_memory_docs_examples.py:129,135`, which asserts the field set is
  `{text, source, score}` and the default is `""`. (Explicit in code)
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:61-63` describes `MemorySnippet` as
  "the formatted text and its score": it documents two fields, not three. (Explicit in code)
- The canonical memory model is Repository Context plus Episodic Memory, so the semantic layer the
  docstring's `"semantic"` value belongs to is a historical record, not live behavior
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md` `SHARED-003`).

## Problem
Three descriptions of the same dataclass disagree: the documentation names two fields, the test locks
three, and the docstring documents a value (`"semantic"`) that no code produces. The field itself has
no consumer, so it is a carried-over name from the retired layer rather than part of the current
contract. A reader choosing a value from the docstring writes one the code never emits, and the
`text` comment tells readers that snippets carry a prefix the redaction module replaced.

## Reason for Change
The memory package is now the canonical episodic layer, so the remaining vocabulary of the removed
layer has no source to describe. Leaving the field and the docstring in place keeps a retired
taxonomy in the live contract, and the test that asserts the field set makes the disagreement hard to
notice because it treats the retired field as documented.

## Implementation Intent
First decide ownership: either `source` is intended as report or display metadata with a defined
consumer, or it is a leftover. In the leftover case, delete the field and update the test that asserts
the field set so the deletion is locked. In the ownership case, give the field a consumer, narrow the
documented value set to the values production produces, and change the `text` comment to name the
label the redaction module owns. Do not invent a new value set.

## Target Files or Areas
- `scripts/agent/memory/models.py` (`MemorySnippet`, `:109-114`)
- `scripts/agent/memory/injection.py` (`:149-172` builds the snippet, `:203-206` supplies the value)
- `scripts/agent/memory/snippet_filter.py` (`PAST_OBSERVATION_LABEL`, `:79`, `:89`) — read only, the owner of the label
- `tests/agent/memory/test_memory_docs_examples.py:125-135` (locks the field set and the default)
- `tests/agent/memory/test_memory_layer.py:127`, `tests/agent/memory/test_memory_injection_security.py:493` (current readers)
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:61-63` (the documented field description)

## Required Changes
- Record the ownership decision for `source` (consumer, or removal) before changing code.
- In the removal case: delete the field, update the test that asserts the field set, and remove the
  value comment.
- In the ownership case: add the consumer that reads it, and narrow the documented domain to the
  values production produces.
- Replace the `[Semantic memory]` prefix example in the `text` comment with the label the redaction
  module owns.
- Keep the documentation description, the docstring, and the test asserting the same field set.

## Constraints
- `MemorySnippet` is a frozen dataclass used by the budget stage (`trim_to_budget`), so the removal
  must not change the fields the budget stage and the reduction ranking read (`text`, `score`).
- `scripts/agent/memory/test_memory_docs_examples.py` treats the field set as documentation-derived;
  after the change it must assert the set the documentation actually states.
- No new value vocabulary: do not reintroduce a `semantic` source value.
- `scripts/agent/memory/models.py` is not an `ADR-019` merge candidate (3978 B, 12 production
  importers), so no merge is proposed here.

## Acceptance Criteria
- The `text` comment names a prefix a memory module actually produces.
- `source` is either removed with its test expectation updated, or it has a production consumer and a
  documented value set that matches what production writes.
- Documentation, docstring, and test agree on the field set.
- `uv run pytest tests/agent/memory/` and the validation gates pass.

## Testing Expectations
- Update the field-set test (`tests/agent/memory/test_memory_docs_examples.py:125-135`) in the same
  change as the field decision; a failing assertion there is the signal that the three descriptions
  still disagree.
- Targeted: `tests/agent/memory/test_memory_injection_security.py` and `tests/agent/memory/test_memory_layer.py` readers must be updated or removed with the field.
- Regression: a test asserting production writes only the documented value, so an undocumented value cannot return.
- Documentation consistency check for the memory data-model page (`tools/check_docs_consistency.py`, memory domain).

## Documentation Impact
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md:61-63` must state the fields the dataclass
carries after the decision. Keep it behavior-level: the snippet's content, its score, and where the
score comes from. Do not add a field-by-field duplication of the dataclass definition.

## Out of Scope
- The `RetrievalMode` vocabulary decision and the mode-typing choice already recorded as an open item
  for this package; this issue changes no enum.
- The label semantics owned by `scripts/agent/memory/snippet_filter.py`.
- Memory package file merges, governed by `ADR-019`'s per-candidate approval gate.
- The `__all__` re-export surface of `scripts/agent/memory/__init__.py`, tracked separately.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs any merge
  decision for this package; this issue requests none.
- If the field-set test is treated as the documentation contract, the documentation decision must land
  before the test is rewritten.

## Unresolved Questions
- Whether `source` is reserved for a future consumer (for example a display or report that names which
  retrieval path produced a snippet). Nothing in the repository states a reservation. (Needs
  confirmation; it decides removal versus narrowing)
- Whether the `[Semantic memory]` example was intended to describe a configurable prefix, since
  `InjectionPolicy.format_prefix_episodic` (`scripts/agent/memory/injection.py:103`) exists while the
  applied label comes from `snippet_filter`. (Needs confirmation)

## AI Implementation Instruction
Do not delete `source` before the ownership decision above is recorded; the field-set test is part of
the contract and must change in the same commit as the field. Change only `MemorySnippet` and its
readers, the `text` comment, and the memory data-model documentation. Do not touch `EpisodicEvent`,
`EpisodicHit`, the redaction module, or the budget stage. Stop and report if the ownership answer is
not available.

## Traceability
- **Workflow phase**: `python-code-review` (memory package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114220
- **Related target files**: `scripts/agent/memory/models.py`, `scripts/agent/memory/injection.py`,
  `scripts/agent/memory/snippet_filter.py`,
  `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_memory_layer.py`,
  `tests/agent/memory/test_memory_injection_security.py`,
  `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
