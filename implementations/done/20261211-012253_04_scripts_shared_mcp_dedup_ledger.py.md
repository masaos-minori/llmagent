## Goal
- Make `scripts/shared/mcp_dedup_ledger.py` carry no requirement-style identifiers in its comments and docstrings and state the current module-size-gate value, while leaving every ledger operation, terminal write and reconciliation refusal exactly as it is.

## Scope
**Release unit**: N/A: not part of a release unit

- The identifier sweep and the gate-value correction (`REQ-007`, `REQ-008`), and the statement that the change is text-only so the call-state behavior stays pinned by the existing tests (`REQ-005` through `AC-07`).

## Assumptions
- The sweep's dry-run reports 11 removed content lines in this file, all `REQ-` tokens in comments and docstrings, and no change to any string literal.
- The token inside the raised `DedupLeaseConflict` message in the reconciliation path is not a comment or docstring, so the sweep leaves it: removing it would change a caller-visible message, which is a behavior change this row does not make.
- The ledger's recorded import cycle through `scripts/shared/mcp_dedup.py` and its inheritance from `DedupClaim` are unchanged, because no import and no class statement changes.

## Design decisions
- The gate sentence names the size-gate tool's current default and keeps the two facts the sentence carries: this file is the ledger half of the split and `DedupClaim` is the base it inherits. The same gate claim in the claim module's own docstring is a handoff, because that file is read-only here (`REQ-010`).
- The sweep runs instead of a hand edit so the family's cleanup follows one tool rule; the `mcpdl005` token it leaves in the metrics-view comment is recorded as a handoff to the tool's owner (`UNK-01`), not hand-removed.
- Docstring sentences that carry an active constraint — the owner-conditional finalization, the single updated row, the legal-hold exclusion and the "pending rows are never purged here" rule — keep their full text; only the identifier tokens are removed, which is what the dry-run output is reviewed for before applying.

## Alternatives considered
- Leave the identifiers in place: rejected because `REQ-008` names this file as one of the four owned files whose comments and docstrings carry provenance tokens, and a partial family cleanup leaves the reader to infer which rule is current.
- Hand-edit including the token inside the raised message: rejected because that changes an exception message a caller can observe, and the row's declared change is text in comments and docstrings only (`AC-07`).
- Merge the ledger docstring with the claim module's to state the gate once: rejected because the claim module is read-only here and the two files state different facts about their own split.

## Implementation
### Target file
`scripts/shared/mcp_dedup_ledger.py`

### Procedure
- Apply `uv run python tools/sweep_history_comments.py scripts/shared/mcp_dedup_ledger.py` after reviewing its `--dry-run` output; confirm the protected docstring header line is untouched and that each changed line removes only a `REQ-` token while the surrounding constraint sentence stays complete.
- Replace the stale gate value in the module docstring with the size-gate tool's current default, keeping the sentence about the claim base and the connection-ownership statement.
- Leave `record_completed`, `record_failed`, `mark_interrupted`, `reconcile_execution`, `try_acquire_execution` as inherited, the retention purge and its legal-hold skip set, `get_dedup_metrics_view`, the control-API projection and the attempt-history append byte-for-byte unchanged apart from the swept tokens.
- Leave the raised `DedupLeaseConflict` messages, including the one whose text still contains a requirement token, unchanged.

### Method
- Sweep-driven text removal plus one docstring value correction. No executable line, SQL statement or message changes.

### Details
- Terminal-state writes are what the membership pin in the test row reads: the completed, failed and interrupted writes stay the only producers of those three row statuses, so the pin and this file agree without either changing behavior.
- The reconciliation refusals — a live lease cannot be reconciled, and exhausted attempts move the row to the reconciliation path — keep their existing messages and codes, which is what `AC-07` requires the existing pins to keep proving.
- The purge contract keeps its two constraints: pending rows are never purged here, and rows in a configured legal-hold state are excluded so the emitted SQL stays byte-identical when no hold is configured.

## Compatibility considerations
- Consumers of this module are `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_metrics.py` and `scripts/shared/mcp_dedup_rows.py`, plus one test file; none is affected, because no export and no signature changes.
- `tests/shared/test_mcp_dedup.py` and `tests/shared/test_mcp_dedup_concurrency.py` pin terminal immutability, replay unavailability, reconciliation and cross-process behavior; they must pass unchanged (`AC-07`).
- Coverage: this file stays at or above its recorded 0.9167 baseline; a text-only change adds no uncovered line.

## Security considerations
- The ledger is the durability half of the dedup boundary: no terminal write, lease rule or legal-hold skip changes, so the immutability evidence property stays intact.
- Sweeping provenance tokens removes no validation and no refusal; the `assert` the bandit baseline already records in the family stays in the facade module, not here.

## Rollback considerations
- Reverting this file restores the swept tokens and the old gate value; nothing in the Plan's other rows depends on this file's text, so a rollback is independent.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_concurrency.py` — passes; terminal immutability, the reconciliation pins and the cross-process pins are unchanged (`AC-07`).
- `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` — clean; the recorded import cycle and the 10 contracts are unchanged.
- `uv run python tools/check_module_size.py` — no finding for this file.
- `uv run bandit -r scripts/ -c pyproject.toml` — unchanged from the recorded ceiling.

## Completion criteria
- AC-06: the module docstring states the size-gate tool's current value.
- AC-07: the ledger's refusals, terminal writes, reconciliation and purge behave exactly as before, proven by the unchanged pins.

## Out of Scope
- The `mcpdl005` identifier the sweep tool does not remove, recorded as a handoff to the tool's owner (`UNK-01`).
- The same stale gate claim in `scripts/shared/mcp_dedup_claim.py`, which is a read-only file and a handoff (`REQ-010`).
- The requirement token inside the reconciliation error message, which is message text rather than a comment or docstring.
- The membership pins that read the terminal statuses (`tests/shared/test_mcp_dedup.py`, its own row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-035508 | 20261211-035508 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-035508 | 20261211-035508 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-035508 | 20261211-035508 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-035508 | 20261211-035508 |  |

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
- **Requirement ID**: `REQ-007`, `REQ-008`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `scripts/shared/mcp_dedup_ledger.py`
