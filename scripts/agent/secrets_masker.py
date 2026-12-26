#!/usr/bin/env python3
"""scripts/agent/secrets_masker.py — Mask sensitive values in log output."""

import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

# Single key-name alternation shared by the keyed patterns (diagmask001 Decision 3).
# The composite names are listed explicitly: quoted-JSON keys must match from the key
# start inside the quotes, so suffix alternation alone cannot reach "client_secret".
_KEY_ALT = (
    "password|passwd|pwd|api[_-]?key|apikey|secret|token|access_token|auth_token|"
    "client_secret|bearer|authorization|credential|private_key"
)

# A quoted value is taken whole; an unquoted one stops at white space.
_ARG_VALUE = r"""(?:"[^"\n]*"|'[^'\n]*'|\S+)"""

# A value named in a sentence: at least 4 printable ASCII characters holding a digit
# or a symbol. Trailing sentence punctuation alone does not count, so an ordinary
# word such as "required." stays readable.
_SENTENCE_VALUE = (
    r"(?=[!-~]{4})(?=[A-Za-z]*(?![.,;:!?)\]'\"`]+(?![!-~]))[!-@\[-`{-~])[!-~]+"
)

# The text between a command name and one of its options, within one command. The
# bound keeps a long line that repeats the command name from a quadratic scan.
_SAME_COMMAND = r"(?:(?!&&)[^\n|;]){0,300}?"

SECRET_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"(?i)((?:password|passwd|pwd)\s*=\s*)(?!>)(\S+)"),
    re.compile(r"(?i)((?:api[_-]?key|apikey)\s*=\s*)(?!>)(\S+)"),
    re.compile(r"(?i)((?:secret|token)\s*=\s*)(?!>)(\S+)"),
    re.compile(r"(?i)(Authorization:\s*\S+\s+)(\S+)"),
    re.compile(r"(?i)(Bearer\s+)(\S+)"),
    re.compile(rf"""(?i)(\"(?:{_KEY_ALT})\"\s*[:,]\s*[\"'])([^\"']+)"""),
    re.compile(
        r"""(?i)((?:password|passwd|pwd|api[_-]?key|apikey|secret|token)\s*:\s*)['"][^'"]*['"]"""
    ),
    re.compile(
        r"(?i)((?:password|passwd|pwd|api[_-]?key|apikey|secret|token)\s*:\s*)(\S+)"
    ),
    re.compile(rf"(?i)((?:{_KEY_ALT})\s*=>\s*)(\S+)"),
    re.compile(
        r"(?i)((?:bearer|authorization|credential|private_key)\s*=\s*)(?!>)(\S+)"
    ),
    re.compile(
        r"(?i)((?:bearer|credential|private_key|access_token|auth_token|client_secret)\s*:\s*)(\S+)"
    ),
    re.compile(r"(?i)((?:authorization)\s*:\s+)(?!(?:Bearer|Basic|Digest)\s)(\S+)"),
    re.compile(
        r"(?i)()(?<![\w.-])eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    ),
    # The lookbehind starts a match only at the beginning of a scheme-character run;
    # without it every start position rescans the whole run (quadratic on long input).
    re.compile(
        r"(?i)((?<![a-z0-9+.-])[0-9+.-]*[a-z][a-z0-9+.-]*://(?:[^/\s:@]+:)?)"
        r"([^/\s@]+)(?=@)"
    ),
    # Prefix-anchored credential formats: GitHub, Anthropic/OpenAI style, AWS access
    # key id, Slack and Google API keys. Each needs a long body, so words such as
    # "task-123" do not match.
    re.compile(
        r"()(?<![A-Za-z0-9_-])(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
        r"|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}|(?:AKIA|ASIA)[0-9A-Z]{16}"
        r"|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35})"
    ),
    # PEM private key blocks, including one cut off before its END line.
    re.compile(
        r"()-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"
    ),
    re.compile(
        r"(?i)((?:aws_)?(?:secret_access_key|secret_key|access_key_id|access_key)"
        r"\s*[=:]\s*)(?![>*])['\"]?([^\s'\"]+)['\"]?"
    ),
    # Full-width separators after the shared key names.
    re.compile(rf"(?i)((?:{_KEY_ALT})[ \t\u3000]*[：＝][ \t\u3000]*){_ARG_VALUE}"),
    # <NAME>_PASS and PASS assignments. A bare lower-case "pass" is left alone, and
    # the ASCII colon is not a separator here: test output prints "PASS: name".
    re.compile(
        rf"((?:(?<=_)(?i:pass)|(?<![A-Za-z0-9_])PASS)[ \t]*[=＝：][ \t]*)(?!>){_ARG_VALUE}"
    ),
    # Japanese and English sentences that state a secret.
    re.compile(
        r"(?i)((?:パスワード|パスフレーズ|暗証番号|トークン|シークレット|APIキー|秘密鍵)"
        r"[ \t\u3000]*(?:は|を|が|[:=：＝])[ \t\u3000]*[「『\"'`]?)" + _SENTENCE_VALUE
    ),
    re.compile(
        r"(?i)((?:password|passphrase|secret|token|api[ _-]?key)[ \t]+is[ \t]+[\"'`]?)"
        + _SENTENCE_VALUE
    ),
    # Credential arguments of command lines.
    re.compile(
        rf"((?<![\w-])(?:curl|wget)(?![\w-]){_SAME_COMMAND}"
        r"""[ \t](?:-[A-Za-z]{0,6}u[ \t]*|--user(?:[ \t]+|=))["']?[^\s:"']*:)"""
        r"""[^\s"']+"""
    ),
    re.compile(
        r"((?<![\w-])--(?:password|passwd|token|api-key|secret)(?:[ \t]+|=))(?!-)"
        + _ARG_VALUE
    ),
    re.compile(rf"((?<![\w-])sshpass[ \t]+-p[ \t]*){_ARG_VALUE}"),
    re.compile(
        rf"((?<![\w-])(?:mysql|mysqldump|mariadb)(?![\w-]){_SAME_COMMAND}[ \t]-p)"
        + _ARG_VALUE
    ),
]


def mask_secrets(text: str) -> str:
    """Mask sensitive values in text using regex patterns."""
    masked = text
    for pattern in SECRET_PATTERNS:
        masked = pattern.sub(lambda m: m.group(1) + "***MASKED***", masked)
    return masked


def detects_secrets(text: str) -> bool:
    """Return True when any SECRET_PATTERNS substitution would change the text."""
    return mask_secrets(text) != text


# The only concrete root in the current source is the stderr log root built by
# StderrLogManager; it is re-derived here instead of importing that module, which
# imports this one (import cycle).
_KNOWN_ROOT = Path(tempfile.gettempdir()) / "mcp_server_logs"


def redact_url(url: str) -> str:
    """Strip userinfo, query, and fragment from a URL, keeping scheme, host, and path."""
    parts = urlsplit(url)
    if not parts.scheme:
        # Not a parseable URL: fall back to the existing userinfo pattern.
        return mask_secrets(url)
    netloc = parts.netloc.rsplit("@", 1)[-1]
    return urlunsplit((parts.scheme, netloc, parts.path, "", ""))


def redact_path(path: str) -> str:
    """Return a logical identifier for a filesystem path, never the absolute path."""
    p = Path(path)
    if p.is_absolute() and _KNOWN_ROOT in p.parents:
        return str(p.relative_to(_KNOWN_ROOT))
    return p.name
