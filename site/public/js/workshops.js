import { initBagDrawer } from "./checkout.js";
import { escapeHtml, fetchBootstrap, hydrateSiteChrome, mountTurnstile } from "./common.js";

function populateSelect(selectEl, workshops) {
  if (!selectEl) return;
  selectEl.innerHTML = `<option value="">Select a workshop</option>`;
  for (const ws of workshops) {
    if (Array.isArray(ws.options) && ws.options.length > 0) {
      for (const optItem of ws.options) {
        const opt = document.createElement("option");
        opt.value = optItem.slug;
        opt.textContent = `${ws.title} — ${optItem.label}`;
        selectEl.appendChild(opt);
      }
    } else {
      const opt = document.createElement("option");
      opt.value = ws.slug;
      opt.textContent = ws.title;
      selectEl.appendChild(opt);
    }
  }
}

function focusWorkshopForm(selectEl, slug) {
  if (selectEl && slug) {
    const match = Array.from(selectEl.options).find((o) => o.value === slug);
    if (match) {
      selectEl.value = slug;
    } else {
      const prefixMatch = Array.from(selectEl.options).find((o) => o.value.startsWith(slug));
      if (prefixMatch) selectEl.value = prefixMatch.value;
    }
  }
  const section = document.getElementById("workshop-interest");
  section?.scrollIntoView({ behavior: "smooth", block: "start" });
  setTimeout(() => {
    document.getElementById("ws-name")?.focus();
  }, 350);
}

function renderWorkshops(mount, workshops, selectEl) {
  mount.innerHTML = "";

  for (const ws of workshops) {
    const hasTracks = Array.isArray(ws.options) && ws.options.length > 0;
    const defaultSelectSlug = hasTracks ? ws.options[0].slug : ws.slug;

    const tracksHtml = hasTracks
      ? `<div class="workshop-tracks">
          ${ws.options
            .map(
              (opt) => `
            <div class="workshop-track-box">
              <strong>${escapeHtml(opt.label)}</strong>
              <span>${escapeHtml(opt.detail)}</span>
              <button type="button" class="workshop-track-btn" data-select-workshop="${escapeHtml(opt.slug)}">
                Choose track &rarr;
              </button>
            </div>`
            )
            .join("")}
        </div>`
      : "";

    const card = document.createElement("article");
    card.className = "workshop-card";
    card.id = `ws-${ws.slug}`;
    card.innerHTML = `
      ${
        ws.image
          ? `<div class="workshop-photo-wrap">
               <img class="workshop-photo" src="${escapeHtml(ws.image)}" alt="${escapeHtml(
                 ws.imageAlt || ws.title
               )}" loading="lazy">
               <span class="workshop-photo-num">${escapeHtml(ws.number || "")}</span>
             </div>`
          : ""
      }
      <div class="workshop-card-inner">
        <div>
          <div class="workshop-card-head">
            <span class="workshop-discipline">${escapeHtml(ws.discipline || "Workshop")}</span>
          </div>
          <h3 class="workshop-title">${escapeHtml(ws.title)}</h3>
          <p class="workshop-summary">${escapeHtml(ws.summary)}</p>
          ${tracksHtml}
        </div>

        <div>
          <dl class="workshop-meta">
            <div class="workshop-meta-row">
              <dt>Format</dt>
              <dd>${escapeHtml(ws.format || "Small-group studio session")}</dd>
            </div>
            <div class="workshop-meta-row">
              <dt>Materials</dt>
              <dd>${escapeHtml(ws.materials || "Provided at the studio")}</dd>
            </div>
            <div class="workshop-meta-row">
              <dt>Cohorts</dt>
              <dd>${escapeHtml(ws.groupNote || "Solo & private groups")}</dd>
            </div>
          </dl>

          <div class="workshop-card-foot" style="margin-top:1.1rem;">
            <span class="workshop-status">Dates Announced Soon</span>
            <button type="button" class="workshop-action" data-select-workshop="${escapeHtml(
              defaultSelectSlug
            )}">
              Register Interest &rarr;
            </button>
          </div>
        </div>
      </div>
    `;
    mount.appendChild(card);
  }

  mount.querySelectorAll("[data-select-workshop]").forEach((btn) => {
    btn.addEventListener("click", () => {
      focusWorkshopForm(selectEl, btn.dataset.selectWorkshop || "");
    });
  });
}

async function init() {
  const mount = document.getElementById("workshops-mount");
  const tabsEl = document.getElementById("workshop-filter-tabs");
  const countEl = document.getElementById("workshops-count");
  const selectEl = document.getElementById("ws-select");
  const form = document.getElementById("workshop-form");
  const feedback = document.getElementById("ws-feedback");
  const submitBtn = document.getElementById("ws-submit-btn");

  let tsHandle = null;

  try {
    const data = await fetchBootstrap();
    hydrateSiteChrome(data.site);
    initBagDrawer(data);

    const allWorkshops = Array.isArray(data.workshops) ? data.workshops : [];
    populateSelect(selectEl, allWorkshops);

    const groups = ["All", ...new Set(allWorkshops.map((w) => w.filterGroup || "Craft"))];
    let activeGroup = "All";

    function renderFiltered() {
      const visible =
        activeGroup === "All"
          ? allWorkshops
          : allWorkshops.filter((w) => (w.filterGroup || "Craft") === activeGroup);

      if (countEl) {
        countEl.textContent = `${visible.length} discipline${visible.length === 1 ? "" : "s"}`;
      }
      renderWorkshops(mount, visible, selectEl);
      tabsEl?.querySelectorAll(".filter-tab").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(btn.dataset.group === activeGroup));
      });
    }

    if (tabsEl) {
      tabsEl.innerHTML = "";
      for (const group of groups) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-tab";
        btn.dataset.group = group;
        btn.textContent = group;
        btn.setAttribute("aria-pressed", String(group === activeGroup));
        btn.addEventListener("click", () => {
          activeGroup = group;
          renderFiltered();
        });
        tabsEl.appendChild(btn);
      }
    }

    renderFiltered();

    const params = new URLSearchParams(window.location.search);
    const preselect = (params.get("w") || "").trim().toLowerCase();
    if (preselect) {
      const targetCard = document.getElementById(`ws-${preselect}`);
      if (targetCard) {
        targetCard.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      if (selectEl) {
        const match = Array.from(selectEl.options).find(
          (o) => o.value === preselect || o.value.startsWith(preselect)
        );
        if (match) selectEl.value = match.value;
      }
    }

    tsHandle = await mountTurnstile(
      document.getElementById("workshop-turnstile"),
      data.site.turnstileSiteKey
    );
  } catch (err) {
    mount.innerHTML = `<div class="notice notice-warn" style="grid-column:1/-1;">${escapeHtml(
      err?.message || "Unable to load workshops right now. Please refresh."
    )}</div>`;
  }

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    feedback.innerHTML = "";

    const fd = new FormData(form);
    const selectedSlug = String(fd.get("itemSlug") || "").trim();
    const selectedLabel = selectEl?.selectedOptions?.[0]?.textContent || selectedSlug;
    const notes = String(fd.get("brief") || "").trim();

    if (!selectedSlug) {
      feedback.innerHTML = `<div class="notice notice-warn">Please select a workshop above.</div>`;
      return;
    }

    submitBtn.disabled = true;
    const prevLabel = submitBtn.textContent;
    submitBtn.textContent = "Submitting...";

    try {
      const res = await fetch("/api/inquiry", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          type: "workshop",
          website: String(fd.get("website") || ""),
          itemSlug: selectedSlug,
          name: String(fd.get("name") || ""),
          email: String(fd.get("email") || ""),
          phone: String(fd.get("phone") || ""),
          quantityTier: String(fd.get("quantityTier") || ""),
          budgetRange: String(fd.get("budgetRange") || ""),
          brief: notes || `Workshop interest: ${selectedLabel}`,
          turnstileToken: tsHandle?.getToken() || ""
        })
      });
      const resp = await res.json();

      if (!res.ok) {
        tsHandle?.reset();
        feedback.innerHTML = `<div class="notice notice-warn">${escapeHtml(
          resp.error || "Could not register interest."
        )}</div>`;
        submitBtn.disabled = false;
        submitBtn.textContent = prevLabel;
        return;
      }

      feedback.innerHTML = `
        <div class="notice notice-ok">
          <strong>Registered · Ref ${escapeHtml(resp.inquiryId)}</strong>
          <p style="margin:0.35rem 0 0;">We have noted your interest in ${escapeHtml(
            selectedLabel
          )} and will email you when the next session opens.</p>
        </div>
      `;
      form.reset();
      tsHandle?.reset();
      submitBtn.disabled = false;
      submitBtn.textContent = prevLabel;
    } catch {
      feedback.innerHTML = `<div class="notice notice-warn">Network error. Please retry in a moment.</div>`;
      submitBtn.disabled = false;
      submitBtn.textContent = prevLabel;
    }
  });
}

init();
