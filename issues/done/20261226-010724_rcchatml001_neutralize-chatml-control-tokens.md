# Neutralize ChatML control tokens in Repository Context

## Priority
Medium

## Summary
Repository file content can carry `<|im_start|>` style control tokens into a reference block unchanged.

## Background
`issues/done/20261225-235850_rcmark001_neutralize-the-repository-context.md` neutralized the block markers and left ChatML-style tags as `Needs confirmation`.

## Problem
`Explicit in code`: the comment in `framing.py` says a role tag or ChatML-style control tag becomes `[tag]` so content cannot form a role marker, but `_ROLE_TAG_RE` matches only a role name between the angle brackets.

Reproduced on 2026-12-26: `_neutralize()` rewrites `<|system|>` but returns `<|im_start|>system`, `<|im_end|>`, and `<|start_header_id|>system<|end_header_id|>` unchanged.

`Strongly implied`, not verified: the Agent renders prompts through the server chat template, and llama.cpp parses special tokens in the rendered prompt, so such text can become a real turn boundary.

## Reason for Change
A repository file could open a new system turn, which is stronger than any textual lookalike.

## Implementation Intent
Treat every `<|...|>` token as untrusted text in content and header fields, in the framing module.

## Target Files or Areas
- `scripts/agent/repository_context/framing.py`
- `tests/agent/repository_context/test_framing.py`

## Required Changes
- Add failing tests first.
- Neutralize any `<|name|>` token, not only role names.

## Constraints
Text without such a token stays unchanged. The two boundary marker literals stay unchanged.

## Acceptance Criteria
- No `<|...|>` token survives in a framed block.

## Testing Expectations
`uv run pytest tests/agent/repository_context`, ruff, mypy.

## Documentation Impact
N/A: the module comment already states the intended guarantee.

## Out of Scope
Zero-width or look-alike normalization (documented as not normalized for RAG context); tool results and other content paths.

## Dependencies
N/A: none

## Unresolved Questions
`Needs confirmation`: the control-token family of the deployed model (for example non-`<|...|>` forms such as `<start_of_turn>`).

## AI Implementation Instruction
Keep `frame` the only public entry point.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010724
- **Related target files**: `scripts/agent/repository_context/framing.py`, `tests/agent/repository_context/test_framing.py`
