"""GCP Dataflow job JSON (optionally with a ``messages`` list of job messages)."""

from __future__ import annotations

from ..models import Cloud, FailureEvent
from ._util import text

# CANCELLED is a non-successful terminal state (same as ADF "Cancelled", Glue STOPPED).
# UPDATED (replaced by an in-place update) and DRAINED (graceful stop) are not failures.
_FAILED = {"JOB_STATE_FAILED", "JOB_STATE_CANCELLED"}
_BAD_IMPORTANCE = {"JOB_MESSAGE_ERROR", "JOB_MESSAGE_WARNING"}


def _jobs(data: object) -> list[dict]:
    if isinstance(data, dict):
        if isinstance(data.get("jobs"), list):
            return [j for j in data["jobs"] if isinstance(j, dict)]
        if "currentState" in data:
            return [data]
    if isinstance(data, list):
        return [j for j in data if isinstance(j, dict) and "currentState" in j]
    return []


def matches(data: object) -> bool:
    return bool(_jobs(data))


def parse(data: object) -> list[FailureEvent]:
    events = []
    for job in _jobs(data):
        state = text(job.get("currentState"))
        if state.upper() not in _FAILED:
            continue
        msgs = job.get("messages")
        msgs = msgs if isinstance(msgs, list) else []
        errors = [
            text(m.get("messageText"))
            for m in msgs
            if isinstance(m, dict)
            and m.get("messageImportance") in _BAD_IMPORTANCE
            and m.get("messageText") is not None
        ]
        events.append(
            FailureEvent(
                cloud=Cloud.GCP,
                service="dataflow",
                pipeline=text(job.get("name"), "unknown"),
                run_id=text(job.get("id")),
                status=state,
                message=" | ".join(errors) or text(job.get("statusMessage")),
                started_at=text(job.get("createTime")),
            )
        )
    return events
