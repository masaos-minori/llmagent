# Mask common secret forms before memory is stored or embedded

## Priority
High

## Summary
Common password forms pass the masker and are persisted, and no operation deletes them.

## Background
`docs/23_agent/agent_11_03_memory-module-reference.md` calls masking partial and asks for credential rotation.

## Problem
- Confirmed (reproduced with `mask_secrets` in `scripts/agent/secrets_masker.py`): these forms are returned unchanged: `パスワードは hunter2 です`, `パスワード：hunter2`, `password：hunter2` (full-width colon), `the password is hunter2`, `curl -u admin:hunter2`, `curl --user admin:hunter2`, `curl --password hunter2`, `sshpass -p hunter2`, `mysql -phunter2`, and `DB_PASS=hunter2`. `password=hunter2`, `DB_PASSWORD=hunter2`, and `PGPASSWORD=hunter2` are masked. The PII patterns of `scripts/agent/memory/snippet_filter.py` add nothing for these forms.
- Refuted in part: `scripts/agent/memory/injection.py` does not send the raw query to the embedding server; it sends `mask_secrets(query)`. The remaining exposure is that a secret in one of the unmasked forms still reaches the server, which `config/agent.toml` configures as plain HTTP on the LAN (`memory_embed_url`).

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Extend the shared patterns for Japanese wording, full-width punctuation, and command-line credential arguments. `injection.py` already masks the query and needs no change.

## Target Files or Areas
- `scripts/agent/secrets_masker.py`

## Required Changes
- Add the missing patterns.
- Cover each with a positive and a negative test.

## Constraints
Avoid masking ordinary prose. Test values must be fake.

## Acceptance Criteria
- Each example in Problem is masked.
- Existing masker tests pass.

## Testing Expectations
Unit tests.

## Documentation Impact
State the remaining limits of masking in agent_11_03.

## Out of Scope
A general secret scanner.

## Dependencies
issues/20261226-152535_mempoison001_memory-poisoning-removal.md provides the purge operation; independent for the patterns.

## Unresolved Questions
- Removing already stored secrets depends on the purge operation.

## AI Implementation Instruction
Re-verify each claim in Problem against current source before changing anything. Keep the change within the responsibility named here, add a regression test for each fixed behavior, and stop and report when a design decision in Unresolved Questions is not settled.

## Verification Results
Verified on 2026-12-26 at commit 20d0bf433.
- The masking gaps hold and are wider than first filed.
- The `injection.py` claim is corrected: the query is masked.
- `mask_secrets` is shared by logging, tool output, approval display, and persistence paths, so a new pattern changes all of them.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152534
- **Related target files**: `scripts/agent/secrets_masker.py`, `scripts/agent/memory/injection.py`
