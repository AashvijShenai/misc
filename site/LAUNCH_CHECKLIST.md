# Sparks & Strokes (`sparksnstrokes.com`) — Master Launch, Security & Operations Checklist

> **Current Status:** Accountant confirmed you can start without Business Registration / GSTIN initially. Domain **`sparksnstrokes.com`** is registered — ready to execute **Gate 1** below! *(Revisit Gate 0 with your accountant as order volume grows.)*
>
> **Companion Docs:**
> * Technical deploy commands: [`DEPLOY.md`](./DEPLOY.md)
> * Manual product catalog schema: [`data/CATALOG_SCHEMA.md`](./data/CATALOG_SCHEMA.md)
> * Automated security & commerce tests: [`scripts/test_worker.mjs`](./scripts/test_worker.mjs)

---

## Architecture Quick Reference (Why It Is Built This Way)

* **Static Pages + Tiny Edge Worker (Cloudflare Free):** Public pages, CSS, JS, and `.webp` images are read-only static files served directly from Cloudflare's edge (`₹0` unlimited bandwidth, zero origin server/VPS/WordPress to patch or root). Only `/api/*` and `/p/*` execute Worker code.
* **Zero Runtime Dependencies:** `site/worker/*.js` uses native Web Crypto + Fetch + D1 with **zero third-party runtime npm packages** (`wrangler` is dev-only). You can audit every backend file yourself in 15 minutes.
* **Zero Customer Logins:** Guest checkout only. No passwords, no session cookies, no password-reset phishing, and zero card/UPI credentials ever touching Sparks & Strokes (Razorpay handles 100% of payment capture and PCI-DSS scope).
* **No Public `/admin` Page:** No admin login URL to brute-force. Inspect orders via authenticated `wrangler d1 execute --remote` from your own laptop plus instant Resend email alerts in your 2FA-protected inbox.
* **Private Studio Data Stays Off the Web:** Never place `.stl`, `.3mf`, CAD `.py` scripts, COGS, supplier lists, or `tools/showcase/catalog_data.json` inside `site/`.

---

## Gate 0 — Business Registration & GSTIN *(Deferred per Accountant — Revisit as Volume Grows)*

* [ ] Finalize legal entity structure (e.g., Sole Proprietorship trading as **Sparks & Strokes**) and official trade name when scaling.
* [ ] Complete **GSTIN** registration *(required under CGST Section 24(i) before shipping physical goods across state lines from your own website)*.
* [ ] Confirm with CA the exact **HSN / SAC codes** and GST rates for:
  * 3D-printed lighting / lamps (e.g., Chapter 9405 vs Chapter 39)
  * Decorative desk & botanical pieces / VanaShila planters
  * Hands-on craft workshops (service SAC code & GST applicability)
* [ ] Confirm GST invoicing & filing workflow with CA (QRMP vs monthly filing, B2C invoice format, Input Tax Credit on filament/packaging/shipping/ads, and Razorpay settlement reconciliation).
* [ ] Open or designate a dedicated **bank account** matching the registered legal entity/proprietor name for Razorpay payouts.
* [ ] Confirm the exact **registered operating address** to display on `/policies#contact` (required by Razorpay KYC).

---

## Gate 1 — Domain, Email & Storefront Config (`site/config.json`)

* [x] Register **`.com` domain** (`sparksnstrokes.com`) on **Cloudflare Registrar**.
* [ ] Enable **Cloudflare Email Routing** (`₹0/mo`): route `hello@sparksnstrokes.com` and `orders@sparksnstrokes.com` → your personal Gmail.
* [ ] Verify `sparksnstrokes.com` on **Resend** (`₹0/mo` up to 3,000 emails/mo, 100/day) and confirm SPF/DKIM DNS records pass.
* [x] Update [`config.json`](./config.json) with `Sparks & Strokes`, `sparksnstrokes.com`, `hello@sparksnstrokes.com`, and `checkoutMode: "inquiry"` (keeping phone/street address hidden off `/policies` until Razorpay KYC).
* [ ] Before applying for Razorpay Live KYC, add operating contact details required by Razorpay (phone/address) and review `/policies`.

---

## Gate 2 — Cybersecurity, Anti-Bot & Anti-Agent Hardening

### A. Account & Secret Hygiene (Your Side)
* [ ] Enable **TOTP authenticator app or hardware-key 2FA** (avoid SMS-only where possible) on:
  * [ ] Cloudflare
  * [ ] Razorpay
  * [ ] Resend
  * [ ] GitHub
  * [ ] Primary Gmail receiving routed `hello@` / `orders@` emails
* [ ] **Never paste live secrets** (`RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `TURNSTILE_SECRET_KEY`, `RESEND_API_KEY`, Cloudflare API tokens) into AI chats, issues, or Git.
* [ ] Upload production secrets **yourself** from your own terminal using `npx wrangler secret put <NAME>`.
* [ ] Verify `.dev.vars` remains gitignored (`git status` never shows `.dev.vars`).

### B. Cloudflare Edge & Anti-Scraping Controls (`₹0/mo` Free Tier)
* [ ] **SSL/TLS → Overview:** Set mode to **Full (Strict)** and enable **Always Use HTTPS**.
* [ ] **DNS → Settings:** Verify **DNSSEC** is enabled.
* [ ] **Security → Bots:** Turn ON **Bot Fight Mode** and **Block AI Scrapers and Crawlers** (stops mass automated crawlers/AI scrapers; remember public product photos/prices remain viewable by humans, so keep CAD/STL/COGS strictly private).
* [ ] **Security → WAF → Managed Rules:** Ensure Cloudflare Free Managed Ruleset is active.
* [ ] **Security → WAF → Rate Limiting Rules:** Create a rule targeting `POST` requests where URI Path starts with `/api/` → block after **5 requests per 10 seconds per IP**.
* [ ] **Turnstile:** Create a Managed Turnstile widget for your `.com` domain, add `turnstileSiteKey` to `config.json`, and set `TURNSTILE_SECRET_KEY` via `wrangler secret put`. *(Production Worker fails closed if `TURNSTILE_SECRET_KEY` is missing.)*

### C. Codebase & AI-Agent Safety Discipline
* [ ] Keep `site/worker/` dependency-free (zero runtime npm packages) and lock `package-lock.json`.
* [ ] Before every deploy, inspect `git diff` across `site/` and run `npm test` (`scripts/test_worker.mjs`) to verify all security invariants still pass:
  * Strict CSP (`default-src 'self'`), `X-Frame-Options: DENY`, `nosniff`, HSTS
  * Server-side authoritative pricing (client-sent prices ignored)
  * Constant-time Web Crypto HMAC-SHA256 verification (checkout + idempotent webhook)
  * Unpaid orders never decrement `weeklySlotLimit` (prevents inventory-hoarding bots)
  * `https://`-only public reference URLs (blocks `javascript:`, `http://`, `localhost`/private IPs)
  * 16 KB streaming JSON body ceiling + honeypot + parameterized D1 SQL
* [ ] **Prompt-injection defense:** Never connect raw customer inquiry text/emails directly into an autonomous AI agent that has email, shell, or payment tools. Read customer emails directly as a human in Gmail.
* [ ] Keep file uploads disabled on public forms (text brief + `https://` links only).

---

## Gate 3 — Customer Data Privacy & Zero-Login Hygiene (India DPDP Mindful)

* [ ] **Keep guest checkout only** — do not add user accounts or passwords unless there is an unmistakable future need.
* [ ] **Data minimization:** Collect only Name, Email, Phone, Shipping Address, and optional project/workshop notes. Never request sensitive IDs or unneeded profile info.
* [ ] **Strict purpose limitation:**
  * Use buyer contact details **only** for order confirmation, dispatch tracking, support, or replying to the specific custom/workshop inquiry they submitted.
  * Never enroll checkout customers into promotional email/WhatsApp broadcasts without a separate explicit opt-in.
* [ ] **No casual PII sharing:** Never paste customer emails, phone numbers, or addresses into public AI chats or unvetted third-party tools.
* [ ] **30-day cleanup of abandoned unpaid rows:** Periodically purge stale unpaid `status = 'created'` rows in D1 (command in Operations section below).
* [ ] **Deletion requests:** Honor deletion requests sent to `hello@sparksnstrokes.com` for inquiries and non-statutory contact records (retaining only paid tax/GST invoices required under Indian tax law).
* [ ] **Analytics:** Enable **Cloudflare Web Analytics** (free, cookie-less, zero tracking banners). Only add ad conversion pixels later via **Cloudflare Zaraz** when you actively start paid ads, and update `/policies#privacy` beforehand.

---

## Gate 4 — End-to-End Flow Verification & Razorpay Activation

* [ ] Create production D1 database (`npx wrangler d1 create storefront-db`), put real `database_id` into [`wrangler.jsonc`](./wrangler.jsonc), and apply **both** migrations remotely:
  * `0001_init.sql` (orders, order_items, inquiries)
  * `0002_workshop_inquiries.sql` (workshop inquiry type)
* [ ] Deploy to Cloudflare Workers (`npm run deploy`) and attach `sparksnstrokes.com` + `www.sparksnstrokes.com` as Custom Domains.
* [ ] Run live smoke check against your domain:
  * [ ] Verify `curl -I https://sparksnstrokes.com/` shows `content-security-policy`, `x-frame-options: DENY`, `x-content-type-options: nosniff`, `strict-transport-security`.
  * [ ] Submit 1 test custom inquiry & 1 test workshop inquiry → confirm Turnstile passes, row lands in remote D1, and Resend alert arrives cleanly in Gmail (then delete test rows).
* [ ] **Razorpay Test Mode Full Dry Run:**
  * [ ] Configure `RAZORPAY_KEY_ID` (`rzp_test_*`), `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` in Cloudflare Secrets + add test webhook `https://sparksnstrokes.com/api/razorpay-webhook` (`payment.captured`, `payment.failed`).
  * [ ] Temporarily add 1 test SKU, complete a real browser checkout in Razorpay Test Mode, verify:
    1. Order created with authoritative server-side price + shipping.
    2. Payment verified via `/api/verify-payment` AND webhook `/api/razorpay-webhook` is idempotent (only 1 confirmation email sent to buyer + 1 alert to you).
    3. Order status flips cleanly to `paid` in remote D1.
* [ ] **Razorpay Live KYC & Switch-Over:**
  * [ ] Submit KYC with PAN, Aadhaar, bank account, and live `https://sparksnstrokes.com` URL (with `/policies` complete and real products/prices visible).
  * [ ] Once approved, swap Worker secrets to Live Razorpay keys + Live Webhook secret, confirm `"checkoutMode": "razorpay"`, and run a real small-value live UPI verification order (then refund it from Razorpay Dashboard).

---

## Gate 5 — Catalog, Workshops & Customer Experience Launch

### A. Initial Collection Rollout (Manual, Real Photos Only)
* [ ] Start focused with **2–4 physically printed hero pieces** (never list unprinted prototypes or CAD-only renders).
* [ ] Shoot real daylight + lit-evening photos (for lamps) and process every image via [`scripts/prep_image.py`](./scripts/prep_image.py) to convert to `.webp` and **strip EXIF/GPS phone metadata**.
* [ ] Add entries manually to [`data/catalog.json`](./data/catalog.json) following [`data/CATALOG_SCHEMA.md`](./data/CATALOG_SCHEMA.md).
* [ ] Set a conservative **`weeklySlotLimit`** per item based on realistic Bambu Lab A1 print hours so an unexpected spike in orders never causes missed dispatch dates.

### B. Workshops Rollout (Start Narrow, Swap to Real Photos)
* [ ] Keep workshops on **Register Interest / Private Group** mode until your first Bengaluru weekend date, venue, and per-person pricing (`₹3,000 – ₹15,000` range) are locked.
* [ ] Launch with **1–2 workshops first** (e.g., *Channapatna Wooden Toy Painting*, *Heritage Lamp Patina & Assembly*, or *Terrariums & VanaShila Living Ruins*) before stocking supplies for all 7 simultaneously.
* [ ] For *Heritage Lamp Patina*, pre-print & matte-prime/prep blanks the night before so acrylics don't bleed along layer lines.
* [ ] During your first real cohort or test run, capture authentic studio photos and replace the generated placeholders in `site/public/assets/workshops/*.webp`.

### C. Fulfillment & Customer Delight Loop
* [ ] **Prepaid-only (UPI / Cards / Netbanking):** Keep Cash-on-Delivery disabled to prevent 20–35% Indian COD RTO losses on made-to-order pieces.
* [ ] **Honest dispatch SLA:** Promise `4–7 business days` and aim to ship on day 3–4.
* [ ] **Packaging standard:** Partitioned 3-ply carton + protective EPE/cushioning + printed **A6 care card** (`<50 °C` indoor PLA care + brand story) + recessed Maker's Mark.
* [ ] **One human touchpoint:** Email the buyer a brief personal dispatch note + courier tracking link when their parcel ships (prevents support anxiety and earns repeat orders).
* [ ] **No-drama transit damage replacement:** Honor the 48-hour unboxing-clip policy promptly — re-print and ship replacements fast to build word-of-mouth trust.

---

## Safe Operations Commands (No `/admin` Panel Needed)

Run these from `site/` on your authenticated machine (`--remote` for live production D1):

```bash
# 1. Inspect recent paid orders waiting to be printed / shipped
npx wrangler d1 execute storefront-db --remote --command \
  "SELECT id, status, total_paise/100 AS total_inr, customer_name, customer_phone, created_at FROM orders WHERE status = 'paid' ORDER BY created_at ASC;"

# 2. View full item & shipping details for a specific order
npx wrangler d1 execute storefront-db --remote --command \
  "SELECT id, items_json, shipping_address_json, notes FROM orders WHERE id = 'ORD-XXXXXX-XXXXXXXX';"

# 3. Mark an order fulfilled after dispatch
npx wrangler d1 execute storefront-db --remote --command \
  "UPDATE orders SET status = 'fulfilled' WHERE id = 'ORD-XXXXXX-XXXXXXXX' AND status = 'paid';"

# 4. View recent custom, bulk & workshop inquiries
npx wrangler d1 execute storefront-db --remote --command \
  "SELECT id, type, item_slug, name, email, quantity_tier, budget_range, brief, created_at FROM inquiries ORDER BY created_at DESC LIMIT 25;"

# 5. Monthly privacy hygiene: purge abandoned unpaid orders older than 30 days
npx wrangler d1 execute storefront-db --remote --command \
  "DELETE FROM orders WHERE status IN ('created', 'failed') AND created_at < strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '-30 days');"
```
