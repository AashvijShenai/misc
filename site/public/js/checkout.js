import { clearBag, getBag, getBagCount, removeFromBag, subscribeBag, updateBagQty } from "./cart.js";
import { escapeHtml, formatInr, loadRazorpayScript, mountTurnstile } from "./common.js";

export function initBagDrawer({ site, states, items }) {
  const root = document.getElementById("bag-root");
  const openBtn = document.getElementById("open-bag-btn");
  const countBadge = document.getElementById("bag-count");
  if (!root) return { open: () => {} };

  const catalogBySlug = new Map((items || []).map((i) => [i.slug, i]));
  let isOpen = false;
  let step = "bag"; // "bag" | "checkout" | "done"
  let donePayload = null;
  let turnstileHandle = null;

  root.innerHTML = `
    <div class="drawer-backdrop" id="bag-backdrop" data-open="false"></div>
    <aside class="drawer" id="bag-drawer" data-open="false" role="dialog" aria-modal="true" aria-labelledby="drawer-title">
      <div class="drawer-header">
        <h2 id="drawer-title" class="h3" style="margin:0;">Your Bag</h2>
        <button type="button" class="btn btn-ghost" id="close-bag-btn" aria-label="Close bag">Close &times;</button>
      </div>
      <div class="drawer-body" id="drawer-body"></div>
      <div class="drawer-footer" id="drawer-footer"></div>
    </aside>
  `;

  const backdrop = document.getElementById("bag-backdrop");
  const drawer = document.getElementById("bag-drawer");
  const closeBtn = document.getElementById("close-bag-btn");
  const bodyEl = document.getElementById("drawer-body");
  const footerEl = document.getElementById("drawer-footer");
  const titleEl = document.getElementById("drawer-title");

  function setOpen(next) {
    isOpen = next;
    backdrop.dataset.open = String(next);
    drawer.dataset.open = String(next);
    openBtn?.setAttribute("aria-expanded", String(next));
    document.body.style.overflow = next ? "hidden" : "";
    if (next) {
      if (step === "done") step = "bag";
      render();
    }
  }

  openBtn?.addEventListener("click", () => setOpen(true));
  closeBtn?.addEventListener("click", () => setOpen(false));
  backdrop?.addEventListener("click", () => setOpen(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && isOpen) setOpen(false);
  });

  function resolveBagLines() {
    const raw = getBag();
    const resolved = [];
    for (let idx = 0; idx < raw.length; idx++) {
      const entry = raw[idx];
      const product = catalogBySlug.get(entry.slug);
      if (!product) continue;
      const extraInr =
        entry.personalization && product.personalization?.enabled
          ? Number(product.personalization.extraInr) || 0
          : 0;
      const unitPriceInr = product.priceInr + extraInr;
      resolved.push({
        idx,
        entry,
        product,
        unitPriceInr,
        lineTotalInr: unitPriceInr * entry.quantity
      });
    }
    return resolved;
  }

  function computeTotals(lines) {
    const subtotalInr = lines.reduce((sum, l) => sum + l.lineTotalInr, 0);
    const flat = Number(site?.shipping?.flatRateInr) || 0;
    const freeAbove = Number(site?.shipping?.freeAboveInr) || 0;
    const shippingInr = subtotalInr === 0 ? 0 : freeAbove > 0 && subtotalInr >= freeAbove ? 0 : flat;
    return { subtotalInr, shippingInr, totalInr: subtotalInr + shippingInr };
  }

  function render() {
    const totalCount = getBagCount();
    if (countBadge) countBadge.textContent = String(totalCount);
    if (openBtn) openBtn.dataset.hasItems = String(totalCount > 0);
    if (!isOpen) return;

    const lines = resolveBagLines();
    const totals = computeTotals(lines);
    const sym = site?.currencySymbol || "₹";

    if (step === "done" && donePayload) {
      titleEl.textContent = donePayload.mode === "razorpay" ? "Order Confirmed" : "Order Request Logged";
      bodyEl.innerHTML = `
        <div class="notice notice-ok" style="margin-top:0;">
          <p class="eyebrow" style="color:inherit;margin-bottom:0.35rem;">Reference · ${escapeHtml(donePayload.orderId)}</p>
          <p style="margin:0 0 0.75rem;">
            ${
              donePayload.mode === "razorpay"
                ? "Payment verified. We have emailed your order receipt and queued your piece for production."
                : "Your order request has been recorded. We will confirm dispatch slots and share a payment link shortly."
            }
          </p>
          ${
            donePayload.paymentId
              ? `<p class="mono" style="margin:0;">Payment ID: ${escapeHtml(donePayload.paymentId)}</p>`
              : ""
          }
        </div>
        <p style="margin-top:1.25rem;color:var(--ink-secondary);font-size:0.9rem;">
          Estimated dispatch: <strong>${escapeHtml(site?.shipping?.dispatchSlaDays || "4–7 business days")}</strong>.
        </p>
      `;
      footerEl.innerHTML = `<button type="button" class="btn btn-primary btn-full" id="done-close-btn">Continue Browsing</button>`;
      document.getElementById("done-close-btn")?.addEventListener("click", () => {
        step = "bag";
        setOpen(false);
      });
      return;
    }

    if (lines.length === 0) {
      step = "bag";
      titleEl.textContent = "Your Bag";
      bodyEl.innerHTML = `
        <p style="color:var(--ink-secondary);margin-top:0;">Your bag is currently empty.</p>
        <p style="color:var(--ink-muted);font-size:0.875rem;">
          Looking for a bespoke print or corporate batch? Submit a brief through Custom &amp; Bulk.
        </p>
      `;
      footerEl.innerHTML = `<a href="/custom" class="btn btn-secondary btn-full">Custom &amp; Bulk Requests</a>`;
      return;
    }

    if (step === "bag") {
      titleEl.textContent = `Your Bag (${lines.reduce((s, l) => s + l.entry.quantity, 0)})`;
      bodyEl.innerHTML = lines
        .map(({ idx, entry, product, lineTotalInr }) => {
          const img = product.media?.[0]?.src || "";
          return `
            <div class="bag-item">
              ${
                img
                  ? `<img class="bag-thumb" src="${escapeHtml(img)}" alt="${escapeHtml(product.name)}">`
                  : `<div class="bag-thumb" aria-hidden="true"></div>`
              }
              <div>
                <div class="bag-item-top">
                  <strong>${escapeHtml(product.name)}</strong>
                  <span class="mono">${escapeHtml(formatInr(lineTotalInr, sym))}</span>
                </div>
                ${
                  entry.swatch
                    ? `<div class="field-hint">Colorway: ${escapeHtml(entry.swatch)}</div>`
                    : ""
                }
                ${
                  entry.personalization
                    ? `<div class="field-hint">Note: ${escapeHtml(entry.personalization)}</div>`
                    : ""
                }
                <div class="bag-qty-row">
                  <div class="qty-stepper" aria-label="Quantity">
                    <button type="button" data-qty-dec="${idx}" aria-label="Decrease quantity">&minus;</button>
                    <span>${entry.quantity}</span>
                    <button type="button" data-qty-inc="${idx}" aria-label="Increase quantity">+</button>
                  </div>
                  <button type="button" class="btn btn-ghost mono" data-remove="${idx}">Remove</button>
                </div>
              </div>
            </div>
          `;
        })
        .join("");

      bodyEl.querySelectorAll("[data-qty-dec]").forEach((btn) =>
        btn.addEventListener("click", () => updateBagQty(Number(btn.dataset.qtyDec), -1))
      );
      bodyEl.querySelectorAll("[data-qty-inc]").forEach((btn) =>
        btn.addEventListener("click", () => updateBagQty(Number(btn.dataset.qtyInc), 1))
      );
      bodyEl.querySelectorAll("[data-remove]").forEach((btn) =>
        btn.addEventListener("click", () => removeFromBag(Number(btn.dataset.remove)))
      );

      footerEl.innerHTML = `
        <div class="summary-row"><span>Subtotal</span><span class="mono">${escapeHtml(
          formatInr(totals.subtotalInr, sym)
        )}</span></div>
        <div class="summary-row"><span>Shipping</span><span class="mono">${
          totals.shippingInr === 0 ? "Free" : escapeHtml(formatInr(totals.shippingInr, sym))
        }</span></div>
        <div class="summary-total"><span>Total</span><span class="mono">${escapeHtml(
          formatInr(totals.totalInr, sym)
        )}</span></div>
        <button type="button" class="btn btn-primary btn-full" id="proceed-checkout-btn">Proceed to Checkout</button>
      `;
      document.getElementById("proceed-checkout-btn")?.addEventListener("click", () => {
        step = "checkout";
        render();
      });
      return;
    }

    // Step 2: Shipping & Payment form
    titleEl.textContent = "Shipping & Checkout";
    const stateOptions = (states || [])
      .map((s) => `<option value="${escapeHtml(s.code)}">${escapeHtml(s.name)}</option>`)
      .join("");
    const payLabel =
      site?.checkoutMode === "inquiry"
        ? `Submit Order Request · ${formatInr(totals.totalInr, sym)}`
        : `Pay ${formatInr(totals.totalInr, sym)} via Razorpay`;

    bodyEl.innerHTML = `
      <button type="button" class="btn btn-ghost mono" id="back-to-bag-btn" style="padding-left:0;margin-bottom:0.75rem;">
        &larr; Back to Bag
      </button>
      <form id="checkout-form" novalidate>
        <input type="text" name="website" class="hp-field" tabindex="-1" autocomplete="off" aria-hidden="true">

        <div class="field">
          <label for="chk-name">Full Name *</label>
          <input id="chk-name" name="name" type="text" required maxlength="100" autocomplete="name">
        </div>
        <div class="field-grid">
          <div class="field">
            <label for="chk-email">Email *</label>
            <input id="chk-email" name="email" type="email" required maxlength="160" autocomplete="email">
          </div>
          <div class="field">
            <label for="chk-phone">Mobile (India) *</label>
            <input id="chk-phone" name="phone" type="tel" required maxlength="20" autocomplete="tel" placeholder="10-digit mobile">
          </div>
        </div>

        <div class="field" style="margin-top:1rem;">
          <label for="chk-line1">Address Line 1 *</label>
          <input id="chk-line1" name="line1" type="text" required maxlength="180" autocomplete="address-line1" placeholder="House / Flat, Street">
        </div>
        <div class="field">
          <label for="chk-line2">Landmark / Area (Optional)</label>
          <input id="chk-line2" name="line2" type="text" maxlength="180" autocomplete="address-line2">
        </div>
        <div class="field-grid">
          <div class="field">
            <label for="chk-city">City *</label>
            <input id="chk-city" name="city" type="text" required maxlength="80" autocomplete="address-level2">
          </div>
          <div class="field">
            <label for="chk-pin">PIN Code *</label>
            <input id="chk-pin" name="pincode" type="text" required maxlength="6" inputmode="numeric" autocomplete="postal-code" placeholder="560001">
          </div>
        </div>
        <div class="field" style="margin-top:1rem;">
          <label for="chk-state">State / UT *</label>
          <select id="chk-state" name="stateCode" required>
            <option value="">Select state</option>
            ${stateOptions}
          </select>
        </div>
        <div class="field">
          <label for="chk-notes">Delivery Note (Optional)</label>
          <input id="chk-notes" name="notes" type="text" maxlength="400" placeholder="Gift note or gate instructions">
        </div>

        <div id="checkout-turnstile" class="turnstile-slot"></div>
        <div id="checkout-feedback" role="status" aria-live="polite"></div>
      </form>
    `;

    footerEl.innerHTML = `
      <div class="summary-row"><span>Total (incl. ${
        totals.shippingInr === 0 ? "free shipping" : `${formatInr(totals.shippingInr, sym)} shipping`
      })</span><span class="mono">${escapeHtml(formatInr(totals.totalInr, sym))}</span></div>
      <button type="submit" form="checkout-form" class="btn btn-primary btn-full" id="checkout-submit-btn">${escapeHtml(
        payLabel
      )}</button>
      <p class="field-hint" style="margin:0.65rem 0 0;text-align:center;">
        Prepaid UPI, Cards &amp; Netbanking · By ordering you agree to our <a href="/policies" style="text-decoration:underline;">Policies</a>.
      </p>
    `;

    document.getElementById("back-to-bag-btn")?.addEventListener("click", () => {
      step = "bag";
      render();
    });

    const tsSlot = document.getElementById("checkout-turnstile");
    turnstileHandle = null;
    mountTurnstile(tsSlot, site?.turnstileSiteKey).then((h) => {
      turnstileHandle = h;
    });

    const form = document.getElementById("checkout-form");
    const feedback = document.getElementById("checkout-feedback");
    const submitBtn = document.getElementById("checkout-submit-btn");

    form?.addEventListener("submit", async (e) => {
      e.preventDefault();
      feedback.innerHTML = "";
      submitBtn.disabled = true;
      const originalText = submitBtn.textContent;
      submitBtn.textContent = "Processing...";

      const fd = new FormData(form);
      const payload = {
        website: String(fd.get("website") || ""),
        turnstileToken: turnstileHandle?.getToken() || "",
        customer: {
          name: String(fd.get("name") || ""),
          email: String(fd.get("email") || ""),
          phone: String(fd.get("phone") || "")
        },
        address: {
          line1: String(fd.get("line1") || ""),
          line2: String(fd.get("line2") || ""),
          city: String(fd.get("city") || ""),
          stateCode: String(fd.get("stateCode") || ""),
          pincode: String(fd.get("pincode") || "")
        },
        notes: String(fd.get("notes") || ""),
        items: lines.map(({ entry }) => ({
          slug: entry.slug,
          quantity: entry.quantity,
          swatch: entry.swatch || "",
          personalization: entry.personalization || ""
        }))
      };

      try {
        const res = await fetch("/api/create-order", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (!res.ok) {
          turnstileHandle?.reset();
          if (data.code === "STATE_UNSERVICEABLE") {
            feedback.innerHTML = `
              <div class="notice notice-warn">
                <p style="margin:0 0 0.65rem;">${escapeHtml(data.error)}</p>
                <button type="button" class="btn btn-secondary btn-full" id="notify-state-btn">
                  Notify me when shipping opens for ${escapeHtml(payload.address.stateCode)}
                </button>
              </div>
            `;
            document.getElementById("notify-state-btn")?.addEventListener("click", async () => {
              await fetch("/api/inquiry", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  type: "notify_state",
                  name: payload.customer.name,
                  email: payload.customer.email,
                  phone: payload.customer.phone,
                  city: payload.address.city,
                  state: payload.address.stateCode,
                  brief: `Requested shipping notification for state ${payload.address.stateCode}`,
                  turnstileToken: turnstileHandle?.getToken() || ""
                })
              });
              feedback.innerHTML = `<div class="notice notice-ok">Noted. We will email you once shipping opens for your region.</div>`;
            });
          } else {
            feedback.innerHTML = `<div class="notice notice-warn">${escapeHtml(
              data.error || "Could not start checkout."
            )}</div>`;
          }
          submitBtn.disabled = false;
          submitBtn.textContent = originalText;
          return;
        }

        if (data.mode === "inquiry") {
          clearBag();
          donePayload = { mode: "inquiry", orderId: data.orderId };
          step = "done";
          render();
          return;
        }

        const RazorpayCtor = await loadRazorpayScript();
        const rzp = new RazorpayCtor({
          key: data.keyId,
          amount: data.amountPaise,
          currency: data.currency || "INR",
          name: site?.brandName || "Sparks & Strokes",
          description: `Order ${data.orderId}`,
          order_id: data.razorpayOrderId,
          prefill: {
            name: payload.customer.name,
            email: payload.customer.email,
            contact: payload.customer.phone
          },
          theme: { color: "#181817" },
          modal: {
            ondismiss: () => {
              submitBtn.disabled = false;
              submitBtn.textContent = originalText;
              turnstileHandle?.reset();
            }
          },
          handler: async (rzpResponse) => {
            submitBtn.textContent = "Verifying payment...";
            const verifyRes = await fetch("/api/verify-payment", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(rzpResponse)
            });
            const verifyData = await verifyRes.json();
            if (!verifyRes.ok) {
              feedback.innerHTML = `<div class="notice notice-warn">${escapeHtml(
                verifyData.error ||
                  "Payment was captured, but confirmation timed out. Contact us with your payment ID."
              )}</div>`;
              submitBtn.disabled = false;
              submitBtn.textContent = originalText;
              return;
            }
            clearBag();
            donePayload = {
              mode: "razorpay",
              orderId: verifyData.orderId || data.orderId,
              paymentId: verifyData.paymentId
            };
            step = "done";
            render();
          }
        });

        rzp.on("payment.failed", (resp) => {
          feedback.innerHTML = `<div class="notice notice-warn">${escapeHtml(
            resp?.error?.description || "Payment was not completed. You can retry safely."
          )}</div>`;
          submitBtn.disabled = false;
          submitBtn.textContent = originalText;
          turnstileHandle?.reset();
        });

        rzp.open();
      } catch (err) {
        feedback.innerHTML = `<div class="notice notice-warn">${escapeHtml(
          err?.message || "Network error. Please retry."
        )}</div>`;
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
        turnstileHandle?.reset();
      }
    });
  }

  subscribeBag(() => render());

  return {
    open: () => setOpen(true),
    close: () => setOpen(false)
  };
}
