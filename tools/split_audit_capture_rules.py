#!/usr/bin/env python3
"""tools/split_audit_capture_rules.py — Move the audit-capture converter's rules to a shared module.

`normalize_audit_capture_tests.py` exceeded the 32768 B module-size gate. This moves the pattern
constants and the pure name-analysis functions to `tools/_audit_capture_rules.py` and keeps the
pass order, the import block, and the file writing in the tool.

The seam is `def rewrite(`: the module-level content before it is rules, the content from it on is
the driver. Each module's own header (docstring and import block) is not content, so the seam is
read after the headers are excluded. That makes the tool idempotent: a run on already-split files
moves nothing, and a run repairs a boundary that landed inside a rule function.

The rule content is copied verbatim, so the conversion output is unchanged; the tool is re-run
against the pre-conversion snapshot to confirm the rule output is byte-identical to the run before
the split.

Usage:
    python tools/split_audit_capture_rules.py [--apply]

Exit codes: 0 no change, 1 content moved, 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
TOOL = REPO_ROOT / "normalize_audit_capture_tests.py"
HELPER = REPO_ROOT / "_audit_capture_rules.py"

SEAM = "def rewrite("

HELPER_HEADER = '''"""tools/_audit_capture_rules.py - Pattern and name-analysis rules for the audit-capture converter.

The rules `normalize_audit_capture_tests.py` applies to Agent test modules that captured an audit
record as a JSON string from a logger mock: the pattern constants and the pure functions that read
a module's names (which variables hold recorded events or dict views, which receiver a slot path
resolves to, which field a view access becomes). The tool owns the pass order, the import block,
and the file writing; this module owns the rules, so both stay under the module-size gate.

Dependency direction: a leaf module; it imports nothing from `tools`.
"""

from __future__ import annotations

import dataclasses
import re

from audit_store.events import DETAILS_ALLOW_LIST, AuditEvent

'''

TOOL_HEADER = '''#!/usr/bin/env python3
"""tools/normalize_audit_capture_tests.py - Convert audit-capture tests to the shared fixture.

Convert Agent test modules that captured an audit record as a JSON string from a logger mock
into assertions against the shared audit-client fixture (Plan `auditsql003` row 1).

The mechanical half of the conversion is done here:

- a helper that left the audit slot empty, or that attached a logger mock to it, binds the
  shared fixture instead through `tests.conftest.attach_audit`, so the recorded events are read
  through `ctx.audit.events`;
- the `info()` call assertions become assertions on the recorded events;
- `json.loads`/`orjson.loads` of a captured payload becomes a dict view of the event;
- the renamed contract fields are rewritten, and a `details_json` allow-list key is read
  through `details_json`.

Value types that change (a boolean becomes the JSON-literal string, an absent value becomes the
empty string) and a test that asserts the no-client state are not converted here: they are
per-file decisions and are done by hand.

The rules are in `tools/_audit_capture_rules.py`; this module owns the pass order, the import
block, and the file writing.

Dry-run by default; `--apply` writes through `_atomic_write.py`.

Usage:
    python tools/normalize_audit_capture_tests.py [--check] [--apply] [paths...]

Exit codes: 0 no changes, 1 changes found, 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audit_store.events import ERROR_CODES, EVENT_TYPES, OUTCOMES

from tools._atomic_write import atomic_write_text
from tools._audit_capture_rules import (
{names}
)

'''


def module_header(text: str) -> str:
    """The module header: the shebang, the docstring, and the top import block."""
    lines = text.splitlines(keepends=True)
    index = 0
    if lines and lines[0].startswith("#!"):
        index = 1
    if index < len(lines) and lines[index].startswith('"""'):
        while not lines[index].rstrip().endswith('"""'):
            index += 1
        index += 1
    start = next(
        (i for i, line in enumerate(lines) if re.match(r"^(import |from )", line)),
        index,
    )
    stop = start
    in_paren = False
    while stop < len(lines):
        line = lines[stop]
        if not line.strip():
            stop += 1
            continue
        if in_paren:
            in_paren = line.strip() != ")"
            stop += 1
            continue
        if re.match(r"^(import |from )", line):
            in_paren = line.rstrip().endswith("(")
            stop += 1
            continue
        if line.startswith(('if __package__ in (None, ""):', "    sys.path.insert(")):
            stop += 1
            continue
        break
    return "".join(lines[:stop])


def module_body(text: str) -> str:
    """The file content after its module header."""
    return text[len(module_header(text)) :]


def rules() -> str:
    """The rules content as it stands: the helper's rules plus any rules left on the tool side."""
    helper_part = (
        module_body(HELPER.read_text(encoding="utf-8")) if HELPER.exists() else ""
    )
    pre = module_body(TOOL.read_text(encoding="utf-8"))
    return helper_part + pre[: pre.index(SEAM)]


def driver_body() -> str:
    """The driver content as it stands: the tool file from the seam on."""
    text = module_body(TOOL.read_text(encoding="utf-8"))
    return text[text.index(SEAM) :]


def import_names(block: str, driver: str) -> list[str]:
    """The rules-module names the driver references, in the order isort writes them."""
    defined = [
        name
        for line in block.splitlines()
        if (m := re.match(r"^([A-Za-z_][A-Za-z0-9_]*) = ", line))
        or (m := re.match(r"^def ([A-Za-z_]+)\(", line))
        for name in [m.group(1)]
    ]
    found = [name for name in defined if re.search(rf"\b{name}\b", driver)]
    # ruff's isort order, so the generated import block is already sorted: an underscore-prefixed
    # name whose next character is uppercase, then an all-uppercase name, then a lowercase one.
    return sorted(
        found,
        key=lambda name: (
            0 if re.match(r"^_[A-Z]", name) else 1 if name.upper() == name else 2,
            name,
        ),
    )


def split() -> tuple[str, str]:
    """The two module texts, with every rule on the rules side of the seam."""
    block = rules()
    driver = driver_body()
    names = "\n".join(f"    {name}," for name in import_names(block, driver))
    # isort wants a blank line between the import block and the first definition.
    return HELPER_HEADER + block, TOOL_HEADER.replace("{names}", names) + "\n" + driver


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write the two files")
    args = parser.parse_args(argv)

    helper, tool = split()
    current_helper = HELPER.read_text(encoding="utf-8") if HELPER.exists() else ""
    changed = helper != current_helper or tool != TOOL.read_text(encoding="utf-8")
    if args.apply and changed:
        HELPER.write_text(helper, encoding="utf-8")
        TOOL.write_text(tool, encoding="utf-8")

    for name, text in ((HELPER.name, helper), (TOOL.name, tool)):
        print(f"{name}: {len(text.encode('utf-8'))} B")
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
