#!/usr/bin/env python3
"""scripts/db/__init__.py — SQLite database layer for RAG and session management.

Import from the db.* submodules directly; the package itself loads none of them.
  - db.config:     DbConfig, build_db_config
  - db.helper:     SQLiteHelper
  - db.models:     DTO dataclasses
  - db.store_protocols: Embedding helpers
  - db.maintenance: WAL checkpoint, vacuum, purge
  - db.capacity:    capacity measurement and classification
  - db.rotation:    database archive rotation
  - db.recovery:    corruption recovery
  - db.artifact_retention: bounded retention sweeps for non-corrupt artifacts
  - db.episodic_retention: state-aware Episodic eligibility and the bounded delete
  - db.schema_sql:  DDL templates for schema creation
  - db.write_gate:  WriteGate, WriteGateClosed, get_write_gate
"""
