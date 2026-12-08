"""Self-contained HTML report and JUnit XML.

The HTML report is built to be read on screen, printed, or scanned and run through OCR:
real text (no text in images), dark text on white, 11pt+ body, one idea per block, no
scripts and no external resources. Every dynamic string is redacted and then escaped.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from html import escape
from xml.sax.saxutils import escape as xml_escape
from xml.sax.saxutils import quoteattr

from . import __version__
from .models import Diagnosis
from .redact import redact

L = {
    "en": {
        "title": "Pipeline failure report",
        "sub": "Plain-language diagnosis of failed data pipeline runs",
        "found": "failed runs found",
        "none": "No failed runs found in the input.",
        "overview": "Overview",
        "run": "Run",
        "cloud": "Cloud",
        "pipeline": "Pipeline",
        "problem": "Problem",
        "match": "Match",
        "terms": "In simple terms",
        "todo": "What to do now",
        "why": "Why this probably happened",
        "docs": "Read more in the official documentation",
        "evidence": "Evidence (secrets already hidden)",
        "ai": "AI analysis (verify before acting)",
        "status": "Status",
        "started": "Started",
        "service": "Service",
        "runid": "Run ID",
        "unknown": "unknown",
        "note": "Secrets, keys, e-mails, IP addresses and account IDs are masked. The match percentage is a "
        "heuristic, not a probability. Verify suggestions before changing production.",
        "gen": "Generated",
        "by": "by Kagenagare",
        "lang": "en",
    },
    "es": {
        "title": "Informe de fallos de pipelines",
        "sub": "Diagnóstico en lenguaje claro de ejecuciones fallidas de pipelines de datos",
        "found": "ejecuciones fallidas",
        "none": "No se encontraron ejecuciones fallidas en el archivo.",
        "overview": "Resumen",
        "run": "Ejecución",
        "cloud": "Nube",
        "pipeline": "Pipeline",
        "problem": "Problema",
        "match": "Coincidencia",
        "terms": "En palabras sencillas",
        "todo": "Qué hacer ahora",
        "why": "Por qué probablemente pasó",
        "docs": "Para leer más: documentación oficial",
        "evidence": "Evidencia (secretos ya ocultos)",
        "ai": "Análisis de IA (verifica antes de actuar)",
        "status": "Estado",
        "started": "Inicio",
        "service": "Servicio",
        "runid": "ID de ejecución",
        "unknown": "desconocido",
        "note": "Se ocultan secretos, claves, correos, IPs e IDs de cuenta. El porcentaje de coincidencia es "
        "una heurística, no una probabilidad. Verifica las sugerencias antes de cambiar producción.",
        "gen": "Generado",
        "by": "por Kagenagare",
        "lang": "es",
    },
}

CATEGORY_LABEL = {
    "en": {
        "permission_denied": "Permission problem",
        "out_of_memory": "Ran out of memory",
        "schema_mismatch": "Data shape changed",
        "timeout": "Took too long",
        "throttling_or_quota": "Limit or quota reached",
        "network_or_connectivity": "Connection problem",
        "missing_resource": "Something is missing",
        "data_quality": "Bad data",
        "configuration_error": "Setting problem",
        "unknown": "Not recognised",
    },
    "es": {
        "permission_denied": "Problema de permisos",
        "out_of_memory": "Se quedó sin memoria",
        "schema_mismatch": "Cambió la forma de los datos",
        "timeout": "Tardó demasiado",
        "throttling_or_quota": "Límite o cuota alcanzada",
        "network_or_connectivity": "Problema de conexión",
        "missing_resource": "Falta algo",
        "data_quality": "Datos defectuosos",
        "configuration_error": "Problema de configuración",
        "unknown": "No reconocido",
    },
}

CSS = """
:root{--ink:#111827;--ink2:#374151;--line:#cbd5e1;--paper:#fff;--bg:#eef2ff;--accent:#2f5bd8;--bad:#b42318;--ok:#067647}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;font:12pt/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);
background:linear-gradient(160deg,#e9e4ff 0,#e3efff 45%,#e1f7fb 100%);background-attachment:fixed}
.page{max-width:900px;margin:0 auto;padding:28px 20px 40px}
header.top{background:linear-gradient(135deg,#7c5cff,#3d7bff 55%,#14c8e8);color:#fff;border-radius:22px;
padding:26px 30px;display:flex;gap:20px;align-items:center}
header.top svg{width:64px;height:64px;flex:none}
header.top h1{margin:0;font-size:26pt;line-height:1.15}
header.top p{margin:4px 0 0;font-size:12.5pt}
.count{margin:18px 0 6px;font-size:16pt;font-weight:700}
.card{background:var(--paper);border:1.5px solid var(--line);border-radius:18px;padding:22px 26px;margin:16px 0;
box-shadow:0 6px 24px rgba(40,60,140,.10);break-inside:avoid;page-break-inside:avoid}
.card.big{break-inside:auto;page-break-inside:auto}
h2{font-size:16pt;margin:0 0 10px}
h3{font-size:12pt;letter-spacing:.04em;text-transform:uppercase;color:var(--ink2);margin:18px 0 6px}
table{border-collapse:collapse;width:100%;font-size:11.5pt}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:#eef2ff;font-weight:700}
.badge{display:inline-block;border:2px solid var(--bad);color:var(--bad);background:#fef3f2;border-radius:999px;
padding:2px 12px;font-weight:700;font-size:11.5pt}
.badge.unk{border-color:#6b7280;color:#374151;background:#f3f4f6}
.meta{display:grid;grid-template-columns:max-content 1fr;gap:3px 14px;font-size:11.5pt;margin:8px 0 4px}
.meta dt{font-weight:700;color:var(--ink2)} .meta dd{margin:0;word-break:break-all}
.terms{background:#eef6ff;border-left:6px solid var(--accent);border-radius:8px;padding:10px 14px;margin:10px 0}
ol,ul{margin:6px 0 6px 22px;padding:0} li{margin:4px 0}
ol.todo{counter-reset:n;list-style:none;margin-left:0}
ol.todo li{counter-increment:n;display:flex;gap:10px}
ol.todo li::before{content:counter(n);flex:none;width:26px;height:26px;border-radius:50%;background:var(--accent);
color:#fff;font-weight:700;text-align:center;line-height:26px;font-size:11pt;margin-top:1px}
code,pre{font:11pt/1.45 ui-monospace,Consolas,"Courier New",monospace}
pre{background:#f3f4f6;border:1px solid var(--line);border-radius:8px;padding:8px 12px;white-space:pre-wrap;word-break:break-word}
a{color:#1d4ed8} .url{font:11.5pt Consolas,"Courier New",monospace;word-break:break-all;color:var(--ink)}
footer{margin-top:22px;font-size:10.5pt;color:var(--ink2);border-top:1.5px solid var(--line);padding-top:12px}
@page{size:A4;margin:16mm}
@media print{
body{background:#fff;font-size:11pt}.page{max-width:none;padding:0}
header.top{background:#fff;color:#111827;border:3px solid #2f5bd8;border-radius:12px}
.card{box-shadow:none;border-radius:8px}
a{color:#111827;text-decoration:underline}
}
"""

LOGO = (
    '<svg viewBox="0 0 128 128" role="img" aria-label="Kagenagare"><rect x="4" y="4" width="120" height="120" '
    'rx="32" fill="#fff" fill-opacity=".22"/><g fill="none" stroke="#fff" stroke-linecap="round">'
    '<path d="M22 80C40 44 58 44 66 68S92 98 108 58" stroke-width="13"/>'
    '<path d="M22 58C36 34 52 34 60 50S82 72 108 36" stroke-width="7" stroke-opacity=".7"/></g>'
    '<circle cx="108" cy="58" r="7.5" fill="#fff"/></svg>'
)


def _e(text: object) -> str:
    return escape(redact(str(text)), quote=True)


def _lang(lang: str) -> str:
    return lang if lang in L else "en"


def to_html(diagnoses: list[Diagnosis], lang: str = "en") -> str:
    lang = _lang(lang)
    t, cats = L[lang], CATEGORY_LABEL[lang]
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    out = [
        f'<!doctype html><html lang="{t["lang"]}"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>Kagenagare - {escape(t["title"])}</title><style>{CSS}</style></head><body><div class="page">',
        f'<header class="top">{LOGO}<div><h1>Kagenagare 影流</h1><p>{escape(t["title"])} · {escape(t["sub"])}</p></div></header>',
    ]
    if not diagnoses:
        out.append(f'<div class="card"><h2>{escape(t["none"])}</h2></div>')
    else:
        out.append(f'<p class="count">{len(diagnoses)} {escape(t["found"])}</p>')
        rows = "".join(
            f"<tr><td>{i}</td><td>{_e(d.event.cloud.value.upper())}</td><td>{_e(d.event.pipeline)}</td>"
            f"<td>{_e(cats.get(d.category.value, d.category.value))}</td><td>{d.confidence:.0%}</td></tr>"
            for i, d in enumerate(diagnoses, 1)
        )
        out.append(
            f'<div class="card"><h2>{escape(t["overview"])}</h2><table><thead><tr><th>#</th><th>{escape(t["cloud"])}'
            f"</th><th>{escape(t['pipeline'])}</th><th>{escape(t['problem'])}</th><th>{escape(t['match'])}</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>"
        )
        for i, d in enumerate(diagnoses, 1):
            e = d.event
            unk = " unk" if d.category.value == "unknown" else ""
            label = cats.get(d.category.value, d.category.value)
            meta = [
                (t["runid"], e.run_id or t["unknown"]),
                (t["status"], e.status),
                (t["started"], e.started_at or t["unknown"]),
                (
                    t["service"],
                    f"{e.cloud.value.upper()} / {e.service}"
                    + (f" / {e.activity}" if e.activity else ""),
                ),
            ]
            out.append(
                f'<section class="card big"><h2>{i}. {_e(e.pipeline)}</h2>'
                f'<span class="badge{unk}">{_e(label)} · {d.confidence:.0%}</span><dl class="meta">'
                + "".join(f"<dt>{escape(k)}</dt><dd>{_e(v)}</dd>" for k, v in meta)
                + "</dl>"
            )
            if d.explanation:
                out.append(
                    f'<h3>{escape(t["terms"])}</h3><div class="terms">{_e(d.explanation)}</div>'
                )
            if d.suggested_actions:
                out.append(
                    f'<h3>{escape(t["todo"])}</h3><ol class="todo">'
                    + "".join(f"<li><span>{_e(a)}</span></li>" for a in d.suggested_actions)
                    + "</ol>"
                )
            if d.likely_causes:
                out.append(
                    f"<h3>{escape(t['why'])}</h3><ul>"
                    + "".join(f"<li>{_e(c)}</li>" for c in d.likely_causes)
                    + "</ul>"
                )
            if d.references:
                out.append(
                    f"<h3>{escape(t['docs'])}</h3><ul>"
                    + "".join(
                        f'<li>{_e(r["title"])}<br><a class="url" href="{_e(r["url"])}" rel="noopener noreferrer">{_e(r["url"])}</a></li>'
                        for r in d.references
                    )
                    + "</ul>"
                )
            if d.evidence:
                out.append(
                    f"<h3>{escape(t['evidence'])}</h3><pre>" + _e("\n".join(d.evidence)) + "</pre>"
                )
            if d.ai_analysis:
                out.append(f"<h3>{escape(t['ai'])}</h3><pre>{_e(d.ai_analysis)}</pre>")
            out.append("</section>")
    out.append(
        f"<footer><p>{escape(t['note'])}</p><p>{escape(t['gen'])}: {now} · Kagenagare {escape(__version__)} · "
        "Apache-2.0 · github.com/Shiroe-95/kagenagare</p></footer></div></body></html>"
    )
    return "".join(out)


_BAD_XML = re.compile("[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd]")


def _x(text: object) -> str:
    return xml_escape(_BAD_XML.sub("", redact(str(text))))


def to_junit(diagnoses: list[Diagnosis], lang: str = "en") -> str:
    """JUnit XML: one failed test case per failed run (for Azure DevOps / GitHub / GitLab panels)."""
    cases = []
    for d in diagnoses:
        e = d.event
        name = quoteattr(_BAD_XML.sub("", redact(f"{e.pipeline} [{e.run_id or 'no-id'}]")))
        cls = quoteattr(f"kagenagare.{e.cloud.value}.{e.service}")
        body = "\n".join(
            [
                d.summary,
                "",
                *[f"- {a}" for a in d.suggested_actions],
                "",
                *[f"{r['title']}: {r['url']}" for r in d.references],
            ]
        )
        cases.append(
            f"    <testcase classname={cls} name={name}>\n"
            f"      <failure message={quoteattr(_BAD_XML.sub('', redact(d.category.value)))} "
            f"type={quoteattr(_BAD_XML.sub('', redact(d.category.value)))}>{_x(body)}</failure>\n    </testcase>"
        )
    n = len(cases)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<testsuites name="kagenagare" tests="{n}" failures="{n}">\n'
        f'  <testsuite name="kagenagare" tests="{n}" failures="{n}">\n'
        + "\n".join(cases)
        + "\n  </testsuite>\n</testsuites>\n"
    )
