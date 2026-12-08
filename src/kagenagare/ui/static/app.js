"use strict";
/* Kagenagare UI logic. SECURITY: all dynamic text is written with textContent
   (never as markup), because error messages come from untrusted logs. */

const I18N = {
  en: {
    tagline: "Find out why your data pipeline failed.", transparency: "Transparency",
    auto: "Auto", light: "Light", dark: "Dark",
    dropTitle: "Drop your cloud JSON here",
    dropHelp: "The output of aws glue get-job-runs, az datafactory pipeline-run query-by-factory or gcloud dataflow jobs describe.",
    choose: "Choose a file", paste: "Paste text", orTry: "or try an example:", diagnose: "Diagnose",
    privacy: "🔒 Everything stays on this computer. Nothing is sent anywhere.",
    working: "Reading…", none: "No failed runs found in this file. Good news!",
    found: (n) => (n === 1 ? "1 failed run found." : `${n} failed runs found.`),
    confidence: "Confidence", causes: "What probably happened", actions: "What to do now",
    evidence: "Evidence (secrets already hidden)", cat: {
      permission_denied: "Permission problem", out_of_memory: "Ran out of memory",
      schema_mismatch: "The data's shape changed", timeout: "It took too long",
      throttling_or_quota: "Too many requests or quota reached", network_or_connectivity: "Connection problem",
      missing_resource: "Something it needs is missing", data_quality: "Bad records in the data",
      configuration_error: "Setup or version problem", unknown: "Not recognised yet" },
  },
  es: {
    tagline: "Descubre por qué falló tu pipeline de datos.", transparency: "Transparencia",
    auto: "Auto", light: "Claro", dark: "Oscuro",
    dropTitle: "Suelta aquí el JSON de tu nube",
    dropHelp: "La salida de aws glue get-job-runs, az datafactory pipeline-run query-by-factory o gcloud dataflow jobs describe.",
    choose: "Elegir archivo", paste: "Pegar texto", orTry: "o prueba un ejemplo:", diagnose: "Diagnosticar",
    privacy: "🔒 Todo se queda en este equipo. No se envía nada a ningún lado.",
    working: "Leyendo…", none: "No hay ejecuciones fallidas en este archivo. ¡Buenas noticias!",
    found: (n) => (n === 1 ? "1 ejecución fallida encontrada." : `${n} ejecuciones fallidas encontradas.`),
    confidence: "Confianza", causes: "Qué probablemente pasó", actions: "Qué hacer ahora",
    evidence: "Evidencia (secretos ya ocultos)", cat: {
      permission_denied: "Problema de permisos", out_of_memory: "Se quedó sin memoria",
      schema_mismatch: "Cambió la forma de los datos", timeout: "Tardó demasiado",
      throttling_or_quota: "Demasiadas peticiones o cuota alcanzada", network_or_connectivity: "Problema de conexión",
      missing_resource: "Falta algo que necesita", data_quality: "Registros defectuosos",
      configuration_error: "Problema de configuración o versión", unknown: "Aún no reconocido" },
  },
};
// Note: the explanatory sentences (causes/actions) come from the engine and are in English for now.

const $ = (s, r = document) => r.querySelector(s);
const root = document.documentElement;
let lang = (navigator.language || "en").toLowerCase().startsWith("es") ? "es" : "en";
let last = null;
const t = () => I18N[lang];

function applyLang() {
  root.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const v = t()[el.dataset.i18n]; if (typeof v === "string") el.textContent = v;
  });
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  if (last) render(last);
}

/* ---- theme + glass slider (persisted locally in this browser only) ---- */
const store = { get: (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
                set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* ignore */ } } };
const mq = matchMedia("(prefers-color-scheme: dark)");
function applyTheme(mode) {
  const dark = mode === "dark" || (mode === "auto" && mq.matches);
  root.dataset.scheme = dark ? "dark" : "light";
  document.querySelectorAll("[data-theme]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.theme === mode)));
  store.set("theme", mode);
}
function applyGlass(v) {
  // slider 0 = most solid, 100 = most see-through; alpha kept >= .16 so text stays readable
  const dark = root.dataset.scheme === "dark";
  const max = dark ? 0.82 : 0.86, min = dark ? 0.22 : 0.18;
  root.style.setProperty("--glass-alpha", (max - (v / 100) * (max - min)).toFixed(3));
  store.set("glass", String(v));
}
const slider = $("#glass");
slider.value = store.get("glass", "55");
document.querySelectorAll("[data-theme]").forEach((b) => b.addEventListener("click", () => { applyTheme(b.dataset.theme); applyGlass(slider.value); }));
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => { lang = b.dataset.lang; store.set("lang", lang); applyLang(); }));
slider.addEventListener("input", () => applyGlass(slider.value));
mq.addEventListener("change", () => { applyTheme(store.get("theme", "auto")); applyGlass(slider.value); });
lang = store.get("lang", lang);
applyTheme(store.get("theme", "auto")); applyGlass(slider.value); applyLang();

/* ---- diagnose ---- */
const status = $("#status");
function setStatus(msg, isError = false) { status.textContent = msg; status.classList.toggle("error", isError); }

async function diagnoseText(text) {
  setStatus(t().working);
  $("#results").replaceChildren();
  try {
    const res = await fetch("/api/diagnose", { method: "POST", headers: { "Content-Type": "application/json" }, body: text });
    const data = await res.json();
    if (!res.ok) { last = null; setStatus(data.error || `Error ${res.status}`, true); return; }
    last = data; render(data);
  } catch (e) { setStatus(String(e), true); }
}

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
function list(items, cls) { const ul = el("ul", cls); items.forEach((x) => ul.append(el("li", "", x))); return ul; }
const COLOR = { permission_denied: "var(--bad)", out_of_memory: "var(--bad)", schema_mismatch: "var(--warn)", timeout: "var(--warn)",
  throttling_or_quota: "var(--warn)", network_or_connectivity: "var(--info)", missing_resource: "var(--warn)",
  data_quality: "var(--warn)", configuration_error: "var(--info)", unknown: "var(--ink-2)" };

function render(data) {
  const out = $("#results"); out.replaceChildren();
  setStatus(data.length ? t().found(data.length) : t().none);
  data.forEach((d) => {
    const e = d.event, card = el("article", "glass card");
    card.style.setProperty("--c", COLOR[d.category] || "var(--ink-2)");
    const head = el("div", "card-head");
    const left = el("div");
    left.append(el("span", "chip", (t().cat[d.category] || d.category)));
    left.append(el("h3", "", e.pipeline));
    left.append(el("div", "where", `${e.cloud.toUpperCase()} · ${e.service} · ${e.status}${e.started_at ? " · " + e.started_at : ""}`));
    const conf = el("div", "conf"); const pct = Math.round(d.confidence * 100);
    const meter = el("div", "meter"); const bar = document.createElement("b"); bar.style.width = pct + "%"; meter.append(bar);
    conf.append(el("span", "", `${t().confidence} ${pct}%`), meter);
    head.append(left, conf);
    const cols = el("div", "cols");
    const c1 = el("div"); c1.append(el("h4", "", t().causes), list(d.likely_causes));
    const c2 = el("div"); c2.append(el("h4", "", t().actions), list(d.suggested_actions, "todo"));
    cols.append(c1, c2);
    card.append(head, cols);
    if (e.message) {
      const det = el("details", "ev"); det.append(el("summary", "", t().evidence), el("pre", "", e.message));
      card.append(det);
    }
    out.append(card);
  });
}

/* ---- inputs: file, drop, paste, examples ---- */
const fileInput = $("#file");
$("#choose").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", async () => { const f = fileInput.files[0]; if (f) diagnoseText(await f.text()); fileInput.value = ""; });
const drop = $("#drop");
["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", async (e) => { const f = e.dataTransfer.files[0]; if (f) diagnoseText(await f.text()); });
const toggle = $("#paste-toggle"), box = $("#paste-box");
toggle.addEventListener("click", () => { box.hidden = !box.hidden; toggle.setAttribute("aria-expanded", String(!box.hidden)); if (!box.hidden) $("#paste").focus(); });
$("#run-paste").addEventListener("click", () => diagnoseText($("#paste").value));
document.querySelectorAll("[data-example]").forEach((b) => b.addEventListener("click", async () => {
  const r = await fetch(`/examples/${b.dataset.example}.json`); diagnoseText(await r.text());
}));
