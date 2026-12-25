## Goal
Add the em-dash justification to the two `# noqa: PLC0415` imports in `_main()` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- Comment-only edit of two lines.

## Assumptions
- Evidence checked at HEAD `9d31185f6` (checked with `rg` and Read). The empty-allowlist command is `uv run python tools/check_suppression_justification.py --allowlist <empty file>`; create the empty file under the scratchpad directory, not under `/tmp/opencode`.
- The other sites of the six `scripts/` entries have no verifiable reason and stay allowlisted (Plan Design item 8).

## Design decisions
- Reason read from the code: `sys` and `uvicorn` are used only inside `_main()` (`rg -n "uvicorn" scripts/eventbus/app.py` finds no other use); the module is imported as the ASGI app (`"eventbus.app:app"`) and by tests without running `_main()`.

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`scripts/eventbus/app.py`

### Procedure
1. Re-run the empty-allowlist command and confirm the two findings (lines 268 and 270 at plan time).
2. Append the justification to each comment.
3. Re-run the command and confirm no finding for this file.

### Method
Edit tool; keep the import statements unchanged.

### Details
- `import sys  # noqa: PLC0415 — used only by the _main() launcher, not when eventbus.app is imported as the ASGI app`.
- `import uvicorn  # noqa: PLC0415 — uvicorn is used only by the _main() launcher; importing eventbus.app as the ASGI app does not load it`.

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Empty-allowlist run: no finding for `scripts/eventbus/app.py`.
- `uv run ruff check scripts/eventbus/app.py`, `uv run ruff format --check scripts/eventbus/app.py`, `uv run mypy scripts/eventbus/app.py`; `uv run pytest tests/eventbus -q -n logical`.

## Completion criteria
- Both imports carry the justification, the empty-allowlist run reports no finding for the file, and ruff, mypy, and the EventBus tests pass.

## Out of Scope
Removing any suppression marker, fixing the findings behind them, `tests/` suppression edits, and every file other than the target (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the target as described in Implementation > Procedure | Completed | 2026-12-25 | 2026-12-25 | Changed scripts/eventbus/app.py (2 PLC0415 justifications); no finding for the file; ruff, mypy, tests/eventbus pass |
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
- **Related target files**: `scripts/eventbus/app.py`
