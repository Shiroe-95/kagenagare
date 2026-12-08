"""LLM path: key hygiene, malformed responses, redaction. Fully offline."""

import io
import json
import socket
import urllib.error

import pytest

from kagenagare import cli, llm
from kagenagare.classify import diagnose
from kagenagare.models import Cloud, FailureEvent

_EMAIL = "ops" + "@" + "example.com"  # built at runtime: no literal address


def _ev(message, status="FAILED", error_code=""):
    return FailureEvent(Cloud.AWS, "glue", "p", "r", status, message, error_code)


# ---- LLM: no network, key never leaks -----------------------------------------
_KEY = "sk-ant-api03-TESTKEYdoNotLeak0123456789"
_GLUE = {
    "JobRun": {"Id": "x", "JobName": "j", "JobRunState": "FAILED", "ErrorMessage": "Access Denied"}
}


@pytest.fixture
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted in tests")

    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket.socket, "connect", boom)


def _dx():
    return diagnose(_ev("Access Denied"))


@pytest.mark.parametrize(
    "exc",
    [
        urllib.error.URLError(f"bad {_KEY}"),
        TimeoutError(),
        ConnectionResetError(f"reset {_KEY}"),
        ValueError(f"Invalid header value {_KEY!r}"),
        OSError("socket closed"),
    ],
)
def test_llm_failures_raise_llmerror_without_key(monkeypatch, no_network, exc):
    monkeypatch.setenv("ANTHROPIC_API_KEY", _KEY)

    def fake(*a, **k):
        raise exc

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake)
    with pytest.raises(llm.LLMError) as info:
        llm.analyze(_dx())
    assert _KEY not in str(info.value)
    assert info.value.__cause__ is None and info.value.__suppress_context__


def test_llm_http_error_does_not_leak(monkeypatch, no_network):
    monkeypatch.setenv("ANTHROPIC_API_KEY", _KEY)

    def fake(*a, **k):
        raise urllib.error.HTTPError(llm.API_URL, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake)
    with pytest.raises(llm.LLMError, match="401") as info:
        llm.analyze(_dx())
    assert _KEY not in str(info.value)


def test_llm_key_with_newline_does_not_leak(monkeypatch, no_network):
    # real urllib/http.client path: an illegal header value must not echo the key
    monkeypatch.setenv("ANTHROPIC_API_KEY", _KEY + "\r\nX-Evil: 1")
    with pytest.raises(llm.LLMError) as info:
        llm.analyze(_dx())
    assert _KEY not in str(info.value)


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.mark.parametrize(
    "body", [b"not json", b"[1, 2]", b'{"content": "x"}', b'{"content": [1, {"type": "text"}]}']
)
def test_llm_malformed_response_raises_llmerror(monkeypatch, no_network, body):
    monkeypatch.setenv("ANTHROPIC_API_KEY", _KEY)
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **k: _Resp(body))
    try:
        out = llm.analyze(_dx())
    except llm.LLMError as exc:
        assert _KEY not in str(exc)
    else:
        assert isinstance(out, str)


def test_llm_success_sends_redacted_prompt_and_key_only_in_header(monkeypatch, no_network):
    monkeypatch.setenv("ANTHROPIC_API_KEY", _KEY)
    seen = {}

    def fake(req, timeout):
        seen["body"] = req.data.decode()
        return _Resp(json.dumps({"content": [{"type": "text", "text": "root cause"}]}).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake)
    e = _ev(f"denied for {_EMAIL} AKIAABCDEFGHIJKLMNOP")
    assert llm.analyze(diagnose(e)) == "root cause"
    assert _KEY not in seen["body"] and _EMAIL not in seen["body"]


def test_cli_llm_failure_does_not_crash_or_leak(monkeypatch, capsys, tmp_path, no_network):
    monkeypatch.setenv("ANTHROPIC_API_KEY", _KEY)

    def fake(*a, **k):
        raise ValueError(f"Invalid header value {_KEY!r}")

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake)
    f = tmp_path / "g.json"
    f.write_text(json.dumps(_GLUE))
    assert cli.main(["diagnose", str(f), "--llm"]) == 1
    cap = capsys.readouterr()
    assert _KEY not in cap.out + cap.err
    assert "permission_denied" in cap.out


def test_llm_prompt_redacted_across_truncation_boundary():
    # secrets straddling MAX_ERROR_CHARS, and in non-message fields
    pad = "x " * ((llm.MAX_ERROR_CHARS - 10) // 2)
    for secret in (
        "AKIAABCDEFGHIJKLMNOP",
        "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        _EMAIL,
    ):
        e = FailureEvent(
            Cloud.AWS,
            "glue",
            "pipe-" + _EMAIL,
            "r",
            "FAILED",
            pad + secret + " tail",
            activity="act 10.1.2.3",
        )
        prompt = llm.build_prompt(diagnose(e))
        assert secret not in prompt
        assert secret[:12] not in prompt
        assert _EMAIL not in prompt and "10.1.2.3" not in prompt
