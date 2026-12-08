"""Classifier precision: word boundaries, ties, status fallback, linear-time patterns."""

import time

import pytest

from kagenagare.classify import diagnose
from kagenagare.connectors import normalize
from kagenagare.models import Category, Cloud, FailureEvent


def _ev(message, status="FAILED", error_code=""):
    return FailureEvent(Cloud.AWS, "glue", "p", "r", status, message, error_code)


def _cat(message, **kw):
    return diagnose(_ev(message, **kw)).category


# ---- classification: word boundaries ------------------------------------------
@pytest.mark.parametrize(
    "msg",
    [
        "Insufficient room on disk for staging",
        "bloom filter build failed",
        "zoom integration step crashed",
    ],
)
def test_oom_does_not_match_inside_words(msg):
    assert _cat(msg) != Category.OUT_OF_MEMORY


@pytest.mark.parametrize(
    "msg", ["Task was OOMKilled", "pod OOM-killed", "OOM in stage 3", "oom_killer invoked"]
)
def test_oom_still_matches_real_oom(msg):
    assert _cat(msg) == Category.OUT_OF_MEMORY


@pytest.mark.parametrize(
    "msg",
    [
        "Failed to process record id 1403992",
        "Processed 14290 bytes then crashed",
        "job id 74291 failed",
        "offset 404404 rejected",
        "at 2026-12-01T10:12:13.403Z worker crashed",
    ],
)
def test_http_codes_do_not_match_inside_numbers(msg):
    assert _cat(msg) not in (Category.PERMISSION, Category.THROTTLING, Category.MISSING_RESOURCE)


@pytest.mark.parametrize(
    "msg,cat",
    [
        ("HTTP 403 returned", Category.PERMISSION),
        ("status code: 429.", Category.THROTTLING),
        ("Status=404", Category.MISSING_RESOURCE),
        ("(403)", Category.PERMISSION),
    ],
)
def test_http_codes_still_match(msg, cat):
    assert _cat(msg) == cat


@pytest.mark.parametrize("msg", ["Something with assl", "unstuck the job", "csvfile written"])
def test_substring_keywords_do_not_match_inside_words(msg):
    assert _cat(msg) == Category.UNKNOWN


def test_csv_mention_alone_is_not_data_quality():
    # the file type alone is not evidence of bad data
    assert _cat("Error in csv writer: unsupported codec snappy2") == Category.CONFIG


def test_csv_parse_error_is_data_quality():
    assert _cat("CsvParseException: unterminated quote") == Category.DATA_QUALITY


def test_permission_error_mentioning_timeout_is_permission():
    d = diagnose(_ev("AccessDenied: not authorized to call glue:GetTable (request timeout 30s)"))
    assert d.category == Category.PERMISSION


def test_connection_timed_out_is_network_not_generic_timeout():
    # equal weights: the more specific (longer) evidence must win, not rule order
    assert _cat("java.net.ConnectException: Connection timed out") == Category.NETWORK


def test_competing_categories_lower_confidence_and_are_listed():
    d = diagnose(_ev("Access denied while reading; OutOfMemoryError"))
    assert d.confidence < 0.9
    assert any(x.startswith("also matches:") for x in d.evidence)


def test_glue_timeout_state_without_message_is_timeout():
    e = normalize({"JobRun": {"Id": "x", "JobName": "j", "JobRunState": "TIMEOUT"}})[0]
    assert diagnose(e).category == Category.TIMEOUT


@pytest.mark.parametrize(
    "prefix",
    ["iam ", "column ", "exceeded ", "concurrent ", "table ", "container killed ", "field "],
)
def test_classifier_is_not_quadratic(prefix):
    msg = prefix * (200_000 // len(prefix))
    t = time.perf_counter()
    d = diagnose(_ev(msg))
    assert time.perf_counter() - t < 2.0
    assert all(len(x) < 1000 for x in d.evidence)
