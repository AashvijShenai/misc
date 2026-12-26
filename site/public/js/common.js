let bootstrapPromise = null;
let turnstileScriptPromise = null;
let razorpayScriptPromise = null;

export function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function formatInr(rupees, symbol = "₹") {
  const n = Math.round(Number(rupees) || 0);
  return `${symbol}${n.toLocaleString("en-IN")}`;
}

export async function fetchBootstrap() {
  if (!bootstrapPromise) {
    bootstrapPromise = fetch("/api/catalog", {
      headers: { Accept: "application/json" }
    })
      .then((res) => {
        if (!res.ok) throw new Error(`Catalog load failed (${res.status})`);
        return res.json();
      })
      .catch((err) => {
        bootstrapPromise = null;
        throw err;
      });
  }
  return bootstrapPromise;
}

export function hydrateSiteChrome(site) {
  if (!site) return;

  document.querySelectorAll("[data-brand-name]").forEach((el) => {
    el.textContent = site.brandName;
  });
  document.querySelectorAll("[data-brand-tagline]").forEach((el) => {
    if (site.tagline) el.textContent = site.tagline;
  });
  document.querySelectorAll("[data-dispatch-sla]").forEach((el) => {
    const sla = site.shipping?.dispatchSlaDays || "4–7 business days";
    el.textContent = el.closest(".intro-meta") ? `Dispatch: ${sla}` : sla;
  });
  document.querySelectorAll("[data-delivery-window]").forEach((el) => {
    el.textContent = site.shipping?.deliveryWindowDays || "3–7 business days after dispatch";
  });
  document.querySelectorAll("[data-shipping-summary]").forEach((el) => {
    const allIndia = (site.serviceableStates || ["ALL"]).includes("ALL");
    const region = allIndia ? "Pan-India shipping" : `Shipping to ${site.serviceableStates.join(", ")}`;
    const freeAbove = site.shipping?.freeAboveInr;
    el.textContent = freeAbove ? `${region} · Free above ${formatInr(freeAbove, site.currencySymbol)}` : region;
  });
  document.querySelectorAll("[data-shipping-detail]").forEach((el) => {
    const flat = site.shipping?.flatRateInr || 0;
    const freeAbove = site.shipping?.freeAboveInr || 0;
    if (flat === 0) {
      el.textContent = "Complimentary tracked shipping on all orders.";
    } else if (freeAbove > 0) {
      el.textContent = `Flat ${formatInr(flat, site.currencySymbol)} shipping; free on orders of ${formatInr(
        freeAbove,
        site.currencySymbol
      )} and above.`;
    } else {
      el.textContent = `Flat ${formatInr(flat, site.currencySymbol)} shipping per order.`;
    }
  });
  document.querySelectorAll("[data-city-state]").forEach((el) => {
    if (site.contact?.cityState) el.textContent = site.contact.cityState;
  });
  document.querySelectorAll("[data-domain]").forEach((el) => {
    if (site.domain) el.textContent = site.domain;
  });
  document.querySelectorAll("[data-legal-entity]").forEach((el) => {
    el.textContent = site.contact?.legalEntity || site.brandName;
  });
  document.querySelectorAll("[data-registered-address]").forEach((el) => {
    if (site.contact?.registeredAddress) el.textContent = site.contact.registeredAddress;
  });
  document.querySelectorAll("[data-contact-email]").forEach((el) => {
    if (site.contact?.email) {
      el.textContent = site.contact.email;
      if (el.tagName === "A") el.setAttribute("href", `mailto:${site.contact.email}`);
    }
  });
  document.querySelectorAll("[data-contact-phone]").forEach((el) => {
    if (site.contact?.phoneDisplay) el.textContent = site.contact.phoneDisplay;
  });
  document.querySelectorAll("[data-bulk-moq]").forEach((el) => {
    const moq = site.customOrders?.bulkMinQty || 10;
    const lead = site.customOrders?.bulkLeadTime || "1–3 weeks";
    el.textContent = `${moq}+ units · ${lead}`;
  });

  const phoneRow = document.getElementById("phone-row");
  if (phoneRow && site.contact?.phoneDisplay) {
    phoneRow.hidden = false;
  }

  const addressRow = document.getElementById("address-row");
  if (addressRow && site.contact?.registeredAddress) {
    addressRow.hidden = false;
  }

  const gstinRow = document.getElementById("gstin-row");
  const gstinEl = document.querySelector("[data-gstin]");
  if (gstinRow && gstinEl && site.contact?.gstin) {
    gstinEl.textContent = site.contact.gstin;
    gstinRow.hidden = false;
  }

  // Update page title suffix gently if generic default is present
  if (document.title.includes("Sparks & Strokes") && site.brandName !== "Sparks & Strokes") {
    document.title = document.title.replace("Sparks & Strokes", site.brandName);
  }

  const footer = document.getElementById("site-footer");
  if (footer) {
    const year = new Date().getFullYear();
    footer.innerHTML = `
      <div class="container">
        <div class="footer-grid">
          <a class="brand-link" href="/">
            <img class="brand-mark" src="/assets/maker_logo.svg" alt="" width="48" height="21">
            <span class="brand-name">${escapeHtml(site.brandName)}</span>
          </a>
          <div class="footer-links">
            <a href="/">Collection</a>
            <a href="/workshops">Workshops</a>
            <a href="/custom">Custom &amp; Bulk</a>
            <a href="/studio">Studio &amp; Care</a>
            <a href="/policies#shipping">Shipping</a>
            <a href="/policies#refunds">Refunds</a>
            <a href="/policies#privacy">Privacy</a>
            <a href="/policies#terms">Terms</a>
            <a href="/policies#contact">Contact</a>
          </div>
        </div>
        <div class="footer-bottom">
          <span>&copy; ${year} ${escapeHtml(site.contact?.legalEntity || site.brandName)}</span>
          <span>${escapeHtml(site.contact?.cityState || "India")} · Secured on Cloudflare · Payments via Razorpay</span>
        </div>
      </div>
    `;
  }
}

export function loadTurnstileScript() {
  if (window.turnstile) return Promise.resolve(window.turnstile);
  if (!turnstileScriptPromise) {
    turnstileScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      script.async = true;
      script.defer = true;
      script.onload = () => resolve(window.turnstile);
      script.onerror = () => {
        turnstileScriptPromise = null;
        reject(new Error("Could not load Cloudflare Turnstile."));
      };
      document.head.appendChild(script);
    });
  }
  return turnstileScriptPromise;
}

export async function mountTurnstile(container, siteKey, onToken) {
  if (!container || !siteKey) {
    return {
      getToken: () => "",
      reset: () => {}
    };
  }

  let currentToken = "";
  let widgetId = null;

  try {
    const ts = await loadTurnstileScript();
    container.innerHTML = "";
    widgetId = ts.render(container, {
      sitekey: siteKey,
      theme: "light",
      callback: (token) => {
        currentToken = token;
        onToken?.(token);
      },
      "expired-callback": () => {
        currentToken = "";
        onToken?.("");
      },
      "error-callback": () => {
        currentToken = "";
        onToken?.("");
      }
    });
  } catch {
    container.innerHTML = `<p class="field-hint">Verification widget could not load. Please disable strict script blockers and reload.</p>`;
  }

  return {
    getToken: () => currentToken,
    reset: () => {
      currentToken = "";
      if (widgetId !== null && window.turnstile) {
        window.turnstile.reset(widgetId);
      }
    }
  };
}

export function loadRazorpayScript() {
  if (window.Razorpay) return Promise.resolve(window.Razorpay);
  if (!razorpayScriptPromise) {
    razorpayScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.async = true;
      script.onload = () => resolve(window.Razorpay);
      script.onerror = () => {
        razorpayScriptPromise = null;
        reject(new Error("Could not load Razorpay Checkout."));
      };
      document.head.appendChild(script);
    });
  }
  return razorpayScriptPromise;
}
