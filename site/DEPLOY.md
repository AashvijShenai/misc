# Deployment & Security Runbook (Cloudflare + `.com` + Razorpay)

Everything in `site/` runs on **Cloudflare Free** (₹0/month hosting, SSL, DDoS, WAF, Turnstile, D1 database, Email Routing) + **Razorpay** (₹0/month fixed; ~2% + GST only on paid orders). Your only upfront fixed cost is a `.com` domain (~$11.17/yr via Cloudflare Registrar).

---

## 1. Local Development

```bash
cd site
npm install
cp .dev.vars.example .dev.vars
npm run db:migrate:local
npm run dev
```

Open `http://127.0.0.1:8787`.

> To test inquiry submission locally without live Cloudflare Turnstile keys, add `ENVIRONMENT=development` to `site/.dev.vars`.

---

## 2. Configure Your Brand & Domain (`site/config.json`)

Before deploying or applying for Razorpay KYC, update `site/config.json`:
* `brandName`, `tagline`, `domain` (your chosen `.com`)
* `contact.email` (e.g. `hello@yourdomain.com`), `contact.phoneDisplay`, `contact.legalEntity`, `contact.registeredAddress`, `contact.gstin` (once issued)
* `shipping.flatRateInr` and `shipping.freeAboveInr`
* `checkoutMode`: set to `"inquiry"` while Razorpay KYC is pending, then switch to `"razorpay"` once live keys are issued.

---

## 3. Domain & Email Setup on Cloudflare (~₹950/yr)

1. Create a free account at `dash.cloudflare.com`.
2. Go to **Domain Registration → Register Domains** and purchase your `.com` domain at wholesale cost (~$11.17/yr; includes free WHOIS privacy & DNSSEC).
3. Set up free business email forwarding:
   * Go to **Email → Email Routing → Enable**.
   * Route `hello@yourdomain.com` (and `orders@yourdomain.com`) → your personal Gmail.

---

## 4. Create Cloudflare D1 Database & Turnstile Widget (₹0/mo)

```bash
cd site
npx wrangler login
npx wrangler d1 create storefront-db
```

1. Copy the returned `database_id` into `site/wrangler.jsonc`.
2. Apply the SQL schema to production D1:
   ```bash
   npm run db:migrate:remote
   ```
3. In Cloudflare Dashboard → **Turnstile → Add Widget**:
   * Add your `.com` domain (Widget Mode: **Managed**).
   * Paste the **Site Key** into `site/config.json` (`"turnstileSiteKey"`).
   * Store the **Secret Key** securely as a Worker secret:
     ```bash
     npx wrangler secret put TURNSTILE_SECRET_KEY
     ```

---

## 5. Set Up Transactional Email Alerts via Resend (₹0/mo up to 3,000/mo)

1. Sign up at `resend.com` (Free tier: 3,000 emails/mo, 100/day).
2. Add your `.com` domain under **Domains** (Resend auto-adds SPF/DKIM records to Cloudflare).
3. Create an API key and store secrets in Cloudflare:
   ```bash
   npx wrangler secret put RESEND_API_KEY
   npx wrangler secret put ALERT_EMAIL_FROM   # e.g. Studio <orders@yourdomain.com>
   npx wrangler secret put ALERT_EMAIL_TO     # your personal inbox
   ```

---

## 6. Deploy Your Storefront

```bash
cd site
npm run deploy
```

Attach your custom `.com` domain in Cloudflare Dashboard → **Workers & Pages → `studio-storefront` → Settings → Domains & Routes → Add Custom Domain** (`yourdomain.com` and `www.yourdomain.com`).

---

## 7. Activate Cloudflare Security & Anti-Bot Rules (₹0/mo — Do This Right After Deploy!)

In Cloudflare Dashboard for your `.com` zone:
1. **Security → Bots**: Turn ON **Bot Fight Mode** (and optionally **Block AI Scrapers and Crawlers** to protect your product photos).
2. **Security → WAF → Rate limiting rules → Create rule**:
   * **Rule name:** `Limit API writes`
   * **When:** URI Path starts with `/api/` AND Request Method equals `POST`
   * **Rate:** `5 requests` per `10 seconds` per IP → Action: **Block** (10s).
3. **SSL/TLS → Overview**: Set encryption mode to **Full (Strict)** and turn ON **Always Use HTTPS**.
4. **Analytics & Logs → Web Analytics**: Enable cookie-less analytics on your domain (free).

---

## 8. Connect Razorpay Live Checkout (Option B)

1. Sign up at `razorpay.com` and complete KYC (PAN, Aadhaar, bank account, GSTIN if registered). Submit your live `.com` URL — `/policies` already contains Terms, Privacy, Shipping, Refunds, and Contact pages required for Razorpay approval.
2. Once live mode is approved:
   * Go to **Account & Settings → API Keys → Generate Live Key**.
   * Go to **Account & Settings → Webhooks → Add New Webhook**:
     * URL: `https://yourdomain.com/api/razorpay-webhook`
     * Secret: generate a strong random string
     * Active Events: `payment.captured`, `payment.failed`
3. Upload Razorpay secrets to Cloudflare (never put them in git!):
   ```bash
   npx wrangler secret put RAZORPAY_KEY_ID
   npx wrangler secret put RAZORPAY_KEY_SECRET
   npx wrangler secret put RAZORPAY_WEBHOOK_SECRET
   ```
4. Ensure `"checkoutMode": "razorpay"` in `site/config.json` and run `npm run deploy`.

---

## 9. Adding Products Manually (Whenever You're Ready)

See `site/data/CATALOG_SCHEMA.md`. In short:
1. Run `python3 site/scripts/prep_image.py photo.jpg --slug <slug> --name main` (converts to WebP and strips EXIF/GPS).
2. Add the item object to `site/data/catalog.json`.
3. Run `npm run deploy` (takes ~5 seconds).

## 10. Viewing Orders & Inquiries in D1

```bash
# View recent orders
npx wrangler d1 execute storefront-db --remote --command "SELECT id, status, total_paise/100 AS total_inr, customer_name, customer_email, created_at FROM orders ORDER BY created_at DESC LIMIT 20;"

# View recent custom & bulk inquiries
npx wrangler d1 execute storefront-db --remote --command "SELECT id, type, name, email, quantity_tier, brief, created_at FROM inquiries ORDER BY created_at DESC LIMIT 20;"
```
