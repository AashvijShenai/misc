# `pebble.sparksnstrokes.com` — Cloud Enablement, Firmware Wire Contract & Edge-Case Test Playbook (`v4.1.0`)

This document covers:
1. **Enabling `pebble.sparksnstrokes.com` right now** on your existing Cloudflare DNS (`$0/mo` Free Plan).
2. **The exact HTTP / WebSocket / OTA wire contract** spoken by ESP32-C3 firmware `v4.1.0+`, so you can build your owner metrics dashboard and remote OTA server into your main `sparksnstrokes.com` site later without ever re-flashing deployed pebbles.
3. **The on-device edge-case verification checklist** to run once both printed pebbles are assembled.

---

## 1. Enabling `pebble.sparksnstrokes.com` Right Now (~2 Minutes)

Because `sparksnstrokes.com` is already on Cloudflare DNS and [ca_bundle.h](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/src/ca_bundle.h) already pins Cloudflare's Root CAs (`ISRG Root X1`, `GTS Root R1/R4`, `DigiCert Global Root G2`), attaching the custom subdomain takes one route entry in [`cloudflare_relay/wrangler.toml`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/cloudflare_relay/wrangler.toml):

```toml
# Add to projects/marble_tray/cloudflare_relay/wrangler.toml
routes = [
  { pattern = "pebble.sparksnstrokes.com", custom_domain = true }
]
```

Then deploy and set your edge gate secret:

```bash
cd projects/marble_tray/cloudflare_relay
npm install
npx wrangler login
npx wrangler deploy
npx wrangler secret put WORKER_GATE_SECRET
```

* Cloudflare automatically creates the proxied DNS record and Universal SSL certificate for `pebble.sparksnstrokes.com` when `custom_domain = true` is deployed.
* Verify it is live:
  ```bash
  curl -i https://pebble.sparksnstrokes.com/healthz
  # Expected: HTTP/2 200  ok
  ```
* **Important:** Until you build your OTA endpoints on `pebble.sparksnstrokes.com`, the firmware's periodic `GET /v2/ota/manifest` check receives `404` and silently backs off for `6 hours` — zero errors, zero wasted requests.

---

## 2. Firmware-to-Cloud Wire Contract (`v4.1.0`)

Use this exact contract when you later add your owner metrics dashboard and OTA push backend to `pebble.sparksnstrokes.com`.

### 2.1 Shared Edge Authentication (`X-Tray-Auth`)
Every WebSocket upgrade (`/v2/mux`), REST fallback (`/v1/room/*`), and OTA endpoint (`/v2/ota/manifest`, `/v2/ota/download`) is authenticated with the same stateless HMAC derived from `WORKER_GATE_SECRET`:

* `gate_key = SHA-256(trim(WORKER_GATE_SECRET))` *(32 raw bytes)*
* `canonical = "MT1-GATE|" + room_hex + "|" + role + "|" + unix_ts`
  * `room_hex`: 32 lowercase hex chars (`16` bytes)
  * `role`: `"A"` or `"B"`
  * `unix_ts`: integer UTC seconds (reject if `|now - unix_ts| > 120`)
* `X-Tray-Auth`: 64 lowercase hex chars of `HMAC-SHA256(gate_key, canonical)`
* `X-Tray-Timestamp`: `unix_ts`

---

### 2.2 Telemetry Headers Sent on `/v2/mux` WebSocket Connect
Every time a pebble connects (or reconnects) to `wss://pebble.sparksnstrokes.com/v2/mux`, it sends:

| Header | Example | Meaning |
| :--- | :--- | :--- |
| `X-Tray-Mux-Room` | `a1b2c3...` *(32 hex)* | Primary paired room ID (opaque hash — zero PII, zero decryption keys) |
| `X-Tray-Mux-Role` | `A` or `B` | Which half of the pair is connecting |
| `X-Tray-Timestamp` | `1798432200` | UTC epoch seconds |
| `X-Tray-Auth` | `9f8e7d...` *(64 hex)* | Stateless edge HMAC signature |
| `X-Tray-FW` | `4.1.0` | Running firmware semantic version |
| `X-Tray-RSSI` | `-58` | Wi-Fi signal strength in `dBm` |
| `X-Tray-Uptime` | `86420` | Seconds since last ESP32-C3 boot (drops to small value on unexpected reboot!) |

**What your future backend can record per `(room_hex, role)` without breaking zero-knowledge privacy:**
* Live `online` state (`webSocket` open/close)
* `last_seen_utc`, `fw_version`, `rssi_dbm`, `uptime_sec`, `reconnect_count`
* `sync_event_count` (incremented whenever an opaque 44-byte `0x11` state frame passes through — never decryptable by the server!)
* Owner-editable fields: `label` (e.g. `"Order #001 — Rahul & Me"`), `ota_channel` (`"canary"` vs `"stable"`)

---

### 2.3 `/v2/mux` Binary Opcodes
| Opcode | Direction | Frame Layout | Purpose |
| :---: | :---: | :--- | :--- |
| `0x10` | Device → Server | `[0x10 \| role(1B) \| room_raw(16B) \| ts_be32(4B) \| hmac(32B)]` (`54 B`) | Subscribe additional room on the same TLS socket |
| `0x11` | Bidirectional | `[0x11 \| room_raw(16B) \| encrypted_state(44B)]` (`61 B`) | End-to-end encrypted (`AES-256-GCM`) marble state + 3-bit double-roll ping counter |
| `0x12` | Server → Device | `[0x12 \| room_raw(16B) \| peer_role(1B) \| online(1B)]` (`19 B`) | Peer online/offline notification |
| **`0x13`** | **Server → Device** | **`[0x13]` (`1 B` broadcast) or `[0x13 \| room_raw(16B)]` (`17 B` targeted)** | **Instant OTA check trigger:** wakes the pebble to immediately poll `GET /v2/ota/manifest` instead of waiting for the 6-hour timer |

---

### 2.4 Remote HTTPS OTA Contract (`/v2/ota/manifest` & `/v2/ota/download`)

#### Step A: Manifest Check
* **Request:**
  ```http
  GET https://pebble.sparksnstrokes.com/v2/ota/manifest?room=<room_hex>&role=<A|B>&fw=<FW_VERSION>
  X-Tray-Timestamp: <unix_ts>
  X-Tray-Auth: <64-hex-hmac>
  X-Tray-FW: 4.1.0
  X-Tray-RSSI: -58
  ```
* **When called:** `45 s` after entering sync mode (once Wi-Fi + NTP are up), every **`6 hours`**, or immediately upon receiving WebSocket opcode **`0x13`**.
* **Responses:**
  * `204 No Content` or `404 Not Found` → Pebble treats as up-to-date and waits `6 hours`.
  * `200 OK` (`application/json`) → Return this exact schema:
    ```json
    {
      "version": "4.2.0",
      "url": "/v2/ota/download?ver=4.2.0",
      "sha256": "a73027d3aa2abebe7088e8f55f13b74ecdbc4404f4910cd28b2f2be060520146",
      "size": 1072272,
      "force": false
    }
    ```
* **Strict Client-Side Safety Rules Enforced by [ota_updater.cpp](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/src/ota_updater.cpp):**
  1. **No Redirects & Same-Host HTTPS Only:** `url` MUST be a relative path starting with `/` (resolved against `https://<worker_host>`) or `https://<worker_host>/...`. Plaintext `http://`, `//...`, and cross-host URLs are rejected.
  2. **Anti-Loop Version Guard:** If `version == FW_VERSION`, the pebble **always skips** (even if `force: true`). If `version < FW_VERSION`, it skips unless `force: true` (allowing deliberate emergency rollbacks).
  3. **Size Bounds:** Must satisfy `4096 <= size <= 1,900,000` (fits inside `min_spiffs.csv`'s dual `1.9 MB` OTA partitions).

#### Step B: Binary Download
* **Important — Which `.bin` to Host for OTA:**
  * **USB / Browser Initial Flash (`0x0`):** [`marble_tray_v4_merged.bin`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/dist/marble_tray_v4_merged.bin) *(bootloader + partitions + boot_app0 + app)*
  * **Remote HTTPS OTA Upload (`/v2/ota/download`):** **[`marble_tray_v4_app.bin`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/dist/marble_tray_v4_app.bin)** *(app partition image ONLY — never serve `*_merged.bin` to `/v2/ota/download`!)*
* **Request:** Same `X-Tray-Timestamp`, `X-Tray-Auth`, `X-Tray-FW` headers sent to the resolved `url`.
* **Response:** `200 OK`, `Content-Type: application/octet-stream`, exact `Content-Length` matching `manifest.size`.
* **Flashing Behavior on Device:**
  1. Closes active `/v2/mux` sockets first to guarantee `100%` free TLS heap on the `320 KB` ESP32-C3.
  2. Streams chunks directly into the inactive OTA slot while showing a smooth **cyan progress arc** around the 8-LED ring (dimmed during quiet hours).
  3. Computes streaming `SHA-256` across every written byte; aborts without rebooting on any mismatch or truncated stream.
  4. Reboots into the new partition in `ESP_OTA_IMG_PENDING_VERIFY` state (`CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y`).
  5. **180-Second Anti-Brick Rollback Guard:** Permanently commits (`esp_ota_mark_app_valid_cancel_rollback()`) **only after** the new firmware connects to Wi-Fi, syncs NTP, and completes a verified TLS+HMAC connection to `pebble.sparksnstrokes.com`. If it crashes or fails to reconnect within `180 s`, the bootloader automatically rolls back to the previous working version.

---

### 2.5 Suggested Schema & Admin Lockdown When You Build Your Site
* **Database (Cloudflare D1 or a singleton SQLite Durable Object):**
  * `devices(room_hex TEXT, role TEXT, label TEXT, ota_channel TEXT DEFAULT 'stable', fw_version TEXT, rssi_dbm INT, uptime_sec INT, online INT, last_seen_utc INT, sync_count INT, PRIMARY KEY(room_hex, role))`
  * `releases(version TEXT PRIMARY KEY, channel TEXT, sha256 TEXT, size INT, force INT DEFAULT 0, created_utc INT)` + binary chunks (in R2 or 64 KB SQLite rows).
* **Owner-Only Protection:** Put `pebble.sparksnstrokes.com/admin*` behind **Cloudflare Zero Trust Access** (free up to 50 users — restrict policy strictly to your email), plus a Worker secret `OWNER_ADMIN_TOKEN` on `/api/admin/*`.

---

## 3. On-Device Edge-Case Test Playbook (Run Once Assembled)

Work through these 10 real-world checks on your desk before gifting Unit #001:

| # | Edge Case | How to Test | Expected Pass Behavior |
| :-: | :--- | :--- | :--- |
| 1 | **Hall Polarity & Signal Margin** | Open `http://192.168.4.1` → check live `mV` parked vs rolled forward | Idle `~1600–1700 mV`; rolling the `Ø 22 mm` chrome ball forward shifts `≥ 150 mV` (`~240 mV` nominal), and calibration succeeds cleanly |
| 2 | **Desk Bump / False Trigger** | Tap the table hard next to the pebble or bump the marble slightly without crossing the detent | `180 ms` debounce + `0.62` hysteresis rejects bumps; zero flicker on partner pebble |
| 3 | **BESCOM Power-Cut Safety** | Leave marble rolled **forward**; unplug USB-C for 5 s and plug back in **without touching the marble** | Sweeps amber → flashes emerald for `3.5 s` → resumes normal sync automatically (does **NOT** get stuck in Setup AP!) |
| 4 | **Moving to a New Wi-Fi** | Unplug/replug USB-C → roll marble **forward** during `0–5 s` amber sweep → roll **back** during `3.5 s` green flash | Opens `MarbleTray-XXXX` (`192.168.4.1`) with existing pairing keys & Hall calibration intact; changing only Wi-Fi reconnects immediately |
| 5 | **Dual Wi-Fi Failover** | Save Home Wi-Fi as Primary and Phone Hotspot as Backup; disable Home Wi-Fi | Pebble fails over to Phone Hotspot automatically within `~25 s` |
| 6 | **Quick Double-Roll Ping** | Roll forward → back → forward within `2.8 s` | Local ring plays `2.4 s` confirmation swirl; friend's pebble plays `8 s` energetic double-comet ripple, then settles into active glow; repeating within `4 s` cooldown does not spam |
| 7 | **Boot-Snapshot Ping Safety** | After triggering a ping, unplug and replug the **receiving** pebble | On reconnect, friend's active state restores cleanly **without** re-firing a stale 8 s ping ripple |
| 8 | **All 6 Animations + Quiet Hours** | Switch modes in UI (`Steady`, `Slow Breathe`, `Fast Pulse`, `Orbital Wave`, `Dual Tide`, `Shimmer`) & test a Quiet Hours window | All 6 effects render smoothly through the `0.40 mm` stone; quiet hours dims softly to `5%` nightlight ember |
| 9 | **Internet Outage Notice** | Turn off router Wi-Fi for `> 90 s`, then roll marble forward | Ring briefly pulses blue (`2.4 s`) to silently signal offline state instead of pretending the ping went through; auto-syncs the moment internet returns |
| 10 | **OTA 404 Graceful No-Op** | Watch Serial Monitor (`115200`) `~45 s` after syncing to `pebble.sparksnstrokes.com` (before OTA endpoints exist) | `/v2/ota/manifest` gets `404`, backs off for `6 h`, zero crashes or disconnects; later test canary OTA with a valid `app.bin` and verify cyan progress arc + version bump in `/api/config` |
