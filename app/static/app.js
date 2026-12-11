"use strict";
// All server text goes through textContent / Node.append(string), never innerHTML.

const $ = (id) => document.getElementById(id);

function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) e.append(c);
  return e;
}

const STEPS = [
  { label: "Checking the video", stages: ["queued", "normalising"] },
  { label: "Finding body points and the bar", stages: ["tracking"] },
  { label: "Drawing the annotated video", stages: ["rendering"] },
  { label: "Checking each rep against the standard", stages: ["assessing"] },
  { label: "Writing your feedback", stages: ["explaining"] },
];

const REASON_LABEL = {
  too_close: "Too close to call",
  view: "Wrong camera angle",
  tracking: "Not tracked well enough",
  document: "No measurable standard in the book",
};
const VERDICT = {
  meets: { icon: "✓", text: "Meets" },
  does_not_meet: { icon: "✗", text: "Does not meet" },
  cannot_assess: { icon: "?", text: "Can’t assess" },
};
const BASIS_LABEL = {
  document: "Standard from the book",
  app_tolerance: "App’s own tolerance",
  none: "The book gives no measurable limit",
};
const COMPONENT_LABEL = {
  landmarks: "How precisely body points are located",
  pose_models: "Our two pose models disagree",
  camera_tilt: "Phone may not be level",
  kneecap_estimate: "Top of kneecap estimated from the knee joint",
  camera_angle: "Camera not exactly side-on",
  bar_tracking: "How precisely the bar is located",
  plate_nearer: "How much nearer the camera the plate is than your feet",
};
const POINT_LABEL = { hip: "Hip", knee: "Knee", ankle: "Ankle", heel: "Heel", toe: "Toe", shoulder: "Shoulder", bar: "Bar" };
const FOOT_NOTE = "A foot length is the length of your own foot, used as a ruler so camera distance doesn’t matter.";

const state = { config: null, jobId: null, pollToken: 0, activeRep: 1, job: null, videoFor: null };

// ---------- formatting ----------
function num(n, d) {
  const s = Number(n).toFixed(d);
  return Number(s) === 0 ? (0).toFixed(d) : s;
}
function withUnit(n, unit, d) {
  if (unit === "deg") return num(n, d ?? 1) + "°";
  if (unit === "foot") return num(n, d ?? 2) + " foot lengths";
  return num(n, d ?? 2) + (unit ? " " + unit : "");
}
function trimmed(n, unit) {
  const s = String(Number(Number(n).toFixed(2)));
  return unit === "deg" ? s + "°" : unit === "foot" ? s + " foot lengths" : s;
}
const secs = (t) => (typeof t === "number" ? t.toFixed(2) + " s" : "");
function ruleText(rule, unit) {
  if (!rule || rule.type === "none" || rule.value == null) return null;
  if (rule.type === "at_least") return "at least " + trimmed(rule.value, unit);
  if (rule.type === "at_most") return "at most " + trimmed(rule.value, unit);
  if (rule.type === "between" && Array.isArray(rule.value))
    return "between " + trimmed(rule.value[0], unit) + " and " + trimmed(rule.value[1], unit);
  return null;
}
function when(epoch) {
  return typeof epoch === "number" ? new Date(epoch * 1000).toLocaleString() : "unknown";
}
function errText(detail, fallback) {
  return typeof detail === "string" && detail ? detail : fallback;
}

// ---------- views ----------
const VIEWS = ["home", "working", "failed", "result"];
function show(name, focus) {
  for (const v of VIEWS) $("view-" + v).hidden = v !== name;
  if (focus) {
    const t = $(name + "-title") || $("result-title");
    if (t) t.focus({ preventScroll: false });
  }
}

function resetToHome() {
  state.pollToken++;
  state.jobId = null;
  state.job = null;
  $("player").pause();
  if (location.hash) history.pushState(null, "", location.pathname + location.search);
  $("file").value = "";
  setUploadError("");
  show("home", false);
  window.scrollTo(0, 0);
}

function setUploadError(msg) {
  const e = $("upload-error");
  e.textContent = msg;
  e.hidden = !msg;
}

function showFailed(msg) {
  state.pollToken++;
  $("failed-msg").textContent = msg || "Something went wrong while checking this video.";
  show("failed", true);
}

// ---------- home content ----------
async function loadHome() {
  try {
    const c = await fetchJson("/api/config");
    state.config = c;
    const fmts = c.formats.join(", ");
    const limits = [
      "Formats: " + fmts,
      "Length: " + c.min_seconds + " to " + c.max_seconds + " seconds",
      "Size: up to " + c.max_upload_mb + " MB",
    ];
    $("limits-line").textContent = limits.join(" · ");
    $("limits-list").replaceChildren(...limits.map((t) => h("li", null, t)));
    $("file").setAttribute("accept", c.formats.join(",") + ",video/*");
  } catch (e) {
    $("limits-line").textContent = "Could not load the upload limits. You can still try a video.";
    $("limits-list").replaceChildren(h("li", null, "Limits unavailable right now."));
  }
  try {
    const s = await fetchJson("/api/skill");
    $("na-home").replaceChildren(...s.not_assessable_from_side.map((n) =>
      h("li", null, h("strong", null, n.title), " (p." + n.page + ")")));
  } catch (e) {
    $("na-home").replaceChildren(h("li", null, "The list is unavailable right now."));
  }
}

async function fetchJson(url, opts) {
  const r = await fetch(url, opts);
  let body = null;
  try { body = await r.json(); } catch (_) { /* non-JSON error body */ }
  if (!r.ok) {
    const err = new Error(errText(body && body.detail, "Request failed (" + r.status + ")."));
    err.status = r.status;
    throw err;
  }
  return body;
}

// ---------- upload ----------
function pickFile(file) {
  if (!file) return;
  setUploadError("");
  const c = state.config;
  if (c) {
    const ext = "." + (file.name.split(".").pop() || "").toLowerCase();
    if (!c.formats.includes(ext)) {
      return setUploadError("That file type isn’t supported. Use one of: " + c.formats.join(", ") + ".");
    }
    if (file.size > c.max_upload_mb * 1024 * 1024) {
      return setUploadError("That file is larger than " + c.max_upload_mb + " MB. Please trim or compress it.");
    }
  }
  upload(file);
}

function upload(file) {
  state.pollToken++;
  renderSteps(-2);
  setWorking("Uploading " + file.name + "…", 0);
  show("working", true);
  const fd = new FormData();
  fd.append("file", file);
  const xhr = new XMLHttpRequest();
  xhr.open("POST", "/api/jobs");
  xhr.upload.onprogress = (ev) => {
    if (ev.lengthComputable) setWorking("Uploading " + file.name + "…", ev.loaded / ev.total);
  };
  xhr.onerror = () => showFailed("The upload could not reach the server. Check your connection and try again.");
  xhr.onload = () => {
    let body = null;
    try { body = JSON.parse(xhr.responseText); } catch (_) { /* ignore */ }
    if (xhr.status >= 200 && xhr.status < 300 && body && body.id) {
      location.hash = "#job=" + encodeURIComponent(body.id); // hashchange starts polling
    } else {
      showFailed(errText(body && body.detail, "The upload was rejected (error " + xhr.status + ")."));
    }
  };
  xhr.send(fd);
}

function setWorking(text, frac) {
  $("working-status").textContent = text;
  const p = Math.max(0, Math.min(1, frac || 0));
  $("working-bar").value = Math.round(p * 100);
  $("working-pct").textContent = Math.round(p * 100) + "%";
}

// currentIdx: -2 = uploading (all pending), otherwise index of the current step
function renderSteps(currentIdx) {
  $("steps").replaceChildren(...STEPS.map((s, i) => {
    const cls = currentIdx > i ? "done" : currentIdx === i ? "current" : "";
    const mark = currentIdx > i ? "✓" : currentIdx === i ? "▶" : "·";
    return h("li", { class: cls, "aria-current": currentIdx === i ? "step" : null },
      h("span", { class: "mark", "aria-hidden": "true" }, mark),
      h("span", null, s.label));
  }));
}

// ---------- polling ----------
async function openJob(id) {
  const token = ++state.pollToken;
  state.jobId = id;
  let fails = 0;
  for (;;) {
    let job;
    try {
      job = await fetchJson("/api/jobs/" + encodeURIComponent(id));
      fails = 0;
    } catch (e) {
      if (token !== state.pollToken) return;
      if (e.status === 404) return showFailed("We couldn’t find that analysis. The link may be wrong, or the server was cleared.");
      if (++fails >= 5) return showFailed("Lost contact with the server: " + e.message);
      await sleep(1500);
      continue;
    }
    if (token !== state.pollToken) return;
    if (job.status === "done" && job.result) {
      state.job = job;
      renderResult(job, true);
      return;
    }
    if (job.status === "failed" || job.status === "done") {
      return showFailed(job.error || "The analysis failed without a message.");
    }
    const idx = STEPS.findIndex((s) => s.stages.includes(job.stage));
    renderSteps(idx < 0 ? 0 : idx);
    const queued = job.status === "queued";
    setWorking(queued ? "Waiting to start…" : (job.stage_label || "Working") + "…", job.progress);
    if ($("view-working").hidden) show("working", true);
    await sleep(1000);
    if (token !== state.pollToken) return;
  }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function route() {
  const m = /^#job=([A-Za-z0-9]+)$/.exec(location.hash);
  if (m) {
    if (m[1] !== state.jobId) {
      renderSteps(0);
      setWorking("Loading…", 0);
      show("working", false);
      openJob(m[1]);
    }
  } else if (state.jobId) {
    resetToHome();
  }
}

// ---------- result ----------
function seek(t) {
  const v = $("player");
  if (typeof t !== "number") return;
  const fps = state.job && state.job.result && state.job.result.video.fps;
  v.currentTime = fps ? t + 0.5 / fps : t;   // aim at the middle of the frame: times are rounded to 0.01 s
  v.pause();
  v.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function renderResult(job, first) {
  const r = job.result;
  if (state.videoFor !== job.id) {
    const v = $("player");
    $("video-error").hidden = true;
    v.onerror = () => { $("video-error").hidden = false; };
    v.src = "/api/jobs/" + encodeURIComponent(job.id) + "/video";
    state.videoFor = job.id;
    state.activeRep = (r.reps[0] && r.reps[0].index) || 1;
  }
  $("result-file").textContent = job.filename ? "File: " + job.filename : "";
  $("view-banner").replaceChildren(viewBanner(r.view));
  $("result-body").replaceChildren(
    summaryCard(r),
    trackingCard(r),
    repsCard(r),
    notAssessableCard(r),
    footerCard(job, r),
  );
  if (first) show("result", true);
}

function viewBanner(view) {
  if (!view) return "";
  if (view.class === "not_side") {
    return h("div", { class: "banner warn", role: "alert" },
      h("strong", null, "This doesn’t look like a side view"),
      "So the side-view checks were not taken and every check below is “can’t assess”. Film again from the side, at hip height.");
  }
  if (view.class === "angled") {
    return h("div", { class: "banner note", role: "note" },
      h("strong", null, "The camera is about " + Math.round(view.yaw_deg) + "° off side-on"),
      "Angle readings carry extra doubt. A true side view gives the most reliable result.");
  }
  return "";
}

function summaryCard(r) {
  const s = r.summary || {};
  const src = s.text_source === "agent"
    ? "Written by the AI coach from your measurements"
    : "Built-in text from the skill file";
  const c = r.counts || {};
  return h("section", { class: "card next", "aria-labelledby": "sum-title" },
    h("h3", { id: "sum-title" }, "Summary"),
    h("p", { class: "source-tag" }, src),
    h("p", null, s.text || ""),
    r.counts ? h("div", { class: "chips" },
      badge("meets", (c.meets ?? 0) + " meet"),
      badge("does_not_meet", (c.does_not_meet ?? 0) + " do not meet"),
      badge("cannot_assess", (c.cannot_assess ?? 0) + " can’t assess")) : null,
    s.next_steps && s.next_steps.length ? [h("h4", null, "What to do next"), h("ol", null, s.next_steps.map((t) => h("li", null, t)))] : null,
    r.agent && r.agent.error ? h("p", { class: "note-small" }, "AI coach note: " + r.agent.error) : null);
}

function trackingCard(r) {
  const t = r.tracking || {};
  const bar = t.bar || {};
  const reps = r.reps || [];
  const ok = reps.filter((x) => x.trackable).length;
  const barLine = bar.found
    ? "The bar was tracked" + (typeof t.bar_observed_frac === "number" ? " (located in " + Math.round(t.bar_observed_frac * 100) + "% of frames)." : ".")
    : "The bar was not tracked" + (bar.reason ? ": " + bar.reason : ".");
  return h("section", { class: "card", "aria-labelledby": "trk-title" },
    h("h3", { id: "trk-title" }, "Tracking notes"),
    h("ul", { class: "kv" },
      h("li", null, barLine),
      h("li", null, reps.length
        ? ok + " of " + reps.length + " reps could be tracked well enough to measure."
        : "No reps were found in this video.")));
}

function badge(verdict, text) {
  const v = VERDICT[verdict] || VERDICT.cannot_assess;
  return h("span", { class: "badge " + (VERDICT[verdict] ? verdict : "cannot_assess") },
    h("span", { "aria-hidden": "true" }, v.icon), text || v.text);
}

function repsCard(r) {
  const reps = r.reps || [];
  const card = h("section", { class: "card", "aria-labelledby": "reps-title" }, h("h3", { id: "reps-title" }, "Rep by rep"));
  if (!reps.length) {
    card.append(h("p", null, "We could not find any reps in this video, so there is nothing to check. Make sure the whole set is in frame, from the side."));
    return card;
  }
  if (!reps.some((x) => x.index === state.activeRep)) state.activeRep = reps[0].index;
  const tabs = h("div", { role: "tablist", "aria-label": "Reps" });
  const panels = h("div");
  const tabEls = [];
  const panelEls = [];
  const select = (idx, focus) => {
    state.activeRep = idx;
    reps.forEach((rep, i) => {
      const on = rep.index === idx;
      tabEls[i].setAttribute("aria-selected", on);
      tabEls[i].tabIndex = on ? 0 : -1;
      panelEls[i].hidden = !on;
      if (on && focus) tabEls[i].focus();
    });
  };
  reps.forEach((rep, i) => {
    const tab = h("button", {
      type: "button", role: "tab", id: "tab-" + rep.index, "aria-controls": "panel-" + rep.index,
      onclick: () => select(rep.index),
      onkeydown: (e) => {
        const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (e.key === "Home") return (e.preventDefault(), select(reps[0].index, true));
        if (e.key === "End") return (e.preventDefault(), select(reps[reps.length - 1].index, true));
        if (d) { e.preventDefault(); select(reps[(i + d + reps.length) % reps.length].index, true); }
      },
    }, "Rep " + rep.index);
    tabEls.push(tab);
    tabs.append(tab);
    const p = repPanel(r, rep);
    panelEls.push(p);
    panels.append(p);
  });
  card.append(tabs, panels);
  select(state.activeRep);
  return card;
}

function repPanel(r, rep) {
  const p = h("div", { role: "tabpanel", id: "panel-" + rep.index, "aria-labelledby": "tab-" + rep.index, tabindex: "0" });
  p.append(h("div", { class: "rep-head" },
    h("p", null, h("strong", null, "Rep " + rep.index), " · " + secs(rep.t_start) + " to " + secs(rep.t_end)),
    h("button", { type: "button", class: "chip-btn", onclick: () => seek(rep.t_bottom) },
      "Show the bottom (" + secs(rep.t_bottom) + ")")));
  if (!rep.trackable) {
    p.append(h("div", { class: "warnbox", role: "note" },
      h("strong", null, "We couldn’t track this rep well enough to measure it."),
      rep.issues && rep.issues.length ? h("ul", null, rep.issues.map((i) => h("li", null, i))) : null));
  }
  const fs = (r.findings || []).filter((f) => f.rep === rep.index);
  if (!fs.length) p.append(h("p", { class: "muted" }, "No checks were produced for this rep."));
  fs.forEach((f) => p.append(findingCard(f)));
  return p;
}

function findingCard(f) {
  const m = f.measurement || {};
  const unit = f.unit || m.unit;
  const reasonLabel = f.reason ? (REASON_LABEL[f.reason.group] || String(f.reason.code || f.reason.group || "").replace(/_/g, " ")) : "";
  const rt = ruleText(f.rule, unit);
  const box = h("article", { class: "finding" },
    h("div", { class: "fhead" },
      h("h4", null, f.title),
      badge(f.verdict),
      reasonLabel ? h("span", { class: "reason" }, reasonLabel) : null),
    h("p", { class: "q" }, f.question));

  if (m.value != null) {
    const txt = withUnit(m.value, unit) + (m.u != null ? " ± " + withUnit(m.u, unit) : "");
    box.append(h("p", { class: "meas", title: unit === "foot" ? FOOT_NOTE : null }, "Measured: " + txt));
    if (unit === "foot") box.append(h("p", { class: "meas-note" }, FOOT_NOTE));
  }

  if (f.rule) {
    box.append(h("p", { class: "rule" },
      h("span", { class: "basis" }, BASIS_LABEL[f.rule.basis] || "Rule"),
      rt ? ": " + rt + ". " : ". ",
      f.rule.note || ""));
  }

  box.append(h("p", null, h("button", { type: "button", class: "chip-btn", onclick: () => seek(f.t) },
    "▶ " + secs(f.t))));

  box.append(h("div", { class: "ftext" },
    f.explanation ? [h("h5", null, "What we found"), h("p", null, f.explanation)] : null,
    f.feedback ? [h("h5", null, "What to do"), h("p", null, f.feedback)] : null));

  if (f.sources && f.sources.length) {
    box.append(h("ul", { class: "sources", "aria-label": "Sources" }, f.sources.map((s) =>
      h("li", null, "Starting Strength p." + s.page + " — " + s.section + ": “" + s.key_phrase + "”"))));
  }

  const comps = Object.entries(m.components || {});
  const inputs = m.inputs || [];
  if (comps.length || inputs.length) {
    box.append(h("details", null,
      h("summary", null, "Why this uncertainty?"),
      comps.length ? h("table", null,
        h("caption", { class: "sr" }, "Sources of uncertainty"),
        h("thead", null, h("tr", null, h("th", { scope: "col" }, "Source"), h("th", { scope: "col" }, "Adds ±"))),
        h("tbody", null, comps.map(([k, v]) => h("tr", null,
          h("td", null, COMPONENT_LABEL[k] || k.replace(/_/g, " ")),
          h("td", { class: "num" }, withUnit(v, unit, unit === "foot" ? 3 : 1)))))) : null,
      inputs.length ? [h("p", { class: "small" }, "Points used:"),
        h("ul", { class: "kv small" }, inputs.map((i) => h("li", null,
          (POINT_LABEL[i.point] || i.point) + ": " + (i.status === "observed" ? "observed" : "estimated (hidden or uncertain)"))))] : null));
  }
  return box;
}

function notAssessableCard(r) {
  const list = r.not_assessable || [];
  return h("section", { class: "card", "aria-labelledby": "na2-title" },
    h("h3", { id: "na2-title" }, "What a side view can’t judge"),
    list.length
      ? h("ul", { class: "na" }, list.map((n) => h("li", null, h("strong", null, n.title), " (p." + n.page + "): " + n.why)))
      : h("p", { class: "muted" }, "Nothing listed."));
}

function footerCard(job, r) {
  const sk = r.skill || {};
  const tm = Object.assign({}, job.timings, r.timings);
  const names = { normalise_s: "checking", track_s: "tracking", render_s: "drawing", assess_s: "assessing", explain_s: "writing" };
  const timing = Object.entries(names).filter(([k]) => typeof tm[k] === "number")
    .map(([k, label]) => label + " " + tm[k].toFixed(1) + " s").join(", ");
  const note = h("p", { class: "note-small", id: "reassess-note", role: "status" });
  const btn = h("button", { type: "button", class: "btn secondary", onclick: () => reassess(btn, note) },
    "Re-assess with the current skill");
  return h("section", { class: "card foot-card", "aria-labelledby": "ft-title" },
    h("h3", { id: "ft-title" }, "About this check"),
    h("dl", null,
      h("dt", null, "Skill"), h("dd", null, "version " + (sk.version ?? "?") + ", hash " + (sk.hash || "?")),
      sk.document ? [h("dt", null, "Standard"), h("dd", null, sk.document.title)] : null,
      h("dt", null, "Assessed"), h("dd", null, when(r.assessed_at)),
      timing ? [h("dt", null, "Timings"), h("dd", null, timing)] : null),
    h("p", { class: "small" }, "Edit skill/criteria.yaml, then re-assess. The video is not processed again."),
    btn, note);
}

async function reassess(btn, note) {
  btn.disabled = true;
  note.textContent = "Re-assessing… this can take up to a minute.";
  note.className = "note-small";
  try {
    const job = await fetchJson("/api/jobs/" + encodeURIComponent(state.jobId) + "/reassess", { method: "POST" });
    if (!job.result) throw new Error("The server returned no result.");
    state.job = job;
    renderResult(job, false);
    const n2 = $("reassess-note");
    if (n2) n2.textContent = "Updated " + new Date().toLocaleTimeString() + ".";
  } catch (e) {
    btn.disabled = false;
    note.className = "error";
    note.setAttribute("role", "alert");
    note.textContent = "Could not re-assess: " + e.message;
  }
}

// ---------- wire up ----------
function init() {
  const input = $("file");
  const drop = $("drop");
  input.addEventListener("change", () => pickFile(input.files[0]));
  ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => pickFile(e.dataTransfer.files[0]));
  // stop the browser opening a file that misses the drop zone
  ["dragover", "drop"].forEach((t) => window.addEventListener(t, (e) => e.preventDefault()));
  $("upload-form").addEventListener("submit", (e) => e.preventDefault());
  $("failed-retry").addEventListener("click", resetToHome);
  $("result-again").addEventListener("click", resetToHome);
  window.addEventListener("hashchange", route);
  loadHome();
  route();
}
init();
