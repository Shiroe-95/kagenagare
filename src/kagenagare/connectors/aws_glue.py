"""AWS Glue: output of ``aws glue get-job-run`` / ``get-job-runs``."""

from __future__ import annotations

from ..models import Cloud, FailureEvent
from ._util import text

# STOPPED (stopped by a user/trigger) and EXPIRED (never ran in time) are non-successful
# terminal states, reported like ADF "Cancelled" and Dataflow JOB_STATE_CANCELLED.
_FAILED = {"FAILED", "ERROR", "TIMEOUT", "STOPPED", "EXPIRED"}


def _eventbridge_detail(data: object) -> dict | None:
    if not isinstance(data, dict):
        return None
    if data.get("source") != "aws.glue":
        return None
    if data.get("detail-type") != "Glue Job State Change":
        return None
    detail = data.get("detail")
    return detail if isinstance(detail, dict) else None


def _runs(data: object) -> list[dict]:
    detail = _eventbridge_detail(data)
    if detail is not None:
        return [
            {
                "JobName": detail.get("jobName"),
                "Id": detail.get("jobRunId"),
                "JobRunState": detail.get("state"),
                "ErrorMessage": detail.get("message"),
            }
        ]
    if isinstance(data, dict):
        if isinstance(data.get("JobRuns"), list):
            return [r for r in data["JobRuns"] if isinstance(r, dict)]
        if isinstance(data.get("JobRun"), dict):
            return [data["JobRun"]]
    return []


def matches(data: object) -> bool:
    # an empty "JobRuns" list is still Glue output (a job with no runs)
    if _eventbridge_detail(data) is not None:
        return True
    return isinstance(data, dict) and (
        isinstance(data.get("JobRuns"), list) or isinstance(data.get("JobRun"), dict)
    )


def parse(data: object) -> list[FailureEvent]:
    events = []
    for run in _runs(data):
        state = text(run.get("JobRunState"))
        if state.upper() not in _FAILED:
            continue
        events.append(
            FailureEvent(
                cloud=Cloud.AWS,
                service="glue",
                pipeline=text(run.get("JobName"), "unknown"),
                run_id=text(run.get("Id")),
                status=state,
                message=text(run.get("ErrorMessage")),
                error_code=text(run.get("ErrorCode")),
                started_at=text(run.get("StartedOn")),
            )
        )
    return events
