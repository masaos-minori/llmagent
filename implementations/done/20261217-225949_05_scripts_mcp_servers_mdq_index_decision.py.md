## Goal

Replace `index_decision.py`'s two `mtime:` state-key constructions — `f"mtime:{path}"` (`:183`) and `f"mtime:{str(path)}"` (`:186`) — with `index_state_key_for_path(path)` and extend the existing `index_state` import block (`:48-52`) (Plan `REQ-002`, `REQ-003`).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 2 (rewire + import extension).

## Assumptions

- `index_state_key_for_path` is created by sibling procedure 02 (earlier `seq`) and resolved by `tools/detect_stale_references.py`.
- The import-block anchor was revalidated at HEAD `f78d452f5` as `:48-52` (plan correction; the earlier `:49-52`/`:53` variants were drift — `:53` is the `index_write` import line).
- No docstring change here: the `Dependency direction:` line (`:25-27`) already names `index_state` (Plan In-Scope bullet 5, Implementation Intent bullet 3).

## Design decisions

- One constructor call in both branches collapses the plan's motivating divergence (Problem bullet 1: `:183` spells `f"mtime:{path}"` while `:186` spells `f"mtime:{str(path)}"`) — byte-identical today because f-string interpolation of a `Path` applies `str()` (Plan REQ-003).
- The import extension adds the name alphabetically inside the existing parenthesized block, keeping the block structure (ruff `I` order).

## Alternatives considered

- Keeping `:183`'s f-string and rewriting only `:186` — rejected: REQ-002 requires zero `f"mtime:"` constructions in `scripts/mcp_servers/mdq`, and keeping one spelling preserves the drift the plan removes.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_decision.py`

### Procedure
1. Extend the `from mcp_servers.mdq.index_state import (...)` block (`:48-52`) with `index_state_key_for_path` (alphabetical first: before `is_stale_index_key`).
2. Replace `:183` (`state_key = f"mtime:{path}"`, record_state branch) with `state_key = index_state_key_for_path(path)`.
3. Replace `:186` (`state_key = f"mtime:{str(path)}"`, no-record branch) with `state_key = index_state_key_for_path(path)`.

### Method

```python
from mcp_servers.mdq.index_state import (
    index_state_key_for_path,
    is_stale_index_key,
    load_index_state,
    stored_document_snapshot,
)
```

Both branches become `state_key = index_state_key_for_path(path)`; the surrounding comments (`:181-182` forced-mode canonical-pair note, `:187-188` never-None note) stay untouched.

### Details

- `compute_source_content_hash` stays imported from `index_write` (`:53`) — the plan names it "a hash definition, not a write" (`:26-27` verified quote); that pattern is the precedent this unification extends (Reason for Change).
- The three-factor refresh comparison (`:196-200`, mtime/size/`compute_source_content_hash` at `:199`) is untouched; it is also the verified evidence that `path_mtime_fingerprint` is never read back (Plan Out-of-Scope).

## Compatibility considerations

- State rows are keyed byte-identically, so `test_mdq_incremental_refresh.py`'s write-path consumers (literals at `:424,635,1181`) pass unchanged; forced-then-incremental "no change" semantics (REQ-004 comment at `:181-182`) are preserved (Plan REQ-008).

## Security considerations

N/A: pure string construction; no auth or connection change.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- Behavior lock (before and after, identical results): `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py -q` (characterization layer) and `uv run pytest tests/mcp_servers/mdq -k "incremental or refresh or stale or state" -q` (150).
- Grep gate: `rg -n "f\"mtime:" scripts/mcp_servers/mdq/index_decision.py` empty (contributes to AC-1).
- Static: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts`, `uv run python tools/check_module_size.py` ALL OK (18723 B today).

## Completion criteria

- Zero `f"mtime:` occurrences remain in the file; both branches call the constructor; the import block names all four `index_state` symbols.
- Refresh characterization and `-k` consumer runs pass unchanged; static gates clean.

## Out of Scope

- The refresh-comparison logic (`:196-200`) and `compute_source_content_hash` usage (already a shared definition).
- `path_mtime_fingerprint` handling (`index_write.py:80`, not read back — Plan Out-of-Scope).
- The `Dependency direction:` docstring line (`:25-27`, verified as already naming `index_state`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-233400 | 20261217-233600 | Plan step 2 for this file Files: scripts/mcp_servers/mdq/index_decision.py |
| 2 | Run the refresh/behavior-lock suites per Validation plan (no new tests in this document) | Completed | 20261217-233600 | 20261217-233600 | no new tests in this document; test_mdq_incremental_refresh 50 passed, -k 150 passed (identical) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-233600 | 20261217-234538 | AC-1 sweeps met package-wide after this member: f"mtime: empty, [6: empty, quoted mtime = 1 line (the constant); ruff clean, mypy Success 721 batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-002` (state-key rule confined to index_state.py), `REQ-003` (byte-identical rules)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`
