## Goal
Reformat the existing reason of the `# type: ignore[attr-defined]` site into the accepted em-dash form (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- Comment-only edit of one line.

## Assumptions
- Evidence checked at HEAD `9d31185f6` (checked with `rg` and Read). The empty-allowlist command is `uv run python tools/check_suppression_justification.py --allowlist <empty file>`; create the empty file under the scratchpad directory, not under `/tmp/opencode`.
- The other sites of the six `scripts/` entries have no verifiable reason and stay allowlisted (Plan Design item 8).

## Design decisions
- The reason already exists in the comment (`self._tkn is object; sudachipy loaded lazily`); only its form changes. `_ensure_loaded()` loads the tokenizer lazily (read at the implementation HEAD).

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`scripts/rag/repository.py`

### Procedure
1. Re-run the empty-allowlist command and confirm the one finding (line 58 at plan time).
2. Replace the trailing `  # self._tkn is object; sudachipy loaded lazily` with `  # — self._tkn is typed object; sudachipy is loaded lazily` (the second `#` is required by mypy).
3. Re-run the command and confirm no finding for this file.

### Method
Edit tool on the one line.

### Details
- Result: `# type: ignore[attr-defined]  # — self._tkn is typed object; sudachipy is loaded lazily`. The form with the em-dash directly after `]` is rejected by mypy (`Invalid "type: ignore" comment`); the repository convention is a second `#` before the em-dash (for example `tests/eventbus/test_eventbus_config.py:911`).

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Empty-allowlist run: no finding for `scripts/rag/repository.py`.
- `uv run ruff check scripts/rag/repository.py`, `uv run ruff format --check scripts/rag/repository.py`, `uv run mypy scripts/rag/repository.py`; `uv run pytest tests/rag -q -n logical`.

## Completion criteria
- The site carries the justification in the accepted form and the empty-allowlist run reports no finding for the file.

## Out of Scope
Removing any suppression marker, fixing the findings behind them, `tests/` suppression edits, and every file other than the target (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the target as described in Implementation > Procedure | Completed | 2026-12-25 | 2026-12-25 | Changed scripts/rag/repository.py; em-dash form needs a second # after type: ignore[code] (mypy rejects text after the bracket); procedure corrected; ruff, mypy, tests/rag pass |
| 2 | Run the validation plan | Completed | 2026-12-25 | 2026-12-25 | Validation plan run; see step 1 |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/20261224-111436_taudit005_suppression-allowlist-pruning.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-223904_taudit005_suppression-allowlist-pruning.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-153808
- **Related target files**: `scripts/rag/repository.py`
