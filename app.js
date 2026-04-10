/**
 * VORTEX — YouTube Downloader
 * ─────────────────────────────────────────────────────────────
 * SETUP: Replace the URL below with your deployed backend URL.
 *   • Render:  https://YOUR-APP-NAME.onrender.com
 *   • Railway: https://YOUR-APP-NAME.up.railway.app
 * ─────────────────────────────────────────────────────────────
 */
const API_BASE = "https://YOUR-BACKEND-URL.onrender.com";

// ── DOM refs ──────────────────────────────────────────────────
const urlInput       = document.getElementById("url-input");
const btnFetch       = document.getElementById("btn-fetch");
const btnDownload    = document.getElementById("btn-download");
const preview        = document.getElementById("preview");
const thumb          = document.getElementById("thumb");
const durationBadge  = document.getElementById("duration-badge");
const vidTitle       = document.getElementById("vid-title");
const vidAuthor      = document.getElementById("vid-author");
const vidViews       = document.getElementById("vid-views");
const selQuality     = document.getElementById("sel-quality");
const statusBox      = document.getElementById("status-box");
const statusSpinner  = document.getElementById("status-spinner");
const statusText     = document.getElementById("status-text");

// ── Helpers ───────────────────────────────────────────────────
function fmtDuration(secs) {
  if (!secs) return "";
  const h = Math.floor(secs / 3600);
  const m = Math.floor((secs % 3600) / 60);
  const s = secs % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`
    : `${m}:${String(s).padStart(2, "0")}`;
}

function fmtViews(n) {
  if (!n) return "";
  if (n >= 1e9) return (n / 1e9).toFixed(1) + "B";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
  if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
  return String(n);
}

function setStatus(type, msg) {
  statusBox.className = type;
  statusText.textContent = msg;
  statusSpinner.style.display = type === "processing" ? "block" : "none";
  if (type === "") statusBox.style.display = "none";
  else statusBox.style.display = "flex";
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ── Fetch video info ──────────────────────────────────────────
async function fetchInfo() {
  const url = urlInput.value.trim();
  if (!url) { alert("Please paste a YouTube URL first."); return; }

  if (API_BASE === "https://YOUR-BACKEND-URL.onrender.com") {
    alert("⚙️ Please set API_BASE in app.js to your backend URL before using the app.\n\nSee README.md for instructions.");
    return;
  }

  btnFetch.disabled = true;
  btnFetch.textContent = "Loading…";
  preview.style.display = "none";
  setStatus("processing", "Fetching video info…");

  try {
    const res = await fetch(`${API_BASE}/api/info`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();

    if (!res.ok || data.error) {
      setStatus("error", data.error || "Failed to fetch info.");
      return;
    }

    // Populate UI
    thumb.src            = data.thumbnail;
    durationBadge.textContent = fmtDuration(data.duration);
    vidTitle.textContent      = data.title;
    vidAuthor.textContent     = data.uploader;
    vidViews.textContent      = fmtViews(data.view_count);

    preview.style.display = "block";
    setStatus("", "");

  } catch (err) {
    setStatus("error", "Network error — is your backend running? Check API_BASE in app.js.");
  } finally {
    btnFetch.disabled = false;
    btnFetch.textContent = "Fetch";
  }
}

// ── Start download job ────────────────────────────────────────
async function startDownload() {
  const url     = urlInput.value.trim();
  const quality = selQuality.value;

  if (!url) { alert("No URL loaded."); return; }

  btnDownload.disabled = true;
  setStatus("processing", "Starting download on server…");

  try {
    // 1. POST → create job
    const startRes = await fetch(`${API_BASE}/api/download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, format: quality }),
    });
    const startData = await startRes.json();

    if (!startRes.ok || startData.error) {
      setStatus("error", startData.error || "Failed to start download.");
      return;
    }

    const jobId = startData.job_id;

    // 2. Poll status
    setStatus("processing", "Processing… this may take a moment.");
    let attempts = 0;
    const maxAttempts = 120; // up to 4 min

    while (attempts < maxAttempts) {
      await sleep(2000);
      attempts++;

      const pollRes = await fetch(`${API_BASE}/api/status/${jobId}`);
      const pollData = await pollRes.json();

      if (pollData.status === "done") {
        // 3. Trigger file download
        setStatus("success", `✓ Ready! Downloading "${pollData.filename}"…`);
        const link = document.createElement("a");
        link.href = `${API_BASE}/api/file/${jobId}`;
        link.download = pollData.filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        return;
      }

      if (pollData.status === "error") {
        setStatus("error", `Error: ${pollData.error}`);
        return;
      }

      // still processing — update dots
      const dots = ".".repeat((attempts % 3) + 1);
      setStatus("processing", `Processing${dots} (${attempts * 2}s)`);
    }

    setStatus("error", "Timed out waiting for download. Try a shorter video.");

  } catch (err) {
    setStatus("error", "Network error — " + err.message);
  } finally {
    btnDownload.disabled = false;
  }
}

// ── Enter key on URL input ────────────────────────────────────
urlInput.addEventListener("keydown", e => {
  if (e.key === "Enter") fetchInfo();
});

// ── Paste auto-fetch ──────────────────────────────────────────
urlInput.addEventListener("paste", () => {
  setTimeout(() => {
    const val = urlInput.value.trim();
    if (val.includes("youtube.com/watch") || val.includes("youtu.be/")) {
      fetchInfo();
    }
  }, 50);
});
