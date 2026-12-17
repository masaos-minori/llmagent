## Goal

Route `index_delete.py`'s doc_id derivation (`:26`) and state-key construction (`:32`) through the sibling procedures' helpers, delete the orphaned `import hashlib` (`:12`), and extend the `Dependency direction:` line (`:6`) with the new helper edges (Plan `REQ-001`, `REQ-002`, `REQ-005`, `REQ-006`).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 2 (rewire + import deletion + dependency line).

## Assumptions

- `doc_id_for_path` and `index_state_key_for_path` are created by sibling procedures 01/02 (earlier `seq`) and resolved by `tools/detect_stale_references.py`; this document assumes they exist when it executes.
- The module docstring keeps its `missing separator` form so `tools/check_docstrings_baseline.txt:170` survives the in-place edit (Plan REQ-005; anchor corrected `:180` -> `:177` -> `:170` in the plan's Assumptions). Only the dependency line's content changes; the docstring's separator layout does not.
- `delete_file_from_index`'s unread `service` parameter stays (Plan Out-of-Scope; `test_index_delete.py:66` characterizes it with `cast("MdqService", None)`).

## Design decisions

- Bind values only: the three ordered DELETE statements (`:28-33`) and the trigger comment (`:27`) stay byte-identical; only the two bind expressions come from the helpers (Plan REQ-004, Implementation Intent bullet 4).
- The new edges are mdq-internal and legal: `.importlinter` has no mdq-internal contract (verified `mdq-no-rag`, `rag_pipeline-no-mdq`, `agent-no-mdq` only), and `index_write` imports only `models` while `index_state` imports nothing from mdq, so no cycle is created (Plan Risks bullet 2; `lint-imports` is the mechanical gate).

## Alternatives considered

N/A: file deletion/merge is recorded as an Issue decision not adopted (Plan Out-of-Scope); no other design axis for a pure call-site rewire.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_delete.py`

### Procedure
1. Delete `import hashlib` (`:12`).
2. Add a first-party import block after the `if TYPE_CHECKING:` block (`:17-18`): `from mcp_servers.mdq.index_state import index_state_key_for_path` and `from mcp_servers.mdq.index_write import doc_id_for_path` (ruff `I` order: `index_state` before `index_write`).
3. Delete the now-unused local `path_str = str(path)` (`:25`) — after rewiring it has zero remaining uses (ruff `F841` is the mechanical gate).
4. Replace `:26` with `doc_id = doc_id_for_path(path)` and `:32` with `(index_state_key_for_path(path),),`.
5. Replace the dependency line `:6` with `Dependency direction: index_delete → models, index_write (doc_id_for_path), index_state (index_state_key_for_path)`.

### Method

Final import/call shape (33-line file; line numbers shift by the import block):

```python
from mcp_servers.mdq.index_state import index_state_key_for_path
from mcp_servers.mdq.index_write import doc_id_for_path
...
    doc_id = doc_id_for_path(path)
    # chunks_ad trigger fires automatically on DELETE — no manual FTS cleanup needed
    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
    conn.execute(
        "DELETE FROM index_state WHERE key = ?",
        (index_state_key_for_path(path),),
    )
```

### Details

- `index_state_key_for_path(path)` emits the same string as today's `f"mtime:{path_str}"` (`:32`); `doc_id_for_path(path)` the same as `sha256(str(path).encode()).hexdigest()` (Plan REQ-003 — the byte-identity is pinned by procedures 06/07 and the characterization layer).
- The module never begins or commits (Plan REQ-004): no call added touches the connection beyond the three existing `conn.execute` statements.

## Compatibility considerations

- Ordered-delete semantics and emitted bind values unchanged (the `test_mdq_foreign_keys.py` header guarantee, `:11-12`, still holds); zero-match deletes stay the documented no-op characterized at `test_index_delete.py:12`.

## Security considerations

N/A: no auth or path-validation change; path handling is the same `str(path)` rule, one level deeper.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- Behavior lock (before and after, identical results): `uv run pytest tests/mcp_servers/mdq/test_index_delete.py -q` (12 at execution HEAD) and the five-file run from procedure 01's Validation plan; `-m characterization` gate (342 collected at execution HEAD).
- Grep gates: `rg -n "hashlib|sha256" scripts/mcp_servers/mdq/index_delete.py` empty; `rg -n "mtime:" scripts/mcp_servers/mdq/index_delete.py` empty.
- Docstring gate: `uv run python tools/check_docstrings.py` no new failure and `git diff tools/check_docstrings_baseline.txt` empty (row `:170` intact — AC-4).
- Static: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts` (F401/F821/F841 clean with no new suppression), `PYTHONPATH=scripts uv run lint-imports` (10 kept / 0 broken).

## Completion criteria

- The file contains no `hashlib` reference and no `mtime:` literal; both helpers are called at the former `:26`/`:32` positions; the dependency line names both helper edges.
- The characterization layer passes unchanged, and the baseline diff is empty (the `missing separator` row survives).

## Out of Scope

- Removing the unread `service` parameter (Plan Out-of-Scope).
- Fixing the docstring's `missing separator` or touching the baseline file (Plan Out-of-Scope, REQ-005).
- The test-side literals (Plan Assumptions Q2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-232500 | 20261217-232700 | Plan step 2 for this file Files: scripts/mcp_servers/mdq/index_delete.py; dependency line wrapped across two lines matching indexer.py style (E501 is ruff-ignored but repo keeps 88 in docstrings) |
| 2 | Run the characterization/behavior-lock suites per Validation plan (no new tests in this document) | Completed | 20261217-232700 | 20261217-232700 | no new tests in this document; test_index_delete 12 passed, five-file lock 29 passed (identical) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-232700 | 20261217-234538 | grep hashlib/sha256/mtime empty in file; check_docstrings OK baseline diff empty (row :170 intact); lint-imports 10 kept / 0 broken batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-001` (single doc_id derivation), `REQ-002` (state-key rule), `REQ-005` (dependency lines + baseline row), `REQ-006` (orphaned import removal)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `scripts/mcp_servers/mdq/index_delete.py`
