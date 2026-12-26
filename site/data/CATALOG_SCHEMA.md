# Storefront Catalog Schema (`site/data/catalog.json`)

`site/data/catalog.json` is the **manual, public-only** product catalog for your storefront.
It is intentionally kept separate from `tools/showcase/catalog_data.json` so internal studio numbers (COGS, filament grams, margins, drafts) can never leak to the web.

## Adding Your First Product

1. Prepare photos (converts to WebP and strips phone EXIF/GPS metadata):
   ```bash
   python3 site/scripts/prep_image.py path/to/photo.jpg --slug rotating-organizer --name main
   python3 site/scripts/prep_image.py path/to/lit.jpg --slug rotating-organizer --name night
   ```
   Files are written to `site/public/assets/media/<slug>/`.

2. Add an entry inside `site/data/catalog.json` (JSON array `[ ... ]`):

```json
[
  {
    "slug": "rotating-organizer",
    "name": "Rotating Desk Organizer",
    "category": "Desk & Home",
    "priceInr": 1899,
    "shortLine": "Bearing-smooth rotating desk vessel in matte PLA.",
    "description": "Precision-printed modular desk organizer with smooth rotation and hidden maker mark.",
    "dimensionsMm": "140 × 140 × 110 mm",
    "material": "Matte PLA",
    "leadTimeDays": "4–6 business days",
    "weeklySlotLimit": 6,
    "status": "made_to_order",
    "swatches": [
      { "name": "Charcoal Slate", "hex": "#3A3F45" },
      { "name": "Warm Sand", "hex": "#DDD2C0" }
    ],
    "personalization": {
      "enabled": false,
      "label": "Optional Monogram",
      "maxLength": 12,
      "extraInr": 0
    },
    "careNotes": "Indoor use only. Keep away from direct sunlight or heat sources above 50 °C. Wipe clean with a dry microfiber cloth.",
    "media": [
      { "src": "/assets/media/rotating-organizer/main.webp", "alt": "Rotating Desk Organizer in daylight", "role": "primary" },
      { "src": "/assets/media/rotating-organizer/night.webp", "alt": "Rotating Desk Organizer detail view", "role": "hover" }
    ]
  }
]
```

## Field Reference

| Field | Required | Notes |
| :--- | :---: | :--- |
| `slug` | Yes | URL-safe lowercase ID (`a-z`, `0-9`, `-`). Served at `/p/<slug>`. |
| `name` | Yes | Public display title. |
| `category` | Yes | Filter tab label (e.g. `Lighting`, `Desk & Home`, `Objects`). |
| `priceInr` | Yes | Whole-rupee selling price (integer). **Authoritative server-side price.** |
| `shortLine` | Yes | Concise 1-line subtitle shown on cards and SEO meta description. |
| `description` | Yes | Detailed object description shown on `/p/<slug>`. |
| `dimensionsMm` | No | Displayed in monospace spec row. |
| `material` | No | e.g. `Matte PLA + Solid Acacia`. |
| `leadTimeDays` | No | Overrides default `config.json` dispatch SLA for this object. |
| `weeklySlotLimit` | No | Max paid units accepted over a rolling 7-day window (`0` or omitted = unlimited). Protects printer capacity. |
| `status` | Yes | `"in_stock"`, `"made_to_order"`, or `"sold_out"` (switches button to Waitlist). |
| `swatches` | No | Array of `{ "name", "hex" }` color options. |
| `personalization` | No | Optional custom engraving/monogram field with optional `extraInr` add-on. |
| `media` | Yes | Array of `{ "src", "alt", "role" }`. Use `"role": "hover"` for the secondary daylight↔lit crossfade image on lamp cards. |

3. Test locally (`npm run dev`), then deploy (`npm run deploy`).
