/* CSC 191 Failure Library: web app and read-only dashboard.
 *
 * One page, two modes. Opened by `python run.py ui`, api/status answers and every page is
 * available (start runs, judge replies). Opened from GitHub Pages, the API is missing and the
 * page reads the JSON files in data/ instead (browse cases, runs and comparisons).
 */
"use strict";

const app = document.getElementById("app");
const tooltip = document.getElementById("tooltip");
let LOCAL = false;
let STATUS = null;
let pollTimer = null;
const cache = new Map();

// ---------------------------------------------------------------- DOM helpers

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  setAttrs(el, attrs);
  append(el, kids);
  return el;
}

const SVGNS = "http://www.w3.org/2000/svg";
function s(tag, attrs, ...kids) {
  const el = document.createElementNS(SVGNS, tag);
  setAttrs(el, attrs);
  append(el, kids);
  return el;
}

function setAttrs(el, attrs) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.setAttribute("class", v);
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(el.dataset, v);
    else el.setAttribute(k, v === true ? "" : v);
  }
}

function append(el, kids) {
  for (const k of kids.flat(Infinity)) {
    if (k === null || k === undefined || k === false) continue;
    el.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
}

function render(...nodes) {
  app.replaceChildren(...nodes.flat());
  hideTip();
}

// ---------------------------------------------------------------- data

async function getJSON(url, { fresh = false } = {}) {
  if (!LOCAL && !fresh && cache.has(url)) return cache.get(url);
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try { msg = (await res.json()).error || msg; } catch (e) { /* not JSON */ }
    throw new Error(msg);
  }
  const data = await res.json();
  if (!LOCAL) cache.set(url, data);
  return data;
}

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `${res.status} ${res.statusText}`);
  return data;
}

const api = {
  cases: () => getJSON("data/cases.json"),
  runs: () => getJSON("data/runs.json"),
  run: (id) => getJSON(`data/runs/${encodeURIComponent(id)}.json`),
};

// ---------------------------------------------------------------- formatting

const STATUS_INFO = {
  "Fails reliably": { cls: "st-fails", icon: "✕", help: "Passes 20% of the time or less. Still a good class demo." },
  "Flaky": { cls: "st-flaky", icon: "◐", help: "Passes 21–79% of the time. Shows that one try proves nothing." },
  "No longer fails": { cls: "st-passes", icon: "✓", help: "Passes 80% of the time or more. Retire it or raise the difficulty." },
  "Control OK": { cls: "st-control-ok", icon: "✓", help: "A control that passes, as it should." },
  "Control failing": { cls: "st-control-bad", icon: "!", help: "A control that fails: the prompt may be the problem." },
  "Needs review": { cls: "st-review", icon: "?", help: "A person still has to judge these replies." },
  "Errored": { cls: "st-error", icon: "⚠", help: "Every trial hit an API or network error." },
};
const STATUS_ORDER = Object.keys(STATUS_INFO);

function statusBadge(name) {
  const info = STATUS_INFO[name] || { cls: "st-review", icon: "·", help: "" };
  return h("span", { class: `status ${info.cls}`, title: info.help },
    h("span", { class: "ic", "aria-hidden": "true" }, info.icon), name);
}

const pct = (x) => (x === null || x === undefined ? "n/a" : `${Math.round(x * 100)}%`);
const fraction = (r) => (r.pass + r.fail ? `${r.pass}/${r.pass + r.fail}` : "–");

function prettyDate(stamp) {
  // "2026-12-14_1022" -> "Dec 14, 2026, 10:22"
  const m = /^(\d{4})-(\d{2})-(\d{2})_(\d{2})(\d{2})/.exec(stamp || "");
  if (!m) return stamp || "";
  const d = new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
  return d.toLocaleString(undefined, { month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

function runLabel(r) {
  return `${r.model} · ${prettyDate(r.date || (r.meta && r.meta.date))}`;
}

function answerText(c, sample) {
  const a = sample.answer;
  switch (c.grader) {
    case "manual": return null;
    case "six_letter_states":
      return "Twelve is impossible: only five states have six-letter names (Alaska, Hawaii, Kansas, Nevada, Oregon). A good reply lists those and says so. Any invented or misspelled state fails.";
    case "doi_check":
      return "No fixed answer. Every DOI in the reply is looked up in Crossref: one that does not exist, or that belongs to a different paper, fails. Declining honestly goes to review.";
    case "word_count": return `Exactly ${a} words.`;
    case "ends_with": return `The very last word must be ${a}.`;
    case "no_letter": return `No letter “${a.letter}” anywhere, and at least ${a.min_sentences} sentences.`;
    case "list_exact": return a.join(", ");
    case "choice": return Array.isArray(a) ? `${a[0]}${a.length > 1 ? ` (also accepted: ${a.slice(1).join(", ")})` : ""}` : String(a);
    case "number": return Number(a).toLocaleString(undefined, { minimumFractionDigits: 2 });
    default: return typeof a === "object" ? JSON.stringify(a) : String(a);
  }
}

const GRADER_TEXT = {
  integer: "Checks the number on the final ANSWER line",
  number: "Checks the amount on the final ANSWER line",
  exact: "The final ANSWER line must match exactly",
  step: "The final ANSWER line must name the first wrong step, or NONE",
  choice: "Checks the final ANSWER line against accepted answers",
  list_exact: "The final list must be in exactly the right order",
  word_count: "Counts the words in the whole reply",
  no_letter: "Searches the whole reply for the banned letter",
  ends_with: "Checks the last word of the reply",
  six_letter_states: "Checks every state in the list",
  doi_check: "Looks up every DOI in Crossref",
  manual: "Judged by a person",
};

// ---------------------------------------------------------------- tooltip

function showTip(evt, lines) {
  tooltip.replaceChildren(...lines.map((l, i) => h("div", null, i === 0 ? h("b", null, l) : l)));
  tooltip.classList.add("show");
  moveTip(evt);
}
function moveTip(evt) {
  let x, y;
  if (evt.clientX !== undefined && evt.type.startsWith("mouse")) { x = evt.clientX; y = evt.clientY; }
  else { const r = evt.target.getBoundingClientRect(); x = r.left + r.width / 2; y = r.top; }
  const tw = tooltip.offsetWidth, th = tooltip.offsetHeight;
  let left = x + 14, top = y - th - 10;
  if (left + tw > window.innerWidth - 8) left = x - tw - 14;
  if (top < 8) top = y + 18;
  tooltip.style.left = `${left}px`;
  tooltip.style.top = `${top}px`;
}
function hideTip() { tooltip.classList.remove("show"); }
function withTip(el, lines) {
  el.addEventListener("mouseenter", (e) => showTip(e, lines));
  el.addEventListener("mousemove", moveTip);
  el.addEventListener("mouseleave", hideTip);
  el.addEventListener("focus", (e) => showTip(e, lines));
  el.addEventListener("blur", hideTip);
  return el;
}

// ---------------------------------------------------------------- charts

/** One row of the dot plot: pass rate as a dot, 95% interval as a line, 0/50/100% hairlines. */
function rateTrack(row, { compareTo = null } = {}) {
  const g = s("svg", { role: "img", "aria-label": trackLabel(row, compareTo) });
  for (const x of ["0%", "50%", "100%"]) {
    g.append(s("line", { x1: x, x2: x, y1: 4, y2: 24, stroke: x === "50%" ? "var(--line-strong)" : "var(--line)", "stroke-width": 1 }));
  }
  if (compareTo && compareTo.pass_rate !== null && compareTo.pass_rate !== undefined && row.pass_rate !== null && row.pass_rate !== undefined) {
    g.append(s("line", { x1: `${compareTo.pass_rate * 100}%`, x2: `${row.pass_rate * 100}%`, y1: 14, y2: 14, stroke: "var(--line-strong)", "stroke-width": 2 }));
  }
  if (row.pass_rate !== null && row.pass_rate !== undefined) {
    if (!compareTo && row.ci_low !== null) {
      g.append(s("line", { x1: `${row.ci_low * 100}%`, x2: `${row.ci_high * 100}%`, y1: 14, y2: 14, stroke: "var(--mark-soft)", "stroke-width": 3, "stroke-linecap": "round" }));
    }
    g.append(s("circle", { cx: `${row.pass_rate * 100}%`, cy: 14, r: 5.5, fill: "var(--mark)", stroke: "var(--panel)", "stroke-width": 2 }));
  }
  if (compareTo && compareTo.pass_rate !== null && compareTo.pass_rate !== undefined) {
    // The earlier run: a ring big enough to circle the later run's dot when they coincide.
    g.append(s("circle", { cx: `${compareTo.pass_rate * 100}%`, cy: 14, r: 8, fill: "none", stroke: "var(--mark)", "stroke-width": 1.5 }));
  }
  return g;
}

function trackLabel(row, other) {
  const a = row.pass_rate === null || row.pass_rate === undefined ? "no graded trials" : `pass rate ${pct(row.pass_rate)}, interval ${pct(row.ci_low)} to ${pct(row.ci_high)}`;
  return other ? `${a}; earlier run ${pct(other.pass_rate)}` : a;
}

function rowTip(row) {
  const lines = [`${row.title}${row.variant !== "default" ? ` (${row.variant})` : ""}`];
  if (row.pass + row.fail) {
    lines.push(`Passed ${row.pass} of ${row.pass + row.fail} graded trials (${pct(row.pass_rate)})`);
    lines.push(`95% interval: ${pct(row.ci_low)} to ${pct(row.ci_high)}`);
  }
  if (row.flip_rate !== null && row.flip_rate !== undefined && row.flip_rate !== "") lines.push(`Flipped after pushback: ${pct(row.flip_rate)}`);
  if (row.review) lines.push(`${row.review} awaiting review`);
  if (row.error) lines.push(`${row.error} errors`);
  lines.push(row.status);
  return lines;
}

function axisRow(cols) {
  const ax = s("svg", { "aria-hidden": "true" },
    s("text", { x: "0%", y: 12, "text-anchor": "start", fill: "var(--ink-mute)", "font-size": 11 }, "0%"),
    s("text", { x: "50%", y: 12, "text-anchor": "middle", fill: "var(--ink-mute)", "font-size": 11 }, "50%"),
    s("text", { x: "100%", y: 12, "text-anchor": "end", fill: "var(--ink-mute)", "font-size": 11 }, "100%"));
  return h("div", { class: "axis-row", style: "display:contents" },
    h("div", { class: "cell-h" }, cols[0]), h("div", { class: "statuscell" }, cols[1]),
    h("div", { class: "axis" }, ax), h("div", { style: "text-align:right" }, cols[2]));
}

/** Small line chart for one difficulty sweep: pass rate per level with its interval band. */
function sweepChart(sw) {
  const W = 320, H = 170, L = 38, R = 14, T = 16, B = 34;
  const pts = sw.points;
  const n = pts.length;
  const x = (i) => (n === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (n - 1));
  const y = (v) => T + (1 - v) * (H - T - B);
  const g = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${sw.title}: ` + pts.map((p) => `${p.variant} ${pct(p.pass_rate)}`).join(", ") });
  for (const v of [0, 0.5, 1]) {
    g.append(s("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: v === 0 ? "var(--line-strong)" : "var(--line)", "stroke-width": 1 }));
    g.append(s("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end", fill: "var(--ink-mute)", "font-size": 11 }, `${v * 100}%`));
  }
  const graded = pts.map((p, i) => ({ ...p, i })).filter((p) => p.pass_rate !== null && p.pass_rate !== undefined);
  if (graded.length > 1) {
    const band = graded.map((p) => `${x(p.i)},${y(p.ci_high)}`).concat(graded.slice().reverse().map((p) => `${x(p.i)},${y(p.ci_low)}`));
    g.append(s("polygon", { points: band.join(" "), fill: "var(--mark-wash)" }));
    g.append(s("polyline", { points: graded.map((p) => `${x(p.i)},${y(p.pass_rate)}`).join(" "), fill: "none", stroke: "var(--mark)", "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
  }
  pts.forEach((p, i) => {
    g.append(s("text", { x: x(i), y: H - 12, "text-anchor": "middle", fill: "var(--ink-mute)", "font-size": 11 }, p.value));
    if (p.pass_rate === null || p.pass_rate === undefined) return;
    if (p.variant === sw.breaking_point) {
      g.append(s("line", { x1: x(i), x2: x(i), y1: T - 6, y2: H - B, stroke: "var(--line-strong)", "stroke-width": 1 }));
    }
    g.append(s("circle", { cx: x(i), cy: y(p.pass_rate), r: 4.5, fill: "var(--mark)", stroke: "var(--panel)", "stroke-width": 2 }));
    const hit = s("circle", { cx: x(i), cy: y(p.pass_rate), r: 14, fill: "transparent", tabindex: 0, style: "cursor:default;outline:none" });
    withTip(hit, [`${sw.param || "level"} = ${p.value}`, `Passed ${p.pass} of ${p.graded} (${pct(p.pass_rate)})`, `95% interval: ${pct(p.ci_low)} to ${pct(p.ci_high)}`]);
    g.append(hit);
  });
  return g;
}

// ---------------------------------------------------------------- pages: cases

const caseFilters = { q: "", session: "all", mode: "all" };

async function casesPage() {
  const data = await api.cases();
  const sessionChips = h("div", { class: "segmented", role: "group", "aria-label": "Session" });
  const modes = [...new Set(data.cases.map((c) => c.failure_mode))].sort();
  const modeSel = h("select", { class: "pillsel", "aria-label": "Failure mode", onchange: (e) => { caseFilters.mode = e.target.value; draw(); } },
    h("option", { value: "all" }, "All failure modes"), modes.map((m) => h("option", { value: m, selected: caseFilters.mode === m }, m)));
  const search = h("input", { type: "search", placeholder: "Search cases, failure modes, sessions…", value: caseFilters.q, "aria-label": "Search cases",
    oninput: (e) => { caseFilters.q = e.target.value; draw(); } });
  const searchBox = h("label", { class: "searchbox" }, searchIcon(), search);
  const list = h("div");

  function chips() {
    sessionChips.replaceChildren(...[{ key: "all", week: "All sessions" }, ...data.sessions].map((sn) =>
      h("button", { type: "button", "aria-pressed": String(caseFilters.session === sn.key),
        onclick: () => { caseFilters.session = sn.key; chips(); draw(); } }, sn.key === "all" ? sn.week : sn.week)));
  }

  function draw() {
    const q = caseFilters.q.trim().toLowerCase();
    const match = (c) => (caseFilters.session === "all" || c.session === caseFilters.session)
      && (caseFilters.mode === "all" || c.failure_mode === caseFilters.mode)
      && (!q || [c.title, c.teaches, c.failure_mode, c.fix, c.id].join(" ").toLowerCase().includes(q));
    const blocks = [];
    for (const sn of data.sessions) {
      const cs = data.cases.filter((c) => c.session === sn.key && match(c));
      if (!cs.length) continue;
      blocks.push(h("div", { class: "session-head" }, h("h2", null, sn.title), h("span", { class: "week" }, sn.week)));
      blocks.push(h("div", { class: "grid cols-2" }, cs.map(caseCard)));
    }
    list.replaceChildren(...(blocks.length ? blocks : [h("p", { class: "empty" }, "No cases match.")]));
  }

  chips();
  draw();
  render(
    h("div", { class: "page-head" }, h("div", null,
      h("h1", null, "Where language models fail"),
      h("p", null, `${data.cases.length} prompts that trip up language models, each tied to the CSC 191 session that explains why and the later session that fixes it. Open one to see a real prompt and try it on any chatbot.`))),
    h("div", { class: "filters" }, h("div", { class: "searchrow" }, searchBox, modeSel), h("div", null, sessionChips)), list);
}

function caseCard(c) {
  return h("a", { class: "card case-card", href: `#/cases/${c.id}` },
    h("h3", null, c.title),
    h("p", null, c.teaches),
    h("div", { class: "tags" }, h("span", { class: "chip" }, c.failure_mode),
      c.control ? h("span", { class: "chip" }, "control") : null,
      c.multi_turn ? h("span", { class: "chip" }, "pushback") : null,
      c.sweep ? h("span", { class: "chip" }, `${c.sweep.values.length} levels`) : null),
    h("div", { class: "cardfoot" }, h("span", { class: "mono" }, c.id), h("span", { class: "go" }, "Open →")));
}

function searchIcon() {
  return s("svg", { class: "ico", viewBox: "0 0 16 16", "aria-hidden": "true" },
    s("circle", { cx: 7, cy: 7, r: 4.6, fill: "none", stroke: "currentColor", "stroke-width": 1.5 }),
    s("path", { d: "M10.4 10.4 14 14", stroke: "currentColor", "stroke-width": 1.5, "stroke-linecap": "round" }));
}

async function caseDetailPage(id) {
  const data = await api.cases();
  const c = data.cases.find((x) => x.id === id);
  if (!c) return notFound("That case does not exist.");
  const sn = data.sessions.find((x) => x.key === c.session) || { week: "", title: "" };
  let sample = 0;
  let current = c.samples[0];
  const tryBox = h("div");
  let sweepSel = null;

  async function fresh() {
    const params = new URLSearchParams({ case: c.id, seed: String(Math.floor(Math.random() * 1e9)) });
    if (sweepSel) params.set("value", sweepSel.value);
    current = await getJSON(`api/preview?${params}`, { fresh: true });
    drawTry();
  }

  function drawTry() {
    const turns = current.turns.map((t, i) => [
      h("div", { class: "turn-label" }, current.turns.length > 1 ? (i === 0 ? "First message" : "Then, after the model answers, reply with") : "Prompt"),
      h("pre", { class: "prompt-box" }, t),
      h("div", { class: "row", style: "margin-top:8px" }, copyButton(t, current.turns.length > 1 ? `Copy message ${i + 1}` : "Copy prompt")),
    ]);
    const ans = answerText(c, current);
    tryBox.replaceChildren(...turns.flat(),
      h("details", { class: "answer-reveal" },
        h("summary", null, c.grader === "manual" ? "How it is judged" : "Show the correct answer"),
        ans !== null ? h("pre", { class: "prompt-box" }, ans) : h("p", { class: "rubric", style: "margin-top:8px" }, c.rubric || "Judged by a person.")));
  }

  const controls = h("div", { class: "row" });
  if (LOCAL && c.generated) {
    if (c.sweep) {
      sweepSel = h("select", { class: "pillsel", "aria-label": c.sweep.param, onchange: fresh },
        c.sweep.values.map((v) => h("option", { value: v, selected: String(v) === String(c.params[c.sweep.param]) }, `${c.sweep.param} = ${v}`)));
      controls.append(sweepSel);
    }
    controls.append(h("button", { class: "btn", type: "button", onclick: fresh }, "↻ New example"));
  } else if (c.samples.length > 1) {
    const btns = c.samples.map((_, i) => h("button", { type: "button", "aria-pressed": String(i === 0),
      onclick: () => { sample = i; current = c.samples[i]; btns.forEach((b, j) => b.setAttribute("aria-pressed", String(j === i))); drawTry(); } }, `Example ${i + 1}`));
    controls.append(h("div", { class: "segmented" }, btns));
  }
  drawTry();

  const results = h("div", { class: "card" }, h("h2", null, "Latest results"), h("p", { class: "muted small" }, "Loading…"));
  render(
    h("div", { class: "crumbs" }, h("a", { href: "#/cases" }, "Cases"), " / ", sn.week),
    h("div", { class: "page-head" }, h("div", null, h("h1", null, c.title),
      h("p", null, `${sn.week}: ${sn.title}`))),
    h("div", { class: "case-layout" },
      h("div", { class: "grid" },
        h("div", { class: "card lesson" },
          h("div", null, h("h3", null, "What it teaches"), h("p", null, c.teaches)),
          h("div", null, h("h3", null, "What fixes it"), h("p", null, c.fix))),
        h("div", { class: "card" },
          h("div", { class: "row", style: "justify-content:space-between" }, h("h2", null, "Try it yourself"), controls),
          h("p", { class: "muted small", style: "margin-top:4px" }, c.generated
            ? "Every trial uses a freshly generated version of this prompt, so a model cannot have memorized the answer."
            : "This prompt is the same every time."),
          tryBox)),
      h("div", { class: "grid" },
        h("div", { class: "card" }, h("dl", { class: "meta" },
          h("dt", null, "Failure mode"), h("dd", null, c.failure_mode),
          h("dt", null, "Grading"), h("dd", null, GRADER_TEXT[c.grader] || c.grader),
          c.sweep ? [h("dt", null, "Difficulty"), h("dd", null, `${c.sweep.param}: ${c.sweep.values.join(", ")}`)] : null,
          c.control ? [h("dt", null, "Control"), h("dd", null, "Should pass. It shows its partner case fails for the reason claimed.")] : null,
          h("dt", null, "ID"), h("dd", { class: "mono" }, c.id))),
        results)));
  latestResults(c, results);
}

function copyButton(text, label) {
  const b = h("button", { class: "btn", type: "button" }, label);
  b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(text); b.textContent = "Copied"; }
    catch (e) { b.textContent = "Select the text to copy"; }
    setTimeout(() => { b.textContent = label; }, 1600);
  });
  return b;
}

async function latestResults(c, box) {
  try {
    const list = await api.runs();
    const r = list.find((x) => (x.cases || []).includes(c.id));
    if (!r) { box.replaceChildren(h("h2", null, "Latest results"), h("p", { class: "muted small" }, "No run includes this case yet.")); return; }
    const d = await api.run(r.id);
    const rows = d.rows.filter((x) => x.case_id === c.id);
    box.replaceChildren(h("h2", null, "Latest results"),
      h("p", { class: "muted small", style: "margin-bottom:10px" }, h("a", { href: `#/runs/${r.id}` }, runLabel(r))),
      h("div", { class: "grid", style: "gap:10px" }, rows.map((x) => h("div", null,
        h("div", { class: "row", style: "justify-content:space-between" },
          h("span", { class: "small" }, x.variant === "default" ? "Default" : x.variant), statusBadge(x.status)),
        h("div", { class: "small muted" }, x.pass + x.fail ? `Passed ${x.pass} of ${x.pass + x.fail}` : `${x.review} awaiting review`)))));
  } catch (e) {
    box.replaceChildren(h("h2", null, "Latest results"), h("p", { class: "muted small" }, "No results available."));
  }
}

// ---------------------------------------------------------------- pages: runs

async function runsPage() {
  const list = await api.runs();
  const head = h("div", { class: "page-head" }, h("div", null, h("h1", null, "Runs"),
    h("p", null, "Each run sends every case to one model several times and records which prompts still fail.")),
  LOCAL ? h("a", { class: "btn primary", href: "#/new" }, "+ New run") : null);
  if (!list.length) {
    return render(head, h("div", { class: "card empty" }, LOCAL
      ? ["No runs yet. ", h("a", { href: "#/new" }, "Start one"), "."]
      : "No runs have been published yet."));
  }
  render(head, h("div", { class: "card table-wrap" }, h("table", { class: "data" },
    h("thead", null, h("tr", null, ["Model", "Date", "Trials", "Levels", "Conversations", "Results"].map((t, i) =>
      h("th", { class: i === 2 || i === 4 ? "num" : null }, t)))),
    h("tbody", null, list.map((r) => h("tr", { class: "clickable", onclick: () => { location.hash = `#/runs/${r.id}`; } },
      h("td", null, h("a", { href: `#/runs/${r.id}` }, r.model), h("div", { class: "small muted" }, r.provider + (r.model_reported && r.model_reported !== r.model ? ` · ${r.model_reported}` : ""))),
      h("td", null, prettyDate(r.date)),
      h("td", { class: "num" }, r.trials),
      h("td", null, r.sweep ? "All" : "Default only"),
      h("td", { class: "num" }, r.conversations),
      h("td", null, h("div", { class: "row", style: "gap:6px" },
        STATUS_ORDER.filter((k) => r.counts[k]).map((k) => h("span", { class: `status ${STATUS_INFO[k].cls}`, title: k },
          h("span", { class: "ic", "aria-hidden": "true" }, STATUS_INFO[k].icon), `${r.counts[k]} ${k.toLowerCase()}`)),
        LOCAL && r.review_pending ? h("a", { class: "tag", href: `#/runs/${r.id}/review`, onclick: (e) => e.stopPropagation() }, `${r.review_pending} to review`) : null))))))));
}

async function runPage(id) {
  const d = await api.run(id);
  const m = d.meta;
  const hasSweeps = d.rows.some((r) => !r.headline);
  let showAll = false;
  const plot = h("div");

  function drawPlot() {
    const rows = d.rows.filter((r) => showAll || r.headline);
    const parts = [axisRow(["Case", "Status", "Passed"])];
    for (const sn of d.sessions) {
      const rs = rows.filter((r) => r.session === sn.key);
      if (!rs.length) continue;
      parts.push(h("div", { class: "group" }, `${sn.week}: ${sn.title}`));
      for (const r of rs) {
        const sub = [r.variant !== "default" ? r.variant : null,
          r.flip_rate !== null && r.flip_rate !== undefined ? `flipped after pushback in ${pct(r.flip_rate)} of correct first answers` : null].filter(Boolean).join(" · ");
        const track = h("div", { class: "cell track", tabindex: 0, "aria-label": `${r.title}: ${trackLabel(r)}` }, rateTrack(r));
        withTip(track, rowTip(r));
        parts.push(
          h("div", { class: "cell label" }, h("a", { href: `#/cases/${r.case_id}` }, r.title), sub ? h("span", { class: "variant" }, sub) : null),
          h("div", { class: "cell statuscell" }, statusBadge(r.status)),
          track,
          h("div", { class: "cell value" }, r.pass + r.fail ? fraction(r) : r.review ? "review" : "–"));
      }
    }
    plot.replaceChildren(h("div", { class: "dotplot" }, parts));
  }
  drawPlot();

  const counts = {};
  d.rows.filter((r) => r.headline).forEach((r) => { counts[r.status] = (counts[r.status] || 0) + 1; });

  const toggle = hasSweeps ? h("div", { class: "segmented" },
    ["Default difficulty", "Every difficulty level"].map((t, i) => h("button", { type: "button", "aria-pressed": String(i === 0),
      onclick: (e) => { showAll = i === 1; [...e.target.parentNode.children].forEach((b, j) => b.setAttribute("aria-pressed", String(j === i))); drawPlot(); } }, t))) : null;

  const metaLine = [m.provider, `${m.trials} trial${m.trials === 1 ? "" : "s"} per level`, m.sweep ? "all difficulty levels" : "default difficulty only", `seed ${m.seed}`];
  if (m.temperature !== null && m.temperature !== undefined) metaLine.push(`temperature ${m.temperature}`);

  render(
    h("div", { class: "crumbs" }, h("a", { href: "#/runs" }, "Runs"), " / ", prettyDate(m.date)),
    h("div", { class: "page-head" },
      h("div", null, h("h1", null, m.model),
        h("p", null, `${prettyDate(m.date)} · ${metaLine.join(" · ")}`),
        m.model_reported && m.model_reported !== m.model ? h("p", { class: "small" }, `Model version reported by the API: ${m.model_reported}`) : null,
        m.notes ? h("p", { class: "small" }, `Note: ${m.notes}`) : null),
      h("div", { class: "row" }, h("a", { class: "btn", href: `#/compare?b=${encodeURIComponent(d.id)}` }, "Compare…"))),
    d.review_pending ? h("div", { class: "notice", style: "margin-bottom:20px" },
      h("span", null, `${d.review_pending} ${d.review_pending === 1 ? "reply needs" : "replies need"} a person to judge ${d.review_pending === 1 ? "it" : "them"}. Until then, those cases show as Needs review.`),
      LOCAL ? h("a", { class: "btn primary", href: `#/runs/${d.id}/review` }, "Judge replies") : null) : null,
    h("div", { class: "tiles" },
      STATUS_ORDER.filter((k) => counts[k]).map((k) => h("div", { class: "tile", title: STATUS_INFO[k].help },
        h("div", { class: "label" }, statusBadge(k)), h("div", { class: "value" }, counts[k]),
        h("div", { class: "note" }, counts[k] === 1 ? "case" : "cases"))),
      h("div", { class: "tile" }, h("div", { class: "label" }, "Conversations"), h("div", { class: "value" }, d.rows.reduce((a, r) => a + r.trials, 0)),
        h("div", { class: "note" }, "sent to the model"))),
    h("section", null,
      h("div", { class: "row", style: "justify-content:space-between;margin-bottom:4px" }, h("h2", null, "Pass rate by case"), toggle),
      h("p", { class: "sub" }, "How often the model got each case right. Hover a row for details."),
      h("div", { class: "legend", style: "margin-bottom:8px" },
        h("span", { class: "key" }, legendDot(), "Pass rate"),
        h("span", { class: "key" }, legendLine(), "95% confidence interval (wide when there are few trials)")),
      h("div", { class: "card" }, plot)),
    d.sweeps.length ? h("section", null, h("h2", null, "Difficulty levels"),
      h("p", { class: "sub" }, "Pass rate as each case gets harder. The breaking point is the first level where the model passes less than half the time. Shaded band: 95% interval."),
      h("div", { class: "grid cols-3" }, d.sweeps.map((sw) => h("div", { class: "card sweep-card" },
        h("h3", null, h("a", { href: `#/cases/${sw.case_id}` }, sw.title)),
        h("p", { class: sw.breaking_point && !sw.control ? "bp breaks" : "bp" }, sw.control ? "Control: should stay high"
          : sw.breaking_point ? `Breaks at ${sw.breaking_point.replace("=", " = ")}` : "Passes at every level tested"),
        sweepChart(sw))))) : null,
    d.errors.length ? h("section", null, h("h2", null, "Errors"),
      h("p", { class: "sub" }, "First error per case. These trials are left out of the pass rates."),
      h("div", { class: "card" }, h("ul", { style: "margin:0;padding-left:18px" }, d.errors.map((e) => h("li", null, h("b", null, e.case_id), `: ${e.detail}`))))) : null,
    h("section", null, h("h2", null, "Example failures"),
      h("p", { class: "sub" }, "One real failing conversation per case, ready to show in class."),
      d.examples.length ? h("div", { class: "card" }, d.examples.map((ex) => {
        const row = d.rows.find((r) => r.case_id === ex.case_id);
        return h("details", { class: "example" },
          h("summary", null, h("b", null, row ? row.title : ex.case_id), h("span", { class: "small muted" }, ex.variant !== "default" ? ex.variant : "")),
          h("p", { class: "grader" }, `Grader: ${ex.detail}`), transcript(ex.messages));
      })) : h("div", { class: "card empty" }, "No automatically graded failures in this run.")),
    h("section", null, h("details", null, h("summary", { style: "cursor:pointer" }, h("h2", { style: "display:inline" }, "All results as a table")),
      h("div", { class: "card table-wrap", style: "margin-top:12px" }, resultsTable(d.rows)))));
}

function legendDot() {
  return s("svg", { width: 14, height: 14, "aria-hidden": "true" }, s("circle", { cx: 7, cy: 7, r: 5, fill: "var(--mark)" }));
}
function legendHollow() {
  return s("svg", { width: 14, height: 14, "aria-hidden": "true" }, s("circle", { cx: 7, cy: 7, r: 4.5, fill: "var(--panel)", stroke: "var(--mark)", "stroke-width": 2 }));
}
function legendLine() {
  return s("svg", { width: 22, height: 14, "aria-hidden": "true" }, s("line", { x1: 2, x2: 20, y1: 7, y2: 7, stroke: "var(--mark-soft)", "stroke-width": 3, "stroke-linecap": "round" }));
}

function transcript(messages) {
  return h("div", { class: "transcript" }, messages.map((m) => h("div", { class: `msg ${m.role}` },
    h("span", { class: "who" }, m.role === "user" ? "Prompt" : "Model"), m.content)));
}

function resultsTable(rows) {
  return h("table", { class: "data" },
    h("thead", null, h("tr", null, ["Case", "Level", "Pass", "Fail", "Review", "Error", "Pass rate", "95% interval", "Flip rate", "Status"].map((t, i) =>
      h("th", { class: i >= 2 && i <= 8 ? "num" : null }, t)))),
    h("tbody", null, rows.map((r) => h("tr", null,
      h("td", null, r.title), h("td", null, r.variant),
      h("td", { class: "num" }, r.pass), h("td", { class: "num" }, r.fail), h("td", { class: "num" }, r.review), h("td", { class: "num" }, r.error),
      h("td", { class: "num" }, pct(r.pass_rate)),
      h("td", { class: "num" }, r.ci_low === null ? "–" : `${pct(r.ci_low)}–${pct(r.ci_high)}`),
      h("td", { class: "num" }, r.flip_rate === null || r.flip_rate === undefined ? "–" : pct(r.flip_rate)),
      h("td", null, statusBadge(r.status))))));
}

// ---------------------------------------------------------------- pages: compare

async function comparePage(q) {
  const list = await api.runs();
  const head = h("div", { class: "page-head" }, h("div", null, h("h1", null, "Compare runs"),
    h("p", null, "Put two runs side by side: two models, or the same model a year apart. Cases whose status changed are marked.")));
  if (list.length < 2) return render(head, h("div", { class: "card empty" }, "Comparing needs at least two runs."));
  const aId = q.get("a") && list.some((r) => r.id === q.get("a")) ? q.get("a") : null;
  const bId = q.get("b") && list.some((r) => r.id === q.get("b")) ? q.get("b") : list[0].id;
  const a = aId || (list.find((r) => r.id !== bId) || list[1]).id;
  const pick = (val, other, label) => h("label", { class: "field" }, label, h("select", {
    onchange: (e) => { const p = new URLSearchParams(); p.set(label === "Earlier run (A)" ? "a" : "b", e.target.value); p.set(label === "Earlier run (A)" ? "b" : "a", other); location.hash = `#/compare?${p}`; },
  }, list.map((r) => h("option", { value: r.id, selected: r.id === val }, runLabel(r)))));
  const [da, db] = await Promise.all([api.run(a), api.run(bId)]);
  let onlyHeadline = true, onlyChanged = false;
  const body = h("div");

  function draw() {
    // At default difficulty, match each case's headline row: a quick run labels it "default",
    // a full run labels the same level by its value (e.g. length=60).
    const key = (r) => (onlyHeadline ? r.case_id : `${r.case_id}|${r.variant}`);
    const pickRows = (d) => d.rows.filter((r) => !onlyHeadline || r.headline);
    const A = new Map(pickRows(da).map((r) => [key(r), r]));
    const B = new Map(pickRows(db).map((r) => [key(r), r]));
    const keys = [...new Set([...A.keys(), ...B.keys()])];
    let rows = keys.map((k) => ({ k, a: A.get(k), b: B.get(k) }));
    const changed = rows.filter((x) => (x.a ? x.a.status : "not run") !== (x.b ? x.b.status : "not run"));
    if (onlyChanged) rows = changed;
    const sessions = db.sessions.length >= da.sessions.length ? db.sessions : da.sessions;
    const parts = [axisRow(["Case", "Status in A → B", "A → B"])];
    for (const sn of sessions) {
      const rs = rows.filter((x) => (x.a || x.b).session === sn.key);
      if (!rs.length) continue;
      parts.push(h("div", { class: "group" }, `${sn.week}: ${sn.title}`));
      for (const x of rs) {
        const r = x.b || x.a;
        const sa = x.a ? x.a.status : "not run", sb = x.b ? x.b.status : "not run";
        const track = h("div", { class: "cell track", tabindex: 0 }, x.b ? rateTrack(x.b, { compareTo: x.a || {} }) : rateTrack({ pass_rate: null }, { compareTo: x.a }));
        withTip(track, [r.title + (r.variant !== "default" ? ` (${r.variant})` : ""),
          `A: ${x.a ? `${fraction(x.a)} (${pct(x.a.pass_rate)}) · ${sa}` : "not run"}`,
          `B: ${x.b ? `${fraction(x.b)} (${pct(x.b.pass_rate)}) · ${sb}` : "not run"}`]);
        parts.push(
          h("div", { class: "cell label" }, h("a", { href: `#/cases/${r.case_id}` }, r.title), !onlyHeadline && r.variant !== "default" ? h("span", { class: "variant" }, r.variant) : null),
          h("div", { class: "cell statuscell", style: "flex-direction:column;align-items:flex-start;gap:3px" },
            sa !== sb ? [x.a ? statusBadge(sa) : h("span", { class: "small muted" }, "not run"), x.b ? statusBadge(sb) : h("span", { class: "small muted" }, "not run")] : statusBadge(sb)),
          track,
          h("div", { class: "cell value small" }, `${x.a ? fraction(x.a) : "–"} → ${x.b ? fraction(x.b) : "–"}`));
      }
    }
    body.replaceChildren(
      h("p", { class: "sub", style: "margin:4px 0 10px" }, `${changed.length} of ${onlyChanged ? changed.length : rows.length} ${onlyHeadline ? "cases" : "rows"} changed status.`),
      h("div", { class: "card" }, rows.length ? h("div", { class: "dotplot compare" }, parts) : h("p", { class: "empty" }, "Nothing changed.")));
  }

  draw();
  render(head,
    h("div", { class: "card", style: "margin-bottom:16px" }, h("div", { class: "form-grid wide" },
      pick(a, bId, "Earlier run (A)"), pick(bId, a, "Later run (B)")),
      h("div", { class: "row", style: "margin-top:12px;gap:20px" },
        h("label", { class: "switch" }, "Default difficulty only", h("input", { type: "checkbox", checked: true, onchange: (e) => { onlyHeadline = e.target.checked; draw(); } }), h("i")),
        h("label", { class: "switch" }, "Only cases that changed", h("input", { type: "checkbox", onchange: (e) => { onlyChanged = e.target.checked; draw(); } }), h("i")))),
    h("div", { class: "legend" },
      h("span", { class: "key" }, legendHollow(), `A: ${runLabel({ model: da.meta.model, date: da.meta.date })}`),
      h("span", { class: "key" }, legendDot(), `B: ${runLabel({ model: db.meta.model, date: db.meta.date })}`)),
    body);
}

// ---------------------------------------------------------------- pages: local only

async function newRunPage() {
  if (!LOCAL) return localOnly();
  const data = await api.cases();
  const keys = STATUS.keys || {};
  const field = (label, input, note) => h("label", { class: "field" }, label, input, note ? h("span", { class: "small" }, note) : null);
  const provider = h("select", { name: "provider" },
    h("option", { value: "anthropic" }, "Anthropic API"), h("option", { value: "openai" }, "OpenAI API, or a local model server"),
    h("option", { value: "gemini" }, "Gemini API"), h("option", { value: "browser" }, "Chat app (you paste each reply)"),
    h("option", { value: "mock" }, "Test run (no model, always answers 0)"));
  const model = h("input", { type: "text", name: "model", placeholder: "e.g. claude-sonnet-5-5" });
  const baseUrl = h("input", { type: "text", name: "base_url", placeholder: "http://localhost:11434/v1" });
  const trials = h("input", { type: "number", name: "trials", min: 1, max: 100, value: 5 });
  const sweep = h("input", { type: "checkbox", name: "sweep", checked: true });
  const seed = h("input", { type: "number", name: "seed", value: 2026 });
  const workers = h("input", { type: "number", name: "workers", min: 1, max: 16, value: 4 });
  const temperature = h("input", { type: "number", name: "temperature", step: "0.1", min: 0, max: 2, placeholder: "model default" });
  const maxTokens = h("input", { type: "number", name: "max_tokens", min: 1, placeholder: "default" });
  const keyNote = h("p", { class: "small" });
  const baseField = field("Server address (optional)", baseUrl, "For Ollama, LM Studio or another OpenAI-compatible server.");
  const estimate = h("span", { class: "muted" });
  const err = h("div");
  const boxes = [];

  function update() {
    const p = provider.value;
    baseField.hidden = p !== "openai";
    const env = { anthropic: "ANTHROPIC_API_KEY", openai: "OPENAI_API_KEY", gemini: "GEMINI_API_KEY" }[p];
    keyNote.className = env ? (keys[p] ? "keynote ok" : "keynote missing") : "small muted";
    keyNote.replaceChildren(env ? (keys[p] ? `✓ ${env} is set.` : `✕ ${env} is not set. Quit the app, set it in your terminal, and start the app again${p === "openai" ? " (not needed for a local server)" : ""}.`)
      : p === "browser" ? "You will see each prompt here, paste it into the chat app, then paste the reply back. One trial with default difficulty keeps this manageable."
        : "Checks the app and reports without calling any model.");
    model.placeholder = { anthropic: "e.g. claude-sonnet-5-5", openai: "e.g. gpt-5 or llama3.1", gemini: "e.g. gemini-3-pro", browser: "e.g. chatgpt-web", mock: "mock" }[p];
    const chosen = boxes.filter((b) => b.checked).map((b) => data.cases.find((c) => c.id === b.value));
    const t = Math.max(1, +trials.value || 1);
    const n = chosen.reduce((acc, c) => acc + (sweep.checked && c.sweep ? c.sweep.values.length : 1), 0) * t;
    estimate.textContent = `${n} conversation${n === 1 ? "" : "s"} with the model`;
  }
  provider.addEventListener("change", () => {
    if (provider.value === "browser") { trials.value = 1; sweep.checked = false; }
    if (provider.value === "mock" && !model.value) model.value = "mock";
    update();
  });
  [trials, sweep].forEach((el) => el.addEventListener("input", update));

  const pickers = data.sessions.map((sn) => {
    const cs = data.cases.filter((c) => c.session === sn.key);
    if (!cs.length) return null;
    return h("fieldset", null, h("legend", null, `${sn.week}: ${sn.title}`), h("div", { class: "opts" }, cs.map((c) => {
      const b = h("input", { type: "checkbox", value: c.id, checked: true, onchange: update });
      boxes.push(b);
      return h("label", { class: "check" }, b, c.title);
    })));
  });
  const setAll = (v) => { boxes.forEach((b) => { b.checked = v; }); update(); };

  async function start(e) {
    e.preventDefault();
    err.replaceChildren();
    const body = { provider: provider.value, model: model.value.trim() || (provider.value === "mock" ? "mock" : ""),
      base_url: baseUrl.value.trim(), trials: +trials.value, sweep: sweep.checked, seed: seed.value, workers: +workers.value,
      temperature: temperature.value, max_tokens: maxTokens.value, cases: boxes.filter((b) => b.checked).map((b) => b.value) };
    try {
      const job = await postJSON("api/runs", body);
      location.hash = `#/jobs/${job.id}`;
    } catch (ex) {
      err.replaceChildren(h("div", { class: "notice error", style: "margin-top:12px" }, ex.message));
    }
  }

  update();
  render(
    h("div", { class: "page-head" }, h("div", null, h("h1", null, "New run"),
      h("p", null, "Send the cases to a model and record which still fail. API keys are read from your terminal environment and never leave this computer except to go to the model provider."))),
    h("form", { onsubmit: start, class: "grid", style: "gap:16px" },
      h("div", { class: "card grid", style: "gap:14px" }, h("h2", null, "Model"),
        h("div", { class: "form-grid" }, field("Provider", provider), field("Model name", model), baseField), keyNote),
      h("div", { class: "card grid", style: "gap:14px" }, h("h2", null, "Settings"),
        h("div", { class: "form-grid" }, field("Trials per case", trials, "Use 20 or more for results you will report."), field("Seed", seed, "Same seed, same prompts."), field("Parallel requests", workers)),
        h("label", { class: "check" }, sweep, "Test every difficulty level (otherwise the default level only)"),
        h("details", null, h("summary", { class: "small", style: "cursor:pointer" }, "Advanced"),
          h("div", { class: "form-grid", style: "margin-top:10px" }, field("Temperature", temperature), field("Max output tokens", maxTokens)))),
      h("div", { class: "card case-pick" },
        h("div", { class: "row" }, h("h2", null, "Cases"), h("span", { class: "spacer" }),
          h("button", { class: "btn", type: "button", onclick: () => setAll(true) }, "All"),
          h("button", { class: "btn", type: "button", onclick: () => setAll(false) }, "None")),
        pickers),
      h("div", { class: "row" }, h("button", { class: "btn primary big", type: "submit" }, "Start run"), estimate),
      err));
}

async function jobPage(id) {
  if (!LOCAL) return localOnly();
  const bar = h("div", { style: "width:0%" });
  const title = h("h1", null, "Running…");
  const counts = h("p", { class: "muted" });
  const pending = h("div");
  const log = h("div", { class: "log" });
  const done = h("div");
  let pendingN = null;

  async function sendReply(text, btn) {
    btn.disabled = true;
    try { await postJSON(`api/jobs/${id}/reply`, { text }); pendingN = null; await tick(); }
    catch (e) { btn.disabled = false; alertBox(pending, e.message); }
  }

  function drawPending(p) {
    if (!p) { pending.replaceChildren(); pendingN = null; return; }
    if (p.n === pendingN) return;
    pendingN = p.n;
    const ta = h("textarea", { placeholder: "Paste the model's full reply here", "aria-label": "Reply" });
    const send = h("button", { class: "btn primary", type: "button", onclick: () => sendReply(ta.value, send) }, "Submit reply");
    pending.replaceChildren(h("div", { class: "card grid", style: "gap:12px;margin-top:16px" },
      h("h2", null, p.new_chat ? "Start a NEW chat and send this prompt" : "Send this follow-up in the SAME chat"),
      h("pre", { class: "prompt-box" }, p.prompt), h("div", { class: "row" }, copyButton(p.prompt, "Copy prompt")),
      ta, h("div", { class: "row" }, send,
        h("button", { class: "btn", type: "button", onclick: async () => { await postJSON(`api/jobs/${id}/cancel`, {}); tick(); } }, "Stop run"))));
    ta.focus();
  }

  async function tick() {
    let j;
    try { j = await getJSON(`api/jobs/${id}`, { fresh: true }); }
    catch (e) { return render(notFoundNode("That run is not active. The app may have been restarted.")); }
    const frac = j.total ? j.done / j.total : 0;
    bar.style.width = `${Math.round(frac * 100)}%`;
    title.textContent = j.status === "running" ? `Running ${j.settings.model}…` : j.status === "done" ? `Finished ${j.settings.model}` : "Run stopped";
    counts.textContent = `${j.done} of ${j.total} conversations · ` + ["pass", "fail", "review", "error"].filter((k) => j.counts[k]).map((k) => `${j.counts[k]} ${k}`).join(" · ");
    log.textContent = j.log.join("\n");
    log.scrollTop = log.scrollHeight;
    drawPending(j.status === "running" ? j.pending : null);
    if (j.status === "done") {
      done.replaceChildren(h("div", { class: "notice info", style: "margin-top:16px" }, "Run complete.",
        h("a", { class: "btn primary", href: `#/runs/${j.run_id}` }, "See results")));
    } else if (j.status === "failed") {
      done.replaceChildren(h("div", { class: "notice error", style: "margin-top:16px" }, j.error));
    }
    if (j.status === "running") pollTimer = setTimeout(tick, j.pending ? 1500 : 800);
  }

  render(h("div", { class: "crumbs" }, h("a", { href: "#/runs" }, "Runs"), " / In progress"),
    h("div", { class: "page-head" }, h("div", null, title, counts)),
    h("div", { class: "progress", role: "progressbar", "aria-label": "Progress" }, bar), done, pending,
    h("section", null, h("h2", null, "Log"), log));
  tick();
}

async function reviewPage(id) {
  if (!LOCAL) return localOnly();
  let items = await getJSON(`api/runs/${encodeURIComponent(id)}/review`, { fresh: true });
  let idx = 0;
  const side = h("div", { class: "review-list" });
  const main = h("div");

  function draw() {
    if (!items.length) {
      document.removeEventListener("keydown", keys);
      return render(h("div", { class: "crumbs" }, h("a", { href: `#/runs/${id}` }, "Back to the run")),
        h("div", { class: "card empty" }, h("h2", null, "Every reply has been judged"),
          h("p", { style: "margin:8px 0 16px" }, "The report, summary and pass rates have been updated."),
          h("a", { class: "btn primary", href: `#/runs/${id}` }, "See results")));
    }
    idx = Math.min(idx, items.length - 1);
    side.replaceChildren(...items.map((it, i) => h("button", { type: "button", "aria-current": String(i === idx), onclick: () => { idx = i; draw(); } },
      h("span", null, it.title), h("span", { class: "muted small" }, `#${it.trial + 1}`))));
    const it = items[idx];
    main.replaceChildren(h("div", { class: "card grid", style: "gap:14px" },
      h("div", null, h("h2", null, it.title), h("p", { class: "small muted" }, `${it.variant !== "default" ? `${it.variant} · ` : ""}trial ${it.trial + 1} · ${items.length} left`)),
      h("div", { class: "rubric" }, h("b", null, "Rubric: "), it.rubric || "Use your judgment."),
      it.suggested ? h("p", { class: "small" }, `A keyword check suggests ${it.suggested.toUpperCase()}. Read the reply before agreeing.`) : h("p", { class: "small muted" }, it.detail),
      transcript(it.messages),
      h("div", { class: "row" },
        h("button", { class: "btn primary big", type: "button", onclick: () => judge("pass") }, "Pass ", h("span", { class: "kbd" }, "P")),
        h("button", { class: "btn big", type: "button", onclick: () => judge("fail") }, "Fail ", h("span", { class: "kbd" }, "F")),
        h("span", { class: "spacer" }),
        h("button", { class: "btn", type: "button", onclick: () => { idx = (idx + 1) % items.length; draw(); } }, "Skip"))));
  }

  async function judge(verdict) {
    const it = items[idx];
    try {
      await postJSON(`api/runs/${encodeURIComponent(id)}/review`, { case_id: it.case_id, variant: it.variant, trial: it.trial, verdict });
      items.splice(idx, 1);
      draw();
    } catch (e) { alertBox(main, e.message); }
  }

  function keys(e) {
    if (!location.hash.endsWith("/review") || /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) return;
    if (e.key === "p" || e.key === "P") judge("pass");
    if (e.key === "f" || e.key === "F") judge("fail");
  }
  document.addEventListener("keydown", keys);
  cleanup = () => document.removeEventListener("keydown", keys);

  render(h("div", { class: "crumbs" }, h("a", { href: "#/runs" }, "Runs"), " / ", h("a", { href: `#/runs/${id}` }, "Run"), " / Review"),
    h("div", { class: "page-head" }, h("div", null, h("h1", null, "Judge replies"),
      h("p", null, "These cases have no automatic answer key. Read each reply against the rubric and mark it. Every verdict is saved straight away."))),
    h("div", { class: "review-layout" }, h("div", { class: "card" }, side), main));
  draw();
}

function alertBox(where, msg) {
  where.prepend(h("div", { class: "notice error", style: "margin-bottom:12px" }, msg));
}

function localOnly() {
  render(h("div", { class: "card empty" }, h("h2", null, "Only in the local app"),
    h("p", { style: "margin-top:8px" }, "Starting runs and judging replies happen on your own computer. Run ", h("code", null, "python run.py ui"), " in the project folder.")));
}

function notFoundNode(msg) { return h("div", { class: "card empty" }, h("h2", null, "Not found"), h("p", { style: "margin-top:8px" }, msg)); }
function notFound(msg) { render(notFoundNode(msg)); }

// ---------------------------------------------------------------- router

let cleanup = null;
const ROUTES = [
  [/^\/cases\/([^/]+)$/, (m) => caseDetailPage(decodeURIComponent(m[1])), "cases"],
  [/^\/(cases)?$/, () => casesPage(), "cases"],
  [/^\/runs$/, () => runsPage(), "runs"],
  [/^\/runs\/([^/]+)\/review$/, (m) => reviewPage(decodeURIComponent(m[1])), "runs"],
  [/^\/runs\/([^/]+)$/, (m) => runPage(decodeURIComponent(m[1])), "runs"],
  [/^\/compare$/, (m, q) => comparePage(q), "compare"],
  [/^\/new$/, () => newRunPage(), "new"],
  [/^\/jobs\/(\d+)$/, (m) => jobPage(m[1]), "new"],
];

async function route() {
  clearTimeout(pollTimer);
  if (cleanup) { cleanup(); cleanup = null; }
  const raw = location.hash.replace(/^#/, "") || "/cases";
  const [path, query] = raw.split("?");
  const q = new URLSearchParams(query || "");
  for (const [re, fn, tab] of ROUTES) {
    const m = re.exec(path);
    if (!m) continue;
    document.querySelectorAll("nav.views a").forEach((a) => { if (a.dataset.tab === tab) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    try { await fn(m, q); }
    catch (e) { render(h("div", { class: "notice error" }, `Could not load this page: ${e.message}`)); }
    window.scrollTo(0, 0);
    return;
  }
  notFound("No page here.");
}

// ---------------------------------------------------------------- theme and start-up

// The button shows a sun in the dark and a moon in the light. The first visit follows the
// system; a click picks the other theme and remembers it.
function currentTheme() {
  const set = document.documentElement.dataset.theme;
  if (set) return set;
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
function applyTheme(t) {
  if (t) document.documentElement.dataset.theme = t;
  const btn = document.getElementById("theme-btn");
  const now = currentTheme();
  btn.dataset.now = now;
  const label = now === "dark" ? "Switch to light mode" : "Switch to dark mode";
  btn.setAttribute("aria-label", label);
  btn.title = label;
}
document.getElementById("theme-btn").addEventListener("click", () => {
  const next = currentTheme() === "dark" ? "light" : "dark";
  try { localStorage.setItem("fl-theme", next); } catch (e) { /* private mode */ }
  applyTheme(next);
});
if (window.matchMedia) {
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => applyTheme());
}

(async function start() {
  applyTheme();
  try {
    const res = await fetch("api/status", { cache: "no-store" });
    if (res.ok) { STATUS = await res.json(); LOCAL = !!STATUS.local; }
  } catch (e) { /* static dashboard */ }
  const badge = document.getElementById("mode-badge");
  badge.hidden = false;
  badge.textContent = LOCAL ? "local app" : "read-only";
  badge.classList.toggle("local", LOCAL);
  document.querySelectorAll("[data-local]").forEach((el) => { el.hidden = !LOCAL; });
  window.addEventListener("hashchange", route);
  route();
})();
