# Stop restating the summary length rule in the memory DTO module and fix its stale justification

## Priority
Medium

## Summary
`scripts/agent/memory/models.py` defines `SUMMARY_MAX_CHARS` as a second copy of the extraction
module's summary default, and its comment justifies the duplication by a module that no longer carries
the rule. Make one module the owner of each length rule, and remove the justification that cannot be
satisfied. The content rule is already a single definition through the shared defaults module, so this
issue changes only the summary rule and the comment.

## Background
- `scripts/agent/memory/models.py:14-18` states that the length rules "are restated here because the
  canonical path must not import from the legacy `types.py`". `SUMMARY_MAX_CHARS = 120` follows at
  `:19`, and `CONTENT_MAX_CHARS = MEMORY_MAX_CONTENT_CHARS` at `:20`. (Explicit in code)
- `scripts/shared/memory_defaults.py:10` defines `MEMORY_MAX_CONTENT_CHARS = 500` as the single
  definition of the stored content limit, and the module docstring states that the config dataclass, the
  section builder, and the memory package all import it. `models.py:11` imports it. So the content rule
  already has one owner; the comment describes it as a restatement. (Explicit in code)
- `scripts/agent/memory/types.py` holds `EmbeddingErrorKind` and `EmbeddingResult` only
  (`:12-29`): no length constant exists there, so the justification names a module that cannot be the
  source of the rule. The memory package is the episodic layer; the semantic layer the comment's
  wording belongs to is a historical record (`SHARED-003` in
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md`). (Confirmed by repository
  evidence)
- `scripts/agent/memory/extract.py:165` defines `_make_summary(content: str, max_chars: int = 120)` and
  calls it at `:225` with the default, not with `SUMMARY_MAX_CHARS`. Two definitions of the same rule
  agree by coincidence, and no test ties them: `tests/agent/memory/test_memory_docs_examples.py:103`
  asserts the truncation length against `SUMMARY_MAX_CHARS` only. (Explicit in code)
- `tests/agent/test_config_dataclasses.py:491-501` asserts `CONTENT_MAX_CHARS == cfg.memory_max_content_chars`, so the content rule is already a locked contract. (Explicit in code)
- `ADR-019` candidate rule: `scripts/agent/memory/models.py` is 3978 B with fan-in 12 at HEAD
  `65db5dd16` (`tools/scan_import_graph.py`), so it is outside the 2 KB candidate rule and no merge is
  proposed here. (Confirmed by repository evidence)

## Problem
The summary length rule has two owners, and the only reason recorded for the second one refers to a
module that no longer contains the rule. The values match today, but nothing prevents them from
diverging: changing the extraction default does not change the DTO limit, and the DTO enforcement at
`models.py:80-81` silently truncates a summary the extraction step produced at a different bound. The
comment also mis-describes the content rule as a restatement when it is an import of the single
definition.

## Reason for Change
The project keeps one definition per memory default in `scripts/shared/memory_defaults.py`, and the
import-layer contract in `skills/DESIGN.md` is the reason the memory package does not import from the
config layer. A duplicated numeric literal with a justification that no longer applies is the kind of
surface that survives after the thing it protected is removed, and it is what makes the ownership of the
summary rule ambiguous.

## Implementation Intent
Choose the owner of the summary length rule and make the other side read it: either the extraction
module keeps its own rule and the DTO reads it, or the rule moves to the shared defaults module next to
the content limit and both read it. The second option matches the existing single-definition pattern
for memory defaults and keeps the config layer independent of the memory package. Remove the comment's
legacy-module justification and state only the current rule. Do not add a new module.

## Target Files or Areas
- `scripts/agent/memory/models.py` (`:14-21` constants and comment, `:78-83` enforcement)
- `scripts/agent/memory/extract.py` (`:165-170` summary rule, `:225` call site, `:290` content bound)
- `scripts/shared/memory_defaults.py` (`:10` the existing single definition, and the summary rule if the
  ownership moves there)
- `tests/agent/memory/test_memory_docs_examples.py:100-105`, `tests/agent/test_config_dataclasses.py:491-501`

## Required Changes
- Record which module owns the summary length rule.
- Replace the duplicated literal with a single definition read by both the DTO enforcement and the
  extraction call.
- Remove the legacy-module justification from the comment and describe only the current rule.
- Add the assertion that ties the extraction path and the DTO enforcement to the same value, so the two
  cannot diverge again.

## Constraints
- `scripts/shared/memory_defaults.py` must keep importing nothing; do not add a dependency to it.
- `CONTENT_MAX_CHARS` is the schema limit and the configured bound cannot exceed it
  (`scripts/shared/memory_defaults.py:9`); changing its value or its test is out of scope.
- Truncation behavior on construction (`models.py:80-81`) must not change: the same lengths must be
  enforced for the same fields.
- `ADR-019` merges are out of scope for this file (3978 B, fan-in 12).
- The import-layer contract in `skills/DESIGN.md` must stay at 10 kept contracts, 0 broken.

## Acceptance Criteria
- One definition of the summary length rule exists in `scripts/`, and both consumers read it.
- No comment in `scripts/agent/memory/models.py` names a module that does not carry the rule.
- A test asserts that the extraction summary and the DTO enforcement use the same value.
- `uv run pytest tests/agent/memory/ tests/agent/test_config_dataclasses.py` and the validation gates
  pass.

## Testing Expectations
- Update `tests/agent/memory/test_memory_docs_examples.py:100-105` to assert against the single
  definition rather than a literal.
- New contract test: the extraction default and the DTO enforcement resolve to the same value, so the
  coincidence cannot become a divergence.
- Keep `tests/agent/test_config_dataclasses.py:491-501` green; no change expected there.

## Documentation Impact
Documentation must not restate the numeric constants; the memory data-model page states behavior
(summaries and content are bounded) and is the place to keep that statement. If the ownership moves to
`scripts/shared/memory_defaults.py`, the shared-defaults page or the module docstring must name the new
entry as the single definition. No other documentation change is required.

## Out of Scope
- The `MemorySnippet.source` field and its value set, tracked separately.
- The package `__all__` re-export surface, tracked separately.
- Any merge in the memory package under `ADR-019`.
- The content-limit value and the configured-bound relationship.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs any merge
  decision for this package; this issue requests none.
- `skills/DESIGN.md` import-layer contract, which is why the memory package cannot import the config
  layer.

## Unresolved Questions
- Whether the summary length is a memory default (shared) or an extraction rule (module-local). The
  current documentation calls it both. (Needs confirmation; it decides which module owns it)

## AI Implementation Instruction
Change only the summary-rule definition, its two consumers, the stale comment, and the tests that lock
the values. Do not change the content limit, do not move any file, and do not add a dependency to
`scripts/shared/memory_defaults.py`. Run the memory suite, the config dataclass test, `uv run lint-imports`,
and the validation gates.

## Traceability
- **Workflow phase**: `python-code-review` (memory package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114223
- **Related target files**: `scripts/agent/memory/models.py`, `scripts/agent/memory/extract.py`,
  `scripts/shared/memory_defaults.py`, `tests/agent/memory/test_memory_docs_examples.py`,
  `tests/agent/test_config_dataclasses.py`
