"""Deterministic, offline rule engine. Works with no network and no LLM."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Category, Diagnosis, FailureEvent
from .redact import redact


@dataclass(frozen=True)
class Rule:
    category: Category
    pattern: re.Pattern[str]
    weight: float
    causes: tuple[str, ...]
    actions: tuple[str, ...]


def _r(category: Category, regex: str, weight: float, causes: tuple[str, ...],
       actions: tuple[str, ...]) -> Rule:
    return Rule(category, re.compile(regex, re.IGNORECASE), weight, causes, actions)


RULES: tuple[Rule, ...] = (
    _r(Category.PERMISSION,
       r"access ?denied|accessdenied|unauthorized|forbidden|not authorized|403|"
       r"authorizationfailed|authorizationpermissionmismatch|permission[_ ]denied|"
       r"iam.*(denied|missing)|insufficient (privileges|permissions)",
       0.9,
       ("The run identity lacks permission on a resource it touches (bucket, table, key, secret).",
        "A role, policy, RBAC assignment or service-account binding changed or expired."),
       ("Identify the principal that ran the job and the exact resource/action denied.",
        "Grant least-privilege access (or fix the trust/assume-role chain) and re-run.",
        "Check recent IAM / RBAC / org-policy changes in the audit log.")),
    _r(Category.OUT_OF_MEMORY,
       r"outofmemory|out of memory|oom|java heap space|container killed.*memory|"
       r"exit code[: ]+137|memory limit|exceeded.*memory|gc overhead",
       0.9,
       ("Executors/workers ran out of memory (skewed partition, large shuffle, collect, wide join).",),
       ("Check for data skew and oversized partitions; repartition or salt hot keys.",
        "Increase worker/executor memory or worker type, or reduce shuffle partition size.",
        "Avoid collect()/toPandas() on large datasets.")),
    _r(Category.SCHEMA,
       r"schema|column .* (not found|does not exist|cannot be resolved)|"
       r"cannot resolve|analysisexception|type mismatch|incompatible (types|schema)|"
       r"cannot cast|unknown column|field .* not found|parquet column",
       0.85,
       ("Upstream schema drift: column added, removed, renamed or its type changed.",
        "Reader schema differs from writer schema (e.g. Parquet/Avro evolution)."),
       ("Diff the current source schema against the last successful run.",
        "Add explicit schema/casting, or enable schema evolution deliberately.",
        "Introduce a data contract check at ingestion.")),
    _r(Category.TIMEOUT,
       r"timed? ?out|timeout|deadline exceeded|exceeded.*(time|duration)|"
       r"heartbeat|stuck|long[- ]running",
       0.8,
       ("A dependency, query or cluster startup exceeded its time limit.",
        "Data volume grew beyond what the allotted time/resources handle."),
       ("Compare run duration against previous successful runs.",
        "Check source/sink latency and cluster start time; raise the timeout only with evidence.",
        "Partition the workload or add incremental processing.")),
    _r(Category.THROTTLING,
       r"throttl|rate ?exceeded|too many requests|429|quota|limit exceeded|"
       r"slowdown|requestlimitexceeded|resource_exhausted|concurrent.*(limit|runs)",
       0.9,
       ("API, storage or service quota was exceeded (burst or concurrency).",),
       ("Add exponential backoff with jitter on the calling step.",
        "Stagger schedules / lower parallelism; request a quota increase if sustained.")),
    _r(Category.NETWORK,
       r"connection (refused|reset|timed out)|could not connect|unreachable|"
       r"unknownhost|name or service not known|ssl|tls|handshake|"
       r"no route to host|vpc|private ?link|firewall|socket",
       0.8,
       ("Network path blocked: VPC/VNet routing, security group/NSG, firewall, DNS or TLS.",),
       ("Verify the job's subnet, security group/NSG and DNS can reach the endpoint.",
        "Check certificate validity/expiry and private endpoint configuration.")),
    _r(Category.MISSING_RESOURCE,
       r"nosuchkey|nosuchbucket|not ?found|does not exist|404|resourcenotfound|"
       r"entitynotfound|no such file|path does not exist|table .* not found",
       0.85,
       ("Input path, table, dataset or linked service no longer exists, or the run is early/late.",
        "Upstream job did not produce its output before this one started."),
       ("Confirm the object exists at run time and the dependency ordering is correct.",
        "Add a sensor/wait or existence check before the step.")),
    _r(Category.DATA_QUALITY,
       r"null (value|constraint)|duplicate|constraint violation|invalid (value|format|date)|"
       r"malformed|corrupt|bad record|parse error|expectation|assertion failed|"
       r"unable to parse|jsonparse|csv",
       0.75,
       ("Bad or unexpected records (nulls, duplicates, malformed rows) reached a strict step.",),
       ("Quarantine bad records to a dead-letter location and profile them.",
        "Add validation (expectations/contract) upstream of the failing step.")),
    _r(Category.CONFIG,
       r"invalid (parameter|argument|config|configuration)|missing (parameter|argument|config)|"
       r"not (a )?valid|unsupported|deprecated|version mismatch|classnotfound|"
       r"modulenotfound|importerror|no module named",
       0.7,
       ("A parameter, library version or runtime setting is invalid or missing.",),
       ("Compare job parameters and library versions to the last good run.",
        "Pin dependencies and runtime versions.")),
)


def diagnose(event: FailureEvent) -> Diagnosis:
    """Classify a normalized failure with rules. Always safe/offline."""
    blob = f"{event.error_code} {event.message}"
    scores: dict[Category, float] = {}
    best: dict[Category, Rule] = {}
    evidence: dict[Category, str] = {}
    for rule in RULES:
        m = rule.pattern.search(blob)
        if not m:
            continue
        score = scores.get(rule.category, 0.0)
        # first match sets the base weight; extra distinct rules do not stack
        if rule.weight > score:
            scores[rule.category] = rule.weight
            best[rule.category] = rule
            evidence[rule.category] = redact(m.group(0))
    if not scores:
        return Diagnosis(
            event=event, category=Category.UNKNOWN, confidence=0.2,
            summary=f"No known pattern matched for {event.pipeline} ({event.status}).",
            likely_causes=["Error text did not match any built-in rule."],
            suggested_actions=["Inspect full logs for the run id; consider running with --llm."],
            evidence=[],
        )
    cat = max(scores, key=lambda c: scores[c])
    rule = best[cat]
    # Slightly lower confidence when several categories compete.
    competing = [c for c in scores if c != cat and scores[c] >= scores[cat] - 0.05]
    confidence = max(0.3, scores[cat] - 0.1 * len(competing))
    return Diagnosis(
        event=event, category=cat, confidence=confidence,
        summary=f"{event.cloud.value.upper()} {event.service} '{event.pipeline}' failed: {cat.value}.",
        likely_causes=list(rule.causes),
        suggested_actions=list(rule.actions),
        evidence=[evidence[cat]] + [f"also matches: {c.value}" for c in competing],
    )
