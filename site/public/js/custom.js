import { initBagDrawer } from "./checkout.js";
import { escapeHtml, fetchBootstrap, hydrateSiteChrome, mountTurnstile } from "./common.js";

async function init() {
  const form = document.getElementById("inquiry-form");
  const feedback = document.getElementById("inq-feedback");
  const submitBtn = document.getElementById("inq-submit-btn");
  const tabCustom = document.getElementById("tab-custom");
  const tabBulk = document.getElementById("tab-bulk");
  const bulkFields = document.getElementById("bulk-fields");
  const qtySelect = document.getElementById("inq-qty-tier");
  const itemSelectField = document.getElementById("item-select-field");
  const itemSelect = document.getElementById("inq-item");
  const briefLabel = document.getElementById("inq-brief-label");

  const params = new URLSearchParams(window.location.search);
  let mode = params.get("mode") === "bulk" ? "bulk" : "custom";
  const prefillItem = (params.get("item") || "").trim().toLowerCase();

  function setMode(nextMode) {
    mode = nextMode === "bulk" ? "bulk" : "custom";
    tabCustom.setAttribute("aria-selected", String(mode === "custom"));
    tabBulk.setAttribute("aria-selected", String(mode === "bulk"));
    bulkFields.hidden = mode !== "bulk";
    qtySelect.required = mode === "bulk";
    briefLabel.textContent = mode === "bulk" ? "Batch & Customization Brief *" : "Project Brief *";
    submitBtn.textContent = mode === "bulk" ? "Request Bulk Quote" : "Send Custom Request";
  }

  tabCustom.addEventListener("click", () => setMode("custom"));
  tabBulk.addEventListener("click", () => setMode("bulk"));
  setMode(mode);

  let siteData = null;
  let tsHandle = null;

  try {
    const data = await fetchBootstrap();
    siteData = data.site;
    hydrateSiteChrome(data.site);
    initBagDrawer(data);

    if (Array.isArray(data.items) && data.items.length > 0) {
      itemSelectField.hidden = false;
      for (const item of data.items) {
        const opt = document.createElement("option");
        opt.value = item.slug;
        opt.textContent = item.name;
        if (item.slug === prefillItem) opt.selected = true;
        itemSelect.appendChild(opt);
      }
    }

    tsHandle = await mountTurnstile(
      document.getElementById("inquiry-turnstile"),
      data.site.turnstileSiteKey
    );
  } catch {
    // Allow form UI to remain usable even if bootstrap fails transiently
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    feedback.innerHTML = "";

    const fd = new FormData(form);
    const refUrl = String(fd.get("referenceUrl") || "").trim();
    if (refUrl && !refUrl.startsWith("https://")) {
      feedback.innerHTML = `<div class="notice notice-warn">Reference link must begin with https://</div>`;
      return;
    }

    submitBtn.disabled = true;
    const prevLabel = submitBtn.textContent;
    submitBtn.textContent = "Sending...";

    const payload = {
      type: mode,
      website: String(fd.get("website") || ""),
      name: String(fd.get("name") || ""),
      email: String(fd.get("email") || ""),
      phone: String(fd.get("phone") || ""),
      city: String(fd.get("city") || ""),
      itemSlug: String(fd.get("itemSlug") || ""),
      quantityTier: mode === "bulk" ? String(fd.get("quantityTier") || "") : "",
      targetDate: mode === "bulk" ? String(fd.get("targetDate") || "") : "",
      budgetRange: String(fd.get("budgetRange") || ""),
      brief: String(fd.get("brief") || ""),
      referenceUrl: refUrl,
      turnstileToken: tsHandle?.getToken() || ""
    };

    try {
      const res = await fetch("/api/inquiry", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const resp = await res.json();

      if (!res.ok) {
        tsHandle?.reset();
        feedback.innerHTML = `<div class="notice notice-warn">${escapeHtml(
          resp.error || "Could not submit your request."
        )}</div>`;
        submitBtn.disabled = false;
        submitBtn.textContent = prevLabel;
        return;
      }

      const waDigits = String(siteData?.contact?.whatsappNumber || "").replace(/[^\d]/g, "");
      const waButton = waDigits
        ? `<p style="margin:0.75rem 0 0;"><a class="btn btn-secondary" target="_blank" rel="noopener noreferrer" href="https://wa.me/${waDigits}?text=${encodeURIComponent(
            `Hi, I just submitted ${mode} inquiry ${resp.inquiryId} on ${siteData?.domain || "your website"}.`
          )}">Optional: Follow up on WhatsApp &rarr;</a></p>`
        : "";

      feedback.innerHTML = `
        <div class="notice notice-ok">
          <strong>Request received · Ref ${escapeHtml(resp.inquiryId)}</strong>
          <p style="margin:0.4rem 0 0;">We will review your brief and respond by email within 48 hours.</p>
          ${waButton}
        </div>
      `;
      form.reset();
      tsHandle?.reset();
      setMode(mode);
      submitBtn.disabled = false;
    } catch {
      feedback.innerHTML = `<div class="notice notice-warn">Network error. Please retry in a moment.</div>`;
      submitBtn.disabled = false;
      submitBtn.textContent = prevLabel;
    }
  });
}

init();
