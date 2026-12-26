"""scripts/entrypoints/__init__.py — single dispatcher for every program name.

Modules: `programs` (agent, eventbus, the MCP servers), `llmctl` (the management
command table), and `dispatch` (the entry function and the import check). This is
the top import layer: no other first-party package imports it (`.importlinter`).
binmod004 replaces the generated launchers of the onefile build scripts with it.
"""
