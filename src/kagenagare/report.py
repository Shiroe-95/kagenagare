"""Render diagnoses as text, Markdown or JSON. Output is always redacted."""

from __future__ import annotations

import json

from .models import Diagnosis
from .redact import redact
from .report_html import to_html, to_junit


def _redact_obj(obj: object) -> object:
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, dict):
        return {_redact_obj(k): _redact_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact_obj(v) for v in obj]
    return obj


def to_json(diagnoses: list[Diagnosis], lang: str = "en") -> str:
    # Redact each string BEFORE serializing: redacting the serialized text sees
    # escaped quotes (\") and can both miss secrets and produce invalid JSON.
    # ASCII-only output stays valid JSON on any console encoding.
    return json.dumps(_redact_obj([d.to_dict() for d in diagnoses]), indent=2, ensure_ascii=True)


def to_markdown(diagnoses: list[Diagnosis], lang: str = "en") -> str:
    if not diagnoses:
        return "# Kagenagare report\n\nNo failed runs found in the input.\n"
    out = ["# Kagenagare report", ""]
    for d in diagnoses:
        e = d.event
        out += [
            f"## {e.cloud.value.upper()} / {e.service} / {e.pipeline}",
            f"- Run: `{e.run_id}`  Status: `{e.status}`  Started: `{e.started_at or 'unknown'}`",
            f"- Category: **{d.category.value}** (confidence {d.confidence:.0%}, source: {d.source})",
            f"- Summary: {d.summary}",
            "",
            *([f"> **In simple terms:** {d.explanation}", ""] if d.explanation else []),
            "**Likely causes**",
            *[f"- {c}" for c in d.likely_causes],
            "",
            "**Suggested actions**",
            *[f"- {a}" for a in d.suggested_actions],
        ]
        if d.references:
            out += [
                "",
                "**Official documentation**",
                *[f"- [{r['title']}]({r['url']})" for r in d.references],
            ]
        if d.evidence:
            out += ["", "**Evidence**", *[f"- `{x}`" for x in d.evidence]]
        if d.ai_analysis:
            out += ["", "**AI analysis (verify before acting)**", "", d.ai_analysis]
        out.append("")
    return redact("\n".join(out))


def to_text(diagnoses: list[Diagnosis], lang: str = "en") -> str:
    if not diagnoses:
        return "No failed runs found in the input."
    blocks = []
    for d in diagnoses:
        e = d.event
        lines = [
            f"[{e.cloud.value.upper()}/{e.service}] {e.pipeline}  run={e.run_id}  {e.status}",
            f"  category : {d.category.value} ({d.confidence:.0%}, {d.source})",
            f"  summary  : {d.summary}",
        ]
        lines += [f"  cause    : {c}" for c in d.likely_causes]
        lines += [f"  action   : {a}" for a in d.suggested_actions]
        if d.ai_analysis:
            lines += ["  ai       : " + d.ai_analysis.replace("\n", "\n             ")]
        blocks.append("\n".join(lines))
    return redact("\n\n".join(blocks))


FORMATS = {"text": to_text, "markdown": to_markdown, "json": to_json}
FORMATS.update({"html": to_html, "junit": to_junit})
