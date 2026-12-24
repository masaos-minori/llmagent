# Redact common credential formats before storing memories

## Priority
High

## Summary
Memory persistence must not store credentials, and must not destroy harmless identifiers.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the memory filter has one generic key pattern requiring 40 or more characters of base64 alphabet (`scripts/agent/memory/snippet_filter.py:25`).
- `Verified by test` (direct call): a GitHub `ghp_` token, an `sk-ant-` key, a `password=` assignment, and an `AKIA` key id are not redacted; a 40-character commit SHA is redacted.

## Problem
Secrets are written to the database, sent to the embedding endpoint, and injected into later prompts.

## Reason for Change
This is a security exposure that persists beyond the session.

## Implementation Intent
Use one shared credential-masking rule set for memory persistence and tune the generic entropy pattern.

## Target Files or Areas
- `scripts/agent/memory/snippet_filter.py`
- `scripts/agent/memory/extract.py`
- `scripts/agent/secrets_masker.py`

## Required Changes
- Cover prefixed tokens, key assignments, and bearer tokens.
- Exclude plain commit hashes and paths from redaction.
- Decide how already stored rows are cleaned.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- The listed credential samples are redacted before persistence and embedding.
- A commit SHA and a long file path are preserved.

## Testing Expectations
Table-driven tests with synthetic credential samples only; never real secrets.

## Documentation Impact
Document what is redacted and what is not guaranteed.

## Out of Scope
Encryption of the database.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.

## Unresolved Questions
Needs confirmation: what `secrets_masker.py` already covers, and whether stored content needs a one-off scrub.

## AI Implementation Instruction
Use synthetic samples. Do not print database content.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211821
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/secrets_masker.py`
