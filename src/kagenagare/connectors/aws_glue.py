"""AWS Glue: output of ``aws glue get-job-run`` / ``get-job-runs``."""

from __future__ import annotations

from ..models import Cloud, FailureEvent

_FAILED = {"FAILED", "ERROR", "TIMEOUT", "STOPPED"}


def _runs(data: object) -> list[dict]:
    if isinstance(data, dict):
        if isinstance(data.get("JobRuns"), list):
            return [r for r in data["JobRuns"] if isinstance(r, dict)]
        if isinstance(data.get("JobRun"), dict):
            return [data["JobRun"]]
    return []


def matches(data: object) -> bool:
    return bool(_runs(data))


def parse(data: object) -> list[FailureEvent]:
    events = []
    for run in _runs(data):
        state = str(run.get("JobRunState", ""))
        if state.upper() not in _FAILED:
            continue
        events.append(FailureEvent(
            cloud=Cloud.AWS,
            service="glue",
            pipeline=str(run.get("JobName", "unknown")),
            run_id=str(run.get("Id", "")),
            status=state,
            message=str(run.get("ErrorMessage", "")),
            error_code=str(run.get("ErrorCode", "")),
            started_at=str(run.get("StartedOn", "")),
        ))
    return events
