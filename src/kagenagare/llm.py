"""Optional AI root-cause analysis. Opt-in only; input is always redacted first.

Uses the Anthropic Messages API over plain HTTPS (stdlib only, no SDK). The model
is configurable so the project does not break when model names change.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .models import Diagnosis
from .redact import redact

API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_ERROR_CHARS = 4000

SYSTEM = (
    "You are a senior data engineer diagnosing a failed cloud data pipeline run. "
    "Use ONLY the evidence given. Say what is a fact, what is a hypothesis, and what is "
    "unknown. Be concise: likely root cause, how to confirm it, smallest safe fix. "
    "Never invent log lines, versions or resource names."
)


class LLMError(RuntimeError):
    pass


def build_prompt(d: Diagnosis) -> str:
    e = d.event
    # Redact the full text first (so a secret is seen whole), truncate, then redact
    # the whole prompt again (other fields, and anything a cut could expose).
    err = redact(f"{e.error_code} {e.message}".strip())[:MAX_ERROR_CHARS]
    return redact(
        f"Cloud: {e.cloud.value}\nService: {e.service}\nPipeline: {e.pipeline}\n"
        f"Status: {e.status}\nActivity: {e.activity or '-'}\n"
        f"Rule-based category: {d.category.value} (confidence {d.confidence:.2f})\n"
        f"Error text (redacted):\n{err}\n"
    )


def _scrub(msg: str, key: str) -> str:
    return redact(msg.replace(key, "[REDACTED]"))


def analyze(d: Diagnosis, model: str | None = None, timeout: float = 60.0) -> str:
    """Return the model's analysis. Raises only :class:`LLMError`, never echoing the key."""
    key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        raise LLMError("ANTHROPIC_API_KEY is not set; --llm needs it.")
    if not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        raise LLMError("ANTHROPIC_API_KEY contains invalid characters (whitespace/control).")
    try:
        return _call(d, key, model, timeout)
    except LLMError:
        raise
    except urllib.error.HTTPError as exc:
        raise LLMError(f"LLM request failed: HTTP {exc.code}") from None
    except Exception as exc:  # noqa: BLE001 - never crash the CLI, never chain the key
        detail = _scrub(str(exc), key)
        raise LLMError(f"LLM request failed: {type(exc).__name__}: {detail}") from None


def _call(d: Diagnosis, key: str, model: str | None, timeout: float) -> str:
    body = json.dumps(
        {
            "model": model or os.environ.get("KAGENAGARE_MODEL", DEFAULT_MODEL),
            "max_tokens": 700,
            "system": SYSTEM,
            "messages": [{"role": "user", "content": build_prompt(d)}],
        }
    ).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        method="POST",
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
            "user-agent": "kagenagare",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.load(resp)
    content = payload.get("content") if isinstance(payload, dict) else None
    if not isinstance(content, list):
        raise LLMError("LLM response had an unexpected shape.")
    parts = [
        str(b.get("text") or "") for b in content if isinstance(b, dict) and b.get("type") == "text"
    ]
    return "\n".join(parts).strip()
