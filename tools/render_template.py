#!/usr/bin/env python3
"""tools/render_template.py

Render one procedure document per record from a Markdown template, in record order.

The 11 identical `contract` rows of plan 20261127-203046_mdqmcp010 produce the same
document body except for the module path, name, and sequence number, so the repeated
operation is driven by a records file instead of being typed row by row. Each record
carries the placeholders the template uses:

- `path`: the target file path
- `name`: the module base name
- `seq`: the plan row number written in Execution Status step 1
- `add_import`: the value written in the Method > Details record line

The template is a Markdown file with `{placeholder}` fields. Rendered text is written to
`{output_dir}/{timestamp}_{seq}_{slug}.md`, where `slug` is `path` with `/` and `.`
replaced by `_`, the same filename convention `tools/generate_workitem.py` uses. Nothing
is written that the template does not contain. `--dry-run` prints the rendered text without
writing. A record missing a placeholder the template uses is refused.

Usage:
    python tools/render_template.py --template <file.md> --records <file.json>
        --output-dir implementations [--timestamp 20261128-095153] [--dry-run]

Exit codes: 0 every record rendered (a dry run included); 1 a record was refused;
2 usage or input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def slugify(path: str) -> str:
    """`generate_workitem.py` convention: separators become underscores, dots are kept."""
    return path.replace("/", "_")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render one procedure document per record from a Markdown template."
    )
    parser.add_argument("--template", required=True, help="Markdown template file")
    parser.add_argument("--records", required=True, help="JSON array of record objects")
    parser.add_argument("--output-dir", required=True, help="Directory to write into")
    parser.add_argument(
        "--timestamp", default="20261128-095153", help="Filename timestamp"
    )
    parser.add_argument("--dry-run", action="store_true", help="Print without writing")
    args = parser.parse_args(argv)

    try:
        template = Path(args.template).read_text(encoding="utf-8")
        records = json.loads(Path(args.records).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read input ({exc})")
        return 2
    if not isinstance(records, list) or not records:
        print(f"{args.records}: records must be a non-empty JSON array")
        return 2

    used = set(re.findall(r"\{(\w+)\}", template))
    out_dir = Path(args.output_dir)
    failures = 0
    for record in records:
        if not isinstance(record, dict):
            print(f"{args.records}: record is not an object")
            return 2
        missing = sorted(used - set(record))
        if missing:
            print(f"record for {record.get('path')}: template uses {missing}")
            failures += 1
            continue
        text = template
        for key in sorted(used):
            text = text.replace("{" + key + "}", str(record[key]))
        name = f"{args.timestamp}_{record['seq']}_{slugify(str(record['path']))}.md"
        if args.dry_run:
            print(f"--- {name} ({len(text)} chars) ---")
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / name).write_text(text, encoding="utf-8")
        print(f"wrote {out_dir / name}")
    print(f"batch: {len(records)} records, {failures} refused")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
