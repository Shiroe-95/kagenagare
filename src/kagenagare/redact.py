"""Secret and PII redaction. Runs BEFORE any text is shown or sent to an LLM.

Input is untrusted and may be very large, so every pattern must run in linear
time: no unbounded quantifiers that can re-scan the same run of characters from
many start positions (hence lookbehinds instead of ``\\b`` before ``[...]+``).
"""

from __future__ import annotations

import re
from collections.abc import Callable

_Repl = str | Callable[[re.Match[str]], str]

_VERSIONISH = re.compile(r"(?i)\b(?:version|ver|v|release|build|driver|runtime)\s*(?:[:=]\s*)?$")
_HEX40 = re.compile(r"[0-9a-fA-F]{40}")


def _ipv4(m: re.Match[str]) -> str:
    """Mask dotted quads that are plausible IPs, keep version strings."""
    ip = m.group(0)
    if any(int(octet) > 255 for octet in ip.split(".")):
        return ip
    if _VERSIONISH.search(m.string[max(0, m.start() - 16) : m.start()]):
        return ip
    return "[REDACTED_IP]"


def _aws_secret(m: re.Match[str]) -> str:
    """Mask bare 40-char base64 tokens shaped like AWS secret access keys."""
    s = m.group(0)
    if _HEX40.fullmatch(s):  # git SHAs, hashes
        return s
    if any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s):
        return "[REDACTED_SECRET]"
    return s


_H = r"[0-9A-Fa-f]{1,4}"
_KV_KEYS = r"AccountKey|SharedAccessKey|Passw(?:or)?d|Pwd|client_secret|api[_-]?secret"

# Order matters: more specific patterns first.
_PATTERNS: list[tuple[re.Pattern[str], _Repl]] = [
    (
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[^-]|-(?!----))*"
            r"-----END [A-Z ]*PRIVATE KEY-----"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    # Truncated key (no END marker), e.g. a log line cut by the cloud API.
    (
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:\\[nr]|\s)*[A-Za-z0-9+/=]{16,}"
            r"[A-Za-z0-9+/=\s\\]*"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
        "[REDACTED_JWT]",
    ),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "[REDACTED_AWS_KEY_ID]"),
    (
        re.compile(
            r"(?i)(aws_secret_access_key|secret[_-]?access[_-]?key)"
            r"([\"']?\s*[=:]\s*[\"']?)[^\s\"',;]+"
        ),
        r"\1\2[REDACTED]",
    ),
    # key="quoted value" / key: 'quoted value' (values may contain spaces)
    (re.compile(rf"(?i)((?:{_KV_KEYS})[\"']?\s*[:=]\s*)\"(?:[^\"\\\n]|\\.)*\""), r'\1"[REDACTED]"'),
    (re.compile(rf"(?i)((?:{_KV_KEYS})[\"']?\s*[:=]\s*)'(?:[^'\\\n]|\\.)*'"), r"\1'[REDACTED]'"),
    (re.compile(rf"(?i)({_KV_KEYS})([\"']?\s*[:=]\s*)(?![\"'])[^;\s\"',&]+"), r"\1\2[REDACTED]"),
    # URL / SAS query parameters (also when the token string starts with them).
    (
        re.compile(
            r"(?i)(?<![\w-])((?:sig|sv|se|(?:access_|refresh_|id_)?token|api[_-]?key)=)"
            r"[^&\s\"']+"
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"(?i)(\b(?:proxy-)?authorization[\"']?\s*[:=]\s*[\"']?"
            r"(?:basic|bearer|digest|token|sharedkey|sharedaccesssignature|apikey)\s+)"
            r"[^\s\"',;]+"
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"(?i)((?<![\w-])(?:x-api-key|x-functions-key|ocp-apim-subscription-key|"
            r"api[_-]?key)[\"']?\s*[:=]\s*[\"']?)[^\s\"',;&]+"
        ),
        r"\1[REDACTED]",
    ),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{10,}"), "Bearer [REDACTED]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_GCP_API_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), "[REDACTED_API_KEY]"),
    # Bare AWS secret access key (40 chars base64, mixed case + digit).
    (re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{40}(?![A-Za-z0-9+/=])"), _aws_secret),
    # Password in URL userinfo: scheme://user:PASSWORD@host -> keep user and host.
    (
        re.compile(r"(?i)(?<![a-z0-9+.-])([a-z][a-z0-9+.-]*://[^\s:/@\"'<>]*:)[^\s/\"'<>]*@"),
        r"\1[REDACTED]@",
    ),
    # ARNs: keep service/resource, hide the 12-digit account id.
    (re.compile(r"(arn:aws[a-z-]*:[a-z0-9-]+:[a-z0-9-]*:)\d{12}(:)"), r"\1[ACCOUNT]\2"),
    (
        re.compile(
            r"(?i)(\b(?:aws[_ ]?)?account(?:[ _-]?id)?[\"']?\s*(?:[:=#]\s*)?[\"']?)"
            r"\d{12}\b"
        ),
        r"\1[ACCOUNT]",
    ),
    (re.compile(r"\b\d{12}(?=\.dkr\.ecr\.)"), "[ACCOUNT]"),
    (re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[REDACTED_EMAIL]"),
    (
        re.compile(
            rf"(?<![\w:.])(?:(?:{_H}:){{7}}{_H}|(?:{_H}:){{1,7}}:(?:{_H}(?::{_H}){{0,5}})?"
            rf"|::{_H}(?::{_H}){{0,6}})(?![\w:.])"
        ),
        "[REDACTED_IP]",
    ),
    (re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"), _ipv4),
    # Azure subscription / tenant GUIDs inside resource IDs.
    (re.compile(r"(?i)(/subscriptions/)[0-9a-f-]{36}"), r"\1[SUBSCRIPTION]"),
]


def redact(text: str) -> str:
    """Return ``text`` with secrets, keys, tokens, emails and IPs masked."""
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text
