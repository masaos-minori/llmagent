# Settle the test-only MemoryStore read surface, dangling section header, and unused nosec waivers

## Priority
Low

## Summary
`MemoryStore.get_event` and `search_events` have no production caller (tests only) while the class is manifest-published; `ingestion.py` ends with a `# ── Manual write ──` section header with no content under it; and `store.py` carries five `nosec B608` waivers bandit reports as unneeded. Decide keep-as-contract or delete, and clear the residue.

## Background
`rg` over `scripts/`, `tests/`, `tools/`, `deploy/`, `scripts/db/`, `scripts/shared/` finds callers of `get_event`/`search_events` only in `tests/agent/memory/test_memory_store.py`; `iter_events` is consumed only by ingestion dedup. The registry manifest (`registry/manifests/memory_api.yaml`) publishes the class with summary "Canonical event read accessors on the store's connection". `scripts/agent/memory/ingestion.py` ends with a dangling `# ── Manual write ──` header. `uv run bandit -q -r scripts/agent/memory -c pyproject.toml` reports 5 "nosec encountered (B608), but no failed test" warnings in `store.py` — suppressions for f-string SQL bandit does not flag. Precedent: `flowrev008` deleted a test-only helper; `issues/20261221-010544_replrev007_unowned-public-surfaces.md` (open) holds the same delete-or-record decision for other modules.

## Problem
A manifest-published class whose live consumers are tests invites maintenance against a surface nothing uses; the dangling header and unneeded waivers add noise that future assert/security sweeps re-flag.

## Reason for Change
Same cleanup class this repository already executes (flowrev008, replrev007); here the surface is additionally published through the registry manifest, so the decision must be recorded rather than silently deleted.

## Implementation Intent
Owner decision per surface: keep `get_event`/`search_events` as a documented intentional read API (then the manifest summary is the record and a comment states production use is deferred) or delete them and narrow the manifest rows. Delete the dangling section header. Remove the five unneeded `nosec` waivers after confirming bandit stays clean without them.

## Target Files or Areas
- `scripts/agent/memory/store.py`
- `scripts/agent/memory/ingestion.py` (header only)
- `registry/manifests/memory_api.yaml` and `tests/agent/memory/test_memory_store.py`

## Required Changes
- A recorded keep-or-delete decision per surface, reflected in code and manifest.
- Dangling header removed; waivers re-validated with `uv run bandit -q -r scripts/agent/memory -c pyproject.toml`.

## Constraints
- If narrowed, regenerate the reference table and update the manifest in the same change (memrev009 commit-hygiene rule: no stale manifest/baseline rows).
- `iter_events` (live for dedup) unchanged.

## Acceptance Criteria
- No dangling section header in `ingestion.py`; `rg` for `nosec` in `store.py` returns only waivers bandit still requires.
- The keep-or-delete decision is recorded in the commit message or issue resolution.

## Testing Expectations
Targeted pytest on `tests/agent/memory/test_memory_store.py` (updated to the decision). No full-suite run.

## Documentation Impact
Manifest and generated-reference regeneration only if the surface is narrowed. No new page.

## Out of Scope
The memory API surface review beyond these two members (memrev013 settled the package `__all__`); manifest schema changes.

## Dependencies
- `issues/20261221-010544_replrev007_unowned-public-surfaces.md` (open) — the shared delete-or-record decision pattern; this issue extends it to the memory package.
- `issues/done/20261214-135108_flowrev008_delete-test-only-query.md` (landed) — deletion precedent.

## Unresolved Questions
- Whether `get_event`/`search_events` are intended as the published read API for a future operator tool (`Needs confirmation`, owner decision this issue frames).

## AI Implementation Instruction
Do not delete manifest-published members before the recorded decision. Header and waiver cleanup can proceed independently.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-022837
- **Related target files**: `scripts/agent/memory/store.py`, `scripts/agent/memory/ingestion.py`, `registry/manifests/memory_api.yaml`
