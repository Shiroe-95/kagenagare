"use strict";
/* Kagenagare UI logic. SECURITY: all dynamic text is written with textContent
   (never as markup), because error messages come from untrusted logs. */

// Command builder: fields -> live command. Values are restricted to shell-safe characters.
// Commands verified against: AWS CLI help (get-job-runs), Microsoft Learn (az datafactory), Google Cloud docs.
const SAFE = {
  name: /^[A-Za-z0-9._-]{1,255}$/, factory: /^[A-Za-z0-9-]{3,63}$/, group: /^[A-Za-z0-9._()-]{1,90}$/,
  region: /^[a-z]{2,}(-[a-z0-9]+)+$/, jobId: /^[A-Za-z0-9_-]{5,100}$/, profile: /^[A-Za-z0-9._-]{1,64}$/,
  project: /^[a-z][a-z0-9-]{4,28}[a-z0-9]$/,
  guid: /^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$/,
};
const isoAgo = (days) => new Date(Date.now() - days * 864e5).toISOString().replace(/\.\d{3}Z$/, "Z");
const BUILDERS = {
  aws: {
    file: "runs.json",
    fields: [
      { id: "job", req: true, label: "fJob", ph: "my-glue-job", re: SAFE.name, tag: "YOUR_JOB_NAME" },
      { id: "region", label: "fRegion", ph: "us-east-1", re: SAFE.region },
      { id: "profile", label: "fProfile", ph: "default", re: SAFE.profile },
    ],
    segs: (v) => ["aws glue get-job-runs --job-name ", { f: "job" }, v.region && [" --region ", { f: "region" }],
      v.profile && [" --profile ", { f: "profile" }], " --max-items 50 > runs.json"],
  },
  azure: {
    file: "runs.json",
    fields: [
      { id: "factory", req: true, label: "fFactory", ph: "my-data-factory", re: SAFE.factory, tag: "YOUR_FACTORY" },
      { id: "group", req: true, label: "fGroup", ph: "my-resource-group", re: SAFE.group, tag: "YOUR_GROUP" },
      { id: "days", label: "fWindow", select: [["1", "w1"], ["7", "w7"], ["30", "w30"]], def: "7" },
      { id: "runId", label: "fRunId", ph: "00000000-0000-0000-0000-000000000000", re: SAFE.guid },
    ],
    segs: (v) => v.runId
      ? ["az datafactory activity-run query-by-pipeline-run --factory-name ", { f: "factory" }, " --resource-group ", { f: "group" },
         " --run-id ", { f: "runId" }, { lit: ` --last-updated-after ${isoAgo(+v.days || 7)} --last-updated-before ${isoAgo(0)}` }, " > runs.json"]
      : ["az datafactory pipeline-run query-by-factory --factory-name ", { f: "factory" }, " --resource-group ", { f: "group" },
         { lit: ` --last-updated-after ${isoAgo(+v.days || 7)} --last-updated-before ${isoAgo(0)}` },
         " --filters operand=Status operator=Equals values=Failed > runs.json"],
  },
  gcp: {
    file: "job.json",
    fields: [
      { id: "job", req: true, label: "fJobId", ph: "2026-12-01_00_00_00-1234567890", re: SAFE.jobId, tag: "YOUR_JOB_ID" },
      { id: "region", req: true, label: "fRegion", ph: "us-central1", re: SAFE.region, def: "us-central1", tag: "YOUR_REGION" },
      { id: "project", label: "fProject", ph: "my-gcp-project", re: SAFE.project, wide: true },
      { id: "shell", label: "fShell", select: [["sh", "shSh"], ["ps", "shPs"]], def: "sh" },
    ],
    // With a project id we call the documented Dataflow messages REST method (error text);
    // without it, gcloud describe gives the job state only.
    segs: (v) => v.project
      ? [v.shell === "ps" ? "curl.exe" : "curl", ' -s -H "Authorization: Bearer $(gcloud auth print-access-token)" ',
         '"https://dataflow.googleapis.com/v1b3/projects/', { f: "project" }, "/locations/", { f: "region" }, "/jobs/", { f: "job" },
         '/messages?minimumImportance=JOB_MESSAGE_ERROR" > messages.json']
      : ["gcloud dataflow jobs describe ", { f: "job" }, " --region ", { f: "region" }, " --format=json > job.json"],
  },
};

const I18N = {
  en: {
    skip: "Skip to content", settings: "Settings", transparency: "Glass transparency", theme: "Appearance", language: "Language",
    auto: "Auto", light: "Light", dark: "Dark",
    title: "Why did my data pipeline fail?",
    lead: "Get a plain-language answer in three steps. Nothing leaves your computer.",
    step1: "Where does your pipeline run?", step2: "Fill in your details, copy the command and run it", step3: "Drop the file here",
    fProject: "Project ID (optional, to also get the error text)", fShell: "Your terminal", shSh: "macOS / Linux / Git Bash", shPs: "Windows PowerShell",
    fJob: "Glue job name", fRegion: "Region (optional)", fProfile: "AWS profile (optional)", fFactory: "Data Factory name",
    fGroup: "Resource group", fWindow: "How far back?", fJobId: "Dataflow job ID", fRunId: "Failed run ID (optional, for the exact error)",
    w1: "Last 24 hours", w7: "Last 7 days", w30: "Last 30 days",
    needFields: "Fill in the highlighted fields first", badChars: "That does not look valid for this field",
    ready: "Ready. Copy it, run it in your terminal, then drop the file below.",
    copy: "Copy", copied: "Copied ✓", copyHint: "Press Ctrl+C", again: "Analyse another file",
    terms: "In simple terms", docs: "Read more in the official documentation", dlh: "Download the report",
    dlHtml: "Report (HTML)", dlMd: "Markdown", dlJson: "JSON", dlJunit: "JUnit (CI)",
    dlHint: "Open the HTML file and press Ctrl+P to save it as PDF.", dlFail: "Could not build the report.",
    dropBig: "Drop your file here, or click to choose", dropSmall: "The .json file you just created",
    paste: "Paste text instead", demo: "No file? Try a demo", diagnose: "Diagnose",
    privacy: "Private by design: everything stays on this computer.", release: "Release to analyse",
    note: {
      aws: "Needs the AWS CLI signed in. Leave region and profile empty to use your defaults. Shows your 50 most recent runs.",
      azure: "Needs the Azure CLI signed in (az login). Lists failed runs first; paste one run ID above to get its exact error.",
      gcp: "Needs the gcloud CLI signed in. Without a project ID you get the job's state only; add your project ID to fetch the error messages too (they live in a separate Dataflow API).",
    },
    working: "Reading your file…", bad: "I could not read that file. Is it the .json you created in step 2?",
    none: "No failed runs found", noneSub: "Everything in this file succeeded. Good news!",
    found: (n) => (n === 1 ? "1 failed run found" : `${n} failed runs found`),
    todo: "What to do now", why: "Why this probably happened", tech: "Technical details (secrets already hidden)",
    conf: { high: "Confident", mid: "Fairly sure", low: "Best guess" },
    cat: {
      permission_denied: "Permission problem", out_of_memory: "Ran out of memory", schema_mismatch: "The data's shape changed",
      timeout: "It took too long", throttling_or_quota: "Too many requests or quota reached", network_or_connectivity: "Connection problem",
      missing_resource: "Something it needs is missing", data_quality: "Bad records in the data",
      configuration_error: "Setup or version problem", unknown: "Not recognised yet",
    },
  },
  es: {
    skip: "Saltar al contenido", settings: "Ajustes", transparency: "Transparencia del cristal", theme: "Apariencia", language: "Idioma",
    auto: "Auto", light: "Claro", dark: "Oscuro",
    title: "¿Por qué falló mi pipeline de datos?",
    lead: "Obtén una respuesta en lenguaje sencillo en tres pasos. Nada sale de tu equipo.",
    step1: "¿Dónde corre tu pipeline?", step2: "Completa tus datos, copia el comando y ejecútalo", step3: "Suelta el archivo aquí",
    fProject: "ID del proyecto (opcional, para obtener también el texto del error)", fShell: "Tu terminal", shSh: "macOS / Linux / Git Bash", shPs: "Windows PowerShell",
    fJob: "Nombre del job de Glue", fRegion: "Región (opcional)", fProfile: "Perfil de AWS (opcional)", fFactory: "Nombre del Data Factory",
    fGroup: "Grupo de recursos", fWindow: "¿Cuánto tiempo atrás?", fJobId: "ID del job de Dataflow", fRunId: "ID de la ejecución fallida (opcional, para el error exacto)",
    w1: "Últimas 24 horas", w7: "Últimos 7 días", w30: "Últimos 30 días",
    needFields: "Primero completa los campos resaltados", badChars: "Eso no parece válido para este campo",
    ready: "Listo. Cópialo, ejecútalo en tu terminal y suelta abajo el archivo.",
    copy: "Copiar", copied: "Copiado ✓", copyHint: "Pulsa Ctrl+C", again: "Analizar otro archivo",
    terms: "En palabras sencillas", docs: "Para leer más: documentación oficial", dlh: "Descargar el informe",
    dlHtml: "Informe (HTML)", dlMd: "Markdown", dlJson: "JSON", dlJunit: "JUnit (CI)",
    dlHint: "Abre el archivo HTML y pulsa Ctrl+P para guardarlo como PDF.", dlFail: "No se pudo crear el informe.",
    dropBig: "Suelta tu archivo aquí, o haz clic para elegirlo", dropSmall: "El archivo .json que acabas de crear",
    paste: "Pegar texto en su lugar", demo: "¿Sin archivo? Prueba una demo", diagnose: "Diagnosticar",
    privacy: "Privado por diseño: todo se queda en este equipo.", release: "Suelta para analizar",
    note: {
      aws: "Necesita la AWS CLI con sesión iniciada. Deja región y perfil vacíos para usar tus valores por defecto. Muestra tus 50 ejecuciones más recientes.",
      azure: "Necesita la Azure CLI con sesión iniciada (az login). Lista primero las ejecuciones fallidas; pega arriba un ID de ejecución para obtener su error exacto.",
      gcp: "Necesita la gcloud CLI con sesión iniciada. Sin ID de proyecto obtienes solo el estado del job; añade tu ID de proyecto para traer también los mensajes de error (están en una API de Dataflow aparte).",
    },
    working: "Leyendo tu archivo…", bad: "No pude leer ese archivo. ¿Es el .json que creaste en el paso 2?",
    none: "No hay ejecuciones fallidas", noneSub: "Todo en este archivo terminó bien. ¡Buenas noticias!",
    found: (n) => (n === 1 ? "1 ejecución fallida encontrada" : `${n} ejecuciones fallidas encontradas`),
    todo: "Qué hacer ahora", why: "Por qué probablemente pasó", tech: "Detalles técnicos (secretos ya ocultos)",
    conf: { high: "Seguro", mid: "Bastante seguro", low: "Mejor suposición" },
    cat: {
      permission_denied: "Problema de permisos", out_of_memory: "Se quedó sin memoria", schema_mismatch: "Cambió la forma de los datos",
      timeout: "Tardó demasiado", throttling_or_quota: "Demasiadas peticiones o cuota alcanzada", network_or_connectivity: "Problema de conexión",
      missing_resource: "Falta algo que necesita", data_quality: "Registros defectuosos",
      configuration_error: "Problema de configuración o versión", unknown: "Aún no reconocido",
    },
  },
};
// Note: the explanatory sentences (causes/actions) come from the engine and are English for now.

const $ = (s, r = document) => r.querySelector(s);
const root = document.documentElement;
const store = {
  get: (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* storage unavailable */ } },
};
let lang = store.get("lang", (navigator.language || "en").toLowerCase().startsWith("es") ? "es" : "en");
let cloud = "aws";
let last = null, lastRaw = "";
const t = () => I18N[lang];

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }

/* ---------- language / theme / glass ---------- */
function applyLang() {
  root.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((n) => { const v = t()[n.dataset.i18n]; if (typeof v === "string") n.textContent = v; });
  $("#settings-btn").setAttribute("aria-label", t().settings);
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  if ($("#fields")) renderFields();
  if (last && lastRaw) refetch();
}
const mq = matchMedia("(prefers-color-scheme: dark)");
function applyTheme(mode) {
  root.dataset.scheme = mode === "dark" || (mode === "auto" && mq.matches) ? "dark" : "light";
  document.querySelectorAll("[data-theme]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.theme === mode)));
  store.set("theme", mode);
}
const slider = $("#glass");
function applyGlass(v) {
  const dark = root.dataset.scheme === "dark", max = dark ? 0.84 : 0.88, min = dark ? 0.24 : 0.2;
  root.style.setProperty("--glass-alpha", (max - (v / 100) * (max - min)).toFixed(3));
  store.set("glass", String(v));
}
slider.value = store.get("glass", "55");
slider.addEventListener("input", () => applyGlass(slider.value));
document.querySelectorAll("[data-theme]").forEach((b) => b.addEventListener("click", () => { applyTheme(b.dataset.theme); applyGlass(slider.value); }));
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => { lang = b.dataset.lang; store.set("lang", lang); applyLang(); }));
mq.addEventListener("change", () => { applyTheme(store.get("theme", "auto")); applyGlass(slider.value); });

/* settings popover */
const sBtn = $("#settings-btn"), sPop = $("#settings");
function toggleSettings(open) { sPop.hidden = !open; sBtn.setAttribute("aria-expanded", String(open)); }
sBtn.addEventListener("click", () => toggleSettings(sPop.hidden));
document.addEventListener("click", (e) => { if (!sPop.hidden && !sPop.contains(e.target) && !sBtn.contains(e.target)) toggleSettings(false); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !sPop.hidden) { toggleSettings(false); sBtn.focus(); } });

/* ---------- step 1/2: cloud tabs + command builder ---------- */
const tabs = [...document.querySelectorAll("[data-cloud]")];
const values = { aws: {}, azure: {}, gcp: {} };
Object.entries(BUILDERS).forEach(([c, B]) => B.fields.forEach((f) => { if (f.def) values[c][f.id] = f.def; }));

function fieldState(f, v) {
  const val = (v[f.id] || "").trim();
  if (f.select) return { val, valid: true, empty: false };
  if (!val) return { val, valid: !f.req, empty: true };
  const good = f.re.test(val);
  return { val, valid: good, empty: false, bad: !good };
}

function renderFields() {
  const box = $("#fields"); box.replaceChildren();
  BUILDERS[cloud].fields.forEach((f) => {
    const wrap = el("div", "field" + (f.id === "runId" || f.wide ? " wide" : "")), lab = el("label", "", t()[f.label] + (f.req ? " *" : "")); lab.htmlFor = "f-" + f.id;
    let input;
    if (f.select) {
      input = document.createElement("select");
      f.select.forEach(([v, k]) => { const o = el("option", "", t()[k]); o.value = v; input.append(o); });
    } else { input = document.createElement("input"); input.type = "text"; input.placeholder = f.ph; input.autocomplete = "off"; input.spellcheck = false; }
    input.id = "f-" + f.id; input.value = values[cloud][f.id] ?? "";
    input.addEventListener("input", () => { values[cloud][f.id] = input.value; renderCommand(); });
    wrap.append(lab, input, el("div", "ferr")); box.append(wrap);
  });
  renderCommand();
}

function commandParts() {
  const B = BUILDERS[cloud], v = values[cloud], st = {};
  B.fields.forEach((f) => { st[f.id] = fieldState(f, v); });
  const out = []; let ready = true;
  const push = (seg) => {
    if (!seg) return;
    if (Array.isArray(seg)) { seg.forEach(push); return; }
    if (typeof seg === "string") { out.push({ text: seg }); return; }
    if (seg.lit) { out.push({ text: seg.lit }); return; }
    const f = B.fields.find((x) => x.id === seg.f), s = st[seg.f];
    if (s.valid && !s.empty) out.push({ text: s.val, kind: "val" });
    else { out.push({ text: f.tag || ("<" + f.id + ">"), kind: "ph" }); ready = false; }
  };
  const clean = Object.fromEntries(Object.entries(st).map(([k, x]) => [k, x.valid && !x.empty ? x.val : ""]));
  push(B.segs(clean));
  // an optional field with a bad value blocks copying too
  if (B.fields.some((f) => st[f.id].bad)) ready = false;
  return { out, ready, st };
}

function renderCommand() {
  const { out, ready, st } = commandParts();
  const code = $("#cmd-text"); code.replaceChildren();
  out.forEach((p) => { if (p.kind) code.append(el("span", p.kind, p.text)); else code.append(document.createTextNode(p.text)); });
  document.querySelectorAll(".field").forEach((w, i) => {
    const f = BUILDERS[cloud].fields[i], s = st[f.id], input = w.querySelector("input,select"), err = w.querySelector(".ferr");
    const bad = !!s.bad; input.setAttribute("aria-invalid", String(bad)); err.textContent = bad ? t().badChars : "";
  });
  $("#copy").setAttribute("aria-disabled", String(!ready));
  $("#cmd").classList.toggle("incomplete", !ready);
  $("#cmd-note").textContent = ready ? t().ready : t().needFields;
  $("#cmd-extra").textContent = t().note[cloud];
}

function selectCloud(c) {
  cloud = c;
  tabs.forEach((b) => { const on = b.dataset.cloud === c; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; });
  store.set("cloud", c);
  renderFields();
}
tabs.forEach((b, i) => {
  b.addEventListener("click", () => selectCloud(b.dataset.cloud));
  b.addEventListener("keydown", (e) => {
    const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; selectCloud(n.dataset.cloud); n.focus(); }
  });
});
$("#copy").addEventListener("click", async () => {
  const btn = $("#copy"), code = $("#cmd-text");
  const { ready, st } = commandParts();
  if (!ready) {
    const first = BUILDERS[cloud].fields.find((f) => st[f.id].bad || (f.req && st[f.id].empty));
    const input = first && $("#f-" + first.id); if (input) input.focus();
    btn.textContent = t().needFields; setTimeout(() => { btn.textContent = t().copy; }, 2200); return;
  }
  let ok = false;
  try {
    // writeText can hang (never settle) when the tab is not focused, so never wait on it forever
    await Promise.race([navigator.clipboard.writeText(code.textContent),
      new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 1200))]);
    ok = true;
  } catch { /* fall back below */ }
  if (!ok) {
    const r = document.createRange(); r.selectNodeContents(code);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
    try { ok = document.execCommand("copy"); } catch { ok = false; }
  }
  btn.textContent = ok ? t().copied : t().copyHint;
  setTimeout(() => { btn.textContent = t().copy; }, 2200);
});

/* Windows PowerShell 5.1 saves "> file" as UTF-16; decode by BOM so it just works. */
async function readFile(f) {
  const b = new Uint8Array(await f.arrayBuffer());
  const enc = b[0] === 0xff && b[1] === 0xfe ? "utf-16le" : b[0] === 0xfe && b[1] === 0xff ? "utf-16be" : "utf-8";
  return new TextDecoder(enc).decode(b).replace(/^\uFEFF/, "");
}

/* ---------- diagnose ---------- */
const status = $("#status");
function setStatus(msg, isError = false) { status.textContent = msg; status.classList.toggle("error", isError); }

async function refetch() {
  try {
    const res = await fetch(`/api/diagnose?lang=${lang}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: lastRaw });
    if (res.ok) { last = await res.json(); render(last); }
  } catch { /* keep the current results */ }
}

async function diagnoseText(text) {
  lastRaw = text;
  setStatus(t().working); $("#results").replaceChildren(); $("#summary").replaceChildren();
  try {
    const res = await fetch(`/api/diagnose?lang=${lang}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: text });
    const data = await res.json();
    if (!res.ok) { last = null; setStatus(res.status === 400 ? t().bad : (data.error || `Error ${res.status}`), true); return; }
    setStatus(""); last = data; render(data); document.body.classList.add("done");
    $("#summary").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  } catch { setStatus(t().bad, true); }
}

const COLOR = { permission_denied: "var(--bad)", out_of_memory: "var(--bad)", schema_mismatch: "var(--warn)", timeout: "var(--warn)",
  throttling_or_quota: "var(--warn)", network_or_connectivity: "var(--info)", missing_resource: "var(--warn)",
  data_quality: "var(--warn)", configuration_error: "var(--info)", unknown: "var(--ink-2)" };
const confWord = (c) => (c >= 0.8 ? "high" : c >= 0.55 ? "mid" : "low");
function list(items, cls) { const ul = el("ul", cls); items.forEach((x) => ul.append(el("li", "", x))); return ul; }

function render(data) {
  const sum = $("#summary"), out = $("#results");
  sum.replaceChildren(); out.replaceChildren();
  const box = el("div", "glass sum" + (data.length ? "" : " good"));
  box.append(el("h2", "", data.length ? t().found(data.length) : t().none));
  if (!data.length) box.append(el("p", "", t().noneSub));
  else {
    const counts = {}; data.forEach((d) => { counts[d.category] = (counts[d.category] || 0) + 1; });
    const tags = el("div", "tags");
    Object.entries(counts).forEach(([k, n]) => { const c = el("span", "chip", `${t().cat[k] || k}${n > 1 ? " × " + n : ""}`); c.style.setProperty("--c", COLOR[k] || "var(--ink-2)"); tags.append(c); });
    box.append(tags);
  }
  if (data.length) {
    const dl = el("div", "dl"); dl.append(el("strong", "", t().dlh));
    [["html", "dlHtml", "html"], ["markdown", "dlMd", "md"], ["json", "dlJson", "json"], ["junit", "dlJunit", "xml"]].forEach(([fmt, key, ext]) => {
      const b = el("button", "btn small", t()[key]); b.type = "button";
      b.addEventListener("click", () => downloadReport(fmt, ext, b)); dl.append(b);
    });
    box.append(dl, el("p", "note", t().dlHint));
  }
  const again = el("button", "btn", t().again); again.type = "button";
  again.addEventListener("click", reset); box.append(again);
  sum.append(box);

  data.forEach((d) => {
    const e = d.event, card = el("article", "glass card");
    card.style.setProperty("--c", COLOR[d.category] || "var(--ink-2)");
    const head = el("div", "card-head"), body = el("div");
    head.append(el("div", "ico", "!"));
    body.append(el("span", "chip", `${t().cat[d.category] || d.category} · ${t().conf[confWord(d.confidence)]}`));
    body.append(el("h3", "", e.pipeline));
    body.append(el("div", "meta", [e.cloud.toUpperCase(), e.service, e.status, e.started_at].filter(Boolean).join(" · ")));
    head.append(body); card.append(head);
    if (d.explanation) { const ex = el("div", "terms"); ex.append(el("strong", "", t().terms + ": "), document.createTextNode(d.explanation)); card.append(ex); }
    const todo = el("div"); todo.append(el("h4", "todo-h", t().todo), list(d.suggested_actions, "todo")); card.append(todo);
    const why = el("details", "more"); why.append(el("summary", "", t().why), list(d.likely_causes)); card.append(why);
    if (d.references && d.references.length) {
      const docs = el("details", "more"), ul = el("ul");
      d.references.filter((r) => /^https:\/\//.test(r.url)).forEach((r) => {
        const li = el("li"), a = el("a", "", r.title); a.href = r.url; a.target = "_blank"; a.rel = "noopener noreferrer"; li.append(a); ul.append(li);
      });
      docs.append(el("summary", "", t().docs), ul); card.append(docs);
    }
    if (e.message) { const tech = el("details", "more"); tech.append(el("summary", "", t().tech), el("pre", "", e.message)); card.append(tech); }
    out.append(card);
  });
}

async function downloadReport(fmt, ext, btn) {
  const label = btn.textContent; btn.setAttribute("aria-disabled", "true");
  try {
    const res = await fetch(`/api/report?format=${fmt}&lang=${lang}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: lastRaw });
    if (!res.ok) throw new Error(String(res.status));
    const url = URL.createObjectURL(await res.blob()), a = document.createElement("a");
    a.href = url; a.download = `kagenagare-report.${ext}`; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    btn.textContent = t().copied;
  } catch { btn.textContent = t().dlFail; }
  setTimeout(() => { btn.textContent = label; btn.removeAttribute("aria-disabled"); }, 1800);
}

function reset() {
  last = null; document.body.classList.remove("done");
  $("#summary").replaceChildren(); $("#results").replaceChildren(); setStatus("");
  scrollTo({ top: 0, behavior: "auto" });
}

/* ---------- step 3: file, drag anywhere, paste, demo ---------- */
const fileInput = $("#file"), veil = $("#veil");
$("#choose").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", async () => { const f = fileInput.files[0]; fileInput.value = ""; if (f) diagnoseText(await readFile(f)); });
let depth = 0;
const hasFiles = (e) => e.dataTransfer && [...e.dataTransfer.types].includes("Files");
window.addEventListener("dragenter", (e) => { if (hasFiles(e)) { e.preventDefault(); depth++; veil.hidden = false; } });
window.addEventListener("dragover", (e) => { if (hasFiles(e)) e.preventDefault(); });
window.addEventListener("dragleave", () => { depth = Math.max(0, depth - 1); if (!depth) veil.hidden = true; });
window.addEventListener("drop", async (e) => {
  if (!hasFiles(e)) return; e.preventDefault(); depth = 0; veil.hidden = true;
  const f = e.dataTransfer.files[0]; if (f) diagnoseText(await readFile(f));
});
const pBtn = $("#paste-toggle"), pBox = $("#paste-box");
pBtn.addEventListener("click", () => { pBox.hidden = !pBox.hidden; pBtn.setAttribute("aria-expanded", String(!pBox.hidden)); if (!pBox.hidden) $("#paste").focus(); });
$("#run-paste").addEventListener("click", () => diagnoseText($("#paste").value));
$("#demo").addEventListener("click", async () => {
  try { const r = await fetch(`/examples/${cloud}.json`); diagnoseText(await r.text()); } catch { setStatus(t().bad, true); }
});

/* ---------- boot ---------- */
applyTheme(store.get("theme", "auto")); applyGlass(slider.value);
selectCloud(BUILDERS[store.get("cloud", "aws")] ? store.get("cloud", "aws") : "aws");
applyLang();
// shareable demo link: http://127.0.0.1:8765/#demo-aws (or -azure / -gcp)
const demoHash = location.hash.match(/^#demo-(aws|azure|gcp)$/);
if (demoHash) { selectCloud(demoHash[1]); $("#demo").click(); }
