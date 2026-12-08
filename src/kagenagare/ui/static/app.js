"use strict";
/* Kagenagare UI logic. SECURITY: all dynamic text is written with textContent
   (never as markup), because error messages come from untrusted logs. */

const CMD = {
  aws: { text: "aws glue get-job-runs --job-name YOUR_JOB_NAME > runs.json", file: "runs.json" },
  azure: {
    text: "az datafactory pipeline-run query-by-factory --factory-name YOUR_FACTORY --resource-group YOUR_GROUP "
      + "--last-updated-after 2026-01-01T00:00:00Z --last-updated-before 2026-12-31T00:00:00Z > runs.json",
    file: "runs.json",
  },
  gcp: { text: "gcloud dataflow jobs describe YOUR_JOB_ID --region YOUR_REGION --format=json > job.json", file: "job.json" },
};

const I18N = {
  en: {
    skip: "Skip to content", settings: "Settings", transparency: "Glass transparency", theme: "Appearance", language: "Language",
    auto: "Auto", light: "Light", dark: "Dark",
    title: "Why did my data pipeline fail?",
    lead: "Get a plain-language answer in three steps. Nothing leaves your computer.",
    step1: "Where does your pipeline run?", step2: "Run this command, then come back", step3: "Drop the file here",
    copy: "Copy", copied: "Copied ✓", again: "Analyse another file",
    dropBig: "Drop your file here, or click to choose", dropSmall: "The .json file you just created",
    paste: "Paste text instead", demo: "No file? Try a demo", diagnose: "Diagnose",
    privacy: "Private by design: everything stays on this computer.", release: "Release to analyse",
    note: {
      aws: "Replace YOUR_JOB_NAME with the name of your Glue job. Needs the AWS CLI signed in.",
      azure: "Replace the YOUR_ words with your own values. If a flag is rejected, check `az datafactory pipeline-run query-by-factory --help`.",
      gcp: "Tip: the exported job needs its messages to include the error text; otherwise the answer may be “not recognised”.",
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
    step1: "¿Dónde corre tu pipeline?", step2: "Ejecuta este comando y vuelve aquí", step3: "Suelta el archivo aquí",
    copy: "Copiar", copied: "Copiado ✓", again: "Analizar otro archivo",
    dropBig: "Suelta tu archivo aquí, o haz clic para elegirlo", dropSmall: "El archivo .json que acabas de crear",
    paste: "Pegar texto en su lugar", demo: "¿Sin archivo? Prueba una demo", diagnose: "Diagnosticar",
    privacy: "Privado por diseño: todo se queda en este equipo.", release: "Suelta para analizar",
    note: {
      aws: "Cambia YOUR_JOB_NAME por el nombre de tu job de Glue. Necesita la AWS CLI con sesión iniciada.",
      azure: "Cambia las palabras YOUR_ por tus valores. Si rechaza una opción, revisa `az datafactory pipeline-run query-by-factory --help`.",
      gcp: "Consejo: el job exportado debe incluir el texto del error en sus mensajes; si no, la respuesta puede ser «no reconocido».",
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
let last = null;
const t = () => I18N[lang];

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }

/* ---------- language / theme / glass ---------- */
function applyLang() {
  root.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((n) => { const v = t()[n.dataset.i18n]; if (typeof v === "string") n.textContent = v; });
  $("#settings-btn").setAttribute("aria-label", t().settings);
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  $("#cmd-note").textContent = t().note[cloud];
  if (last) render(last);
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

/* ---------- step 1/2: cloud tabs + command ---------- */
const tabs = [...document.querySelectorAll("[data-cloud]")];
function selectCloud(c) {
  cloud = c;
  tabs.forEach((b) => { const on = b.dataset.cloud === c; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; });
  $("#cmd-text").textContent = CMD[c].text;
  $("#cmd-note").textContent = t().note[c];
  store.set("cloud", c);
}
tabs.forEach((b, i) => {
  b.addEventListener("click", () => selectCloud(b.dataset.cloud));
  b.addEventListener("keydown", (e) => {
    const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; selectCloud(n.dataset.cloud); n.focus(); }
  });
});
$("#copy").addEventListener("click", async () => {
  const btn = $("#copy");
  try { await navigator.clipboard.writeText(CMD[cloud].text); btn.textContent = t().copied; }
  catch { const r = document.createRange(); r.selectNodeContents($("#cmd-text")); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
  setTimeout(() => { btn.textContent = t().copy; }, 1800);
});

/* ---------- diagnose ---------- */
const status = $("#status");
function setStatus(msg, isError = false) { status.textContent = msg; status.classList.toggle("error", isError); }

async function diagnoseText(text) {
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
    const todo = el("div"); todo.append(el("h4", "todo-h", t().todo), list(d.suggested_actions, "todo")); card.append(todo);
    const why = el("details", "more"); why.append(el("summary", "", t().why), list(d.likely_causes)); card.append(why);
    if (e.message) { const tech = el("details", "more"); tech.append(el("summary", "", t().tech), el("pre", "", e.message)); card.append(tech); }
    out.append(card);
  });
}

function reset() {
  last = null; document.body.classList.remove("done");
  $("#summary").replaceChildren(); $("#results").replaceChildren(); setStatus("");
  scrollTo({ top: 0, behavior: "auto" });
}

/* ---------- step 3: file, drag anywhere, paste, demo ---------- */
const fileInput = $("#file"), veil = $("#veil");
$("#choose").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", async () => { const f = fileInput.files[0]; fileInput.value = ""; if (f) diagnoseText(await f.text()); });
let depth = 0;
const hasFiles = (e) => e.dataTransfer && [...e.dataTransfer.types].includes("Files");
window.addEventListener("dragenter", (e) => { if (hasFiles(e)) { e.preventDefault(); depth++; veil.hidden = false; } });
window.addEventListener("dragover", (e) => { if (hasFiles(e)) e.preventDefault(); });
window.addEventListener("dragleave", () => { depth = Math.max(0, depth - 1); if (!depth) veil.hidden = true; });
window.addEventListener("drop", async (e) => {
  if (!hasFiles(e)) return; e.preventDefault(); depth = 0; veil.hidden = true;
  const f = e.dataTransfer.files[0]; if (f) diagnoseText(await f.text());
});
const pBtn = $("#paste-toggle"), pBox = $("#paste-box");
pBtn.addEventListener("click", () => { pBox.hidden = !pBox.hidden; pBtn.setAttribute("aria-expanded", String(!pBox.hidden)); if (!pBox.hidden) $("#paste").focus(); });
$("#run-paste").addEventListener("click", () => diagnoseText($("#paste").value));
$("#demo").addEventListener("click", async () => {
  try { const r = await fetch(`/examples/${cloud}.json`); diagnoseText(await r.text()); } catch { setStatus(t().bad, true); }
});

/* ---------- boot ---------- */
applyTheme(store.get("theme", "auto")); applyGlass(slider.value);
selectCloud(CMD[store.get("cloud", "aws")] ? store.get("cloud", "aws") : "aws");
applyLang();
// shareable demo link: http://127.0.0.1:8765/#demo-aws (or -azure / -gcp)
const demoHash = location.hash.match(/^#demo-(aws|azure|gcp)$/);
if (demoHash) { selectCloud(demoHash[1]); $("#demo").click(); }
