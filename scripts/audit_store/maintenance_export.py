"""scripts/audit_store/maintenance_export.py — The controlled export writer.

An export writes the rows one bounded run returns into a file under the configured export
root (REQ-004). The formats are a closed set, the root and the file are owner-only, and the
file name is the run id the Writer assigns: no caller-supplied name reaches the filesystem.

The run id is the one the caller (the Writer worker) assigns, as `retention.py` receives its
own run id, so the file name is the Writer's job id rather than a value invented here.

The read path is not redefined here. The bounds and the statement come from
`scripts/audit_store/maintenance_query.py`, the single authority for a bounded maintenance
read, and the export projection is that projection plus `details_json`, which the query reply
excludes (owner decision of 2026-12-08). No new redaction rule is added: the store holds
already-hashed values, so a path or URL cannot appear in an exported cell because
`validate_event()` refused it at append time.

One `maintenance_op` record is appended after the file is written, through the normal append
path, so its chain position is the store's and not this module's. The record names the written
file as `path_hash`, because an absolute path cannot enter `details_json`; the file itself is
the evidence, not the record. The reply reports the same facts through the `manifest` object
rather than `rows`, because the reply contract's `rows` is limited to the query projection and
cannot carry the export projection's `details_json` (owner decision of 2026-12-08). The record's
`backup_id` is the run id, which is the file name the Writer assigned.
"""

from __future__ import annotations

import csv
import io
import os
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from shared.json_utils import dumps

from audit_store import maintenance_query
from audit_store.events import AuditEvent, detail_value, maintenance_event
from audit_store.maintenance_protocol import MaintenanceRequest, PartialEffectError
from audit_store.writer_config import WriterConfig

OP_EXPORT = "export"

EXPORT_FORMATS = frozenset({"json", "jsonl", "csv"})

# The export projection: the reply contract's identification fields plus the row's
# `details_json`, which the query reply does not carry.
EXPORT_FIELDS = (*maintenance_query.ROW_FIELDS, "details_json")

# Formula-leading characters (REQ-004). A single leading apostrophe is the escape marker,
# pinned by the companion test.
FORMULA_LEADING_CHARS = ("=", "+", "-", "@", "\t", "\r")
ESCAPE_MARKER = "'"

DIRECTORY_MODE = 0o700
FILE_MODE = 0o600


class ExportError(RuntimeError):
    """An export request the closed format set or the export root cannot serve."""


@dataclass(frozen=True)
class ExportResult:
    """One run's file, its report, the rows it carries, and the truncation report.

    `manifest` is the reply's content: the same facts the record carries. `rows` in the reply
    contract is limited to the query projection, so it cannot hold the export projection's
    `details_json` (owner decision of 2026-12-08); the file is the evidence for the rows.
    """

    path: str
    run_id: str
    manifest: dict[str, str] = field(default_factory=dict)
    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False


def escape_csv_cell(value: str) -> str:
    """Prefix a formula-leading cell with the escape marker.

    Only the first character is examined: quoting alone does not stop a spreadsheet from
    evaluating a cell that begins with a formula character.
    """
    if value and value[0] in FORMULA_LEADING_CHARS:
        return ESCAPE_MARKER + value
    return value


def resolve_export_path(root: str, run_id: str, fmt: str) -> Path:
    """The file for one run, refused when it would fall outside the configured root.

    The name is built here from the run id, so an id carrying a separator or a traversal
    segment cannot move the write outside the root. The root itself is not created here; the
    caller creates it with the directory mode before writing.
    """
    if fmt not in EXPORT_FORMATS:
        raise ExportError(f"format outside the closed set: {fmt!r}")
    if not run_id:
        raise ExportError("run id cannot name a file")
    # The suffix is the format name; the file name is the generated run id, never an argument.
    name = f"{run_id}.{fmt}"
    root_path = Path(root)
    target = root_path / name
    if target.parent != root_path:
        raise ExportError("export path outside the configured root")
    return target


def ensure_export_root(root: str) -> Path:
    """Create the export root with owner-only permissions, or confirm the existing one."""
    root_path = Path(root)
    Path(root_path).mkdir(mode=DIRECTORY_MODE, exist_ok=True, parents=True)
    # `os.makedirs` applies the process umask, so the mode is set explicitly.
    Path(root_path).chmod(DIRECTORY_MODE)
    return root_path


def render_output(fmt: str, rows: list[dict[str, Any]]) -> str:
    """The file contents for one format, with the escaping rule applied to CSV cells."""
    if fmt == "json":
        return dumps(rows)
    if fmt == "jsonl":
        return "".join(f"{dumps(row)}\n" for row in rows)
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(EXPORT_FIELDS)
    for row in rows:
        writer.writerow([escape_csv_cell(str(row[name])) for name in EXPORT_FIELDS])
    return buffer.getvalue()


def write_export_file(path: Path, fmt: str, rows: list[dict[str, Any]]) -> None:
    """Write the file with the explicit file mode rather than a default-umask write."""
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
    try:
        # The mode argument is also subject to the umask, so the mode is set explicitly.
        os.fchmod(fd, FILE_MODE)
    except OSError:
        os.close(fd)
        raise
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
        handle.write(render_output(fmt, rows))


def run_export(
    conn: sqlite3.Connection,
    *,
    append: Callable[[AuditEvent], str],
    config: WriterConfig,
    request: MaintenanceRequest,
    run_id: str,
) -> ExportResult:
    """Run one bounded export and append the record for it (REQ-004, REQ-008).

    The bounds are the configured ones, read through the query module's single authority, and
    `run_id` is the job id the worker assigns. A format outside the closed set and a name
    outside the root are refused before anything is written, so a refused request creates
    neither a file nor a record.
    """
    arguments = request.arguments
    fmt = arguments.get("format", "")
    period = maintenance_query.resolve_period(arguments, config)
    column = arguments.get("filter_column", "")
    cap = maintenance_query.resolve_row_cap(arguments, config)
    path = resolve_export_path(config.export_dir, run_id, fmt)
    rows = maintenance_query.read_rows(
        conn,
        projection=EXPORT_FIELDS,
        period=period,
        filter_column=column,
        filter_value=arguments.get("filter_value", ""),
        cap=cap,
    )
    record = {
        "op": OP_EXPORT,
        "format": fmt,
        "rows_returned": len(rows),
        "truncated": len(rows) == cap,
        "path_hash": str(path),
        "backup_id": run_id,
    }
    manifest = {name: detail_value(value) for name, value in record.items()}
    result = ExportResult(
        path=str(path),
        run_id=run_id,
        manifest=manifest,
        rows=rows,
        truncated=len(rows) == cap,
    )
    ensure_export_root(config.export_dir)
    try:
        write_export_file(path, fmt, rows)
        append(
            maintenance_event(
                manifest,
            )
        )
    except Exception as exc:
        # The name is this run's own, so an existing file is what this run wrote.
        if path.exists():
            raise PartialEffectError("export failed after writing its file") from exc
        raise
    return result
