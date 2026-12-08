"""Self-contained, 100% offline mobile web interface for Phone Remote & Mobile Lyrics Editor."""
from __future__ import annotations

MOBILE_REMOTE_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Tamil Lyrics PPT Remote</title>
<style>
  :root {
    --bg: #0f172a;
    --surface: #1e293b;
    --surface2: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --primary: #3b82f6;
    --primary-active: #2563eb;
    --success: #10b981;
    --danger: #ef4444;
    --warn: #f59e0b;
    --border: #334155;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans Tamil", "Latha", sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 12px 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    position: sticky;
    top: 0;
    z-index: 20;
  }
  .brand { font-weight: 700; font-size: 16px; }
  .status-pill {
    font-size: 12px;
    padding: 4px 10px;
    border-radius: 999px;
    background: var(--surface2);
    color: var(--muted);
    font-weight: 600;
  }
  .status-pill.connected { background: rgba(16,185,129,0.2); color: #34d399; }
  .status-pill.error { background: rgba(239,68,68,0.2); color: #f87171; }

  .tabs {
    display: flex;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
  }
  .tab {
    flex: 1;
    padding: 12px;
    text-align: center;
    font-weight: 600;
    font-size: 14px;
    color: var(--muted);
    border-bottom: 3px solid transparent;
    cursor: pointer;
  }
  .tab.active { color: var(--primary); border-bottom-color: var(--primary); }

  main { flex: 1; padding: 14px; max-width: 640px; width: 100%; margin: 0 auto; }
  .hidden { display: none !important; }

  /* PIN Pairing Gate */
  .pin-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 24px;
    margin-top: 32px;
    text-align: center;
  }
  .pin-card h2 { font-size: 20px; margin-bottom: 8px; }
  .pin-card p { font-size: 14px; color: var(--muted); margin-bottom: 16px; }
  .pin-input {
    width: 100%;
    padding: 14px;
    font-size: 24px;
    text-align: center;
    letter-spacing: 8px;
    border-radius: 12px;
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--text);
    margin-bottom: 14px;
  }

  /* Preview Card */
  .counter-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
    font-size: 14px;
    color: var(--muted);
  }
  .slide-badge { font-weight: 700; color: var(--text); font-size: 16px; }
  .preview-box {
    width: 100%;
    aspect-ratio: 16 / 9;
    border-radius: 14px;
    border: 2px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 18px;
    white-space: pre-wrap;
    font-size: 18px;
    font-weight: 700;
    line-height: 1.4;
    overflow: hidden;
    margin-bottom: 14px;
    background: #000000;
    color: #ffffff;
    position: relative;
  }
  .screen-overlay-tag {
    position: absolute;
    top: 8px;
    right: 8px;
    background: rgba(245,158,11,0.9);
    color: #000;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 6px;
  }

  /* Controls */
  .nav-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-bottom: 12px;
  }
  .btn {
    border: none;
    border-radius: 12px;
    padding: 16px 14px;
    font-size: 16px;
    font-weight: 700;
    cursor: pointer;
    color: var(--text);
    background: var(--surface2);
    transition: transform 0.06s, opacity 0.15s;
  }
  .btn:active { transform: scale(0.97); }
  .btn-primary { background: var(--primary); }
  .btn-success { background: var(--success); color: #052e16; }
  .btn-danger { background: var(--danger); }
  .btn-big { padding: 22px 14px; font-size: 18px; }
  .btn-sm { padding: 10px 12px; font-size: 13px; border-radius: 9px; }
  .btn.active-toggle { outline: 3px solid var(--warn); }

  .action-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-bottom: 16px;
  }

  .section-title {
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin: 14px 0 8px;
  }
  .thumb-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .thumb-item {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
    display: flex;
    gap: 10px;
    align-items: flex-start;
    cursor: pointer;
  }
  .thumb-item.current {
    border-color: var(--primary);
    background: rgba(59,130,246,0.16);
  }
  .thumb-num {
    min-width: 28px;
    height: 28px;
    border-radius: 8px;
    background: var(--surface2);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
    font-weight: 700;
  }
  .thumb-item.current .thumb-num { background: var(--primary); }
  .thumb-text {
    font-size: 14px;
    line-height: 1.35;
    white-space: pre-line;
    flex: 1;
    color: var(--text);
  }

  /* Mobile Editor */
  .editor-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px;
    margin-bottom: 10px;
  }
  .editor-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }
  .editor-actions { display: flex; gap: 6px; flex-wrap: wrap; }
  .editor-textarea {
    width: 100%;
    min-height: 92px;
    background: var(--bg);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    font-size: 15px;
    line-height: 1.45;
    font-family: inherit;
    resize: vertical;
  }
  .sticky-save-bar {
    position: sticky;
    bottom: 10px;
    display: flex;
    gap: 10px;
    margin-top: 12px;
  }
  .toast {
    position: fixed;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: #10b981;
    color: #052e16;
    font-weight: 700;
    padding: 10px 18px;
    border-radius: 999px;
    font-size: 14px;
    display: none;
    z-index: 50;
  }
</style>
</head>
<body>
<header>
  <div class="brand">Tamil Lyrics Remote</div>
  <div id="statusPill" class="status-pill">Connecting...</div>
</header>

<div id="tabsBar" class="tabs hidden">
  <div class="tab active" id="tabRemote" onclick="switchTab('remote')">Remote Control</div>
  <div class="tab" id="tabEditor" onclick="switchTab('editor')">Edit Lyrics</div>
</div>

<main>
  <!-- Pairing Gate -->
  <section id="pinGate" class="pin-card hidden">
    <h2>Pair with Desktop</h2>
    <p>Enter the 6-digit pairing PIN shown on Tamil Lyrics PPT Maker.</p>
    <input id="pinInput" class="pin-input" type="tel" maxlength="6" placeholder="000000">
    <button class="btn btn-primary" style="width:100%" onclick="submitPin()">Connect</button>
    <p id="pinError" style="color:#f87171;margin-top:10px;font-size:13px;"></p>
  </section>

  <!-- Remote Control View -->
  <section id="remoteView" class="hidden">
    <div class="counter-row">
      <span id="projectTitle">Untitled Song</span>
      <span id="slideCounter" class="slide-badge">0 / 0</span>
    </div>

    <div id="previewBox" class="preview-box">No slides loaded</div>

    <div class="nav-grid">
      <button class="btn btn-big" onclick="sendCmd('prev')">&#9664; Previous</button>
      <button class="btn btn-primary btn-big" onclick="sendCmd('next')">Next &#9654;</button>
    </div>

    <div class="action-grid">
      <button id="btnStartPres" class="btn btn-success btn-sm" onclick="sendCmd('start_presentation')">Start Presentation</button>
      <button id="btnEndPres" class="btn btn-danger btn-sm" onclick="sendCmd('end_presentation')">End Presentation</button>
      <button id="btnBlack" class="btn btn-sm" onclick="sendCmd('toggle_black')">Black Screen</button>
      <button id="btnWhite" class="btn btn-sm" onclick="sendCmd('toggle_white')">White Screen</button>
    </div>

    <div class="section-title">Jump to Slide</div>
    <div id="thumbList" class="thumb-list"></div>
  </section>

  <!-- Mobile Lyrics Editor View -->
  <section id="editorView" class="hidden">
    <div class="counter-row">
      <span>Edit lyrics &amp; reorder slides</span>
      <button class="btn btn-sm btn-primary" onclick="addSlideMobile()">+ Add Slide</button>
    </div>
    <div id="editorList"></div>
    <div class="sticky-save-bar">
      <button class="btn btn-success" style="flex:1" onclick="saveMobileEdits()">Save &amp; Sync to Desktop</button>
    </div>
  </section>
</main>

<div id="toast" class="toast">Synced with desktop</div>

<script>
let ws = null;
let sessionToken = new URLSearchParams(window.location.search).get("token") || "";
let appState = {
  project_name: "Untitled Song",
  slides: [],
  current_index: 0,
  presenting: false,
  screen_mode: "normal",
  bg_color: "#000000",
  text_color: "#ffffff"
};
let draftSlides = [];
let activeTab = "remote";

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.style.display = "block";
  setTimeout(() => { el.style.display = "none"; }, 2200);
}

function setStatus(text, cls) {
  const pill = document.getElementById("statusPill");
  pill.textContent = text;
  pill.className = "status-pill " + (cls || "");
}

function switchTab(tab) {
  activeTab = tab;
  document.getElementById("tabRemote").classList.toggle("active", tab === "remote");
  document.getElementById("tabEditor").classList.toggle("active", tab === "editor");
  document.getElementById("remoteView").classList.toggle("hidden", tab !== "remote");
  document.getElementById("editorView").classList.toggle("hidden", tab !== "editor");
  if (tab === "editor") {
    draftSlides = appState.slides.map(s => ({ id: s.id, text: s.text }));
    renderEditor();
  }
}

async function submitPin() {
  const pin = document.getElementById("pinInput").value.trim();
  const err = document.getElementById("pinError");
  err.textContent = "";
  try {
    const resp = await fetch("/api/pair", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin })
    });
    const data = await resp.json();
    if (!resp.ok || !data.token) {
      err.textContent = data.detail || "Invalid pairing PIN.";
      return;
    }
    sessionToken = data.token;
    connectWS();
  } catch (e) {
    err.textContent = "Cannot reach desktop server.";
  }
}

function connectWS() {
  if (!sessionToken) {
    document.getElementById("pinGate").classList.remove("hidden");
    setStatus("Pairing Required", "");
    return;
  }
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const url = `${proto}//${location.host}/ws?token=${encodeURIComponent(sessionToken)}`;
  ws = new WebSocket(url);

  ws.onopen = () => {
    setStatus("Connected", "connected");
    document.getElementById("pinGate").classList.add("hidden");
    document.getElementById("tabsBar").classList.remove("hidden");
    switchTab(activeTab);
  };

  ws.onmessage = (evt) => {
    const msg = JSON.parse(evt.data);
    if (msg.type === "state_sync") {
      appState = msg.state;
      renderRemote();
    } else if (msg.type === "toast") {
      showToast(msg.message || "Done");
    }
  };

  ws.onclose = (evt) => {
    if (evt.code === 4001) {
      sessionToken = "";
      document.getElementById("tabsBar").classList.add("hidden");
      document.getElementById("remoteView").classList.add("hidden");
      document.getElementById("editorView").classList.add("hidden");
      document.getElementById("pinGate").classList.remove("hidden");
      setStatus("PIN Required", "error");
    } else {
      setStatus("Reconnecting...", "error");
      setTimeout(connectWS, 2000);
    }
  };
}

function sendCmd(action, payload) {
  if (!ws || ws.readyState !== WebSocket.OPEN) return;
  ws.send(JSON.stringify({ action, ...(payload || {}) }));
}

function renderRemote() {
  const total = appState.slides.length;
  const idx = Math.max(0, Math.min(appState.current_index, Math.max(0, total - 1)));
  document.getElementById("projectTitle").textContent = appState.project_name || "Untitled Song";
  document.getElementById("slideCounter").textContent = total ? `${idx + 1} / ${total}` : "0 / 0";

  const box = document.getElementById("previewBox");
  box.style.background = appState.screen_mode === "black" ? "#000000" :
                         appState.screen_mode === "white" ? "#ffffff" : (appState.bg_color || "#000000");
  box.style.color = appState.screen_mode === "white" ? "#000000" : (appState.text_color || "#ffffff");

  let text = total ? appState.slides[idx].text : "No slides yet";
  if (appState.screen_mode === "black" || appState.screen_mode === "white") {
    box.innerHTML = `<span class="screen-overlay-tag">${appState.screen_mode.toUpperCase()} SCREEN ACTIVE</span>`;
  } else {
    box.textContent = text;
  }

  document.getElementById("btnBlack").classList.toggle("active-toggle", appState.screen_mode === "black");
  document.getElementById("btnWhite").classList.toggle("active-toggle", appState.screen_mode === "white");

  const list = document.getElementById("thumbList");
  list.innerHTML = "";
  appState.slides.forEach((s, i) => {
    const item = document.createElement("div");
    item.className = "thumb-item" + (i === idx ? " current" : "");
    item.onclick = () => sendCmd("goto", { index: i });
    const num = document.createElement("div");
    num.className = "thumb-num";
    num.textContent = String(i + 1);
    const txt = document.createElement("div");
    txt.className = "thumb-text";
    txt.textContent = s.text || "(Empty slide)";
    item.appendChild(num);
    item.appendChild(txt);
    list.appendChild(item);
  });
}

function renderEditor() {
  const container = document.getElementById("editorList");
  container.innerHTML = "";
  draftSlides.forEach((s, i) => {
    const card = document.createElement("div");
    card.className = "editor-card";
    card.innerHTML = `
      <div class="editor-card-header">
        <strong>Slide ${i + 1}</strong>
        <div class="editor-actions">
          <button class="btn btn-sm" onclick="moveSlideMobile(${i}, -1)">&#9650;</button>
          <button class="btn btn-sm" onclick="moveSlideMobile(${i}, 1)">&#9660;</button>
          <button class="btn btn-sm" onclick="splitSlideMobile(${i})">Split</button>
          <button class="btn btn-sm btn-danger" onclick="deleteSlideMobile(${i})">Del</button>
        </div>
      </div>
    `;
    const ta = document.createElement("textarea");
    ta.className = "editor-textarea";
    ta.value = s.text;
    ta.placeholder = "Type Tamil lyrics or add [NEW SLIDE] to break...";
    ta.oninput = (e) => { draftSlides[i].text = e.target.value; };
    card.appendChild(ta);
    container.appendChild(card);
  });
}

function addSlideMobile() {
  draftSlides.push({ id: "", text: "" });
  renderEditor();
}

function deleteSlideMobile(i) {
  if (draftSlides.length <= 1) {
    draftSlides[0].text = "";
  } else {
    draftSlides.splice(i, 1);
  }
  renderEditor();
}

function moveSlideMobile(i, delta) {
  const target = i + delta;
  if (target < 0 || target >= draftSlides.length) return;
  const tmp = draftSlides[i];
  draftSlides[i] = draftSlides[target];
  draftSlides[target] = tmp;
  renderEditor();
}

function splitSlideMobile(i) {
  const lines = (draftSlides[i].text || "").split("\n");
  const mid = Math.max(1, Math.floor(lines.length / 2));
  const part1 = lines.slice(0, mid).join("\n").trim();
  const part2 = lines.slice(mid).join("\n").trim();
  draftSlides[i].text = part1;
  draftSlides.splice(i + 1, 0, { id: "", text: part2 });
  renderEditor();
}

function saveMobileEdits() {
  // Expand any [NEW SLIDE] markers typed on mobile
  const expanded = [];
  for (const s of draftSlides) {
    const parts = (s.text || "").split(/\[NEW\s+SLIDE\]/i);
    for (const p of parts) {
      expanded.push({ id: s.id || "", text: p.trim() });
    }
  }
  sendCmd("update_slides", { slides: expanded });
  showToast("Saved & synced to desktop");
}

connectWS();
</script>
</body>
</html>
"""
