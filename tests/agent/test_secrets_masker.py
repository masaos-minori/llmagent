"""Unit tests for agent.secrets_masker.mask_secrets."""

import os
import random
import re
import tempfile
import time
from pathlib import Path

import pytest
from agent.secrets_masker import (
    SECRET_PATTERNS,
    mask_secrets,
    redact_path,
    redact_url,
)


class TestMaskSecrets:
    """Tests for mask_secrets masking behavior."""

    @pytest.mark.parametrize(
        "input_text,expected",
        [
            # Short values — the case the old code leaked
            ("token=abc", "token=***MASKED***"),
            ("secret=x", "secret=***MASKED***"),
            # Long values
            ("api_key=sk-1234567890abcdef", "api_key=***MASKED***"),
            ("GITHUB_TOKEN=ghp_abcdef123", "GITHUB_TOKEN=***MASKED***"),
            # Mixed-case keys
            ("PASSWORD=hunter2", "PASSWORD=***MASKED***"),
            ("Api_Key=abc123", "Api_Key=***MASKED***"),
            # Value with spaces (\S+ stops at whitespace — only "abc" masked)
            ("token=abc def", "token=***MASKED*** def"),
        ],
    )
    def test_masks_secret_values(self, input_text: str, expected: str) -> None:
        """Secret values are fully masked regardless of length."""
        result = mask_secrets(input_text)
        assert result == expected

    @pytest.mark.parametrize(
        "input_text,expected",
        [
            # REQ-002: Authorization: Bearer <token>
            (
                "Authorization: Bearer dGhpczBzZWNyZXQ=",
                "Authorization: Bearer ***MASKED***",
            ),
            # REQ-003: generic Authorization: <scheme> <token>
            (
                "Authorization: Basic YWxsb246cGFzcw==",
                "Authorization: Basic ***MASKED***",
            ),
            ("Authorization: Digest abc123def", "Authorization: Digest ***MASKED***"),
            # REQ-004: standalone Bearer <token> (no Authorization: prefix)
            ("Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig", "Bearer ***MASKED***"),
        ],
    )
    def test_bearer_header_shapes(self, input_text: str, expected: str) -> None:
        """Bearer-header and standalone bearer-token shapes are masked."""
        result = mask_secrets(input_text)
        assert result == expected

    def test_no_secret_returns_unchanged(self) -> None:
        """Text with no secrets is returned unchanged."""
        text = "hello world"
        assert mask_secrets(text) == text

    def test_empty_string_returns_unchanged(self) -> None:
        """Empty string returns empty string."""
        assert mask_secrets("") == ""

    def test_arbitrary_text_never_raises(self) -> None:
        """Arbitrary text never raises."""
        random_text = os.urandom(100).decode("latin-1")
        result = mask_secrets(random_text)
        assert isinstance(result, str)

    def test_short_value_full_masking(self) -> None:
        """Short values must have NO characters of the secret value survive."""
        for short_val in ["abc", "x", "1", "a"]:
            result = mask_secrets(f"token={short_val}")
            assert short_val not in result, f"Value '{short_val}' leaked in: {result}"
            assert "***MASKED***" in result


class TestJsonSecretMasking:
    """REQ-004: JSON-style secret values for known key names are masked.

    Covers both `:` and `,` separators and multiple known key names while leaving
    non-secret quoted values untouched (no false positives).
    """

    @pytest.mark.parametrize(
        "input_text,expected",
        [
            ('{"token": "abc123"}', '{"token": "***MASKED***"}'),
            ('"api_key":"xyz"', '"api_key":"***MASKED***"'),
            (
                '{"password": "pw", "name": "John"}',
                '{"password": "***MASKED***", "name": "John"}',
            ),
            ('{"secret":"s3cr3t"}', '{"secret":"***MASKED***"}'),
            (
                '{"api_key": "AKIA123", "region": "us-east-1"}',
                '{"api_key": "***MASKED***", "region": "us-east-1"}',
            ),
        ],
    )
    def test_json_secret_values_are_masked(
        self, input_text: str, expected: str
    ) -> None:
        result = mask_secrets(input_text)
        assert result == expected
        assert "***MASKED***" in result

    @pytest.mark.parametrize(
        "key_name",
        [
            "token",
            "api_key",
            "apikey",
            "api-key",
            "password",
            "passwd",
            "pwd",
            "secret",
        ],
    )
    def test_json_known_key_names_all_masked(self, key_name: str) -> None:
        input_text = f'{{"{key_name}": "value"}}'
        result = mask_secrets(input_text)
        assert "***MASKED***" in result
        assert "value" not in result

    def test_non_secret_stderr_sample_unchanged(self) -> None:
        """REQ-003: a plausible stderr line without a known-secret-key + quoted
        value is returned unchanged (no false positive)."""
        sample = (
            "2026-10-18 12:00:00 INFO request handled "
            "path=/api/items status=200 duration_ms=12 "
            'user="John Doe" role="assistant"'
        )
        assert mask_secrets(sample) == sample

    def test_pattern_count_matches_inventory(self) -> None:
        """REQ-006: the pattern inventory is 25 (8 secmask001 patterns, six diagmask001
        shapes, the prefixed-token, private-key and access-key patterns, and eight
        memmask001 patterns); no stray bare-token pattern slipped in."""
        from agent.secrets_masker import SECRET_PATTERNS

        assert len(SECRET_PATTERNS) == 25


class TestColonFormMasking:
    """Colon-separated `key: value` forms are masked like their `key=value` forms.

    Pins the recorded whitespace decision: quoted values are masked in full
    including whitespace; unquoted values stop at the first whitespace or newline.
    """

    @pytest.mark.parametrize(
        "input_text,expected",
        [
            ("password: hunter2", "password: ***MASKED***"),
            ("token: abc123", "token: ***MASKED***"),
            # Key suffixes match without word boundaries, as in the = patterns
            ("access_token: abc", "access_token: ***MASKED***"),
            ("X-Api-Key: abc", "X-Api-Key: ***MASKED***"),
            # Case-insensitive, spaces around the colon
            ("PWD : s3cret", "PWD : ***MASKED***"),
        ],
    )
    def test_unquoted_colon_forms(self, input_text: str, expected: str) -> None:
        result = mask_secrets(input_text)
        assert result == expected

    @pytest.mark.parametrize(
        "input_text,expected",
        [
            ("api_key: 'abc def'", "api_key: ***MASKED***"),
            ('password: "two words"', "password: ***MASKED***"),
        ],
    )
    def test_quoted_colon_forms(self, input_text: str, expected: str) -> None:
        result = mask_secrets(input_text)
        assert result == expected
        assert '"' not in result and "'" not in result

    def test_whitespace_decision_pinned(self) -> None:
        """Unquoted values stop at whitespace/newline; the next line survives."""
        assert mask_secrets("token: abc def") == "token: ***MASKED*** def"
        masked = mask_secrets("password: hunter2\npath=/api/items status=200")
        first, second = masked.splitlines()
        assert first == "password: ***MASKED***"
        assert second == "path=/api/items status=200"

    def test_bearer_ordering_no_partial_leak(self) -> None:
        """The Bearer pattern runs before the colon patterns; no value part survives."""
        masked = mask_secrets("token: Bearer abc123")
        assert "abc123" not in masked
        auth = mask_secrets("Authorization: Bearer abc123")
        assert auth.startswith("Authorization: Bearer")
        assert "abc123" not in auth

    def test_idempotence_double_application(self) -> None:
        """Applying the masker twice equals applying it once."""
        samples = [
            "token: abc123",
            "api_key: 'abc def'",
            (
                "2026-10-18 12:00:00 INFO request handled "
                "path=/api/items status=200 duration_ms=12 "
                'user="John Doe" role="assistant"'
            ),
        ]
        for sample in samples:
            once = mask_secrets(sample)
            assert mask_secrets(once) == once


class TestExtendedShapeMasking:
    """diagmask001 REQ-003/REQ-005: the extended pattern inventory masks the new
    shapes with no part of the secret left, keeps the empty-value exemption, and
    stays idempotent. Red until the extended SECRET_PATTERNS land (Plan Phase 1).
    """

    @pytest.mark.parametrize(
        "input_text,value",
        [
            ("authorization=xyz", "xyz"),
            ("credential=xyz", "xyz"),
            ("private_key=xyz", "xyz"),
            ("bearer=xyz", "xyz"),
            ("authorization: xyz", "xyz"),
            ("credential: abc", "abc"),
            ("private_key: abc", "abc"),
            ('{"authorization": "xyz"}', "xyz"),
            ('{"credential": "xyz"}', "xyz"),
            ('{"private_key": "xyz"}', "xyz"),
            # Composite quoted-JSON keys: not masked by the 8-pattern inventory
            # today, but refused by the old diagnostic guard (REQ-002).
            ('{"access_token": "xyz"}', "xyz"),
            ('{"auth_token": "xyz"}', "xyz"),
            ('{"client_secret": "xyz"}', "xyz"),
        ],
    )
    def test_new_key_names_masked(self, input_text: str, value: str) -> None:
        """New key names mask in the =, : and quoted-JSON forms."""
        result = mask_secrets(input_text)
        assert value not in result
        assert "***MASKED***" in result

    def test_arrow_separator(self) -> None:
        """REQ-003: the `=>` separator masks the value."""
        assert mask_secrets("api_key => topsecretxyz") == "api_key => ***MASKED***"

    def test_bare_jwt_masked(self) -> None:
        """A three-segment eyJ token in prose is fully masked; a shorter eyJ
        word stays unchanged."""
        token = "eyJhbGciOiJIUzI1NiJ9.c2VjcmV0cGF5bG9hZA.qS3pR8xYvZ0aB1cD2eF3gH4i"
        result = mask_secrets(f"the token is {token}")
        assert "eyJ" not in result
        assert result == "the token is ***MASKED***"
        assert mask_secrets("retry eyJabc counter") == "retry eyJabc counter"

    def test_url_credential_masked(self) -> None:
        """Only the password segment of a scheme://user:password@host URL is
        masked; a plain URL without userinfo is unchanged."""
        result = mask_secrets("postgres://admin:s3cr3tpw@db:5432/x")
        assert "s3cr3tpw" not in result
        assert result == "postgres://admin:***MASKED***@db:5432/x"
        plain = "https://example.com/api/items"
        assert mask_secrets(plain) == plain

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("x=https://LONECRED@h/p", "x=https://***MASKED***@h/p"),
            (
                "raw=https://RAWJWTTOKENEXAMPLEABC123@svc.io/x",
                "raw=https://***MASKED***@svc.io/x",
            ),
            ("redis://:pw@host:6379/0", "redis://***MASKED***@host:6379/0"),
        ],
    )
    def test_bare_password_url_masked(self, raw: str, expected: str) -> None:
        """A bare-password userinfo (scheme://token@host) is masked like the
        colon form (secmask002 REQ-001)."""
        result = mask_secrets(raw)
        assert result == expected

    def test_username_only_userinfo_is_masked(self) -> None:
        """Accepted over-mask: username-only userinfo is masked too, matching
        _redact_remote_url in mcp_servers/git/write_reconciliation.py."""
        assert (
            mask_secrets("ssh://git@github.com/o/r.git")
            == "ssh://***MASKED***@github.com/o/r.git"
        )

    @pytest.mark.parametrize(
        "text",
        [
            "https://example.com/api/items",
            "https://example.com:8080/a?e=a@b.co",
            "mail a@b.com",
            "a_b@domain.org",
        ],
    )
    def test_userinfo_negative_cases(self, text: str) -> None:
        """Plain URLs (host:port, query with @) and bare emails are unchanged
        (secmask002 REQ-003)."""
        assert mask_secrets(text) == text

    def test_scheme_preserved_with_authorization_key(self) -> None:
        """The extended authorization key names must not mask the scheme keyword
        the pre-existing Authorization pattern already handles (secmask001 AC-4)."""
        assert (
            mask_secrets("Authorization: Bearer abc123")
            == "Authorization: Bearer ***MASKED***"
        )

    def test_empty_json_value_not_masked(self) -> None:
        """UNK-01 exemption: an empty quoted-JSON value is returned unchanged."""
        assert mask_secrets('{"token": ""}') == '{"token": ""}'
        assert mask_secrets('{"password": ""}') == '{"password": ""}'

    def test_extended_idempotence(self) -> None:
        """AC-5: applying the masker twice equals applying it once for every new
        shape."""
        samples = [
            "api_key => topsecretxyz",
            "the token is eyJhbGciOiJIUzI1NiJ9.c2VjcmV0cGF5bG9hZA.qS3pR8xYvZ0aB1cD2eF3gH4i",
            "postgres://admin:s3cr3tpw@db:5432/x",
            "https://LONECRED@h/p",
            '{"credential": "hunter2"}',
            "authorization: abcdefghijkl",
            '{"private_key": "abc"}',
        ]
        for sample in samples:
            once = mask_secrets(sample)
            assert mask_secrets(once) == once

    def test_large_input_terminates(self) -> None:
        """Plan Risks 4: a 10 000-char mixed payload completes and stays
        idempotent."""
        chunk = (
            "token=abcdefghij api_key => xyz123 credential: abcdefgh "
            '{"note": "postgres://u:p@h/x"} '
        )
        payload = (chunk * 300)[:10000]
        assert len(payload) == 10000
        result = mask_secrets(payload)
        assert isinstance(result, str)
        assert mask_secrets(result) == result


# The URL userinfo pattern as it was before it was anchored to the start of a
# scheme-character run. It is kept only to check that the anchored pattern masks the
# same text; it is quadratic on long input, so run it on short inputs only.
_PRE_FIX_URL_USERINFO = re.compile(
    r"(?i)([a-z][a-z0-9+.-]*://(?:[^/\s:@]+:)?)([^/\s@]+)(?=@)"
)
_URL_USERINFO = next(p for p in SECRET_PATTERNS if "://" in p.pattern)


def _sub(pattern: re.Pattern[str], text: str) -> str:
    return pattern.sub(lambda m: m.group(1) + "***MASKED***", text)


class TestUrlUserinfoParity:
    """The anchored URL userinfo pattern masks exactly what the pre-fix pattern did."""

    @pytest.mark.parametrize(
        "text",
        [
            "postgres://admin:s3cr3tpw@db:5432/x",
            "https://LONECRED@h/p",
            "HTTP://USER:PW@HOST/x",
            "1http://u:p@h",
            "9+8-7.x://u:p@h",
            "a+b.c-d://user:pw@h",
            "see https://u:p@h and ftp://v:q@g",
            "no scheme u:p@h",
            "://u:p@h",
            "http://host/path",
            "http://host:80@",
            "",
            "x" * 50 + "://u:p@h",
        ],
    )
    def test_fixed_forms_match_pre_fix_output(self, text: str) -> None:
        assert _sub(_URL_USERINFO, text) == _sub(_PRE_FIX_URL_USERINFO, text), repr(
            text
        )

    def test_userinfo_is_masked_by_the_anchored_pattern(self) -> None:
        masked = _sub(_URL_USERINFO, "postgres://admin:s3cr3tpw@db:5432/x")
        assert masked == "postgres://admin:***MASKED***@db:5432/x"

    def test_generated_corpus_matches_pre_fix_output(self) -> None:
        rng = random.Random(20261113)
        pieces = list("abxX12+.-:/@ ") + ["://", "http", "@h", "u:p@"]
        for _ in range(20_000):
            text = "".join(rng.choice(pieces) for _ in range(rng.randint(0, 30)))
            assert _sub(_URL_USERINFO, text) == _sub(_PRE_FIX_URL_USERINFO, text), repr(
                text
            )


def _best_time(pattern: re.Pattern[str], text: str, repeats: int = 3) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        _sub(pattern, text)
        best = min(best, time.perf_counter() - start)
    return best


class TestUrlUserinfoScaling:
    """The URL userinfo scan stays linear on a long run of scheme characters."""

    @pytest.mark.parametrize("unit", ["x", "1", "a."])
    def test_cost_is_not_superlinear_in_run_length(self, unit: str) -> None:
        small = (unit * 10_000)[:10_000]
        large = (unit * 20_000)[:20_000]
        t_small = _best_time(_URL_USERINFO, small)
        t_large = _best_time(_URL_USERINFO, large)
        # Doubling the input costs about 2x when linear and about 4x when quadratic;
        # the additive slack keeps millisecond-scale timings from failing the ratio.
        assert t_large <= 3 * t_small + 0.05, (t_small, t_large)
        assert t_large < 2.0, t_large


class TestUrlRedaction:
    """REQ-001: redact_url strips userinfo, query, and fragment while keeping
    scheme, host, and path; a non-URL value falls back to the userinfo pattern."""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (
                "https://admin:s3cr3tpw@db.example.com:5432/x?token=abc#frag",
                "https://db.example.com:5432/x",
            ),
            ("https://user@host/path?secret=1", "https://host/path"),
            ("postgres://admin:pw@db:5432/x", "postgres://db:5432/x"),
            ("https://example.com/api/items", "https://example.com/api/items"),
            ("https://example.com/a?token=xyz", "https://example.com/a"),
            ("https://example.com/a#frag", "https://example.com/a"),
        ],
    )
    def test_strips_userinfo_query_fragment(self, raw: str, expected: str) -> None:
        assert redact_url(raw) == expected

    def test_non_url_falls_back_to_userinfo_pattern(self) -> None:
        """A value that is not a parseable URL keeps the existing masking behavior."""
        assert redact_url("x=https://LONECRED@h/p") == "x=https://***MASKED***@h/p"

    def test_redaction_leak_cases(self) -> None:
        for raw in [
            "https://admin:s3cr3tpw@db.example.com/x?token=abc#frag",
            "redis://:pw@host:6379/0?db=secret",
        ]:
            result = redact_url(raw)
            for part in ("s3cr3tpw", "pw", "token=abc", "db=secret", "#frag"):
                assert part not in result, f"{part} leaked in: {result}"


class TestPathRedaction:
    """REQ-001: redact_path returns a logical identifier — basename, or a
    root-relative id under the known root — never the absolute path."""

    def test_basename_form(self) -> None:
        assert redact_path("/opt/llm/secrets/token.txt") == "token.txt"

    def test_root_relative_form_under_known_root(self) -> None:
        root = Path(tempfile.gettempdir()) / "mcp_server_logs"
        assert redact_path(f"{root}/server_key/stderr.log") == "server_key/stderr.log"

    def test_absolute_path_never_returned(self) -> None:
        result = redact_path("/opt/llm/conf.d/secret.toml")
        assert result == "secret.toml"
        assert not result.startswith("/")


class TestRedactBeforeTruncate:
    """AC-2: helpers do not truncate themselves; consumers truncate after redaction,
    so a truncated result contains no secret part."""

    def test_redact_then_truncate_leaks_nothing(self) -> None:
        raw = "https://admin:s3cr3tpw@db.example.com/x?token=abc#frag"
        truncated = redact_url(raw)[:20]
        assert truncated == "https://db.example.c"
        assert "s3cr3tpw" not in truncated

    def test_path_redact_then_truncate(self) -> None:
        raw = "/opt/llm/secrets/token.txt"
        truncated = redact_path(raw)[:8]
        assert truncated == "token.tx"
        assert "/opt" not in truncated


@pytest.mark.parametrize(
    "secret",
    [
        "ghp_" + "a1B2" * 9,
        "github_pat_" + "a1_B" * 9,
        "sk-ant-" + "a1B2" * 9,
        "sk-proj-" + "a1B2" * 9,
        "AKIA" + "ABCD1234" * 2,
        "xoxb-1234567890-abcdefghij",
        "AIza" + "a" * 35,
        "-----BEGIN RSA PRIVATE KEY-----\nMIIabc\n-----END RSA PRIVATE KEY-----",
    ],
)
def test_prefixed_credentials_are_masked(secret: str) -> None:
    from agent.secrets_masker import mask_secrets

    masked = mask_secrets(f"value {secret} end")

    assert secret not in masked
    assert mask_secrets(masked) == masked


def test_access_key_assignment_is_masked_and_prose_is_unchanged() -> None:
    from agent.secrets_masker import mask_secrets

    assert "abc/def" not in mask_secrets("aws_secret_access_key = abc/def+ghi")
    prose = "see task-123, ask-the-user and the sk-test fixture"
    assert mask_secrets(prose) == prose


class TestMemoryMasking:
    """memmask001: full-width, sentence and command-line credential forms.

    Every value is fake.
    """

    @pytest.mark.parametrize(
        ("text", "secret"),
        [
            ("パスワードは hunter2 です", "hunter2"),
            ("パスワード：hunter2", "hunter2"),
            ("暗証番号は「4821」です", "4821"),
            ("APIキーを abc-12345 に変えた", "abc-12345"),
            ("password：hunter2", "hunter2"),
            ("password＝hunter2", "hunter2"),
            ('password： "two words"', "two words"),
            ("the password is hunter2", "hunter2"),
            ("the api key is 'ab_cd_ef'", "ab_cd_ef"),
            ("DB_PASS=hunter2", "hunter2"),
            ("db_pass=hunter2", "hunter2"),
            ("PASS=hunter2", "hunter2"),
            ("curl -u admin:hunter2 http://h/x", "hunter2"),
            ("curl -sSu admin:hunter2 http://h/x", "hunter2"),
            ('curl "http://h/x?a=1&b=2" --user admin:hunter2', "hunter2"),
            ("wget --user=admin:hunter2 http://h/x", "hunter2"),
            ("curl --password hunter2 http://h/x", "hunter2"),
            ("tool --passwd hunter2", "hunter2"),
            ("tool --token hunter2", "hunter2"),
            ("tool --api-key 'hunter two'", "hunter two"),
            ("tool --secret=hunter2", "hunter2"),
            ("sshpass -p hunter2 ssh host", "hunter2"),
            ("mysql -u root -phunter2 db", "hunter2"),
            ("mysqldump -phunter2 db", "hunter2"),
            ("mariadb -phunter2", "hunter2"),
        ],
    )
    def test_masks_the_value(self, text: str, secret: str) -> None:
        masked = mask_secrets(text)

        assert secret not in masked
        assert "***MASKED***" in masked
        assert mask_secrets(masked) == masked

    @pytest.mark.parametrize(
        "text",
        [
            "パスワードは忘れました",
            "パスワードは abc です",
            "the password is required",
            "the password is required.",
            "the token is expired",
            "git push -u origin main",
            "docker run -u 1000:1000 image",
            "curl http://h/x && docker run -u 1000:1000 image",
            "curl -u admin http://h/x",
            "echo pw | docker login --password-stdin",
            "bypass=true",
            "tests pass=12",
            "PASS: test_login",
            "mkdir -p dir",
            "mysql -p dbname",
            "mysql -P3306 -h host",
            "ssh -p 22 host",
        ],
    )
    def test_leaves_ordinary_text_unchanged(self, text: str) -> None:
        assert mask_secrets(text) == text

    @pytest.mark.parametrize(
        "unit",
        [
            "curl ",
            "mysql ",
            "PASS ",
            "a_pass ",
            "パスワード ",
            "token is ",
            "password： ",
        ],
    )
    def test_long_input_finishes_quickly(self, unit: str) -> None:
        text = (unit * 40_000)[:40_000]
        start = time.perf_counter()
        mask_secrets(text)

        assert time.perf_counter() - start < 5.0

    def test_long_value_without_digit_or_symbol_finishes_quickly(self) -> None:
        text = "token is " + "a" * 40_000 + " token is " + "." * 40_000
        start = time.perf_counter()
        mask_secrets(text)

        assert time.perf_counter() - start < 5.0
