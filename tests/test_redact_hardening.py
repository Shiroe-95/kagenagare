"""Redaction coverage, false positives, idempotency and linear-time behaviour on adversarial input."""

import time

import pytest

from kagenagare.redact import redact

_EMAIL = "ops" + "@" + "example.com"  # built at runtime: no literal address


# ---- redaction: false negatives -----------------------------------------------
@pytest.mark.parametrize(
    "text,secret",
    [
        (
            (
                '{"private_key": "-----BEGIN PRIVATE KEY-----\\nMIIEvQIBADANBgkqhkiG\\n'
                '-----END PRIVATE KEY-----\\n"}'
            ),
            "MIIEvQIBADANBgkqhkiG",
        ),
        ("-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEAtruncatedKEYbody", "MIIEpAIBAAKCAQEA"),
        (
            (
                "DefaultEndpointsProtocol=https;AccountName=acct;AccountKey=ABCdef123+/xyz==;"
                "EndpointSuffix=core.windows.net"
            ),
            "ABCdef123+/xyz==",
        ),
        ("secret wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY used", "wJalrXUtnFEMI/K7MDENG"),
        ('"SecretAccessKey": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"', "bPxRfiCYEXAMPLEKEY"),
        ("Authorization: Basic dXNlcjpwYXNzd29yZA==", "dXNlcjpwYXNzd29yZA"),
        ("redis://:s3cretpw@redis-cache:6379/0", "s3cretpw"),
        ("postgres://admin:p@ss!word@db.internal:5432/x", "ss!word"),
        ("sig=AbCdEf%2FGh%3D&se=2026-12-31&sv=2022-11-02", "AbCdEf%2FGh%3D"),
        ("connect to 2001:db8:85a3::8a2e:370:7334 failed", "2001:db8:85a3::8a2e:370:7334"),
        ("connect to 2001:0db8:85a3:0000:0000:8a2e:0370:7334 failed", "0db8:85a3:0000"),
        ("AWS account 123456789012 lacks permission", "123456789012"),
        ("pull 123456789012.dkr.ecr.us-east-1.amazonaws.com/img failed", "123456789012"),
        ("x-api-key: abcd1234efgh5678ijkl", "abcd1234efgh5678ijkl"),
        ('{"x-api-key": "abcd1234efgh5678ijkl"}', "abcd1234efgh5678ijkl"),
        ('{"password": "hunter2 with spaces"}', "with spaces"),
        ("password: hunter2hunter2", "hunter2hunter2"),
    ],
)
def test_redact_false_negatives(text, secret):
    assert secret not in redact(text)


def test_redact_url_password_keeps_host():
    out = redact("jdbc:postgresql://admin:Sup3rS3cret@db.internal:5432/x")
    assert "Sup3rS3cret" not in out and "db.internal:5432" in out


# ---- redaction: false positives -----------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "glue version 3.3.0.1 on spark",
        "library version: 1.2.3.4 loaded",
        "commit abcdef0123456789abcdef0123456789abcdef01",
        "trace 4bf92f3577b34da6a3ce929d0e0e4736",
        "Processed 123456789012 bytes",
        "started at 2026-12-01T03:00:00Z",
        "Basic authentication failed for user",
        "Scala type x :: Int",
    ],
)
def test_redact_keeps_diagnostic_text(text):
    assert redact(text) == text


# ---- redaction: idempotency, robustness, speed --------------------------------
_SAMPLES = [
    f"AKIAABCDEFGHIJKLMNOP {_EMAIL} 10.0.0.1 2001:db8::1",
    "Authorization: Bearer abcdefghijklmnop12345",
    "Authorization: Basic dXNlcjpwYXNzd29yZA==",
    "postgres://admin:p@ss@db.internal:5432/x",
    '{"password": "a b", "x-api-key": "k1234567"}',
    "-----BEGIN PRIVATE KEY-----\nMIIabcdefghijklmnopq",
    "arn:aws:iam::123456789012:role/etl account 123456789012",
    "?sig=abc&sv=2022 AccountKey=xyz== wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
]


@pytest.mark.parametrize("text", _SAMPLES)
def test_redact_is_idempotent(text):
    once = redact(text)
    assert redact(once) == once


@pytest.mark.parametrize(
    "adv",
    [
        "a" * 200_000,
        "a." * 100_000,
        "1." * 100_000,
        "a-" * 100_000,
        "a+" * 100_000,
        "a@" * 100_000,
        "x" * 100_000 + "@" + "a." * 50_000,
        "-----BEGIN PRIVATE KEY-----" * 7_500,
        "-----BEGIN PRIVATE KEY-----" + "A" * 200_000,
        "1:" * 100_000,
        "a:" * 100_000,
        "a://b:" * 35_000,
        "password: " * 20_000,
        "Authorization: Basic " * 10_000,
        "\x00\ud800 \u202e" * 50_000,
    ],
)
def test_redact_is_linear_on_adversarial_input(adv):
    t = time.perf_counter()
    redact(adv)
    assert time.perf_counter() - t < 2.0
