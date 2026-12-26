"""CLI robustness: stdin, BOM, bad bytes, exit codes, console encoding."""

import io
import json

import pytest

from kagenagare import cli
from kagenagare.models import Cloud, FailureEvent

_EMAIL = "ops" + "@" + "example.com"  # built at runtime: no literal address


def _ev(message, status="FAILED", error_code=""):
    return FailureEvent(Cloud.AWS, "glue", "p", "r", status, message, error_code)


# ---- CLI ----------------------------------------------------------------------
_GLUE = {
    "JobRun": {"Id": "x", "JobName": "j", "JobRunState": "FAILED", "ErrorMessage": "Access Denied"}
}


def _stdin(monkeypatch, raw: bytes):
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8"))


def test_cli_stdin(monkeypatch, capsys):
    _stdin(monkeypatch, json.dumps(_GLUE).encode())
    assert cli.main(["diagnose", "-"]) == 1
    assert "permission_denied" in capsys.readouterr().out


def test_cli_stdin_with_bom(monkeypatch, capsys):
    _stdin(monkeypatch, b"\xef\xbb\xbf" + json.dumps(_GLUE).encode())
    assert cli.main(["diagnose", "-"]) == 1


def test_cli_file_with_bom(tmp_path):
    f = tmp_path / "bom.json"
    f.write_bytes(b"\xef\xbb\xbf" + json.dumps(_GLUE).encode())
    assert cli.main(["diagnose", str(f)]) == 1


def test_cli_empty_file_returns_2(tmp_path, capsys):
    f = tmp_path / "empty.json"
    f.write_bytes(b"")
    assert cli.main(["diagnose", str(f)]) == 2
    assert "error" in capsys.readouterr().err


def test_cli_non_utf8_bytes_do_not_crash(tmp_path, capsys):
    f = tmp_path / "latin1.json"
    f.write_bytes(
        json.dumps(_GLUE)
        .replace("Access Denied", "Acc\u00e8s refus\u00e9 Access Denied")
        .encode("latin-1")
    )
    assert cli.main(["diagnose", str(f)]) == 1
    assert "permission_denied" in capsys.readouterr().out


def test_cli_missing_file_returns_2(tmp_path, capsys):
    assert cli.main(["diagnose", str(tmp_path / "nope.json")]) == 2
    assert cli.main(["redact", str(tmp_path / "nope.txt")]) == 2


def test_cli_redact_non_utf8(tmp_path, capsys):
    f = tmp_path / "x.txt"
    f.write_bytes(b"caf\xe9 " + _EMAIL.encode())
    assert cli.main(["redact", str(f)]) == 0
    assert _EMAIL not in capsys.readouterr().out


def test_cli_deeply_nested_json_returns_2(tmp_path):
    f = tmp_path / "deep.json"
    f.write_text("[" * 200_000 + "]" * 200_000)
    assert cli.main(["diagnose", str(f)]) == 2


@pytest.mark.parametrize(
    "payload,rc",
    [
        ("null", 2),
        ("42", 2),
        ("[]", 2),
        ('{"JobRuns": []}', 0),
        ('{"JobRun": {"JobRunState": "SUCCEEDED"}}', 0),
    ],
)
def test_cli_exit_codes(tmp_path, payload, rc):
    f = tmp_path / "x.json"
    f.write_text(payload)
    assert cli.main(["diagnose", str(f)]) == rc


def test_cli_output_survives_non_utf8_console(monkeypatch, tmp_path):
    f = tmp_path / "jp.json"
    f.write_text(
        json.dumps(
            {
                "JobRun": {
                    "Id": "x",
                    "JobName": "\u5f71\u6d41",
                    "JobRunState": "FAILED",
                    "ErrorMessage": "denied",
                }
            }
        ),
        encoding="utf-8",
    )
    buf = io.BytesIO()
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(buf, encoding="cp1252"))
    assert cli.main(["diagnose", str(f), "--format", "json"]) == 1
    import sys

    sys.stdout.flush()
    assert json.loads(buf.getvalue().decode("cp1252"))[0]["event"]["pipeline"] == "\u5f71\u6d41"


@pytest.mark.parametrize("encoding", ["utf-32-le", "utf-32-be"])
@pytest.mark.parametrize("source", ["file", "stdin"])
def test_cli_utf32_with_bom(encoding, source, tmp_path, monkeypatch, capsys):
    bom = b"\xff\xfe\x00\x00" if encoding == "utf-32-le" else b"\x00\x00\xfe\xff"
    raw = bom + json.dumps(_GLUE).encode(encoding)
    if source == "stdin":
        _stdin(monkeypatch, raw)
        path = "-"
    else:
        path = tmp_path / "run.json"
        path.write_bytes(raw)
        path = str(path)
    assert cli.main(["diagnose", path]) == 1
    assert "permission_denied" in capsys.readouterr().out
