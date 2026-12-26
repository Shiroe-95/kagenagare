"""Connectors: malformed shapes and run-state semantics."""

import time

import pytest

from kagenagare.classify import diagnose
from kagenagare.connectors import normalize
from kagenagare.models import Cloud
from kagenagare.report import FORMATS


# ---- connectors: malformed shapes and state semantics ------------------------
def test_glue_none_values_do_not_become_the_string_none():
    e = normalize(
        {"JobRuns": [{"JobRunState": "FAILED", "JobName": None, "ErrorMessage": None, "Id": None}]}
    )[0]
    assert "None" not in (e.message, e.pipeline, e.run_id)


def test_glue_non_string_state_is_ignored():
    assert normalize({"JobRuns": [{"JobRunState": None}]}, Cloud.AWS) == []


@pytest.mark.parametrize(
    "state,failed",
    [
        ("FAILED", True),
        ("ERROR", True),
        ("TIMEOUT", True),
        ("STOPPED", True),
        ("EXPIRED", True),
        ("SUCCEEDED", False),
        ("RUNNING", False),
        ("STOPPING", False),
    ],
)
def test_glue_state_semantics(state, failed):
    out = normalize({"JobRun": {"Id": "x", "JobName": "j", "JobRunState": state}})
    assert bool(out) is failed


@pytest.mark.parametrize(
    "state,failed",
    [
        ("JOB_STATE_FAILED", True),
        ("JOB_STATE_CANCELLED", True),  # non-successful terminal state, like ADF Cancelled
        ("JOB_STATE_UPDATED", False),  # replaced by an in-place update: not a failure
        ("JOB_STATE_DRAINED", False),  # graceful stop
        ("JOB_STATE_DONE", False),
        ("JOB_STATE_RUNNING", False),
        ("job_state_failed", True),
    ],
)
def test_dataflow_state_semantics(state, failed):
    out = normalize({"id": "1", "name": "n", "currentState": state}, Cloud.GCP)
    assert bool(out) is failed


@pytest.mark.parametrize(
    "messages",
    [
        "oops",
        {"a": 1},
        [None, 1, "x"],
        [{"messageImportance": "JOB_MESSAGE_ERROR", "messageText": None}],
    ],
)
def test_dataflow_malformed_messages(messages):
    e = normalize(
        {
            "id": "1",
            "name": "n",
            "currentState": "JOB_STATE_FAILED",
            "messages": messages,
            "statusMessage": "boom",
        }
    )[0]
    assert "None" not in e.message


def test_adf_activity_run_is_parsed():
    data = {
        "value": [
            {
                "activityRunId": "a1",
                "pipelineRunId": "p1",
                "activityName": "Copy",
                "pipelineName": "p",
                "status": "Failed",
                "error": {
                    "errorCode": 2200,
                    "message": "column x does not exist",
                    "failureType": "UserError",
                },
            }
        ]
    }
    e = normalize(data)[0]
    assert (e.run_id, e.activity, e.error_code) == ("a1", "Copy", "2200")


def test_adf_none_values():
    e = normalize(
        {
            "value": [
                {
                    "runId": "x",
                    "pipelineName": None,
                    "status": "Failed",
                    "error": None,
                    "message": None,
                }
            ]
        }
    )[0]
    assert "None" not in (e.message, e.pipeline)


def test_huge_message_is_processed_quickly():
    msg = ("iam role " + "x" * 50 + " column ") * 5_000 + " AccountKey=SECRET123"
    data = {"JobRun": {"Id": "x", "JobName": "j", "JobRunState": "FAILED", "ErrorMessage": msg}}
    t = time.perf_counter()
    for fmt in FORMATS.values():
        out = fmt([diagnose(e) for e in normalize(data)])
        assert "SECRET123" not in out
    assert time.perf_counter() - t < 5.0


@pytest.mark.parametrize(
    "state,failed", [("FAILED", True), ("TIMEOUT", True), ("SUCCEEDED", False)]
)
def test_glue_eventbridge_state(state, failed):
    detail = {"jobName": "demo", "jobRunId": "jr_1", "state": state, "message": "AccessDenied"}
    event = {"source": "aws.glue", "detail-type": "Glue Job State Change", "detail": detail}
    out = normalize(event)
    assert bool(out) is failed
    if failed:
        assert (out[0].pipeline, out[0].run_id, out[0].message) == ("demo", "jr_1", "AccessDenied")
