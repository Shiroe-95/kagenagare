"""Secret and PII redaction. Runs BEFORE any text is shown or sent to an LLM."""

from __future__ import annotations

import re

# Order matters: more specific patterns first.
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL),
     "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "[REDACTED_AWS_KEY_ID]"),
    (re.compile(r"(?i)(aws_secret_access_key|secret[_-]?access[_-]?key)(\s*[=:]\s*)\S+"),
     r"\1\2[REDACTED]"),
    (re.compile(r"(?i)\b(AccountKey|SharedAccessKey|Password|Pwd|client_secret)\s*=\s*[^;\s\"']+"),
     r"\1=[REDACTED]"),
    (re.compile(r"(?i)([?&](?:sig|sv|se|token|access_token|api[_-]?key)=)[^&\s\"']+"),
     r"\1[REDACTED]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{10,}"), "Bearer [REDACTED]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_GCP_API_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), "[REDACTED_API_KEY]"),
    # ARNs: keep service/resource, hide the 12-digit account id.
    (re.compile(r"(arn:aws[a-z-]*:[a-z0-9-]+:[a-z0-9-]*:)\d{12}(:)"), r"\1[ACCOUNT]\2"),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"), "[REDACTED_IP]"),
    # Azure subscription / tenant GUIDs inside resource IDs.
    (re.compile(r"(?i)(/subscriptions/)[0-9a-f-]{36}"), r"\1[SUBSCRIPTION]"),
]


def redact(text: str) -> str:
    """Return ``text`` with secrets, keys, tokens, emails and IPs masked."""
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text
