export const ADMIN_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="noindex, nofollow">
  <title>Fleet Console</title>
  <style>
    :root {
      --bg: #f6f4ef;
      --surface: #fcfbf8;
      --ink: #181817;
      --muted: #656056;
      --line: #e2dcd0;
      --line-strong: #c8c0b2;
      --accent: #c85a32;
      --ok: #2f6b47;
      --ok-bg: #e6f2ea;
      --warn: #8c5a18;
      --warn-bg: #f8efd9;
      --bad: #8e2f2f;
      --bad-bg: #f7e4e4;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--sans);
      font-size: 14px;
      line-height: 1.5;
      background: var(--bg);
      color: var(--ink);
    }
    header {
      background: var(--surface);
      border-bottom: 1px solid var(--line);
      padding: 14px 24px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      position: sticky;
      top: 0;
      z-index: 10;
    }
    header h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
      letter-spacing: 0.01em;
    }
    .hdr-right {
      display: flex;
      align-items: center;
      gap: 12px;
      font-size: 12px;
      color: var(--muted);
    }
    main {
      max-width: 1380px;
      margin: 0 auto;
      padding: 20px 24px 64px;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 12px;
      margin-bottom: 18px;
    }
    .stat {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
    }
    .stat-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
    .stat-val { font-size: 22px; font-weight: 600; margin-top: 2px; font-family: var(--mono); }
    .tabs {
      display: flex;
      gap: 6px;
      border-bottom: 1px solid var(--line);
      margin-bottom: 18px;
    }
    .tab-btn {
      background: none;
      border: 0;
      border-bottom: 2px solid transparent;
      padding: 10px 14px;
      font: inherit;
      font-weight: 500;
      color: var(--muted);
      cursor: pointer;
    }
    .tab-btn[aria-selected="true"] {
      color: var(--ink);
      border-bottom-color: var(--accent);
    }
    .panel[hidden] { display: none; }
    .card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 16px;
      margin-bottom: 16px;
    }
    .card h2 {
      margin: 0 0 12px;
      font-size: 15px;
      font-weight: 600;
    }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
    }
    .row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    input[type="text"], input[type="password"], input[type="file"], select, textarea {
      font: inherit;
      padding: 6px 10px;
      border: 1px solid var(--line-strong);
      border-radius: 6px;
      background: #fff;
      color: var(--ink);
    }
    input.mono, code { font-family: var(--mono); font-size: 12px; }
    button.btn {
      font: inherit;
      font-size: 12.5px;
      font-weight: 500;
      padding: 6px 12px;
      border-radius: 6px;
      border: 1px solid var(--line-strong);
      background: #fff;
      color: var(--ink);
      cursor: pointer;
    }
    button.btn:hover:not(:disabled) { border-color: var(--ink); }
    button.btn:disabled { opacity: 0.45; cursor: not-allowed; }
    button.btn-primary { background: var(--ink); color: #fff; border-color: var(--ink); }
    button.btn-danger { color: var(--bad); border-color: #dfbdbd; background: var(--bad-bg); }
    button.btn-warn { color: var(--warn); border-color: #e6d1a4; background: var(--warn-bg); }
    .badge {
      display: inline-block;
      font-family: var(--mono);
      font-size: 11px;
      padding: 2px 7px;
      border-radius: 999px;
      background: #ece8df;
      color: var(--muted);
    }
    .badge-ok { background: var(--ok-bg); color: var(--ok); }
    .badge-warn { background: var(--warn-bg); color: var(--warn); }
    .badge-bad { background: var(--bad-bg); color: var(--bad); }
    .room-group {
      border: 1px solid var(--line);
      border-radius: 8px;
      margin-bottom: 12px;
      overflow: hidden;
      background: #fff;
    }
    .room-head {
      background: #f2efe8;
      padding: 9px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      border-bottom: 1px solid var(--line);
    }
    .room-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .slot {
      padding: 12px 14px;
      border-right: 1px solid var(--line);
    }
    .slot:last-child { border-right: 0; }
    .slot-empty { color: var(--muted); font-size: 12.5px; display: flex; align-items: center; }
    .kv {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 4px 12px;
      margin: 8px 0 10px;
      font-size: 12px;
      color: var(--muted);
    }
    .kv strong { color: var(--ink); font-family: var(--mono); font-weight: 500; }
    table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
    th { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); background: #f8f6f1; }
    .form-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 10px;
      align-items: end;
    }
    label.field { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--muted); }
    .toast {
      position: fixed;
      bottom: 20px;
      right: 20px;
      padding: 10px 14px;
      border-radius: 8px;
      background: var(--ink);
      color: #fff;
      font-size: 13px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
      z-index: 50;
    }
    .toast[hidden] { display: none; }
    .toast.err { background: var(--bad); }
    .warn-box {
      background: var(--warn-bg);
      border: 1px solid #e6d1a4;
      color: var(--warn);
      border-radius: 6px;
      padding: 8px 12px;
      font-size: 12px;
      margin-top: 8px;
    }
    .muted { color: var(--muted); font-size: 12px; }
    @media (max-width: 820px) {
      .room-grid { grid-template-columns: 1fr; }
      .slot { border-right: 0; border-bottom: 1px solid var(--line); }
      .slot:last-child { border-bottom: 0; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Pebble Fleet Console</h1>
    <div class="hdr-right">
      <span id="owner-email" class="mono"></span>
      <button type="button" class="btn" id="refresh-btn">Refresh</button>
    </div>
  </header>

  <main>
    <div class="stats" id="stats-bar"></div>

    <div class="tabs" role="tablist">
      <button type="button" class="tab-btn" role="tab" data-tab="fleet" aria-selected="true">Fleet &amp; Pairs</button>
      <button type="button" class="tab-btn" role="tab" data-tab="releases" aria-selected="false">Releases &amp; OTA</button>
      <button type="button" class="tab-btn" role="tab" data-tab="audit" aria-selected="false">Audit Log</button>
    </div>

    <section class="panel" id="panel-fleet">
      <div class="card">
        <div class="toolbar">
          <h2 style="margin:0;">Registration &amp; Pair Keys</h2>
          <label class="row" style="font-size:12.5px;cursor:pointer;">
            <input type="checkbox" id="open-reg-toggle">
            <span>Allow open registration (global <code>WORKER_GATE_SECRET</code>)</span>
          </label>
        </div>
        <p class="muted" style="margin:0 0 10px;">
          Keep open registration <strong>off</strong> when shipping units. Give each pair its own unique passphrase so one compromised ESP32 can be revoked without affecting anyone else. Never paste <code>MT1-</code> tokens here.
        </p>
        <form id="pair-key-form" class="form-grid">
          <label class="field">
            <span>Room ID (32 lowercase hex)</span>
            <input type="text" id="pk-room" class="mono" maxlength="32" pattern="[0-9a-f]{32}" placeholder="a1b2c3..." required>
          </label>
          <label class="field">
            <span>Unique Pair Passphrase (&ge; 8 chars)</span>
            <input type="text" id="pk-pass" class="mono" minlength="8" placeholder="pb-..." required>
          </label>
          <label class="field">
            <span>Owner Label (optional)</span>
            <input type="text" id="pk-label" maxlength="80" placeholder="Pair #01 — Rahul &amp; Me">
          </label>
          <div class="row">
            <button type="button" class="btn" id="gen-pass-btn">Generate Passphrase</button>
            <button type="submit" class="btn btn-primary">Register Pair Key</button>
          </div>
        </form>
        <div id="pair-keys-table" style="margin-top:14px;"></div>
      </div>

      <div class="card">
        <div class="toolbar">
          <h2 style="margin:0;">Connected &amp; Known Pairs</h2>
          <div class="row">
            <input type="text" id="filter-q" placeholder="Search label or room...">
            <select id="filter-ch">
              <option value="all">All channels</option>
              <option value="canary">canary</option>
              <option value="stable">stable</option>
              <option value="paused">paused</option>
            </select>
            <select id="filter-status">
              <option value="all">Online &amp; offline</option>
              <option value="online">Online only</option>
              <option value="offline">Offline only</option>
            </select>
          </div>
        </div>
        <div id="fleet-mount">Loading&hellip;</div>
      </div>
    </section>

    <section class="panel" id="panel-releases" hidden>
      <div class="card">
        <h2>Upload Firmware (<code>pebbles_v4_app.bin</code> only)</h2>
        <form id="upload-form" class="form-grid">
          <label class="field">
            <span>Version (semver)</span>
            <input type="text" id="rel-ver" class="mono" placeholder="4.3.0" pattern="[0-9]+\\.[0-9]+\\.[0-9]+" required>
          </label>
          <label class="field">
            <span>Channel</span>
            <select id="rel-ch">
              <option value="canary" selected>canary (recommended first)</option>
              <option value="stable">stable</option>
            </select>
          </label>
          <label class="field">
            <span>App Binary (.bin)</span>
            <input type="file" id="rel-file" accept=".bin" required>
          </label>
          <label class="field">
            <span>Notes</span>
            <input type="text" id="rel-notes" maxlength="240" placeholder="Short changelog">
          </label>
          <label class="row" style="font-size:12.5px;padding-bottom:6px;cursor:pointer;">
            <input type="checkbox" id="rel-force">
            <span>Force rollback/pin</span>
          </label>
          <div>
            <button type="submit" class="btn btn-primary" id="upload-btn">Upload &amp; Hash</button>
          </div>
        </form>
        <div id="force-warn" class="warn-box" hidden>
          <strong>Rollback mode enabled:</strong> devices on a newer version in this channel will downgrade to this build on their next OTA check.
        </div>
      </div>

      <div class="card">
        <div class="toolbar">
          <h2 style="margin:0;">Releases</h2>
          <div class="row">
            <button type="button" class="btn btn-warn" id="push-canary-btn">Push 0x13 to Canary</button>
            <button type="button" class="btn btn-danger" id="push-stable-btn">Push 0x13 to Stable</button>
          </div>
        </div>
        <div id="releases-mount">Loading&hellip;</div>
      </div>
    </section>

    <section class="panel" id="panel-audit" hidden>
      <div class="card">
        <h2>Admin Audit Log</h2>
        <div id="audit-mount">Loading&hellip;</div>
      </div>
    </section>
  </main>

  <div class="toast" id="toast" hidden role="status"></div>
  <script type="module" src="/admin/app.js"></script>
</body>
</html>
`;

export const ADMIN_JS = `let state = null;
let toastTimer = null;

function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function toast(msg, isErr = false) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.className = isErr ? "toast err" : "toast";
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 3500);
}

async function api(path, opts = {}) {
  const res = await fetch(path, opts);
  const text = await res.text();
  let data = {};
  try { data = text ? JSON.parse(text) : {}; } catch {}
  if (!res.ok) throw new Error(data.error || ("HTTP " + res.status));
  return data;
}

function fmtAge(utcSec) {
  if (!utcSec) return "—";
  const diff = Math.max(0, Math.floor(Date.now() / 1000) - utcSec);
  if (diff < 60) return diff + "s ago";
  if (diff < 3600) return Math.floor(diff / 60) + "m ago";
  if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
  return Math.floor(diff / 86400) + "d ago";
}

function fmtUptime(sec) {
  if (sec === null || sec === undefined) return "—";
  if (sec < 60) return sec + "s";
  if (sec < 3600) return Math.floor(sec / 60) + "m";
  if (sec < 86400) return (sec / 3600).toFixed(1) + "h";
  return (sec / 86400).toFixed(1) + "d";
}

function rssiBadge(rssi) {
  if (rssi === null || rssi === undefined) return '<span class="badge">—</span>';
  const cls = rssi >= -65 ? "badge badge-ok" : rssi >= -78 ? "badge badge-warn" : "badge badge-bad";
  return '<span class="' + cls + '">' + rssi + " dBm</span>";
}

function renderStats() {
  const devs = state.devices || [];
  const online = devs.filter((d) => d.online === 1).length;
  const activeKeys = (state.pairKeys || []).filter((k) => !k.revoked).length;
  const rels = (state.releases || []).length;
  document.getElementById("stats-bar").innerHTML = [
    ["Online Slots", online + " / " + devs.length],
    ["Active Pair Keys", String(activeKeys)],
    ["Releases", String(rels)],
    ["Registration", state.allowOpenRegistration ? "OPEN" : "ALLOWLIST"],
  ]
    .map(([k, v]) => '<div class="stat"><div class="stat-label">' + esc(k) + '</div><div class="stat-val">' + esc(v) + "</div></div>")
    .join("");
}

function renderPairKeys() {
  const mount = document.getElementById("pair-keys-table");
  const keys = state.pairKeys || [];
  if (keys.length === 0) {
    mount.innerHTML = '<p class="muted" style="margin:0;">No dedicated pair keys registered yet.</p>';
    return;
  }
  mount.innerHTML =
    "<table><thead><tr><th>Room</th><th>Label</th><th>Status</th><th>Created</th><th>Actions</th></tr></thead><tbody>" +
    keys
      .map((k) => {
        const st = k.revoked
          ? '<span class="badge badge-bad">revoked</span>'
          : '<span class="badge badge-ok">active</span>';
        const toggleLbl = k.revoked ? "Restore" : "Revoke";
        const toggleCls = k.revoked ? "btn" : "btn btn-danger";
        return (
          "<tr>" +
          "<td><code>" + esc(k.room_hex) + "</code></td>" +
          "<td>" + esc(k.label || "—") + "</td>" +
          "<td>" + st + "</td>" +
          "<td>" + esc(fmtAge(k.created_utc)) + "</td>" +
          '<td class="row">' +
          '<button type="button" class="' + toggleCls + '" data-toggle-key="' + esc(k.room_hex) + '" data-next-revoked="' + (!k.revoked) + '">' + toggleLbl + "</button>" +
          '<button type="button" class="btn" data-del-key="' + esc(k.room_hex) + '">Delete</button>' +
          "</td></tr>"
        );
      })
      .join("") +
    "</tbody></table>";

  mount.querySelectorAll("[data-toggle-key]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const room = btn.dataset.toggleKey;
      const revoked = btn.dataset.nextRevoked === "true";
      if (revoked && !confirm("Revoke room " + room + "? Any active sockets for this pair will be disconnected immediately.")) return;
      try {
        await api("/api/admin/pair-keys/" + room, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ revoked }),
        });
        toast(revoked ? "Pair key revoked." : "Pair key restored.");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });

  mount.querySelectorAll("[data-del-key]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const room = btn.dataset.delKey;
      if (!confirm("Delete pair key for " + room + "?")) return;
      try {
        await api("/api/admin/pair-keys/" + room, { method: "DELETE" });
        toast("Pair key deleted.");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });
}

function renderSlot(roomHex, role, dev) {
  if (!dev) {
    return '<div class="slot slot-empty">Role ' + role + " — not seen yet</div>";
  }
  const on = dev.online === 1;
  return (
    '<div class="slot">' +
    '<div class="row" style="justify-content:space-between;">' +
    '<div class="row"><strong>Role ' + role + "</strong>" +
    '<span class="badge ' + (on ? "badge-ok" : "") + '">' + (on ? "online" : "offline") + "</span>" +
    rssiBadge(dev.rssi_dbm) +
    "</div>" +
    '<button type="button" class="btn" data-push-dev="' + esc(roomHex) + ":" + role + '">Push 0x13</button>' +
    "</div>" +
    '<div class="kv">' +
    "<div>FW: <strong>" + esc(dev.fw_version || "—") + "</strong></div>" +
    "<div>Uptime: <strong>" + esc(fmtUptime(dev.uptime_sec)) + "</strong></div>" +
    "<div>Reconnects: <strong>" + esc(dev.reconnect_count) + "</strong></div>" +
    "<div>Syncs: <strong>" + esc(dev.sync_event_count) + "</strong></div>" +
    "<div>Last seen: <strong>" + esc(fmtAge(dev.last_seen_utc)) + "</strong></div>" +
    "<div>First seen: <strong>" + esc(fmtAge(dev.first_seen_utc)) + "</strong></div>" +
    "</div>" +
    '<div class="row">' +
    '<input type="text" style="flex:1;min-width:140px;" value="' + esc(dev.label) + '" placeholder="Label..." data-lbl="' + esc(roomHex) + ":" + role + '">' +
    '<select data-ch="' + esc(roomHex) + ":" + role + '">' +
    ["canary", "stable", "paused"]
      .map((c) => '<option value="' + c + '"' + (dev.ota_channel === c ? " selected" : "") + ">" + c + "</option>")
      .join("") +
    "</select>" +
    '<button type="button" class="btn btn-primary" data-save-dev="' + esc(roomHex) + ":" + role + '">Save</button>' +
    "</div></div>"
  );
}

function renderFleet() {
  const mount = document.getElementById("fleet-mount");
  const q = (document.getElementById("filter-q").value || "").trim().toLowerCase();
  const ch = document.getElementById("filter-ch").value;
  const st = document.getElementById("filter-status").value;

  const keyByRoom = new Map((state.pairKeys || []).map((k) => [k.room_hex, k]));
  const groups = new Map();
  for (const d of state.devices || []) {
    if (ch !== "all" && d.ota_channel !== ch) continue;
    if (st === "online" && d.online !== 1) continue;
    if (st === "offline" && d.online === 1) continue;
    const pk = keyByRoom.get(d.room_hex);
    if (q) {
      const hay = (d.room_hex + " " + d.label + " " + (pk?.label || "")).toLowerCase();
      if (!hay.includes(q)) continue;
    }
    if (!groups.has(d.room_hex)) groups.set(d.room_hex, { A: null, B: null });
    groups.get(d.room_hex)[d.role] = d;
  }

  if (groups.size === 0) {
    mount.innerHTML = '<p class="muted" style="margin:0;">No devices match the current filters.</p>';
    return;
  }

  mount.innerHTML = Array.from(groups.entries())
    .map(([room, pair]) => {
      const pk = keyByRoom.get(room);
      const badge = pk
        ? pk.revoked
          ? '<span class="badge badge-bad">revoked</span>'
          : '<span class="badge badge-ok">key registered</span>'
        : '<span class="badge badge-warn">global secret (unpinned)</span>';
      const pinBtn = !pk
        ? '<button type="button" class="btn btn-warn" data-pin-room="' + esc(room) + '">Lock to Allowlist</button>'
        : "";
      return (
        '<div class="room-group">' +
        '<div class="room-head">' +
        '<div class="row"><code>' + esc(room) + "</code>" + badge + (pk?.label ? "<span>" + esc(pk.label) + "</span>" : "") + "</div>" +
        '<div class="row">' + pinBtn + "</div>" +
        "</div>" +
        '<div class="room-grid">' + renderSlot(room, "A", pair.A) + renderSlot(room, "B", pair.B) + "</div>" +
        "</div>"
      );
    })
    .join("");

  mount.querySelectorAll("[data-save-dev]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const key = btn.dataset.saveDev;
      const [room, role] = key.split(":");
      const label = mount.querySelector('[data-lbl="' + key + '"]').value;
      const ota_channel = mount.querySelector('[data-ch="' + key + '"]').value;
      try {
        await api("/api/admin/devices/" + room + "/" + role, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ label, ota_channel }),
        });
        toast("Device updated.");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });

  mount.querySelectorAll("[data-push-dev]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const [room_hex, role] = btn.dataset.pushDev.split(":");
      try {
        const r = await api("/api/admin/ota/push", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ scope: "device", room_hex, role }),
        });
        toast("Sent 0x13 OTA trigger (" + r.socketsPushed + " socket pushed).");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });

  mount.querySelectorAll("[data-pin-room]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const room_hex = btn.dataset.pinRoom;
      try {
        await api("/api/admin/pair-keys", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ room_hex, use_global_secret: true }),
        });
        toast("Room pinned to allowlist using current secret.");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });
}

function renderReleases() {
  const mount = document.getElementById("releases-mount");
  const rels = state.releases || [];
  if (rels.length === 0) {
    mount.innerHTML = '<p class="muted" style="margin:0;">No firmware releases uploaded yet.</p>';
    return;
  }
  mount.innerHTML =
    "<table><thead><tr><th>Version</th><th>Channel</th><th>Size</th><th>SHA-256</th><th>Notes</th><th>Uploaded</th><th>Actions</th></tr></thead><tbody>" +
    rels
      .map((r) => {
        const chBadge = r.channel === "stable" ? "badge badge-ok" : "badge badge-warn";
        const forceTag = r.force ? ' <span class="badge badge-bad">force</span>' : "";
        const promoteBtn =
          r.channel === "canary"
            ? '<button type="button" class="btn btn-primary" data-promote="' + esc(r.version) + '">Promote &rarr; Stable</button>'
            : "";
        return (
          "<tr>" +
          "<td><code>" + esc(r.version) + "</code>" + forceTag + "</td>" +
          '<td><span class="' + chBadge + '">' + esc(r.channel) + "</span></td>" +
          '<td class="mono">' + r.size.toLocaleString() + " B</td>" +
          "<td><code>" + esc(r.sha256.slice(0, 16)) + "&hellip;</code></td>" +
          "<td>" + esc(r.notes || "—") + "</td>" +
          "<td>" + esc(fmtAge(r.created_utc)) + "</td>" +
          '<td class="row">' +
          promoteBtn +
          '<button type="button" class="btn btn-danger" data-del-rel="' + esc(r.version) + '">Delete</button>' +
          "</td></tr>"
        );
      })
      .join("") +
    "</tbody></table>";

  mount.querySelectorAll("[data-promote]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const ver = btn.dataset.promote;
      if (!confirm("Promote " + ver + " from canary to stable?")) return;
      try {
        await api("/api/admin/releases/" + encodeURIComponent(ver), {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ channel: "stable" }),
        });
        toast("Promoted " + ver + " to stable.");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });

  mount.querySelectorAll("[data-del-rel]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const ver = btn.dataset.delRel;
      if (!confirm("Delete firmware release " + ver + " and all stored chunks?")) return;
      try {
        await api("/api/admin/releases/" + encodeURIComponent(ver), { method: "DELETE" });
        toast("Deleted release " + ver + ".");
        await loadOverview();
      } catch (e) { toast(e.message, true); }
    });
  });
}

function renderAudit() {
  const mount = document.getElementById("audit-mount");
  const rows = state.audit || [];
  if (rows.length === 0) {
    mount.innerHTML = '<p class="muted" style="margin:0;">No admin actions recorded yet.</p>';
    return;
  }
  mount.innerHTML =
    "<table><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Target</th><th>Detail</th></tr></thead><tbody>" +
    rows
      .map(
        (a) =>
          "<tr><td>" + esc(new Date(a.timestamp_utc * 1000).toISOString().replace("T", " ").slice(0, 19)) + "Z</td>" +
          "<td><code>" + esc(a.actor_email) + "</code></td>" +
          "<td><code>" + esc(a.action) + "</code></td>" +
          "<td><code>" + esc(a.target || "—") + "</code></td>" +
          "<td>" + esc(a.detail || "—") + "</td></tr>"
      )
      .join("") +
    "</tbody></table>";
}

async function loadOverview() {
  try {
    state = await api("/api/admin/overview");
    document.getElementById("owner-email").textContent = state.ownerEmail || "";
    document.getElementById("open-reg-toggle").checked = Boolean(state.allowOpenRegistration);
    renderStats();
    renderPairKeys();
    renderFleet();
    renderReleases();
    renderAudit();
  } catch (e) {
    toast(e.message, true);
  }
}

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.tab;
    document.querySelectorAll(".tab-btn").forEach((b) => b.setAttribute("aria-selected", String(b === btn)));
    document.querySelectorAll(".panel").forEach((p) => { p.hidden = p.id !== "panel-" + target; });
  });
});

document.getElementById("refresh-btn").addEventListener("click", loadOverview);
["filter-q", "filter-ch", "filter-status"].forEach((id) => {
  document.getElementById(id).addEventListener("input", renderFleet);
});

document.getElementById("open-reg-toggle").addEventListener("change", async (e) => {
  const next = e.target.checked;
  if (next && !confirm("Temporarily enable open registration using WORKER_GATE_SECRET? Turn it back off once your desk pair is registered.")) {
    e.target.checked = false;
    return;
  }
  try {
    await api("/api/admin/settings", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ allow_open_registration: next }),
    });
    toast(next ? "Open registration enabled." : "Locked to allowlist.");
    await loadOverview();
  } catch (err) {
    e.target.checked = !next;
    toast(err.message, true);
  }
});

document.getElementById("gen-pass-btn").addEventListener("click", () => {
  const alphabet = "abcdefghjkmnpqrstuvwxyz23456789";
  const bytes = new Uint8Array(20);
  crypto.getRandomValues(bytes);
  const token = "pb-" + Array.from(bytes, (b) => alphabet[b % alphabet.length]).join("");
  document.getElementById("pk-pass").value = token;
});

document.getElementById("pair-key-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const room_hex = document.getElementById("pk-room").value.trim().toLowerCase();
  const passphrase = document.getElementById("pk-pass").value.trim();
  const label = document.getElementById("pk-label").value.trim();
  try {
    await api("/api/admin/pair-keys", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ room_hex, passphrase, label }),
    });
    e.target.reset();
    toast("Pair key registered. Copy the passphrase onto Pebble A (never stored in plaintext here).");
    await loadOverview();
  } catch (err) { toast(err.message, true); }
});

document.getElementById("rel-force").addEventListener("change", (e) => {
  document.getElementById("force-warn").hidden = !e.target.checked;
});

document.getElementById("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("upload-btn");
  const fd = new FormData();
  fd.set("version", document.getElementById("rel-ver").value.trim());
  fd.set("channel", document.getElementById("rel-ch").value);
  fd.set("notes", document.getElementById("rel-notes").value.trim());
  fd.set("force", document.getElementById("rel-force").checked ? "true" : "false");
  const file = document.getElementById("rel-file").files[0];
  if (!file) { toast("Choose a pebbles_v4_app.bin file.", true); return; }
  fd.set("file", file);

  btn.disabled = true;
  btn.textContent = "Uploading...";
  try {
    const res = await api("/api/admin/releases", { method: "POST", body: fd });
    e.target.reset();
    document.getElementById("force-warn").hidden = true;
    toast("Uploaded " + res.release.version + " (" + res.release.size.toLocaleString() + " B, SHA-256 verified).");
    await loadOverview();
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Upload & Hash";
  }
});

async function pushChannel(channel) {
  if (!confirm("Send immediate 0x13 OTA check trigger to all online " + channel + " Pebbles?")) return;
  try {
    const r = await api("/api/admin/ota/push", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scope: "channel", channel }),
    });
    toast("Pushed 0x13 to " + r.socketsPushed + " / " + r.targets + " " + channel + " slot(s).");
    await loadOverview();
  } catch (err) { toast(err.message, true); }
}

document.getElementById("push-canary-btn").addEventListener("click", () => pushChannel("canary"));
document.getElementById("push-stable-btn").addEventListener("click", () => pushChannel("stable"));

loadOverview();
`;
