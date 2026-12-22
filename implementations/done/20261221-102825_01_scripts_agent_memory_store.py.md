## Goal
- Remove the unused read surface of `MemoryStore` (owner decision recorded in the Plan): delete get_event and search_events and their module-docstring lines so `iter_events` is the only read accessor (REQ-001), and remove the `nosec B608` waivers that bandit does not need (REQ-003). `iter_events` behavior is unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/memory/store.py` (the two methods, the module docstring list, the `iter_events` docstring wording, and the waiver comments) and its companion test file.
- Plan: `plans/20261221-095008_memrev006_memory-dead-read-surface.md`, row 1 (companion: row 3).

## Assumptions
- Verified in the Plan and re-checked while writing this procedure: the only direct callers of get_event and search_events on `MemoryStore` are in `tests/agent/memory/test_memory_store.py`; other matches in the repository are unrelated names (`target_event_id`, the event bus get_event). `tests/integration/test_rag_llm_integration.py` builds `MagicMock(spec=MemoryStore)` without calling either method; `registry/manifests/memory_api.yaml` and the generated reference keep only the `MemoryStore` class row, so they stay unchanged (REQ-006).
- Correction found during procedure writing (applied to the Plan): the `iter_events` docstring names search_events ("unlike search_events it has no `limit`", "the same ones search_events applies"), so it must be reworded when the method is deleted; this is a wording change only.
- Non-blocking caveat (Plan UNK-01): whether bandit stays clean with every `nosec B608` waiver removed is unknown until the edited file is checked. At implementation, run `uv run bandit -q -r scripts/agent/memory -c pyproject.toml` before and after removing the waivers, and restore only a waiver bandit then reports as required. The baseline already reports the three waivers in this file as unneeded ("nosec encountered" warnings). Resolved at implementation (20261222): bandit reports B608 (Medium/Low) on the `iter_events` f-string SQL without the waiver, so the waiver is restored; the residual "nosec encountered" warning is a bandit artifact of a waiver on a multi-line statement (same pattern as `retriever.py`), not proof of an unneeded waiver.
- Compatible overlap: the memrev005 procedure edits the `__init__` docstring and one comment of this file (`implementations/20261221-102538_01_scripts_agent_memory_store.py.md`); this document edits the methods, the module docstring, and the `iter_events` docstring. Re-read the file before editing; the order between the two does not matter.
- The `SQLiteHelper`, `row_to_event`, and `_EVENT_COLUMNS` imports stay used by `iter_events`.

## Design decisions
- Delete rather than keep as an intended read API (owner decision); a future operator tool adds its own accessor.
- Remove the waivers only after the bandit check, so a required one is restored instead of guessed.

## Alternatives considered
- Keeping both accessors with a "deferred production use" comment was rejected by the owner decision.

## Implementation
### Target file
`scripts/agent/memory/store.py`

### Procedure
1. Delete the get_event method and the search_events method (the section between the `# ── Canonical read API ──` header and `iter_events`), keeping the header and `iter_events`.
2. In the module docstring, delete the `get_event()` and `search_events()` lines of the `Responsibilities` list, leaving the `iter_events()` line.
3. Reword the `iter_events` docstring so it no longer names search_events: say the accessor covers the whole scope with no ranking limit, so a walk reaches rows older than any ranked window, and that the hard `repository` and `branch` filters match the row value exactly when not `None`.
4. Run `uv run bandit -q -r scripts/agent/memory -c pyproject.toml`, then remove the remaining `# nosec B608` comment on the `iter_events` SQL, run bandit again, and restore the waiver only if it now reports a finding.

### Method
- Check no reference remains: `rg -n "get_event|search_events" scripts/agent/memory/store.py` returns nothing.

### Details
- Do not change the `iter_events` signature, SQL, or ordering.
- Do not edit the `__init__` docstring or the comment above `self._embed_dim` (memrev005).

### Companion test files
- `tests/agent/memory/test_memory_store.py`
  - Procedure: Delete TestCanonicalRead and its section header; keep `test_embed_dim_accessor_mirrors_constructor`. Add to `TestIterEvents` a repository-and-branch hard-filter case (events of another repository, another branch, and an unscoped event are not returned for `iter_events("repo-a", "main")`). In `test_batch_boundary_covers_every_row`, replace the final search_events length assertion with an assertion that the walk returns all 25 rows with a batch size of 10 (already asserted by the list equality), and update the module docstring and the comment so they no longer name the deleted methods.
  - Validation: `uv run pytest tests/agent/memory/test_memory_store.py -q`

## Compatibility considerations
- Removes two public-looking methods with no production caller; the test-only callers are updated in the companion file. Mock specs built from `MemoryStore` are unaffected because no test calls the deleted methods on a spec mock.

## Security considerations
- The SQL in `iter_events` keeps its parameter placeholders and its literal-only `WHERE` pieces; the waiver comments are removed only when bandit reports no finding, so no unsafe SQL is hidden or introduced.

## Rollback considerations
N/A: revert the commit (the methods return from history).

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_store.py tests/agent/memory/test_memory_layer.py -q`
- `uv run bandit -q -r scripts/agent/memory -c pyproject.toml`
- `uv run ruff check scripts/agent/memory/store.py tests/agent/memory/test_memory_store.py` and `uv run mypy scripts/agent/memory/store.py`
- `uv run lint-imports`

## Completion criteria
- get_event and search_events no longer exist in `store.py`, and nothing in `scripts` or `tests` references them on `MemoryStore`.
- No `nosec B608` waiver remains unless bandit reports a finding without it. The `iter_events` waiver is retained because bandit reports B608 without it; bandit reports no finding for `store.py` (the residual "nosec encountered" warning is the bandit artifact recorded in the Assumptions).
- The store tests pass and the hard-filter behavior is still asserted through `iter_events`.

## Out of Scope
- The memory API review beyond these two members, manifest schema changes, moving `embed_dim`, and any `iter_events` behavior change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two methods, trim the module docstring, and reword the `iter_events` docstring | Completed | 20261222-071345 | 20261222-071510 | Files: scripts/agent/memory/store.py, tests/agent/memory/test_memory_store.py; 3a: claims verified (callers only in companion test; 3 waivers at lines 58/100/143; mock spec and manifest claims hold); 3c: no open-sibling conflict |
| 2 | Run bandit, remove the unneeded `nosec B608` waiver, and re-run bandit | Completed | 20261222-071510 | 20261222-071730 | Restore a waiver only if bandit reports a finding (Plan UNK-01) bandit pre-removal: 0 findings, store.py waivers 80/82 reported unneeded bandit after waiver removal: B608 finding at store.py:80:22 (rc=1); waiver restored per UNK-01 rule; post-restore bandit: 0 findings rc=0; residual artifact warning recorded in Assumptions |
| 3 | Update `test_memory_store.py` (delete the old tests, add the `iter_events` filter case) | Completed | 20261222-071730 | 20261222-071940 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-071940 | 20261222-074000 | targeted pytest 61 passed; bandit rc=0; ruff+mypy Pass; lint-imports 10 kept; rg: no MemoryStore references remain gate fixes (3b, template citation convention): deleted-symbol mentions rewritten without backticks (get_event 5, search_events 9, TestCanonicalRead 1); TestIterEvents docstring cites REQ-001 to restore the contract marker citation lost with TestCanonicalRead; detect_stale + taxonomy green all Validation plan commands executed green; batch end-of-batch coverage run still to come end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master) 20261222 |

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
- **Requirement ID**: `REQ-001` (delete the two accessors, `iter_events` unchanged), `REQ-003` (no unneeded `nosec B608`), `REQ-004` (tests no longer call the deleted methods), `REQ-006` (manifest and generated reference unchanged)
- **Source issue**: issues/20261221-022837_memrev006_memory-dead-read-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095008_memrev006_memory-dead-read-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-102825
- **Related target files**: `scripts/agent/memory/store.py`, `tests/agent/memory/test_memory_store.py`
