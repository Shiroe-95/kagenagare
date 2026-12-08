"""Reports never leak secrets and JSON output stays valid."""

import json

import pytest

from kagenagare.classify import diagnose
from kagenagare.models import Cloud, FailureEvent
from kagenagare.report import FORMATS


def _ev(message, status="FAILED", error_code=""):
    return FailureEvent(Cloud.AWS, "glue", "p", "r", status, message, error_code)


# ---- reports: secrets never leak, JSON stays valid ----------------------------
_LEAKY = (
    'connect "Password=hunter2" failed; {"password": "p w"} Authorization: Basic '
    "dXNlcjpwYXNz x-api-key: KEY12345678 redis://:pw123456@cache:6379"
)


@pytest.mark.parametrize("fmt", sorted(FORMATS))
def test_reports_never_leak_secrets(fmt):
    e = FailureEvent(Cloud.AZURE, "data-factory", "p", "r", "Failed", _LEAKY, "E1", activity="a")
    out = FORMATS[fmt]([diagnose(e)])
    for s in ("hunter2", "p w", "dXNlcjpwYXNz", "KEY12345678", "pw123456"):
        assert s not in out
    if fmt == "json":
        json.loads(out)


def test_json_report_valid_when_secret_value_precedes_quote():
    e = _ev('connect "AccountKey=abc" failed')
    out = FORMATS["json"]([diagnose(e)])
    assert json.loads(out)[0]["event"]["message"].count('"') == 2
    assert "abc" not in json.loads(out)[0]["event"]["message"]
