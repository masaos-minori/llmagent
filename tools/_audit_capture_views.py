"""tools/_audit_capture_views.py - Dict-view and read-rewrite rules for the audit-capture converter.

The rules that turn a captured-record read into a contract view: which variables hold recorded events
or dict views, which field a view access becomes, and how a `details_json` read, a hashed comparison,
a shape set, or a list read is rewritten. `tools._audit_capture_rules` owns the pattern constants and
the pure name analysis and this module uses them, so both stay under the module-size gate.

Dependency direction: imports `tools._audit_capture_rules`, nothing else from `tools`.
"""

from __future__ import annotations

import re

from tools._audit_capture_rules import (
    _DETAIL_MAP,
    _DETAIL_PAIR,
    _HASH_COMPARE,
    _NAME,
    _RETIRED_NAME,
    _SHAPE_SET,
    _URL_BINDING,
    FIELD_RENAMES,
    HASHED_FIELDS,
    SLOT_PARAM,
)


def _event_list_vars(text: str) -> set[str]:
    """Names that hold recorded events, so a comprehension over them iterates events.

    A parameter is one too when a call site passes it an event list: the helper body reads the same
    objects the caller holds, so the boundary between the two names is not a boundary of meaning.
    """
    lists = {
        m.group(1)
        for m in re.finditer(
            rf"\b({_NAME}) = (?:{_NAME}(?:\.audit)?\.events|attach_audit\([^)]*\)\.events)\n",
            text,
        )
    }
    while True:
        added = set()
        for match in re.finditer(rf"(?:{_NAME}\.)?({_NAME})\(([^)]*)\)", text):
            name, arguments = match.group(1), match.group(2)
            passed = [part.strip() for part in arguments.split(",")]
            if not any(part in lists for part in passed):
                continue
            signature = re.search(rf"^[ \t]*def {name}\(([^)]*)\)", text, re.M)
            if not signature:
                continue
            params = [
                part.split(":")[0].split("=")[0].strip()
                for part in signature.group(1).split(",")
                if part.strip() and part.strip() != "self"
            ]
            for param, argument in zip(params, passed, strict=False):
                if argument in lists:
                    added.add(param)
        if not added - lists:
            break
        lists |= added
    return lists


def _asdict_bound(text: str) -> set[str]:
    """Names bound directly to `dataclasses.asdict(...)`, the spelling a dict view is built by.

    The assignment can be a comprehension that wraps onto the next line, so the view source is not
    always on the same line as the name.
    """
    return {
        m.group(1)
        for m in re.finditer(
            rf"\b({_NAME})[^=\n]*= \[?(?:\n[ \t]*)?dataclasses\.asdict\(", text
        )
    }


def _event_iter_vars(text: str) -> set[str]:
    """Names that read recorded events: the event lists themselves and their comprehension variables.

    Only a source that ends at the name, or at its recorded-event list, is a source of events:
    `for m in ctx.conv.history` iterates conversation messages, not events, so the boundary is what
    separates the two. A fixture itself is never iterable, so it only counts through `.events`.
    """
    fixtures = _fixture_vars(text)
    lists = _event_list_vars(text)
    for match in re.finditer(rf"for ({_NAME}) in ({_NAME})(\.events)?(?![.\w])", text):
        source = match.group(2)
        if source in lists or (source in fixtures and match.group(3)):
            lists.add(match.group(1))
    return lists


def _view_helpers(text: str) -> set[str]:
    """Names whose own body builds a dict view, so a call to them is a view source."""
    definitions = list(re.finditer(rf"(?m)^[ \t]*(?:async )?def ({_NAME})\(", text))
    asdict_offsets = [m.start() for m in re.finditer(r"dataclasses\.asdict\(", text)]
    helpers = set()
    for position, match in enumerate(definitions):
        # A helper is a view source only when its own body builds the view.
        end = (
            definitions[position + 1].start()
            if position + 1 < len(definitions)
            else len(text)
        )
        if any(match.end() < offset < end for offset in asdict_offsets):
            helpers.add(match.group(1))
    for match in re.finditer(rf"^([ \t]*)({_NAME}) = lambda[^\n]*", text, re.M):
        if "dataclasses.asdict(" in match.group(0):
            helpers.add(match.group(2))
    return helpers


def _dict_view_vars(text: str) -> set[str]:
    """Names bound to a dict view of an event, so a membership test reads dict keys.

    Four spellings name a dict view: an `asdict()` assignment, a variable assigned from a helper
    that returns the dict-view list built from the recorded events, a comprehension variable
    iterating over such a list, and a parameter annotated as a dict whose indexed keys are contract
    fields. The helper name itself is included so an inline call to it, `helper(x)[0]["key"]`, reads
    dict keys too, and a helper that hands back one element of a view list, `return records[0]`, is a
    view source as well.

    Each name is decided from one scan of the text: the whole-text search per match made this
    quadratic on a large module, so the offsets are collected once and compared.
    """
    views = _asdict_bound(text)
    helpers = _view_helpers(text)
    views |= helpers
    # A dict-annotated parameter is a view only when the keys it is indexed with are contract
    # fields; a response-body dict that carries none stays a response body.
    for match in re.finditer(rf"({_NAME}): dict\[str, (?:Any|str)\]", text):
        name = match.group(1)
        keys = "|".join(sorted(FIELD_RENAMES))
        if re.search(rf"{name}\[\"(?:{keys})\"\]", text):
            views.add(name)
    # A parameter annotated as the reader closure is the view list itself, so a helper that takes it
    # and hands back one element reads dict keys.
    for match in re.finditer(
        rf"({_NAME}): Callable\[\[\], list\[dict\[str, (?:Any|str|object)\]\]\]", text
    ):
        views.add(match.group(1))
    # A fixture that hands back the reader closure is a view source too: the test calls it and
    # indexes one record, so the fixture name itself reads dict keys. The closure inside is a nested
    # def, so the outer name is not a helper by the scan above and needs this.
    for match in re.finditer(
        rf"(?:^def |^@pytest\.fixture[^\n]*\ndef )({_NAME})\([^)]*\) -> "
        rf"Callable\[\[\], list\[dict\[str, (?:Any|str|object)\]\]\]:",
        text,
        re.M,
    ):
        views.add(match.group(1))
    for match in re.finditer(rf"\b({_NAME}) = (?:{_NAME}\.)?({_NAME})\(", text):
        if match.group(2) in helpers:
            views.add(match.group(1))
    # One record taken out of a view list is a view itself, so a name bound that way reads the same keys.
    for match in re.finditer(
        rf"\b({_NAME}) = ({_NAME})(?:\([^)\n]*\))?\[(-?\d+)\]", text
    ):
        if match.group(2) in views:
            views.add(match.group(1))
    # A comprehension variable is one element of the list it iterates, an alias names the same
    # object, and `events[0]` is one element of the helper's view list; each is a view when its
    # source is one. Repeat until no new name appears.
    while True:
        added = set()
        for match in re.finditer(rf"for ({_NAME}) in ({_NAME})(?![.\w])", text):
            if match.group(2) in views:
                added.add(match.group(1))
        for match in re.finditer(rf"\b({_NAME}) = ({_NAME})(?:\[\d+\])?(?:\n|$)", text):
            base = match.group(2).split("[", 1)[0]
            if base in views and match.group(2) != match.group(1):
                added.add(match.group(1))
        # A local bound to a call of a view helper holds the view list itself, and one bound to an
        # element of that call is one dict view.
        for match in re.finditer(
            rf"\b({_NAME}) = (?:{_NAME}\.)?({_NAME})\([^()\n]*\)(?:\[\d+\])?(?:\n|$)",
            text,
        ):
            if match.group(2) in views and match.group(2) != match.group(1):
                added.add(match.group(1))
        # A helper that returns one element of a view list is a view source too.
        for match in re.finditer(rf"^\s*return ({_NAME})\[\d+\]", text, re.M):
            if match.group(1).split("[", 1)[0] in views:
                name = re.findall(rf"def ({_NAME})\(", text[: match.start()])
                if name:
                    added.add(name[-1])
        # A name bound to a list of views is read as its elements.
        for match in re.finditer(
            rf"\b({_NAME}) = \[\s*(?:\n\s*)?({_NAME})\s+for\s+({_NAME})\s+in\s+[^\]]*\]",
            text,
        ):
            if match.group(2) == match.group(3) and match.group(3) in views:
                added.add(match.group(1))
        if not added - views:
            break
        views |= added
    return views


def hashed_comparison(text: str, views: set[str], prefix: bool = False) -> str:
    """Rewrite a record comparison whose value can only enter the contract hashed."""
    url_names = {match.group("name") for match in _URL_BINDING.finditer(text)}

    def sub(match: re.Match[str]) -> str:
        # A reader call is the record variable too, so the name is the part before the call.
        base = match.group("var").split("[", 1)[0].split(".", 1)[0].split("(", 1)[0]
        if base not in views:
            return match.group(0)
        field = FIELD_RENAMES.get(match.group("field"), match.group("field"))
        if field not in HASHED_FIELDS:
            return match.group(0)
        value = match.group("value")
        name = value.split("[", 1)[0].split(".", 1)[0].split("(", 1)[0]
        if "http" not in value and name not in url_names:
            return match.group(0)
        # An already-hashed comparison is the hand form of this rule, so a second pass must not
        # wrap it again; re-running the loop on hand content produced nested calls.
        if "hash_query_value(" in value:
            return match.group(0)
        hashed = f"hash_query_value({value})"
        # A source that writes the target as `f"sha256:{...}"` puts the prefix in the stored value,
        # so the assertion has to carry it too. The inner literal uses the other quote style so the
        # f-string does not nest the same quote.
        if prefix:
            inner = value.replace('"', "'") if value.startswith('"') else value
            hashed = f'f"sha256:{{hash_query_value({inner})}}"'
        return f'{match.group("var")}["{field}"] == {hashed}'

    return _HASH_COMPARE.sub(sub, text)


def shape_set(text: str, views: set[str]) -> str:
    """Rewrite an assertion of the retired record key set as an assertion of the contract fields."""

    def sub(match: re.Match[str]) -> str:
        base = match.group("var").split("[", 1)[0].split(".", 1)[0]
        if base not in views:
            return match.group(0)
        names = _RETIRED_NAME.findall(match.group(0))
        if not names or not any(name in FIELD_RENAMES for name in names):
            return match.group(0)
        return f"set({match.group('var')}) == {{f.name for f in dataclasses.fields(AuditEvent)}}"

    return _SHAPE_SET.sub(sub, text)


def detail_map(text: str, views: set[str]) -> str:
    """Rewrite a `key=value` test against the details mapping.

    The mapping is reached either through a name the file bound to it or through a dict view, so both
    spellings read the mapping the contract stores. A pair with no value asserts the key is absent,
    which is the same fact the mapping holds as its own key.
    """
    names = {match.group(1) for match in _DETAIL_MAP.finditer(text)}

    def sub(match: re.Match[str]) -> str:
        key, value, negated, var = (
            match.group(1),
            match.group(2),
            match.group(3),
            match.group(4),
        )
        # A pair read out of a serialized record is the same mapping fact; the name inside the
        # serialization call is the view.
        inner = re.search(r"json\.dumps?\(([^)]+)\)", var)
        if inner:
            var = inner.group(1)
        base = var.split("[", 1)[0].split("(", 1)[0]
        if base in names:
            # The name already names the mapping, so the key is read on it directly.
            prefix = var
        elif base in views:
            # The retired `detail` string is the mapping itself, so a read through it is dropped.
            prefix = f'{base}["details_json"]'
        else:
            return match.group(0)
        key = FIELD_RENAMES.get(key, key)
        op = "!=" if negated else "=="
        if not value:
            return f'"{key}" {("not in" if negated else "in")} {prefix}'
        value = value.strip("'")
        if value == " ":
            return f'"{key}" {("not in" if negated else "in")} {prefix}'
        # A pair written with a trailing separator was read as the start of a field in the retired
        # `detail` string; the mapping holds the field's own value, so the prefix form is the fact.
        if value.endswith("|"):
            return f'{prefix}["{key}"].startswith("{value[:-1]}")'
        return f'{prefix}["{key}"] {op} "{value}"'

    return _DETAIL_PAIR.sub(sub, text)


def _helper_context(text: str) -> str:
    """A helper that builds the mock context the audit path reads binds the shared fixture.

    The helper keeps its own shape: only the binding is added, because a mock slot records nothing an
    assertion can read. A helper that already binds the fixture is left alone, and a helper that
    builds no context is not touched. The binding goes after the `services_required` alias when the
    helper creates one, since `attach_audit` fills the slot on the object it is given.
    """
    out = []
    for block in re.split(r"(?m)^(?=(?:async )?def )", text):
        if "attach_audit(" in block or f"{SLOT_PARAM}=" not in block:
            out.append(block)
            continue
        assignment = re.search(
            rf"^(?P<indent>[ \t]+)(?P<var>{_NAME}) = SimpleNamespace\(", block, re.M
        )
        if not assignment:
            out.append(block)
            continue
        position = block.index(assignment.group(0))
        depth = 1
        cursor = position + assignment.end() - assignment.start()
        while depth:
            depth += block[cursor] == "("
            depth -= block[cursor] == ")"
            cursor += 1
        alias = re.search(
            rf"^[ \t]+{assignment.group('var')}\.services_required = {_NAME}.*\n",
            block[position:],
            re.M,
        )
        line_end = cursor + (1 if block[cursor] == "\n" else 0)
        insert_at = position + alias.end() if alias else line_end
        indent = assignment.group("indent")
        out.append(block[:insert_at])
        out.append(f"{indent}attach_audit({assignment.group('var')})\n")
        out.append(block[insert_at:])
    return "".join(out)


def _view_field(var: str, field: str, dict_views: set[str]) -> str:
    base = var.split("[", 1)[0].split(".", 1)[0].split("(", 1)[0]
    if base in dict_views:
        # The element index the assertion already carried is part of the fact: `lines[0]` is one
        # record, `lines` is the whole list, so the index must survive the rename.
        return f'{var}["{field}"]'
    return f"{var}.{field}"


def _list_view_vars(text: str) -> set[str]:
    """Names bound to the whole view list rather than to one record in it.

    A helper returns the view list, so a name assigned from the helper call names the list, not a
    record; a comprehension that builds the view list names it the same way. Both need the element
    index the retired test had.
    """
    helpers = _view_helpers(text)
    names = set()
    for match in re.finditer(
        rf"^[ \t]*({_NAME}) = (?:{_NAME}\.)?({_NAME})\((?P<rhs>[^\n]*)", text, re.M
    ):
        # An assignment that already takes one element names that record, not the list. The index
        # can sit after the helper argument, so the whole right-hand side is checked.
        if match.group(2) in helpers and "[0]" not in match.group("rhs"):
            names.add(match.group(1))
    for match in re.finditer(
        rf"^[ \t]*({_NAME}) = \[dataclasses\.asdict\(", text, re.M
    ):
        names.add(match.group(1))
    # A filtered copy of the helper's list is still the list, not one record.
    for match in re.finditer(rf"^[ \t]*({_NAME}) = \[[^\]]*\]", text, re.M):
        inner = re.search(rf" for {_NAME} in ({_NAME})\(", match.group(0))
        if inner and inner.group(1) in helpers:
            names.add(match.group(1))
    return names


def _fix_list_reads(text: str, list_vars: set[str]) -> str:
    """Put the record index back on a view read made through a name that holds the whole list."""
    if not list_vars:
        return text
    names = "|".join(sorted(list_vars))
    pattern = re.compile(rf'(?P<var>(?:{names})(?!\[0-9]))\["')
    return pattern.sub(lambda match: f'{match.group("var")}[0]["', text)


def _fixture_vars(text: str) -> set[str]:
    """Names bound to the shared fixture, so a failure injection reaches the stand-in writer."""
    names = set()
    for match in re.finditer(
        rf"\b({_NAME}) = (?:attach_audit\(|build_audit_fixture\()", text
    ):
        # A name bound to the fixture's event list is that list, not the fixture: an element of it
        # is one recorded event, so the rule must not read it as a dict view.
        if ".events" in text[match.end() :].split("\n", 1)[0]:
            continue
        names.add(match.group(1))
    # A helper that binds the fixture on the context attribute names the context, not `ctx.audit`.
    for match in re.finditer(
        rf"\b({_NAME})\.audit = (?:attach_audit\(|build_audit_fixture\()", text
    ):
        names.add(match.group(1))
    # A helper parameter annotated as the fixture is the fixture inside that helper.
    for match in re.finditer(rf"\b({_NAME}): AuditClientFixture", text):
        names.add(match.group(1))
    return names


def _event_params(text: str) -> str:
    """A helper parameter used as `{param}.events` is the fixture, not a mock."""
    views = _dict_view_vars(text)
    if not views:
        return text
    # Names read through `.events`, collected once: a whole-text search per parameter is quadratic.
    event_names = {m.group(1) for m in re.finditer(rf"\b({_NAME})\.events\b", text)}

    def sub(match: re.Match[str]) -> str:
        params = []
        for part in match.group(2).split(","):
            name, _, annotation = part.partition(":")
            if annotation.strip() == "MagicMock" and name.strip() in event_names:
                params.append(f"{name.strip()}: AuditClientFixture")
            else:
                params.append(part)
        return f"def {match.group(1)}(" + ", ".join(params) + ")"

    return re.sub(r"^def (_NAME)\(([^)]*)\)", sub, text, flags=re.M)
