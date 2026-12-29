# `pebble-relay` Deployment & Security Runbook (`pebble.sparksnstrokes.com`)

Runs entirely on **Cloudflare Free Tier (`$0/mo`)** using Workers + Hibernatable SQLite Durable Objects (`TrayRoomDO`) + D1 (`pebble-fleet-db`, including 64 KB chunked firmware storage — no R2 / credit card activation required).

Keep this Worker **strictly separate** from the public `site/` storefront:
- Never link to `pebble.sparksnstrokes.com` from `sparksnstrokes.com`.
- Never put `/admin*` or `WORKER_GATE_SECRET` inside `site/`.
- Keep `workers_dev = false` in `wrangler.toml` so nobody can bypass domain-scoped Cloudflare Access or WAF rules.

---

## 1. Local Development & Automated Tests

```bash
cd projects/pebbles/cloudflare_relay
npm install
cp .dev.vars.example .dev.vars
npm run db:migrate:local
npm run typecheck
npm run dev
```

In a second terminal, run the full verification suite against `http://127.0.0.1:8788`:

```bash
LIVE_URL=http://127.0.0.1:8788 DEV_ADMIN_EMAIL=owner@example.com DEV_GATE_SECRET=dev-only-change-me-at-least-16-chars npm test
```

---

## 2. First-Time Production Deploy (Windows PowerShell)

Inside `projects/pebbles/cloudflare_relay`:

```powershell
npm install
npx wrangler login
npx wrangler d1 create pebble-fleet-db
```

1. Copy the returned `database_id` into `wrangler.toml` (replacing `00000000-0000-0000-0000-000000000000`).
2. Apply the D1 schema remotely:
   ```powershell
   npm run db:migrate:remote
   ```
3. Upload the required Worker secrets (never commit them to git):
   ```powershell
   npx wrangler secret put WORKER_GATE_SECRET     # long random passphrase (>= 24 chars)
   npx wrangler secret put OWNER_EMAIL            # your exact Cloudflare Access email
   npx wrangler secret put CF_ACCESS_TEAM_DOMAIN  # e.g. yourteam.cloudflareaccess.com (from Step 3)
   npx wrangler secret put CF_ACCESS_AUD          # Application AUD tag (from Step 3)
   ```
4. Deploy the Worker (Cloudflare automatically provisions the proxied DNS record and Universal SSL cert for `pebble.sparksnstrokes.com`):
   ```powershell
   npm run deploy
   ```

*(Until `CF_ACCESS_TEAM_DOMAIN`, `CF_ACCESS_AUD`, and `OWNER_EMAIL` are all set, `/admin` and `/api/admin/*` fail closed with `403 Forbidden`.)*

---

## 3. Lock `/admin` Behind Cloudflare Zero Trust Access (Mandatory Gate 1)

1. Open **Cloudflare Dashboard → Zero Trust → Access → Applications → Add an application → Self-hosted**.
2. Create an app with **two** paths (or two apps):
   - `pebble.sparksnstrokes.com/admin` *(covers `/admin` and `/admin/*`)*
   - `pebble.sparksnstrokes.com/api/admin` *(covers `/api/admin/*`)*
   - **CRITICAL:** Do **NOT** cover `/v2/*`, `/v1/*`, or `/healthz` — ESP32-C3 Pebbles cannot solve Access login redirects!
3. Add **one** policy:
   - **Action:** `Allow`
   - **Include → Emails:** your exact personal email (the same value stored in `OWNER_EMAIL`), using Google SSO or One-Time PIN + MFA.
   - No catch-all domain rules, no bypass rules.
4. Copy the **Application Audience (AUD) Tag** from the app's Overview page and your team domain (`<team>.cloudflareaccess.com`), then save both via `npx wrangler secret put CF_ACCESS_AUD` and `npx wrangler secret put CF_ACCESS_TEAM_DOMAIN`.

---

## 4. Edge WAF Rate Limiting (Protects Your Shared 100k/day Free Quota)

Because Cloudflare Free Tier shares the `100,000` Worker requests/day limit across your account (including `sparksnstrokes.com`), add an edge **WAF Rate Limiting** rule so floods against `pebble.sparksnstrokes.com` are dropped *before* invoking a Worker:

In **Cloudflare Dashboard → `sparksnstrokes.com` → Security → WAF → Rate limiting rules → Create rule**:
- **Rule name:** `Limit Pebble Device Plane`
- **When:** Hostname equals `pebble.sparksnstrokes.com` **AND** URI Path starts with `/v`
- **Characteristics:** IP
- **Rate:** e.g. `30 requests` per `10 seconds` → **Block** (60s).
- **OTA Download burst (optional second rule):** Hostname equals `pebble.sparksnstrokes.com` **AND** URI Path starts with `/v2/ota/download` → `5 requests` per `10 minutes` → **Block**.

*(Note on Bot Fight Mode: test `/healthz` and `/v2/ota/manifest` with `curl` and a real ESP32-C3 once deployed. ESP32 firmware disables HTTP redirects (`HTTPC_DISABLE_FOLLOW_REDIRECTS`) and cannot solve JS challenges.)*

---

## 5. Provisioning & Revoking Pebble Pairs

By default `allow_open_registration` is **`0` (closed allowlist)** — unknown rooms get `401` with zero D1 writes.

- **Recommended (for every gifted/sold pair):**
  1. Open `https://pebble.sparksnstrokes.com/admin` → **Fleet & Pairs**.
  2. Click **Generate Passphrase** (`pb-...`) and keep it copied.
  3. On Pebble A's local Setup AP (`192.168.4.1`), paste that passphrase as the gate secret, click **Create Pair**, and paste the resulting `MT1-...` token onto Pebble B.
  4. Copy Pebble A's 32-hex `room_hex` and save `(room_hex, passphrase, label)` in **Register Pair Key** *(never paste the `MT1-...` token into `/admin`!)*.
  5. If that Pebble is ever lost, tampered with, or leaks its key, click **Revoke** — its active WebSocket is disconnected immediately and it gets `401` without affecting any other Pebble.
- **Quick desk bring-up (personal pair only):**
  1. Temporarily flip **Allow open registration** ON.
  2. Pair your desk Pebbles with the global `WORKER_GATE_SECRET` and let them connect.
  3. Click **Lock to Allowlist** on the pair card, then flip **Allow open registration** back OFF.

---

## 6. Pushing OTA Updates Safely

1. Build `pebbles_v4_app.bin` in `projects/pebbles/firmware/` (never upload `pebbles_v4_merged.bin` — the server rejects it automatically via offset `0x8000` partition magic `0xAA 0x50` and checks ESP32-C3 chip ID `0x0005`).
2. In `/admin` → **Releases & OTA**, upload `pebbles_v4_app.bin` on the **`canary`** channel first.
3. Set your desk test Pebble's channel to **`canary`** and click **Push 0x13** on that single slot.
4. Confirm it reconnects with the new `fw_version` and passes its 180s rollback guard.
5. Click **Promote → Stable** (and optionally **Push 0x13 to Stable**).

---

## 7. Future Hardware Hardening (Before Retail Scale)

Standard Arduino/PlatformIO builds leave ESP32-C3 flash readable over USB (`esptool.py read_flash`). While per-pair revocable keys + strict allowlist + E2EE protect your site and other users today, before selling commercial batches you should migrate the production build to ESP-IDF and burn **Flash Encryption (Release mode)** + **Secure Boot V2** eFuses on retail chips (**irreversible** — never burn eFuses on development boards).

---

## 8. Post-Deploy Verification Checklist

```bash
# 1. Silent root & robots.txt (expect 404 + X-Robots-Tag: noindex, nofollow)
curl -i https://pebble.sparksnstrokes.com/
curl -i https://pebble.sparksnstrokes.com/robots.txt

# 2. Health check (expect 200 ok)
curl -i https://pebble.sparksnstrokes.com/healthz

# 3. Admin plane locked (expect 302 Access redirect or 403, never 200)
curl -i https://pebble.sparksnstrokes.com/admin
curl -i https://pebble.sparksnstrokes.com/api/admin/devices

# 4. Device plane rejects missing/bad HMAC with 401 (NOT a 302 Access redirect!)
curl -i "https://pebble.sparksnstrokes.com/v2/ota/manifest?room=00000000000000000000000000000000&role=A&fw=4.2.0"

# 5. *.workers.dev disabled
curl -i https://pebble-relay.<your-subdomain>.workers.dev/healthz
```
