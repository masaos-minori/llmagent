# Remove the rrf_k default restatement that fails the strict docs content policy check

## Priority
Medium

## Summary
Make the `Governance Docs Consistency` workflow pass again by removing, or rewording, the one default-value restatement that `tools/check_docs_content_policy.py --strict` reports in the RAG query pipeline search-stages document.

## Background
- Operationally observed: the `Governance Docs Consistency` workflow has concluded `failure` on every push to `master` since 2026-12-16T21:35:43Z (14 consecutive runs, the last on commit `fb1815a31`); its last success was 2026-12-15T12:40:22Z. The failing step is `Run docs content policy check (blocking)`, which runs `python tools/check_docs_content_policy.py --strict`.
- Explicit in code: running the same command locally reproduces the failure (`Found 1 warning(s)`, exit 1). The single warning is `21_rag/rag_03_04_query_pipeline-search-stages.md:53: default-value restatement outside a table`.
- Explicit in code: line 53 of that document states that `rrf_k` defaults to a literal value for the rag layer. `git log -S` attributes that sentence to commit `32f0ecd6e` (2026-12-16, `piprev007` phases 5-6), which is the commit before the first failing run. The purpose of that commit was to state the default, its owner, and the required-pass rule; see `plans/done/20261215-094805_piprev007_single-source-rrf-k.md`.
- Strongly implied by code: the detector skips table rows and lines that carry a rationale marker such as "because" (`check_default_value_restatement`), so the sentence can stay if it is restructured.

## Problem
A blocking CI workflow has been red for 14 consecutive pushes because one sentence repeats a default value that `skills/DESIGN.md` "Docs content policy — remove" forbids in prose. Every later push adds one more red run, which hides any new, unrelated failure of the same workflow.

## Reason for Change
The failure is deterministic and has a one-line cause, and each further push extends the red streak. Fixing it restores the workflow's signal.

## Implementation Intent
Rewrite the sentence so the document keeps the facts that `piprev007` wanted to record (who owns the default, that it is configurable, and that values below 1 are rejected) without restating the literal default value in prose. Preferred order from `workflow.md` Documentation cleanup: remove, compress, replace with a source reference. Keep the change to the one sentence.

## Target Files or Areas
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

## Required Changes
- Reword the `rrf_k` bullet in section 5.3 so that `check_default_value_restatement` no longer flags it, for example by naming the owner of the default (`_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`) instead of the literal value.
- Keep the statements that the value is configurable through `cfg.rrf_k` and that values below 1 are rejected at config resolution.

## Constraints
- The text MUST NOT add content forbidden by `skills/DESIGN.md` "Avoid implementation-reference duplication" or "Docs content policy — remove".
- Documentation under `docs/` is written in English.

## Acceptance Criteria
- `uv run python tools/check_docs_content_policy.py --strict` exits 0 with no warning.
- The `Governance Docs Consistency` workflow concludes `success` on the commit that lands the change.
- No other line of the document changes.

## Testing Expectations
Documentation consistency checks only: `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_consistency.py --domain rag`, and `uv run python tools/run_validation_gates.py`. No code behavior changes.

## Documentation Impact
This issue is the documentation change: the `rrf_k` bullet of section 5.3 states its owner and configurability, not the literal default.

## Out of Scope
- Changing `tools/check_docs_content_policy.py` or its detection rules.
- Changing any other document or any `rrf_k` code.
- Making the local gate strict (tracked in issues/20261218-094122_govdocs002_strict-docs-policy-gate.md).

## Dependencies
- Blocks: issues/20261218-094122_govdocs002_strict-docs-policy-gate.md (that issue makes the local gate strict and needs this warning gone first).

## Unresolved Questions
- Needs confirmation: whether the owner of `piprev007` still wants the literal default visible in this document. If so, the owner must choose another form that the detector accepts (a table row or a rationale sentence); this issue assumes the literal value may be dropped.

## AI Implementation Instruction
Edit only the one bullet. Do not touch the detector or other documents. Stop and report if removing the value conflicts with a statement elsewhere in the document.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261218-094121
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`
