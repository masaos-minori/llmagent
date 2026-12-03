"""scripts/audit_store/__init__.py — Audit event contract, DDL authority, store identity, append-only store.

Package marker with no imports (procedure 1 style): the `.importlinter` contract
`audit-store-is-leaf` forbids `agent`, `mcp_servers`, `rag`, and `db`, so this
marker imports nothing, and the package may import `scripts/shared/` only.
"""
