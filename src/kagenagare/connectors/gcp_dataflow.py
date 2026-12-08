"""GCP Dataflow: a job (``gcloud dataflow jobs describe``), optionally with a ``messages`` list,
or the REST ``projects.locations.jobs.messages.list`` response (``{"jobMessages": [...]}``)."""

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


def _job_messages(data: object) -> list[dict] | None:
    """Messages from a ``jobMessages`` REST response; None when the input is not that shape."""
    if isinstance(data, dict) and isinstance(data.get("jobMessages"), list):
        return [m for m in data["jobMessages"] if isinstance(m, dict)]
    return None


def matches(data: object) -> bool:
    return bool(_jobs(data)) or _job_messages(data) is not None


def _parse_messages(msgs: list[dict]) -> list[FailureEvent]:
    """A messages-only response has no job state, so only explicit ERROR messages count."""
    errors = [
        m
        for m in msgs
        if m.get("messageImportance") == "JOB_MESSAGE_ERROR" and m.get("messageText") is not None
    ]
    if not errors:
        return []
    return [
        FailureEvent(
            cloud=Cloud.GCP,
            service="dataflow",
            pipeline="Dataflow job (messages only)",
            run_id="",
            status="JOB_MESSAGE_ERROR",
            message=" | ".join(text(m.get("messageText")) for m in errors),
            started_at=text(errors[0].get("time")),
        )
    ]


def parse(data: object) -> list[FailureEvent]:
    msgs = _job_messages(data)
    if msgs is not None:
        return _parse_messages(msgs)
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
