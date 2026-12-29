import { initBagDrawer } from "./checkout.js";
import { fetchBootstrap, hydrateSiteChrome, renderProductCard } from "./common.js";

const FEATURED_SLUGS = [
  "frog-mushroom-lamp",
  "snapscape-sunlit-courtyard",
  "vanashila-pushkarini-gate",
  "venera-kyoto-pagoda"
];

async function init() {
  const picksMount = document.getElementById("home-picks-mount");
  const picksLink = document.getElementById("home-picks-link");

  try {
    const data = await fetchBootstrap();
    hydrateSiteChrome(data.site);
    initBagDrawer(data);

    const items = Array.isArray(data.items) ? data.items : [];
    const sym = data.site?.currencySymbol || "₹";

    if (picksLink && items.length > 0) {
      picksLink.textContent = "See all →";
    }

    if (picksMount && items.length > 0) {
      const bySlug = new Map(items.map((item) => [item.slug, item]));
      const chosen = FEATURED_SLUGS.map((s) => bySlug.get(s)).filter(Boolean);
      const display = chosen.length > 0 ? chosen : items.slice(0, 4);

      picksMount.innerHTML = "";
      for (const item of display) {
        picksMount.appendChild(renderProductCard(item, sym));
      }
    }
  } catch {
    // Keep static HTML readable even if API fails transiently
  }
}

init();
