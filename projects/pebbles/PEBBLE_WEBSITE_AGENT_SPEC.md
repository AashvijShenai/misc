# `pebble.sparksnstrokes.com` — Architecture, Data, Security & Wire-Contract Spec (Website Agent Brief)

> **Audience**: Engineering agent building `sparksnstrokes.com` and the private backend on `pebble.sparksnstrokes.com`.
> **Purpose**: This is the canonical specification for **why** `pebble.sparksnstrokes.com` exists, **what** it must and must not store, the **exact immutable wire protocol** spoken by deployed ESP32-C3 hardware (`v4.2.0`), and the **strict security & non-exposure rules** required to keep the admin plane invisible and locked down to the owner alone.

---

## 1. Motivation & Product Mental Model

**Pebbles** is a hardware product made of palm-sized, tabletop presence stones (each containing an `ESP32-C3 SuperMini`, an 8-LED WS2812B ring, and a Hall sensor that detects when a steel sphere is rolled onto or away from the glowing ring). Pebbles are gifted or sold in pairs (or small friend groups of up to 8 paired friends). When one person rolls their stone onto the ring, their friend's Pebble gently glows in their chosen color across the internet.

`pebble.sparksnstrokes.com` exists for **three concrete jobs** on the Cloudflare Free Tier (`$0/mo`):

1. **Real-Time Zero-Knowledge Presence Relay**: Forward tiny, end-to-end encrypted (`AES-256-GCM`) 44-byte state frames between paired Pebbles over a single multiplexed WebSocket (`/v2/mux`), plus an HTTPS REST fallback (`/v1/room/*`).
2. **Owner-Only Fleet Telemetry & Pairing Tracker**: Let the product owner (and **nobody else**) track which paired units exist (using private owner-assigned labels like `"Pair #01 — Rahul & Me"`), whether each unit is currently online, its running firmware version, Wi-Fi RSSI, uptime/reboot stability, and aggregate sync activity — **without ever being able to decrypt user presence state**.
3. **Owner-Only Remote OTA Firmware Updates**: Let the owner upload new ESP32-C3 app binaries (`pebbles_v4_app.bin`), roll them out to `"canary"` test Pebbles first and `"stable"` units second, trigger immediate update checks via WebSocket opcode `0x13`, or issue an emergency rollback (`force: true`).

### Strict Two-Plane Separation
`pebble.sparksnstrokes.com` has **no public website, no customer login, and no public HTML**. It consists strictly of two isolated planes:

| Plane | Routes | Callers | Auth Mechanism |
| :--- | :--- | :--- | :--- |
| **Device Plane** | `/v2/mux`, `/v1/room/:roomId`, `/v2/ota/manifest`, `/v2/ota/download`, `/healthz` | ESP32-C3 Pebbles only | Stateless `HMAC-SHA256` (`X-Tray-Auth`, `±120 s`) using `WORKER_GATE_SECRET` *(except `/healthz` which returns bare `200 ok`)* |
| **Owner Operations Plane** | `/admin`, `/admin/*`, `/api/admin/*` | Owner's browser only | **Cloudflare Zero Trust Access** (owner email + MFA) **AND** in-Worker cryptographic verification of `Cf-Access-Jwt-Assertion` |
| **Everything Else** | `/`, `/robots.txt`, `/favicon.ico`, any unknown path | Scanners / accidental visitors | Bare `404 Not Found` (`text/plain`, zero branding, zero redirects, `X-Robots-Tag: noindex, nofollow`) |

---

## 2. Domain & Cloudflare Infrastructure Structure

`sparksnstrokes.com` is already on Cloudflare DNS. Keep the Pebble backend **completely separate** from the public `sparksnstrokes.com` website code, build pipeline, and deployment:

* **Dedicated Cloudflare Worker** bound exclusively via Custom Domain:
  ```toml
  routes = [
    { pattern = "pebble.sparksnstrokes.com", custom_domain = true }
  ]
  workers_dev = false   # CRITICAL: disable *.workers.dev once custom domain is live!
  ```
* **Storage & State (Cloudflare Free Tier)**:
  * **Hibernatable SQLite Durable Objects (`TrayRoomDO`)**: One isolated DO instance per `room_hex` (`idFromName(roomHex)`). Handles real-time WebSocket relay and caches only the latest opaque 44-byte ciphertext per role (`state_A`, `state_B`). Uses `new_sqlite_classes` in `wrangler.toml` so it stays `$0/mo`.
  * **Fleet Registry & OTA Metadata (`D1` or a singleton `FleetRegistryDO` SQLite DB)**: Tracks known `(room_hex, role)` devices, telemetry snapshots, owner labels, OTA channels, release metadata, and audit logs.
  * **OTA Binary Storage (`R2` or chunked SQLite/KV)**: Stores uploaded `pebbles_v4_app.bin` payloads (`~1.1 MB` each). Must stream with an exact `Content-Length` header and **zero HTTP redirects**.
* **Existing Reference Relay**: The current working device relay (`TrayRoomDO` + `/v2/mux` + `/v1/room/*`) already lives in `projects/pebbles/cloudflare_relay/src/index.ts`. Extend that Worker (or preserve 100% of its device-plane behavior) rather than rewriting the binary framing from scratch.

### Critical Cloudflare TLS & Edge Rules for ESP32-C3 Compatibility
1. **Keep Cloudflare Proxied (`custom_domain = true` / Universal SSL)**: The ESP32-C3 firmware pins Cloudflare's Root CAs (`ISRG Root X1`, `GTS Root R1`, `GTS Root R4`, `DigiCert Global Root G2`) in `ca_bundle.h`. Standard Cloudflare Universal SSL certificates work out of the box.
2. **NEVER place Cloudflare Access, Bot Fight Mode, Managed/JS Challenges, or Under-Attack Mode on Device Plane paths** (`/v2/*`, `/v1/*`, `/healthz`). ESP32-C3 cannot solve JavaScript challenges and explicitly disables HTTP redirects (`HTTPC_DISABLE_FOLLOW_REDIRECTS`).
3. **NEVER return `301`/`302`/`307`/`308` redirects** on `/v2/ota/manifest` or `/v2/ota/download` — the firmware will reject any redirect as a security violation.
4. **Always reply `"pong"` to WebSocket text `"ping"`** at the edge (`setWebSocketAutoResponse` / `edgeWs` listener) without waking Durable Object billing or writing to D1.

---

## 3. Data Handling & Zero-Knowledge Privacy Boundary

Privacy is a core product promise. Even if the server database is dumped, **nobody can tell when a user placed or removed their stone, or who they are**.

### 3.1 Data the Server MUST NEVER Collect, Decrypt, or Persist
* **Zero Decryption Capability**: The server never receives `master_key`, `K_e2ee`, or pairing invite tokens (`MT1-...`).
* **Zero Presence Content**: Never attempt to parse or log the interior of the 44-byte `AES-256-GCM` state frame (stone active/resting state, double-roll pings, triple-roll hugs).
* **Zero End-User PII**: Never collect or store user Wi-Fi SSIDs/passwords, friend nicknames from the device, GPS/location, or end-user email addresses.
* **No Persisted Raw Client IPs**: Do **not** store `CF-Connecting-IP` in D1/SQLite tables or long-term logs. (Cloudflare edge rate-limiting handles abuse transiently without storing home IP histories.)
* **No Secrets in Logs**: Never log `WORKER_GATE_SECRET`, `X-Tray-Auth` HMAC values, `Cf-Access-Jwt-Assertion` tokens, or raw cookies.

### 3.2 Operational Metadata Stored by the Backend

#### Table 1: `devices` (1 row per physical Pebble slot `(room_hex, role)`)
`room_hex` is an opaque 32-char lowercase hex hash derived on-device via `HKDF-SHA256(master_key, "MarbleTray-v1-Salt", "marble-tray-v1-room-id")`.

| Column | Type | Source | Purpose |
| :--- | :--- | :--- | :--- |
| `room_hex` | `TEXT NOT NULL` | `X-Tray-Mux-Room` / `0x10` subscribe | Opaque 128-bit room ID (PK part 1) |
| `role` | `TEXT NOT NULL` | `X-Tray-Mux-Role` (`'A'` or `'B'`) | Which side of the pair (PK part 2) |
| `label` | `TEXT DEFAULT ''` | Owner-edited in `/admin` | Human note, e.g. `"Pair #01 — Friend Gift (Unit A)"` |
| `ota_channel` | `TEXT DEFAULT 'stable'` | Owner-edited in `/admin` | `'canary'` or `'stable'` (or `'paused'`) |
| `online` | `INTEGER DEFAULT 0` | WebSocket open/close | Live connection state (`0` or `1`) |
| `fw_version` | `TEXT DEFAULT ''` | `X-Tray-FW` header | Currently running firmware semver (e.g. `"4.2.0"`) |
| `rssi_dbm` | `INTEGER` | `X-Tray-RSSI` header | Wi-Fi signal strength in `dBm` (e.g. `-58`) |
| `uptime_sec` | `INTEGER` | `X-Tray-Uptime` header | Seconds since last ESP32 boot (spots reboot loops) |
| `reconnect_count` | `INTEGER DEFAULT 0` | Incremented on `/v2/mux` connect | Detects flaky Wi-Fi or unstable firmware |
| `sync_event_count` | `INTEGER DEFAULT 0` | Incremented on opaque `0x11` relay | Usage health metric without decrypting state |
| `first_seen_utc` | `INTEGER NOT NULL` | Server UTC epoch | When unit first came online |
| `last_seen_utc` | `INTEGER NOT NULL` | Server UTC epoch | Updated on connect, disconnect, and OTA check |

*(Note: A single physical Pebble paired with N friends has N rooms on its single `/v2/mux` socket; its primary room arrives in `X-Tray-Mux-Room` and extra rooms arrive via opcode `0x10`. Record `fw_version`, `rssi_dbm`, `uptime_sec` on connect and during `/v2/ota/manifest` checks.)*

#### Table 2: `releases` (Owner-uploaded firmware builds)
| Column | Type | Purpose |
| :--- | :--- | :--- |
| `version` | `TEXT PRIMARY KEY` | Semver `MAJOR.MINOR.PATCH` (e.g. `"4.3.0"`) |
| `channel` | `TEXT NOT NULL` | `'canary'` or `'stable'` |
| `sha256` | `TEXT NOT NULL` | 64 lowercase hex — **computed server-side on upload** |
| `size` | `INTEGER NOT NULL` | Exact byte length (`4096..1900000`) — **computed server-side** |
| `force` | `INTEGER DEFAULT 0` | `1` only for deliberate emergency rollback/pin |
| `notes` | `TEXT DEFAULT ''` | Owner changelog notes |
| `blob_key` | `TEXT NOT NULL` | Storage key for raw `pebbles_v4_app.bin` bytes |
| `created_utc` | `INTEGER NOT NULL` | Upload timestamp |

#### Table 3: `admin_audit_log`
Records every owner mutation (`label_updated`, `channel_changed`, `release_uploaded`, `release_promoted`, `ota_push_triggered`, `release_deleted`) with `timestamp_utc`, `actor_email` (from verified Access JWT), `action`, and `target`.

---

## 4. Immutable Firmware Wire Contract (`v4.2.0`)

The deployed ESP32-C3 firmware speaks this **exact** protocol. Do not alter header names, canonical strings, opcode bytes, or JSON keys.

### 4.1 Edge Gate Authentication (`X-Tray-Auth`)
Used on `/v2/mux`, `/v1/room/:roomId`, `/v2/ota/manifest`, and `/v2/ota/download`:

1. `gate_key = SHA-256(UTF8(trim(WORKER_GATE_SECRET)))` *(32 raw bytes)*
2. `canonical = "MT1-GATE|" + room_hex + "|" + role + "|" + unix_ts`
   * `room_hex` MUST match `/^[0-9a-f]{32}$/`.
   * `role` MUST be `"A"` or `"B"`.
   * `unix_ts` MUST be an integer UTC epoch within `±120 seconds` of server time.
3. Verify using constant-time `crypto.subtle.verify("HMAC", hmacKey, sigBytes, canonicalBytes)`:
   * **HTTP headers**: `X-Tray-Timestamp: <unix_ts>`, `X-Tray-Auth: <64 lowercase hex chars>`
   * **Binary `0x10` frame**: `ts_be32` (4-byte big-endian unsigned int) + `hmac` (32 raw bytes)
4. Return bare `401 Unauthorized` on any failure (no error detail revealing whether timestamp, room, or signature failed).

### 4.2 Multiplexed WebSocket (`GET /v2/mux`)
* **Upgrade Request Headers**:
  * `Upgrade: websocket`
  * `X-Tray-Mux-Room`: 32 lowercase hex chars
  * `X-Tray-Mux-Role`: `A` or `B`
  * `X-Tray-Timestamp`: UTC epoch seconds
  * `X-Tray-Auth`: 64 lowercase hex HMAC
  * `X-Tray-FW`: e.g. `4.2.0`
  * `X-Tray-RSSI`: e.g. `-58`
  * `X-Tray-Uptime`: seconds since boot (e.g. `86420`)
* **Binary Opcodes**:
  | Opcode | Direction | Exact Frame Layout | Rules |
  | :---: | :---: | :--- | :--- |
  | `0x10` | Device → Server | `[0x10 \| role(1B) \| room_raw(16B) \| ts_be32(4B) \| hmac(32B)]` (`54 B`) | Verify edge HMAC; attach room's `TrayRoomDO` (max `12` rooms per socket) |
  | `0x11` | Bidirectional | `[0x11 \| room_raw(16B) \| encrypted_frame(44B)]` (`61 B`) | Validate `encrypted_frame[0] == 0x01` and `encrypted_frame[1] == bound.role`; relay to `TrayRoomDO`; increment `sync_event_count` |
  | `0x12` | Server → Device | `[0x12 \| room_raw(16B) \| peer_role(1B) \| online(1B)]` (`19 B`) | Sent on peer join/leave (`online` = `0x01` or `0x00`) |
  | `0x13` | Server → Device | `[0x13]` (`1 B` broadcast) or `[0x13 \| room_raw(16B)]` (`17 B` targeted) | **Instant OTA trigger**: wakes connected Pebble(s) to immediately poll `GET /v2/ota/manifest` |

### 4.3 REST & Direct-WS Fallback (`GET` / `PUT` `/v1/room/:roomId?role=A|B`)
* Authenticate via `X-Tray-Timestamp` + `X-Tray-Auth` against `:roomId` and `role`.
* `Upgrade: websocket`: direct room socket (44-byte `0x01` state frames, 3-byte `0x02` presence frames).
* `PUT`: body MUST be exact 44-byte `0x01` frame with byte 1 matching `role`; stores `state_<role>` and fans out to peer sockets → `204 No Content`.
* `GET`: returns cached 44-byte `state_<peerRole>` as `200 application/octet-stream` with `Cache-Control: no-store` and `X-Peer-Online: 1|0` (or `204 No Content` if none).

### 4.4 Remote HTTPS OTA Endpoints (`/v2/ota/manifest` & `/v2/ota/download`)

#### Step 1: Manifest Poll (`GET /v2/ota/manifest?room=<room_hex>&role=<A|B>&fw=<FW_VERSION>`)
* **Headers**: `X-Tray-Timestamp`, `X-Tray-Auth`, `X-Tray-FW`, `X-Tray-RSSI`.
* **Auth**: Verify `X-Tray-Auth` using the `room` and `role` query parameters.
* **Side Effect**: Update `last_seen_utc`, `fw_version`, and `rssi_dbm` in `devices`.
* **Lookup**: Look up device's `ota_channel` (default `'stable'`). Find latest release for that channel.
  * If no release exists, or `release.version == fw`, or (`release.version < fw` and `!release.force`), return **`204 No Content`**.
  * Otherwise return **`200 OK` (`application/json`, `Cache-Control: no-store`)**:
    ```json
    {
      "version": "4.3.0",
      "url": "/v2/ota/download?ver=4.3.0&room=<room_hex>&role=<A|B>",
      "sha256": "ddd76a7f331769de529bab38626b464353f9c6b6f7cb2a78fb51f51e9c173806",
      "size": 1119248,
      "force": false
    }
    ```
  * **IMPORTANT Implementation Detail (Verified in `ota_updater.cpp`)**: On the follow-up binary download, the ESP32 sends `X-Tray-Timestamp`, `X-Tray-Auth`, and `X-Tray-FW` headers (signed with `room_hex` and `role`), **not** `X-Tray-Mux-Room`/`Role` headers. Therefore `/v2/ota/manifest` **MUST include `&room=<room_hex>&role=<A|B>` in the returned relative `url`** so `/v2/ota/download` can verify `X-Tray-Auth` identically!
  * **Client-Side Hard Checks** (the firmware rejects any manifest violating these):
    * `url` MUST start with `/` (single slash, not `//`) or `https://pebble.sparksnstrokes.com/...` — **no redirects, no external hosts**.
    * `sha256` MUST be 64 hex chars matching the streamed bytes (`mbedtls_md` SHA-256).
    * `4096 <= size <= 1900000`.

#### Step 2: Binary Stream (`GET /v2/ota/download?ver=<semver>&room=<room_hex>&role=<A|B>`)
* **Auth**: Verify `X-Tray-Timestamp` + `X-Tray-Auth` against `room` and `role`.
* **Response**: `200 OK`, `Content-Type: application/octet-stream`, `Cache-Control: no-store`, and exact `Content-Length` equal to `release.size`.
* **Binary Validation Rule**: Only accept **`pebbles_v4_app.bin`** (app partition image, starts with ESP-IDF image magic byte `0xE9`, size `~1.0–1.5 MB`). **NEVER** serve `pebbles_v4_merged.bin` (which starts with the bootloader for `0x0` USB flashing and would fail/brick OTA). The ESP32-C3 bootloader keeps `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y` and automatically rolls back if the new image fails to reconnect & verify TLS+HMAC within `180 s`.

---

## 5. Security Architecture & How to NEVER Expose This

> **Core Principle**: Subdomains with HTTPS certificates appear automatically in public Certificate Transparency (CT) logs. Treat `pebble.sparksnstrokes.com` as **discoverable by scanners**, and ensure that **even someone who knows the exact URL `/admin` sees nothing and cannot reach a single admin endpoint**.

### 5.1 Zero Public Footprint (Main Website Isolation)
1. **Zero References on `sparksnstrokes.com`**:
   * Never link to `pebble.sparksnstrokes.com` from `sparksnstrokes.com` (not in navbars, footers, HTML comments, `sitemap.xml`, `robots.txt`, CSP headers, or client-side JS bundles).
   * Do not build the Pebble admin UI inside the public `sparksnstrokes.com` frontend bundle — keep it in its own Worker/build so public source maps or JS chunks never contain `/api/admin/*` paths or schema details.
2. **Silent Root & Unknown Paths on `pebble.sparksnstrokes.com`**:
   * `GET /`, `GET /robots.txt`, and any non-matching route MUST return a bare `404 Not Found` (`Content-Type: text/plain`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: no-store`).
   * Never serve a custom login page or redirect `/` → `/admin`.
3. **Disable `*.workers.dev` Immediately**:
   * Set `workers_dev = false` in `wrangler.toml` as soon as `pebble.sparksnstrokes.com` is bound. Leaving `*.workers.dev` enabled creates a backdoor that bypasses domain-scoped Cloudflare Zero Trust Access and WAF rules!

### 5.2 Defense-in-Depth Lock on `/admin` & `/api/admin/*` (Two Independent Gates)
Never rely on a single layer. Enforce **both**:

1. **Gate 1 — Cloudflare Zero Trust Access (Edge Identity Gate)**:
   * Create a **Self-Hosted Application** in Cloudflare Zero Trust (`Free` up to 50 users) covering:
     * `pebble.sparksnstrokes.com/admin` and `pebble.sparksnstrokes.com/admin/*`
     * `pebble.sparksnstrokes.com/api/admin/*`
   * **Policy**: `Action: Allow` → `Include: Emails = [owner's exact email]` (backed by Google SSO or One-Time PIN + MFA). No catch-all domain rules, no bypass rules.
   * **Verify Scope**: Confirm Zero Trust Access does **NOT** match `/v2/*`, `/v1/*`, or `/healthz` (so Pebbles never get redirected to an Access login page).
2. **Gate 2 — In-Worker Cryptographic JWT Verification (Fail-Closed)**:
   * Every handler under `/admin*` and `/api/admin/*` MUST verify the `Cf-Access-Jwt-Assertion` header (or `CF_Authorization` cookie) **inside the Worker** before executing any logic:
     * Fetch & cache public JWKS from `https://${env.CF_ACCESS_TEAM_DOMAIN}/cdn-cgi/access/certs`.
     * Cryptographically verify RS256 signature, `exp` / `nbf` timestamps, `aud === env.CF_ACCESS_AUD`, and `email.toLowerCase() === env.OWNER_EMAIL.toLowerCase()`.
     * If `CF_ACCESS_AUD`, `CF_ACCESS_TEAM_DOMAIN`, or `OWNER_EMAIL` is unset, or verification fails, **fail closed** with `403 Forbidden` (never fall back to unauthenticated access in production).
3. **CSRF & Browser Hardening on `/admin*` and `/api/admin/*`**:
   * Require `Sec-Fetch-Site: same-origin` (and matching `Origin: https://pebble.sparksnstrokes.com`) on all `POST`/`PUT`/`PATCH`/`DELETE` `/api/admin/*` endpoints.
   * **Zero static secrets in frontend JS / `localStorage`**: browser auth relies exclusively on the HttpOnly Cloudflare Access session cookie verified server-side.
   * **No CORS headers**: never emit `Access-Control-Allow-Origin` on any admin endpoint.
   * **Strict Security Headers** on `/admin*`:
     * `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`
     * `X-Frame-Options: DENY`
     * `X-Content-Type-Options: nosniff`
     * `Referrer-Policy: no-referrer`
     * `Cache-Control: no-store`
     * `X-Robots-Tag: noindex, nofollow`
     * `Strict-Transport-Security: max-age=31536000; includeSubDomains`

### 5.3 Device Plane & OTA Supply-Chain Hardening
* **Rate Limiting**: Configure Cloudflare WAF Rate Limiting rules on `/v2/mux`, `/v1/room/*`, and `/v2/ota/*` (e.g., burst limits per IP) so credential-stuffing or flood traffic is dropped at the edge.
* **OTA Upload Validation (`/api/admin/releases`)**:
  * Verify `Content-Length` is `4096..1900000` bytes.
  * Verify byte `0` of the uploaded binary is `0xE9` (ESP-IDF app image magic byte) and reject obviously wrong files (HTML, ZIP, or `pebbles_v4_merged.bin` if bootloader partition pattern is detected — e.g., check that `0x8000` does not contain the ESP32 partition table magic `0xAA 0x50`, which is present in merged `0x0` images and absent in app-only images!).
  * Compute `sha256` and `size` **exclusively on the server** from the uploaded bytes.
  * Require explicit confirmation (and canary-first workflow) before promoting a release to `'stable'` or broadcasting opcode `0x13`.
* **Secret Hygiene**:
  * Store `WORKER_GATE_SECRET`, `CF_ACCESS_AUD`, `CF_ACCESS_TEAM_DOMAIN`, and `OWNER_EMAIL` ONLY via `npx wrangler secret put ...`.
  * Never commit secrets to git, `.env`, or `wrangler.toml`.

---

## 6. Owner Admin Dashboard Scope (`/admin`)

Keep the owner UI clean, fast, and focused on operational control:
1. **Fleet Overview & Pairing Table**:
   * List all devices grouped by `room_hex` (showing `Role A` & `Role B` side-by-side), with live `Online/Offline` badge, owner-editable `label`, `ota_channel` selector (`canary` / `stable` / `paused`), `fw_version`, `rssi_dbm` (color-coded signal health), `uptime_sec`, `reconnect_count`, `sync_event_count`, and `last_seen_utc`.
   * Quick filter/search by label, channel, or online status.
2. **Firmware Releases & OTA Rollout Panel**:
   * Upload `pebbles_v4_app.bin` with `version` (semver), `channel` (`canary` default), `notes`, and optional `force` checkbox (with warning banner).
   * Server displays computed `sha256` and `size` upon upload.
   * Actions: **Promote Canary → Stable**, **Push Instant OTA Check (`0x13`)** to a single `room_hex` (canary test) or channel, and **Delete / Rollback**.
3. **Audit Log Tab**: Read-only table of recent `admin_audit_log` events.

---

## 7. Pre-Launch Verification Checklist (Must All Pass)

Before declaring `pebble.sparksnstrokes.com` production-ready, the implementing agent must verify every item below:

- [ ] `curl -i https://pebble.sparksnstrokes.com/` → `404 Not Found` (bare text, `X-Robots-Tag: noindex, nofollow`, zero branding/links).
- [ ] `curl -i https://pebble.sparksnstrokes.com/healthz` → `200 ok`.
- [ ] `curl -i https://pebble.sparksnstrokes.com/admin` (unauthenticated) → intercepted by Cloudflare Zero Trust Access (not `200`), **and** direct call without valid `Cf-Access-Jwt-Assertion` fails closed with `403`.
- [ ] `curl -i https://pebble.sparksnstrokes.com/api/admin/devices` (unauthenticated) → rejected (`302` Access login or `403`), zero data leaked.
- [ ] `*.workers.dev` URL is disabled (`workers_dev = false`) and unreachable.
- [ ] `curl -i https://pebble.sparksnstrokes.com/v2/ota/manifest?room=00000000000000000000000000000000&role=A&fw=4.2.0` (no/bad `X-Tray-Auth`) → `401 Unauthorized` (and **not** redirected to Cloudflare Access!).
- [ ] Valid HMAC-signed `GET /v2/ota/manifest` returns `204` when up-to-date and `200` JSON containing relative `url` with `&room=...&role=...` when an update is staged; `GET /v2/ota/download` returns `200` with exact `Content-Length` and zero redirects.
- [ ] Uploading a `pebbles_v4_merged.bin` (with partition table `0xAA 0x50` at offset `0x8000`) is **rejected** by `/api/admin/releases`, while `pebbles_v4_app.bin` succeeds with server-computed `sha256`.
- [ ] Search across the entire `sparksnstrokes.com` main website repo & built bundle confirms **zero occurrences** of `pebble.sparksnstrokes.com`, `/api/admin`, or `WORKER_GATE_SECRET`.
- [ ] Live ESP32-C3 Pebble (`v4.2.0`) connects over `wss://pebble.sparksnstrokes.com/v2/mux`, appears online in `/admin` with real `fw_version`, `rssi_dbm`, and `uptime_sec`, relays an E2EE state frame without server decryption, and upgrades cleanly via canary `0x13` OTA push.
