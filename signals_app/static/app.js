const POLL_MS = 30000;
const $ = (id) => document.getElementById(id);
let cfg = { short_window: 20, long_window: 60 };
let chart = null;
let selectedTicker = null;
let pollTimer = null;
const shownSignalIds = new Set();

async function api(path, opts = {}) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join(", ") : data.detail;
    const err = new Error(detail || res.statusText);
    err.status = res.status;
    throw err;
  }
  return data;
}

const fmt = (v) => (v == null ? "—" : Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 }));
const pill = (dir) =>
  dir ? `<span class="pill ${dir}">${dir === "bullish" ? "▲ Bullish" : "▼ Bearish"}</span>` : "—";
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.add("hidden"), 3000);
}

// ---------- auth ----------
function showAuth() {
  $("app-view").classList.add("hidden");
  $("auth-view").classList.remove("hidden");
  clearInterval(pollTimer);
}

async function showApp(username) {
  $("me").textContent = username;
  $("auth-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  await Promise.all([loadSubscriptions(), loadSignals()]);
  await pollSignals();
  clearInterval(pollTimer);
  pollTimer = setInterval(pollSignals, POLL_MS);
}

$("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const mode = e.submitter?.dataset.mode || "login";
  $("auth-error").textContent = "";
  try {
    const user = await api(`/api/${mode}`, {
      method: "POST",
      body: JSON.stringify({ username: $("auth-username").value.trim(), password: $("auth-password").value }),
    });
    $("auth-password").value = "";
    await showApp(user.username);
  } catch (err) {
    $("auth-error").textContent = err.message;
  }
});

$("logout-btn").addEventListener("click", async () => {
  await api("/api/logout", { method: "POST" });
  shownSignalIds.clear();
  showAuth();
});

// ---------- subscriptions ----------
async function loadSubscriptions() {
  const subs = await api("/api/subscriptions");
  const body = $("subs-body");
  body.innerHTML = "";
  $("subs-empty").classList.toggle("hidden", subs.length > 0);
  for (const s of subs) {
    const tr = document.createElement("tr");
    tr.className = "clickable" + (s.ticker === selectedTicker ? " active" : "");
    tr.innerHTML = `
      <td><b>${esc(s.ticker)}</b></td>
      <td>${fmt(s.price)}</td>
      <td>${fmt(s.sma_short)}</td>
      <td>${fmt(s.sma_long)}</td>
      <td>${pill(s.state)}</td>
      <td>${s.last_cross_date ? `${pill(s.last_cross_direction)} <span class="muted">${s.last_cross_date}</span>` : "—"}</td>
      <td><button class="danger" title="Unsubscribe">✕</button></td>`;
    tr.addEventListener("click", () => selectTicker(s.ticker));
    tr.querySelector("button").addEventListener("click", async (e) => {
      e.stopPropagation();
      if (!confirm(`Unsubscribe from ${s.ticker}?`)) return;
      await api(`/api/subscriptions/${s.id}`, { method: "DELETE" });
      if (selectedTicker === s.ticker) clearChart();
      loadSubscriptions();
    });
    body.appendChild(tr);
  }
  if (!selectedTicker && subs.length) selectTicker(subs[0].ticker);
}

$("sub-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = $("sub-ticker");
  const btn = e.submitter;
  $("sub-error").textContent = "";
  btn.disabled = true;
  try {
    const sub = await api("/api/subscriptions", { method: "POST", body: JSON.stringify({ ticker: input.value }) });
    input.value = "";
    toast(`Subscribed to ${sub.ticker}`);
    selectedTicker = sub.ticker;
    await loadSubscriptions();
    selectTicker(sub.ticker);
  } catch (err) {
    $("sub-error").textContent = err.message;
  } finally {
    btn.disabled = false;
  }
});

$("check-btn").addEventListener("click", async () => {
  const btn = $("check-btn");
  btn.disabled = true;
  try {
    const created = await api("/api/check", { method: "POST" });
    toast(created.length ? `${created.length} new signal(s)` : "No new crossovers");
    await Promise.all([loadSubscriptions(), loadSignals()]);
    await pollSignals();
  } finally {
    btn.disabled = false;
  }
});

// ---------- chart ----------
function clearChart() {
  selectedTicker = null;
  chart?.destroy();
  chart = null;
  $("chart-title").textContent = "Chart";
  $("chart-empty").classList.remove("hidden");
}

async function selectTicker(ticker) {
  selectedTicker = ticker;
  document.querySelectorAll("#subs-body tr").forEach((tr) =>
    tr.classList.toggle("active", tr.querySelector("b")?.textContent === ticker));
  const data = await api(`/api/chart/${encodeURIComponent(ticker)}`);
  if (selectedTicker !== ticker) return;
  $("chart-title").textContent = `${ticker} — close & SMA ${cfg.short_window}/${cfg.long_window}`;
  $("chart-empty").classList.add("hidden");

  const crossIdx = new Map(data.crosses.map((c) => [c.date, c]));
  const crossPoints = data.dates.map((d) => (crossIdx.has(d) ? data.sma_short[data.dates.indexOf(d)] : null));
  const crossColors = data.dates.map((d) => (crossIdx.get(d)?.direction === "bullish" ? "#22c55e" : "#ef4444"));

  chart?.destroy();
  chart = new Chart($("chart"), {
    type: "line",
    data: {
      labels: data.dates,
      datasets: [
        { label: "Close", data: data.close, borderColor: "#8b95ab", borderWidth: 1, pointRadius: 0 },
        { label: `SMA ${cfg.short_window}`, data: data.sma_short, borderColor: "#4f8cff", borderWidth: 2, pointRadius: 0 },
        { label: `SMA ${cfg.long_window}`, data: data.sma_long, borderColor: "#f59e0b", borderWidth: 2, pointRadius: 0 },
        {
          label: "Cross", data: crossPoints, showLine: false, pointRadius: 6, pointStyle: "rectRot",
          pointBackgroundColor: crossColors, pointBorderColor: crossColors,
        },
      ],
    },
    options: {
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: {
        x: { ticks: { color: "#8b95ab", maxTicksLimit: 8 }, grid: { color: "#1e2639" } },
        y: { ticks: { color: "#8b95ab" }, grid: { color: "#1e2639" } },
      },
      plugins: { legend: { labels: { color: "#e6eaf2" } } },
    },
  });
}

// ---------- signals ----------
async function loadSignals() {
  const signals = await api("/api/signals");
  const body = $("signals-body");
  body.innerHTML = "";
  $("signals-empty").classList.toggle("hidden", signals.length > 0);
  for (const s of signals) {
    const tr = document.createElement("tr");
    if (!s.seen) tr.className = "unseen";
    tr.innerHTML = `
      <td>${new Date(s.created_at).toLocaleString()}</td>
      <td><b>${esc(s.ticker)}</b></td>
      <td>${pill(s.direction)}</td>
      <td>${fmt(s.price)}</td>
      <td>${fmt(s.sma_short)}</td>
      <td>${fmt(s.sma_long)}</td>
      <td>${s.bar_date}</td>`;
    body.appendChild(tr);
  }
}

async function pollSignals() {
  let unseen;
  try {
    unseen = await api("/api/signals?unseen=true");
  } catch (err) {
    if (err.status === 401) showAuth();
    return;
  }
  const fresh = unseen.filter((s) => !shownSignalIds.has(s.id));
  if (!fresh.length) return;
  fresh.forEach((s) => shownSignalIds.add(s.id));
  openModal(fresh);
  loadSignals();
  loadSubscriptions();
}

function openModal(signals) {
  $("modal-list").innerHTML = signals
    .map((s) => `
      <div class="modal-item">
        <div class="row" style="justify-content:space-between">
          <b>${esc(s.ticker)}</b> ${pill(s.direction)}
        </div>
        <div class="muted" style="margin-top:6px">
          SMA ${cfg.short_window} crossed ${s.direction === "bullish" ? "above" : "below"} SMA ${cfg.long_window}
          on ${s.bar_date} — price ${fmt(s.price)}
        </div>
      </div>`)
    .join("");
  $("modal").dataset.ids = JSON.stringify(signals.map((s) => s.id));
  $("modal").classList.remove("hidden");
}

$("modal-ok").addEventListener("click", async () => {
  const ids = JSON.parse($("modal").dataset.ids || "[]");
  $("modal").classList.add("hidden");
  if (ids.length) await api("/api/signals/seen", { method: "POST", body: JSON.stringify(ids) });
  loadSignals();
});

$("seen-all-btn").addEventListener("click", async () => {
  const unseen = await api("/api/signals?unseen=true&limit=500");
  if (unseen.length) await api("/api/signals/seen", { method: "POST", body: JSON.stringify(unseen.map((s) => s.id)) });
  loadSignals();
});

// ---------- boot ----------
(async function init() {
  try {
    cfg = await api("/api/config");
    document.querySelectorAll(".win-short").forEach((el) => (el.textContent = cfg.short_window));
    document.querySelectorAll(".win-long").forEach((el) => (el.textContent = cfg.long_window));
  } catch {}
  try {
    const me = await api("/api/me");
    await showApp(me.username);
  } catch {
    showAuth();
  }
})();
