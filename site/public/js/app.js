import { initBagDrawer } from "./checkout.js";
import { escapeHtml, fetchBootstrap, formatInr, hydrateSiteChrome } from "./common.js";

function renderEmptyCatalog(mount, site) {
  const dispatch = site?.shipping?.dispatchSlaDays || "4–7 business days";
  const moq = site?.customOrders?.bulkMinQty || 10;

  mount.innerHTML = `
    <div class="empty-gallery">
      <div>
        <p class="eyebrow">First Release · In Preparation</p>
        <h2>Collection pieces are being photographed and queued.</h2>
        <p>
          Our initial small-batch collection is being prepared for direct release. In the meantime, explore our hands-on craft workshops or send a brief for bespoke prints and small-batch bulk runs.
        </p>
        <div class="empty-actions">
          <a class="btn btn-primary" href="/workshops">Explore Workshops</a>
          <a class="btn btn-secondary" href="/custom?mode=custom">Custom Request</a>
          <a class="btn btn-ghost" href="/custom?mode=bulk">Bulk (${moq}+) &rarr;</a>
        </div>
      </div>
      <dl class="empty-specs">
        <div class="empty-spec-row">
          <dt>Production</dt>
          <dd>Small-batch additive manufacturing, assembled &amp; inspected by hand</dd>
        </div>
        <div class="empty-spec-row">
          <dt>Typical Dispatch</dt>
          <dd>${escapeHtml(dispatch)} from order confirmation</dd>
        </div>
        <div class="empty-spec-row">
          <dt>Checkout</dt>
          <dd>UPI, Cards &amp; Netbanking via Razorpay</dd>
        </div>
      </dl>
    </div>
  `;
}

function renderCatalogGrid(mount, items, site) {
  const sym = site?.currencySymbol || "₹";
  const grid = document.createElement("div");
  grid.className = "catalog-grid";

  for (const item of items) {
    const primary = item.media?.find((m) => m.role === "primary") || item.media?.[0];
    const hover = item.media?.find((m) => m.role === "hover") || item.media?.[1];

    const statusBadge =
      item.status === "sold_out"
        ? `<span class="card-status">Next Batch Soon</span>`
        : item.remainingSlots !== null && item.remainingSlots <= 3
          ? `<span class="card-status">${item.remainingSlots} slot${item.remainingSlots === 1 ? "" : "s"} left</span>`
          : "";

    const card = document.createElement("article");
    card.className = "product-card";
    card.innerHTML = `
      <a href="/p/${encodeURIComponent(item.slug)}" class="card-media-wrap">
        ${
          primary
            ? `<img class="card-media card-media-primary" src="${escapeHtml(primary.src)}" alt="${escapeHtml(
                primary.alt || item.name
              )}" loading="lazy">`
            : ""
        }
        ${
          hover
            ? `<img class="card-media card-media-hover" src="${escapeHtml(hover.src)}" alt="" aria-hidden="true" loading="lazy">`
            : ""
        }
        ${statusBadge}
      </a>
      <div class="card-meta">
        <h3 class="card-title"><a href="/p/${encodeURIComponent(item.slug)}">${escapeHtml(item.name)}</a></h3>
        <span class="card-price">${escapeHtml(formatInr(item.priceInr, sym))}</span>
      </div>
      <p class="card-sub">${escapeHtml(item.shortLine || item.material || "")}</p>
    `;
    grid.appendChild(card);
  }

  mount.innerHTML = "";
  mount.appendChild(grid);
}

async function init() {
  const mount = document.getElementById("catalog-mount");
  const filterBar = document.getElementById("filter-bar");
  const tabsEl = document.getElementById("category-tabs");
  const countEl = document.getElementById("catalog-count");

  try {
    const data = await fetchBootstrap();
    hydrateSiteChrome(data.site);
    initBagDrawer(data);

    const allItems = Array.isArray(data.items) ? data.items : [];
    if (allItems.length === 0) {
      filterBar.hidden = true;
      renderEmptyCatalog(mount, data.site);
      return;
    }

    const categories = ["All", ...new Set(allItems.map((i) => i.category || "Collection"))];
    let activeCategory = "All";

    function renderFiltered() {
      const visible =
        activeCategory === "All"
          ? allItems
          : allItems.filter((i) => (i.category || "Collection") === activeCategory);

      countEl.textContent = `${visible.length} piece${visible.length === 1 ? "" : "s"}`;
      renderCatalogGrid(mount, visible, data.site);

      tabsEl.querySelectorAll(".filter-tab").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(btn.dataset.category === activeCategory));
      });
    }

    tabsEl.innerHTML = "";
    for (const cat of categories) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "filter-tab";
      btn.dataset.category = cat;
      btn.textContent = cat;
      btn.setAttribute("aria-pressed", String(cat === activeCategory));
      btn.addEventListener("click", () => {
        activeCategory = cat;
        renderFiltered();
      });
      tabsEl.appendChild(btn);
    }

    filterBar.hidden = false;
    renderFiltered();
  } catch (err) {
    mount.innerHTML = `<div class="notice notice-warn">${escapeHtml(
      err?.message || "Unable to load catalog right now. Please refresh."
    )}</div>`;
  }
}

init();
