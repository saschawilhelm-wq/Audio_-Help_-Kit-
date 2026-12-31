// Audio Help Kit app. Screens follow the Figma file "Audio Help Kit – App":
// 01 Start, 02 Bericht, 03 Arbeitet, 04 Fertig, 05 Fehler.
"use strict";

const ICONS = {
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
  lock: '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  wave: '<line x1="4" y1="10" x2="4" y2="14"/><line x1="8" y1="6" x2="8" y2="18"/><line x1="12" y1="3" x2="12" y2="21"/><line x1="16" y1="7" x2="16" y2="17"/><line x1="20" y1="10" x2="20" y2="14"/>',
  check: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
  alert: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
  x: '<circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
  arrow: '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
};
const STATUS_ICON = { ok: "check", warning: "alert", problem: "x" };

const TEXT = {
  de: {
    privacy: "Läuft nur auf deinem Computer. Deine Datei verlässt ihn nicht.",
    title: "Wie klingt deine Folge?",
    intro: "Zieh eine Audiodatei hierher. Audio Help Kit misst die Lautstärke und sagt dir in normalen Worten, was zu tun ist.",
    dropTitle: "Folge hierher ziehen",
    or: "oder",
    choose: "Datei auswählen",
    formats: "WAV, MP3, M4A oder FLAC",
    platformQ: "Wo veröffentlichst du?",
    all: "Alle Plattformen",
    platformHint: "Unsicher? Wenn dein Hoster überall veröffentlicht, nimm Apple Podcasts. Das ist der übliche Podcast-Standard.",
    measuring: "Deine Folge wird gemessen …",
    fixing: "Deine Folge wird an {p} angepasst …",
    waitHint: "Das dauert meist nur ein paar Sekunden, bei langen Folgen bis zu einer Minute.",
    measured: "Gemessen: Lautheit {i} LUFS · höchste Spitze {tp} dBTP · Schwankung {lra} LU",
    otherFile: "Andere Datei",
    status: { ok: "In Ordnung", warning: "Achtung", problem: "Problem" },
    checks: {
      loudness: "Lautstärke", true_peak: "Spitzen", mono: "Kanäle", noise: "Hintergrund",
      levels: "Gleichmäßigkeit", clipping: "Übersteuerung", dropouts: "Aussetzer", silence: "Lücken",
    },
    recording: "Klang der Aufnahme",
    unverified: "{p} veröffentlicht keinen offiziellen Zielwert. Der Wert ist eine Empfehlung von Audio Help Kit.",
    fixFor: "Für {p} korrigieren",
    fixNote: "Dein Original bleibt unverändert. Du bekommst eine neue Datei mit „_normalized“ im Namen.",
    doneTitle: "Fertig für {p}",
    notQuite: "Fast fertig für {p}",
    before: "Vorher",
    after: "Nachher",
    tooQuiet: "Zu leise für {p}",
    tooLoud: "Zu laut für {p}",
    peaksHigh: "Spitzen zu hoch für {p}",
    fits: "Passt für {p}",
    numbers: "Lautheit {i} LUFS · Spitze {tp} dBTP",
    whatHappened: "Was passiert ist",
    gain: "Lautstärke um {g} dB geändert.",
    limited: "Die lautesten Spitzen wurden mit einem Limiter abgefangen, damit nichts verzerrt.",
    lossy: "Die Datei wurde dafür neu kodiert. Bei MP3 oder AAC kostet das ein klein wenig Qualität. Wenn du die unkomprimierte Fassung (z. B. WAV) noch hast, korrigiere lieber die.",
    missed: "Das Ziel wurde nicht ganz erreicht. Prüf die neue Datei, bevor du sie hochlädst.",
    save: "Korrigierte Datei speichern",
    newFile: "Neue Datei prüfen",
    saveNote: "Die neue Datei landet in deinem Download-Ordner. Dein Original wurde nicht verändert.",
    errorTitle: "Das hat nicht geklappt",
    ffmpegTitle: "ffmpeg fehlt auf diesem Computer",
    ffmpegText: "Audio Help Kit braucht das kostenlose Programm ffmpeg, um Audiodateien zu lesen. Installiere es, beende Audio Help Kit im Terminal mit Strg+C und starte es neu.",
    installGuide: "Anleitung Schritt für Schritt",
    tryAgain: "Andere Datei wählen",
    offline: "Audio Help Kit antwortet nicht. Läuft es noch im Terminal?",
  },
  en: {
    privacy: "Runs only on your computer. Your file never leaves it.",
    title: "How does your episode sound?",
    intro: "Drop an audio file here. Audio Help Kit measures the loudness and tells you in plain words what to do.",
    dropTitle: "Drop your episode here",
    or: "or",
    choose: "Choose file",
    formats: "WAV, MP3, M4A or FLAC",
    platformQ: "Where do you publish?",
    all: "All platforms",
    platformHint: "Not sure? If your host publishes everywhere, pick Apple Podcasts. It's the common podcast standard.",
    measuring: "Measuring your episode …",
    fixing: "Adjusting your episode for {p} …",
    waitHint: "This usually takes a few seconds, up to a minute for long episodes.",
    measured: "Measured: loudness {i} LUFS · highest peak {tp} dBTP · variation {lra} LU",
    otherFile: "Other file",
    status: { ok: "OK", warning: "Warning", problem: "Problem" },
    checks: {
      loudness: "Loudness", true_peak: "Peaks", mono: "Channels", noise: "Background",
      levels: "Evenness", clipping: "Clipping", dropouts: "Dropouts", silence: "Gaps",
    },
    recording: "Sound of the recording",
    unverified: "{p} publishes no official target. The value is a recommendation by Audio Help Kit.",
    fixFor: "Fix for {p}",
    fixNote: "Your original stays untouched. You get a new file with “_normalized” in its name.",
    doneTitle: "Done for {p}",
    notQuite: "Almost done for {p}",
    before: "Before",
    after: "After",
    tooQuiet: "Too quiet for {p}",
    tooLoud: "Too loud for {p}",
    peaksHigh: "Peaks too high for {p}",
    fits: "Right for {p}",
    numbers: "Loudness {i} LUFS · peak {tp} dBTP",
    whatHappened: "What happened",
    gain: "Level changed by {g} dB.",
    limited: "The loudest peaks were caught with a limiter so nothing distorts.",
    lossy: "The file had to be encoded again for this. With MP3 or AAC that costs a tiny bit of quality. If you still have the uncompressed version (e.g. WAV), fix that instead.",
    missed: "The target was not quite reached. Check the new file before you upload it.",
    save: "Save corrected file",
    newFile: "Check another file",
    saveNote: "The new file goes to your Downloads folder. Your original was not changed.",
    errorTitle: "That didn't work",
    ffmpegTitle: "ffmpeg is missing on this computer",
    ffmpegText: "Audio Help Kit needs the free program ffmpeg to read audio files. Install it, stop Audio Help Kit in the terminal with Ctrl+C and start it again.",
    installGuide: "Step-by-step guide",
    tryAgain: "Choose another file",
    offline: "Audio Help Kit isn't responding. Is it still running in the terminal?",
  },
};
const INSTALL_URL = {
  de: "https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/blob/main/docs/install.de.md",
  en: "https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/blob/main/docs/install.md",
};
const FFMPEG_COMMANDS = "macOS:    brew install ffmpeg\nWindows:  winget install ffmpeg\nLinux:    sudo apt install ffmpeg";

// ---------- state
const state = { lang: "de", platform: "spotify", platforms: [], screen: "start", check: null, fix: null, fixPlatform: null, error: null, busyText: null };

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
};

// ---------- helpers
const t = (key, vars = {}) => {
  let s = TEXT[state.lang][key] ?? TEXT.de[key] ?? key;
  for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
  return s;
};
const num = (x, signed = false) => {
  const s = (signed && x > 0 ? "+" : "") + Number(x).toFixed(1);
  return state.lang === "de" ? s.replace(".", ",") : s;
};
const msg = (obj, key) => obj[`${key}_${state.lang}`] ?? obj[`${key}_de`];
const platformName = key => key === "all" ? t("all") : (state.platforms.find(p => p.key === key)?.name ?? key);

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return el;
}
function icon(name, size = 20) {
  const span = h("span", { class: "icon", "data-size": size, "aria-hidden": "true" });
  span.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`;
  return span;
}
const button = (label, kind, onclick, iconName) => h("button", { type: "button", class: `btn btn-${kind}`, onclick }, iconName ? icon(iconName, 20) : null, label);

// ---------- API
async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(path, { ...options, headers: { "X-Audio-Help-Kit": "1", ...(options.headers || {}) } });
  } catch {
    throw { code: "offline", message_de: TEXT.de.offline, message_en: TEXT.en.offline };
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw data.error || { code: "unexpected", message_de: TEXT.de.errorTitle, message_en: TEXT.en.errorTitle };
  return data;
}

async function checkFile(file) {
  if (!file) return;
  state.busyText = "measuring";
  show("working");
  try {
    state.check = await api(`/api/check?platform=${encodeURIComponent(state.platform)}`, {
      method: "POST",
      headers: { "X-Filename": encodeURIComponent(file.name), "Content-Type": "application/octet-stream" },
      body: file,
    });
    state.fix = null;
    show("report");
  } catch (err) {
    showError(err);
  }
}

async function fixFor(platform) {
  state.fixPlatform = platform;
  state.busyText = "fixing";
  show("working");
  try {
    state.fix = await api("/api/fix", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: state.check.token, platform }),
    });
    show("done");
  } catch (err) {
    showError(err);
  }
}

function showError(err) {
  state.error = err;
  show("error");
}

function chooseFile() {
  const input = document.getElementById("file-input");
  input.value = "";
  input.click();
}

// ---------- screens
function screenStart() {
  const drop = h("div", { class: "drop", role: "button", tabindex: "0", "aria-label": t("dropTitle"),
    onclick: chooseFile, onkeydown: e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); chooseFile(); } } },
    h("span", { class: "circle" }, icon("upload", 28)),
    h("p", { class: "t-heading" }, t("dropTitle")),
    h("p", { class: "t-small muted" }, t("or")),
    h("span", { class: "btn btn-secondary" }, t("choose")),
    h("p", { class: "t-small muted" }, t("formats")),
  );
  const chips = h("div", { class: "chips", role: "group", "aria-label": t("platformQ") },
    [...state.platforms.map(p => p.key), "all"].map(key =>
      h("button", { type: "button", class: "chip", "aria-pressed": String(state.platform === key),
        onclick: () => { state.platform = key; store.set("ahk-platform", key); render(); } }, platformName(key))));
  return [
    h("div", { class: "stack" }, h("h1", { class: "t-title" }, t("title")), h("p", { class: "t-body muted" }, t("intro"))),
    drop,
    h("div", { class: "stack" }, h("p", { class: "t-strong" }, t("platformQ")), chips, h("p", { class: "t-small muted" }, t("platformHint"))),
  ];
}

function screenWorking() {
  const label = state.busyText === "fixing" ? t("fixing", { p: platformName(state.fixPlatform) }) : t("measuring");
  return [h("div", { class: "card center", role: "status" },
    h("div", { class: "spinner", "aria-hidden": "true" }),
    h("p", { class: "t-heading" }, label),
    h("p", { class: "t-small muted" }, t("waitHint")))];
}

function finding(c) {
  return h("div", { class: `finding ${c.status}` },
    icon(STATUS_ICON[c.status], 20),
    h("div", { class: "stack-xs grow" },
      h("p", { class: "t-strong" }, TEXT[state.lang].checks[c.check] ?? c.check),
      h("p", { class: "t-body" }, msg(c, "message")),
      h("p", { class: "t-strong rec" }, "→ " + msg(c, "recommendation"))));
}

function badge(status) {
  return h("span", { class: `badge ${status}` }, TEXT[state.lang].status[status]);
}

function reportCard(report, withButton) {
  const p = report.platform;
  return h("section", { class: "card", "aria-label": p.name },
    h("div", { class: "card-head" }, h("h2", { class: "t-heading" }, p.name), badge(report.status)),
    h("div", { class: "divider" }),
    report.checks.map(finding),
    p.verified ? null : h("p", { class: "t-small muted" }, t("unverified", { p: p.name })),
    withButton ? h("div", {}, button(t("fixFor", { p: p.name }), "secondary", () => fixFor(p.key))) : null);
}

function measuredLine(m) {
  return t("measured", { i: num(m.integrated_lufs), tp: num(m.true_peak_dbtp), lra: num(m.loudness_range_lu) });
}

function screenReport() {
  const c = state.check;
  const single = c.reports.length === 1;
  const out = [
    h("div", { class: "row file-row" },
      h("span", { class: "file-icon" }, icon("music", 20)),
      h("div", { class: "stack-xs grow" }, h("p", { class: "t-heading" }, c.file), h("p", { class: "t-small muted" }, measuredLine(c.measurement))),
      button(t("otherFile"), "secondary", () => show("start"))),
  ];
  const recording = h("section", { class: "card", "aria-label": t("recording") },
    h("div", { class: "card-head" }, h("h2", { class: "t-heading" }, t("recording")), badge(c.recording.status)),
    h("div", { class: "divider" }),
    [...c.recording.checks, ...c.notes].map(finding));
  if (!single) out.push(recording); // below five platform cards nobody would find it
  for (const r of c.reports) out.push(reportCard(r, !single));
  if (single) {
    const p = c.reports[0].platform;
    out.push(h("div", { class: "stack" },
      h("div", {}, button(t("fixFor", { p: p.name }), "primary", () => fixFor(p.key))),
      h("p", { class: "t-small muted" }, t("fixNote"))), recording);
  }
  return out;
}

function verdict(report) {
  const p = report.platform.name;
  if (report.status === "ok") return t("fits", { p });
  const loud = report.checks.find(c => c.check === "loudness");
  if (loud && loud.status !== "ok") return t(loud.value < loud.target ? "tooQuiet" : "tooLoud", { p });
  return t("peaksHigh", { p });
}

function screenDone() {
  const f = state.fix;
  const p = f.after.platform.name;
  const compare = h("div", { class: "compare" },
    [[t("before"), f.before, f.before_measurement], [t("after"), f.after, f.after_measurement]].map(([label, rep, m]) =>
      h("section", { class: "card", "aria-label": label },
        h("div", { class: "card-head" }, h("span", { class: "t-small muted" }, label), badge(rep.status)),
        h("p", { class: "t-heading" }, verdict(rep)),
        h("p", { class: "t-small muted" }, t("numbers", { i: num(m.integrated_lufs), tp: num(m.true_peak_dbtp) })))));
  const changes = [["arrow", "", t("gain", { g: num(f.gain_db, true) })]];
  if (f.limited) changes.push(["arrow", "", t("limited")]);
  if (f.lossy_reencode) changes.push(["alert", "warning", t("lossy")]);
  if (!f.reached_target) changes.push(["x", "problem", t("missed")]);
  return [
    h("div", { class: "row" },
      h("span", { class: `circle ${f.reached_target ? "ok" : "warning"}` }, icon(f.reached_target ? "check" : "alert", 24)),
      h("div", { class: "stack-xs grow" },
        h("h1", { class: "t-title" }, t(f.reached_target ? "doneTitle" : "notQuite", { p })),
        h("p", { class: "t-body muted" }, f.output_name))),
    compare,
    h("section", { class: "card" }, h("p", { class: "t-strong" }, t("whatHappened")),
      changes.map(([ic, cls, line]) => h("div", { class: `change ${cls}` }, icon(ic, 18), h("p", { class: "t-body" }, line)))),
    h("div", { class: "stack" },
      h("div", { class: "buttons" },
        h("a", { class: "btn btn-primary", href: f.download, download: f.output_name }, icon("download", 20), t("save")),
        button(t("newFile"), "secondary", () => show("start"))),
      h("p", { class: "t-small muted" }, t("saveNote"))),
  ];
}

function screenError() {
  const e = state.error || {};
  const ffmpeg = e.code === "ffmpeg_missing";
  return [h("section", { class: "card error", role: "alert" },
    h("div", { class: "row" }, h("span", { class: "head-icon" }, icon("x", 24)), h("h1", { class: "t-heading" }, ffmpeg ? t("ffmpegTitle") : t("errorTitle"))),
    h("p", { class: "t-body" }, ffmpeg ? t("ffmpegText") : msg(e, "message")),
    ffmpeg ? h("div", { class: "code" }, h("p", { class: "t-mono" }, FFMPEG_COMMANDS)) : null,
    ffmpeg ? h("p", { class: "t-small" }, h("a", { href: INSTALL_URL[state.lang], target: "_blank", rel: "noopener" }, t("installGuide")))
           : h("div", {}, button(t("tryAgain"), "secondary", () => show("start"))))];
}

const SCREENS = { start: screenStart, working: screenWorking, report: screenReport, done: screenDone, error: screenError };

function show(screen) {
  state.screen = screen;
  render();
  window.scrollTo(0, 0);
}

function render() {
  document.documentElement.lang = state.lang;
  document.getElementById("privacy").textContent = t("privacy");
  for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang));
  document.getElementById("main").replaceChildren(...SCREENS[state.screen]());
  document.title = state.screen === "start" ? "Audio Help Kit" : `${state.check?.file ?? ""} · Audio Help Kit`;
}

// ---------- startup
function setupDragAndDrop() {
  let depth = 0;
  window.addEventListener("dragenter", e => { e.preventDefault(); depth++; document.body.classList.add("dragging"); });
  window.addEventListener("dragleave", e => { e.preventDefault(); if (--depth <= 0) { depth = 0; document.body.classList.remove("dragging"); } });
  window.addEventListener("dragover", e => e.preventDefault());
  window.addEventListener("drop", e => {
    e.preventDefault(); depth = 0; document.body.classList.remove("dragging");
    if (state.screen === "working") return;
    const file = e.dataTransfer?.files?.[0];
    if (file) checkFile(file);
  });
}

async function init() {
  const urlLang = new URLSearchParams(location.search).get("lang");
  state.lang = ["de", "en"].includes(urlLang) ? urlLang : (store.get("ahk-lang") || "de");
  if (!TEXT[state.lang]) state.lang = "de";
  const savedPlatform = store.get("ahk-platform");
  document.querySelector(".mark").append(icon("wave", 18));
  document.querySelector('.footer [data-icon="lock"]').replaceWith(icon("lock", 16));
  for (const b of document.querySelectorAll("[data-lang]")) b.addEventListener("click", () => { state.lang = b.dataset.lang; store.set("ahk-lang", state.lang); render(); });
  document.getElementById("file-input").addEventListener("change", e => checkFile(e.target.files[0]));
  setupDragAndDrop();
  try {
    const [status, platforms] = await Promise.all([api("/api/status"), api("/api/platforms")]);
    state.platforms = platforms;
    if (savedPlatform && (savedPlatform === "all" || platforms.some(p => p.key === savedPlatform))) state.platform = savedPlatform;
    if (!status.ffmpeg) return showError({ code: "ffmpeg_missing" });
    show("start");
  } catch (err) {
    showError(err);
  }
}

init();
