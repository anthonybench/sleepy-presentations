const $ = (s) => document.querySelector(s);
const STAGES = ["transcribing", "directing", "rendering", "learning"];
let all = [];
let pollTimer = null;

// ---------------------------------------------------------------- nav ---
async function loadList() {
  all = await (await fetch("/api/presentations")).json();
  renderList();
  // keep polling while anything is in flight
  clearTimeout(loadList._t);
  if (all.some((p) => !["done", "failed"].includes(p.status))) loadList._t = setTimeout(loadList, 4000);
}

function statusClass(s) {
  return s === "done" ? "done" : s === "failed" ? "failed" : "working";
}

function fmtDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" }) + " · " +
         d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

function renderList() {
  const q = $("#search").value.trim().toLowerCase();
  const cur = currentId();
  const rows = all.filter((p) => !q ||
    (p.title || "").toLowerCase().includes(q) || (p.transcript_text || "").toLowerCase().includes(q));
  $("#list").innerHTML = rows.length ? rows.map((p) => `
    <li><a href="#/p/${p.id}" class="${p.id === cur ? "active" : ""}">
      <div class="t"><span class="status ${statusClass(p.status)}"></span>${esc(p.title || "Untitled")}</div>
      <div class="d">${fmtDate(p.created_at)}</div>
    </a><button class="del" data-id="${p.id}" title="Delete" aria-label="Delete">×</button></li>`).join("")
    : `<li class="empty">${q ? "No matches" : "Nothing yet — record something."}</li>`;
}

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
$("#search").addEventListener("input", renderList);

// Delete: first click arms the button ("delete?"), second click within 3s deletes.
$("#list").addEventListener("click", async (e) => {
  const btn = e.target.closest(".del");
  if (!btn) return;
  e.preventDefault();
  e.stopPropagation();
  if (!btn.classList.contains("armed")) {
    document.querySelectorAll(".del.armed").forEach((b) => { b.classList.remove("armed"); b.textContent = "×"; });
    btn.classList.add("armed");
    btn.textContent = "delete?";
    clearTimeout(btn._t);
    btn._t = setTimeout(() => { btn.classList.remove("armed"); btn.textContent = "×"; }, 3000);
    return;
  }
  const id = btn.dataset.id;
  const r = await fetch(`/api/presentations/${id}`, { method: "DELETE" });
  if (!r.ok) {
    const msg = (await r.json().catch(() => ({}))).error || "Couldn't delete.";
    btn.textContent = "busy";
    btn.title = msg;
    return;
  }
  all = all.filter((p) => p.id !== id);
  if (currentId() === id) location.hash = "#/";
  else renderList();
});

// ------------------------------------------------------------- routing ---
const currentId = () => (location.hash.match(/^#\/p\/(.+)$/) || [])[1];

function route() {
  clearTimeout(pollTimer);
  const id = currentId();
  $("#home").hidden = !!id;
  $("#detail").hidden = !id;
  renderList();
  if (id) showDetail(id, true);
}
window.addEventListener("hashchange", route);

// -------------------------------------------------------------- detail ---
async function showDetail(id, fresh) {
  const r = await fetch(`/api/presentations/${id}`);
  if (!r.ok) { location.hash = "#/"; return; }
  const p = await r.json();
  if (currentId() !== id) return;

  $("#d-title").textContent = p.title || "Untitled";
  $("#d-date").textContent = fmtDate(p.created_at);
  $("#d-transcript").textContent = p.transcript_text || "";
  $("#d-log").textContent = (p.log_tail || []).join("\n");
  if (fresh) {
    $("#d-audio").src = `/media/${id}/audio.wav`;
    $("#d-video").hidden = true;
    $("#d-video").removeAttribute("src");
    $("#d-sync").pause();
    $("#d-sync").removeAttribute("src");
    $("#d-actions").hidden = true;
  }

  const stage = $("#d-stage");
  if (p.status === "done") {
    const notes = [];
    if (p.learned && p.learned.length) notes.push(`learned ${p.learned.map(esc).join(", ")}`);
    if (p.updated && p.updated.length) notes.push(`improved ${p.updated.map(esc).join(", ")}`);
    if (p.rejected && p.rejected.length) notes.push(`rejected ${p.rejected.map(esc).join(", ")} (failed to render)`);
    stage.innerHTML = notes.length ? `<span class="learned">Library: ${notes.join(" · ")}</span>` : "";
    if ($("#d-video").hidden) setupPlayer(p);
    renderActions(p);
  } else if (p.status === "failed") {
    stage.innerHTML = `<div class="err">${esc(p.error || "Something went wrong.")}</div><button id="retry">Retry</button>`;
    $("#retry").onclick = async () => { await fetch(`/api/presentations/${id}/retry`, { method: "POST" }); loadList(); showDetail(id); };
  } else {
    const at = STAGES.indexOf(p.stage);
    stage.innerHTML = `<div class="steps">${STAGES.map((s, i) =>
      `<span class="step ${i < at ? "done" : i === at ? "now" : ""}">${s}</span>`).join("")}</div>`;
    pollTimer = setTimeout(() => { showDetail(id); loadList(); }, 3000);
  }
}

// The rendered video is silent; play the original audio alongside it, kept in sync.
// Older presentations only have a pre-stitched presentation.mp4 — just play that.
function setupPlayer(p) {
  const v = $("#d-video"), a = $("#d-sync");
  if (p.has_silent_video) {
    v.src = `/media/${p.id}/video.mp4`;
    a.src = `/media/${p.id}/audio.wav`;
  } else {
    v.src = `/media/${p.id}/presentation.mp4`;
    a.removeAttribute("src");
  }
  v.hidden = false;
}

(function syncAudioToVideo() {
  const v = $("#d-video"), a = $("#d-sync");
  const on = () => !!a.getAttribute("src");
  const align = () => { if (on() && Math.abs(a.currentTime - v.currentTime) > 0.12) a.currentTime = v.currentTime; };
  v.addEventListener("play", () => { if (on()) { align(); a.play().catch(() => {}); } });
  v.addEventListener("pause", () => on() && a.pause());
  v.addEventListener("seeking", align);
  v.addEventListener("waiting", () => on() && a.pause());
  v.addEventListener("playing", () => { if (on()) { align(); a.play().catch(() => {}); } });
  v.addEventListener("timeupdate", align);
  v.addEventListener("ratechange", () => { a.playbackRate = v.playbackRate; });
  v.addEventListener("volumechange", () => { a.volume = v.volume; a.muted = v.muted; });
  v.addEventListener("ended", () => on() && a.pause());
})();

function renderActions(p) {
  const box = $("#d-actions");
  const m = (f, dl) => `/media/${p.id}/${f}${dl ? "?download=1" : ""}`;
  const parts = [];
  if (p.has_stitched) parts.push(`<a class="primary" href="${m("presentation.mp4", 1)}">download video with audio</a>`);
  else if (p.has_silent_video) parts.push(`<button id="stitch" class="primary">stitch audio + video into one file</button>`);
  if (p.has_silent_video) parts.push(`<a href="${m("video.mp4", 1)}">video only</a>`);
  parts.push(`<a href="${m("audio.wav", 1)}">audio only</a>`);
  box.innerHTML = parts.join("");
  box.hidden = false;
  const b = $("#stitch");
  if (b) b.onclick = async () => {
    b.disabled = true;
    b.textContent = "stitching…";
    const r = await fetch(`/api/presentations/${p.id}/stitch`, { method: "POST" });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) { b.className = "err"; b.textContent = body.error || "stitch failed"; b.disabled = false; return; }
    renderActions(body);
  };
}

// --------------------------------------------------------------- upload ---
// Shared by recording and file upload. XHR so we can show progress.
function send(blob, filename, source) {
  return new Promise((resolve, reject) => {
    const fd = new FormData();
    fd.append("audio", blob, filename);
    fd.append("source", source);
    const x = new XMLHttpRequest();
    x.open("POST", "/api/presentations");
    x.upload.onprogress = (e) => {
      if (e.lengthComputable) $("#timer").textContent = `Uploading… ${Math.round((e.loaded / e.total) * 100)}%`;
    };
    x.onload = () => (x.status < 300 ? resolve(JSON.parse(x.responseText)) : reject(new Error(x.statusText)));
    x.onerror = () => reject(new Error("network"));
    $("#timer").textContent = "Uploading…";
    x.send(fd);
  });
}

async function submit(blob, filename, source) {
  $("#rec").disabled = true;
  $("#upload-btn").disabled = true;
  try {
    const p = await send(blob, filename, source);
    $("#timer").textContent = "";
    await loadList();
    location.hash = `#/p/${p.id}`;
  } catch {
    $("#timer").textContent = "Upload failed.";
  } finally {
    $("#rec").disabled = false;
    $("#upload-btn").disabled = false;
  }
}

const looksLikeAudio = (f) => /^(audio|video)\//.test(f.type) ||
  /\.(m4a|mp3|wav|webm|ogg|opus|flac|aac|aiff?|caf|mov|mp4|m4v|mkv)$/i.test(f.name);

$("#upload-btn").addEventListener("click", () => $("#file").click());
$("#file").addEventListener("change", (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (f) submit(f, f.name, "upload");
});

// drag & drop anywhere on the home view
(function dragDrop() {
  const home = $("#home");
  let depth = 0;
  home.addEventListener("dragenter", (e) => { e.preventDefault(); depth++; home.classList.add("dragging"); });
  home.addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; home.classList.remove("dragging"); } });
  home.addEventListener("dragover", (e) => e.preventDefault());
  home.addEventListener("drop", (e) => {
    e.preventDefault();
    depth = 0;
    home.classList.remove("dragging");
    const f = [...(e.dataTransfer.files || [])].find(looksLikeAudio);
    if (!f) { $("#timer").textContent = "That doesn't look like an audio file."; return; }
    if (rec && rec.state === "recording") return;
    submit(f, f.name, "upload");
  });
})();

// ------------------------------------------------------------ metronome ---
// Purely visual (it must never make a sound — the mic would pick it up).
const metro = { on: false, bpm: 90, start: performance.now(), raf: 0 };
try {
  const saved = JSON.parse(localStorage.getItem("sleepy.metronome") || "{}");
  if (typeof saved.on === "boolean") metro.on = saved.on;
  if (saved.bpm) metro.bpm = saved.bpm;
} catch {}
const saveMetro = () => { try { localStorage.setItem("sleepy.metronome", JSON.stringify({ on: metro.on, bpm: metro.bpm })); } catch {} };

function metroFrame(now) {
  const beatMs = 60000 / metro.bpm;
  const beat = Math.floor((now - metro.start) / beatMs);
  const into = (now - metro.start) % beatMs;
  const lit = into < Math.min(160, beatMs * 0.4) ? beat % 4 : -1; // a short flash on each beat
  document.querySelectorAll("#meter i").forEach((el, i) => el.classList.toggle("on", i === lit));
  metro.raf = requestAnimationFrame(metroFrame);
}

function renderMetro() {
  $("#metro-toggle").setAttribute("aria-pressed", String(metro.on));
  $("#metro-toggle").textContent = metro.on ? "metronome on" : "metronome";
  $("#metro-bpm").hidden = !metro.on;
  $("#bpm-val").textContent = metro.bpm;
  $("#meter").hidden = !metro.on;
  cancelAnimationFrame(metro.raf);
  if (metro.on) metro.raf = requestAnimationFrame(metroFrame);
}

$("#metro-toggle").addEventListener("click", () => { metro.on = !metro.on; metro.start = performance.now(); saveMetro(); renderMetro(); });
$("#metro-bpm").addEventListener("click", (e) => {
  const d = Number(e.target.dataset.d);
  if (!d) return;
  metro.bpm = Math.min(200, Math.max(40, metro.bpm + d));
  saveMetro();
  renderMetro();
});
renderMetro();

// ------------------------------------------------------------ recording ---
let rec = null, chunks = [], t0 = 0, tick = null;

$("#rec").addEventListener("click", async () => {
  if (rec && rec.state === "recording") return rec.stop();
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  } catch {
    $("#timer").textContent = "Microphone access was blocked.";
    return;
  }
  const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((m) => MediaRecorder.isTypeSupported(m)) || "";
  rec = new MediaRecorder(stream, mime ? { mimeType: mime } : {});
  chunks = [];
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    stream.getTracks().forEach((t) => t.stop());
    clearInterval(tick);
    $("#rec").classList.remove("on");
    $("#meter").classList.remove("live");
    $("#upload-btn").disabled = false;
    const blob = new Blob(chunks, { type: rec.mimeType || "audio/webm" });
    await submit(blob, "recording", "recording");
  };
  rec.start(1000);
  t0 = Date.now();
  metro.start = performance.now(); // beat one lands when you start talking
  $("#meter").classList.add("live");
  $("#upload-btn").disabled = true;
  $("#rec").classList.add("on");
  const upd = () => {
    const s = Math.floor((Date.now() - t0) / 1000);
    $("#timer").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  };
  upd();
  tick = setInterval(upd, 250);
});

// ---------------------------------------------------------------- auth ---
async function loadAuth(fresh) {
  const el = $("#auth");
  try {
    const a = await (await fetch("/api/auth" + (fresh ? "?fresh=1" : ""))).json();
    el.classList.toggle("bad", !a.ok);
    el.textContent = a.ok ? `Claude: ${a.label}` : a.problem;
    el.title = a.ok ? `SLEEPY_AUTH=${a.mode} (set in .env)` : "Click to check again";
    el.hidden = false;
  } catch { el.hidden = true; }
}
$("#auth").addEventListener("click", () => loadAuth(true));

// ---------------------------------------------------------------- boot ---
loadAuth();
loadList().then(route);
