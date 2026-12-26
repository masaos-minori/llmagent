## Goal
- Mask the Japanese, full-width, and command-line password forms that today are stored in memory, logged, and sent to the embedding server unchanged.

## Priority
High

## Scope
- **In-Scope**: New patterns in the shared masker, positive and negative tests, and the stated limits of masking.
- **Out-of-Scope**: A general secret scanner; purging secrets already stored (the delete operation is the mempoison001 Plan); any change to `scripts/agent/memory/injection.py`, which already masks the query.
- **Dependencies**: N/A: none. The patterns do not depend on the mempoison001 Plan; only removal of already stored values does.

## Background
`docs/23_agent/agent_11_03_memory-module-reference.md` calls masking partial and asks for credential rotation.

## Problem
- Confirmed (reproduced with `mask_secrets` in `scripts/agent/secrets_masker.py`): these forms are returned unchanged: `パスワードは hunter2 です`, `パスワード：hunter2`, `password：hunter2` (full-width colon), `the password is hunter2`, `curl -u admin:hunter2`, `curl --user admin:hunter2`, `curl --password hunter2`, `sshpass -p hunter2`, `mysql -phunter2`, and `DB_PASS=hunter2`. `password=hunter2`, `DB_PASSWORD=hunter2`, and `PGPASSWORD=hunter2` are masked. The PII patterns of `scripts/agent/memory/snippet_filter.py` add nothing for these forms.
- Refuted in part: `scripts/agent/memory/injection.py` does not send the raw query to the embedding server; it sends `mask_secrets(query)`. The remaining exposure is that a secret in one of the unmasked forms still reaches the server, which `config/agent.toml` configures as plain HTTP on the LAN (`memory_embed_url`).

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Extend `SECRET_PATTERNS` with narrowly anchored patterns: full-width separators, a `_PASS` key suffix, Japanese and English password sentences whose value looks like a secret, and command-line credential arguments.

## Requirements
- `REQ-001`: The masker MUST treat full-width `：` and `＝` as key separators for the existing key names and MUST mask `PASS`, `<NAME>_PASS` assignments.
- `REQ-002`: The masker MUST mask the value of a Japanese sentence (パスワード, パスフレーズ, 暗証番号, トークン, シークレット, APIキー, 秘密鍵 followed by は, を, が, or a separator) and of an English `password|passphrase|secret|token|api key is` sentence, only when the value is at least 4 printable ASCII characters and holds a digit or a symbol.
- `REQ-003`: The masker MUST mask credential arguments: `curl`/`wget` `-u` and `--user` passwords, `--password`, `--passwd`, `--token`, `--api-key`, `--secret` values, `sshpass -p`, and the attached `-p` value of `mysql`, `mysqldump`, and `mariadb`.
- `REQ-004`: Ordinary prose and unrelated options MUST stay unchanged: for example `パスワードは忘れました`, `the password is required`, `git push -u origin main`, `docker run -u 1000:1000`, `--password-stdin`, `bypass=true`, and `mkdir -p dir`.
- `REQ-005`: The memory module document MUST state the remaining limits of masking.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Modify `SECRET_PATTERNS` with the new patterns. | Listed forms pass the masker. | REQ-001, REQ-002, REQ-003, REQ-004 | `SECRET_PATTERNS` and `mask_secrets`; reproduction of the unmasked forms (checked in Step 2) | `tests/agent/test_secrets_masker.py` | Verified |
| `tests/agent/test_secrets_masker.py` | Modify: add a positive and a negative test per new pattern, with fake values. | Each pattern needs both. | REQ-001, REQ-002, REQ-003, REQ-004 | Existing masker tests in this file (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the redaction limits bullet. | The stated limits change. | REQ-005 | Bullet starting `Redaction is partial` (checked in Step 3) | N/A: documentation only | Verified |

### Direct route details
- `scripts/agent/secrets_masker.py`: location: `SECRET_PATTERNS` list; method: append the patterns of REQ-001 to REQ-003 after the existing keyed patterns; keep the group-1 prefix convention of `mask_secrets`; anchor every scan so that no pattern is quadratic on long input; validation: uv run pytest tests/agent/test_secrets_masker.py
- `tests/agent/test_secrets_masker.py`: location: new test class; method: parametrize the examples of the Problem section as positive cases and the examples of REQ-004 as negative cases; validation: uv run pytest tests/agent/test_secrets_masker.py
- `docs/23_agent/agent_11_03_memory-module-reference.md`: location: bullet `Redaction is partial`; method: name the forms that still pass: values without a digit or symbol in sentences, short values, other languages, and unknown command options; validation: uv run python tools/run_validation_gates.py

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | `filter_pii` runs the masker before storage. | REQ-001 |
| `scripts/agent/memory/injection.py` | The query is masked before embedding; no change. | REQ-001 |
| `scripts/agent/tool_approval.py` | A consumer whose displayed text changes with new patterns. | REQ-003 |
| `tests/agent/memory/test_snippet_filter.py` | Consumer tests that must still pass. | REQ-004 |
| `tests/agent/test_diagnostic_store_security.py` | Consumer tests that must still pass. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003): Every example in the Problem section is masked.
- `AC-2` (REQ-004): Every negative example of REQ-004 is returned unchanged and the existing masker tests pass.
- `AC-3` (REQ-005): The redaction bullet lists the remaining limits.

## Tests
- REQ-001 to REQ-003: one positive test per new pattern.
- REQ-004: one negative test per new pattern, plus a long-input test that the new patterns finish quickly.
- REQ-005: documentation gates.

## Documentation Impact
The memory module reference states the redaction limits (REQ-005).

## Assumptions
- All values in tests are fake.
- A false negative on an all-letter password in a sentence is preferred to masking ordinary prose (Issue Constraints).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None open. Decision taken: sentence patterns require a digit or a symbol in the value. | N/A: decided | N/A: decided | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Modify | Medium: shared by logging, tool output, approval display, and persistence | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_secrets_masker.py` | Modify | Low: tests | N/A | N/A | not applicable (not deployed) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: prose only | N/A | N/A | not applicable (not deployed) |

## Design
Path A: three files, no interface change. Consumer scan: `mask_secrets` is imported by logging, lifecycle, tool output, approval, persistence, and memory modules; all receive the new patterns, which is intended. Module size: 4166 B, not affected. New patterns follow the existing bounded-lookbehind style to avoid quadratic scans.

## Implementation steps
1. **Phase 1: Add patterns with tests**
   - [ ] Add the patterns (REQ-001, REQ-002, REQ-003; `scripts/agent/secrets_masker.py`)
   - [ ] Add positive and negative tests (REQ-004; `tests/agent/test_secrets_masker.py`)
2. **Phase 2: State the limits**
   - [ ] Update the redaction bullet (REQ-005; `docs/23_agent/agent_11_03_memory-module-reference.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Unit | `uv run pytest tests/agent/test_secrets_masker.py` | All pass | Passed within the 1524-test baseline run at 20d0bf433 |
| Consumers | Unit | `uv run pytest tests/agent/memory/test_snippet_filter.py tests/agent/test_diagnostic_store_security.py tests/agent/test_retry_helper.py` | No new failure | Not run at plan time for the two tests outside the baseline run |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: A pattern masks ordinary prose or a harmless option in tool output. → **Mitigation**: Anchor on command names and require a digit or symbol; negative tests.
- **Risk**: A new pattern is quadratic on long input. → **Mitigation**: Keep anchored prefixes and add a long-input test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add patterns with tests | Completed | 20261226-172601 | 20261226-172601 | Files: scripts/agent/secrets_masker.py, tests/agent/test_secrets_masker.py, docs/23_agent/agent_11_03_memory-module-reference.md. Cycle suite 21078 passed; coverage run at end of batch. |
| 2 | State the limits | Completed | 20261226-172601 | 20261226-172601 | Files: scripts/agent/secrets_masker.py, tests/agent/test_secrets_masker.py, docs/23_agent/agent_11_03_memory-module-reference.md. Cycle suite 21078 passed; coverage run at end of batch. |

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
- **Source issue**: issues/20261226-152534_memmask001_memory-secret-masking.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160103
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/secrets_masker.py`, `tests/agent/test_secrets_masker.py`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem, first item | `scripts/agent/secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item; Constraints | `scripts/agent/secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Derived from confirmed evidence |
| REQ-003 | Problem, first item | `scripts/agent/secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `scripts/agent/secrets_masker.py` | 1 | AC-2 | `tests/agent/test_secrets_masker.py` | Explicit in issue |
| REQ-001 | Problem, first item | `tests/agent/test_secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-002 | Problem, first item; Constraints | `tests/agent/test_secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Derived from confirmed evidence |
| REQ-003 | Problem, first item | `tests/agent/test_secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `tests/agent/test_secrets_masker.py` | 1 | AC-2 | `tests/agent/test_secrets_masker.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_03_memory-module-reference.md` | 2 | AC-3 | Documentation gates | Explicit in issue |
