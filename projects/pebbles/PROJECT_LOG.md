# Project Log: Paired Long-Distance Presence Pebbles (`pebbles`)

## 1. Goal & Requirements
- **Concept (`v4.2 — Solo Pebble 8-Bit Edition`)**: A pair of compact, palm-sized architectural stone-and-walnut tabletop presence pebbles connected over the internet (`$0/mo` Cloudflare Free Tier). Each pebble features **one centered kinematic thumb-roll saddle track** (`X = 0.0 mm`, `Y = +13.0 ↔ -21.0 mm`, `34.0 mm` stroke over a `2.20 mm` cosine detent) cradling **one weighted `Ø 22.0 mm` (`7/8"`) solid chrome steel / magnetic hematite sphere** — zero legend to memorize, `~65%` fewer parts & wiring than the 3-marble tray, and rich software lighting animations + gestures.
- **Interaction Model**:
  - **One-Finger Tactile Roll (`Resting ↔ Active`)**: Roll the single stone onto the glowing ring to light your friend's pebble; roll it away from the glowing ring to rest without ever lifting or losing the stone in the dark.
  - **9 Configurable Lighting Styles + Expressive Quirks (8-LED Halo)**: Pick independent styles in the Setup Portal (with live hardware preview!) for **Friend Lights Up**, **Both Lit Together**, and **My Own Stone** (`Steady Glow`, `Slow Breathe`, `Fast Pulse`, `Orbital Wave`, `Dual Wave`, `Soft Shimmer`, `Candlelight`, `Firefly Drift`, `Apricot & Lavender`), plus automatic expressive quirks (`Connect Swirl` apricot-then-lavender circle, `Friend Arrives` outward bloom, `Together Sparkle`, `Morning Sunrise`, and `Ember Fade`).
  - **Double-Roll Ping & Triple-Roll Hug Gestures**: Rolling on → off → on (`2×`) sends an encrypted **Double-Roll Ping Ripple** (`8 s`); rolling a 3rd time (`3×`) sends an encrypted **Triple-Roll Hug Aurora** (`10 s` warm apricot-rose-lavender swirl, encoded in bit 6 of the existing 44-byte AES-256-GCM frame — zero relay changes!).
- **Key Mechanical, Optical & Physics Highlights (`v4.0`)**:
  - **Compact Palm-Sized Gallery Form (`122.0 × 114.0 × 22.0 mm`, `R = 20.0 mm` corners)**: Clean pipless stone top deck with a centered **`30.0 × 0.60 mm` subtractive Maker's Mark** (`tools/maker_mark.py`, `Y = +40.0 mm`), printed **Top-Face-Down (`Z_bed = 0`)** on Bambu Textured PEI with **`Supports = OFF`**.
  - **Standard `8-Bit WS2812B` Halo Optics (`OD 32.0 / ID 18.0 mm`, `R_led = 12.50 mm`)**: Widely stocked on Robu.in (`1` ring per pebble). Raised `Z = 10.40 mm` seat (`8.35 mm` throw), `8` `45°` V-notched shadowless baffles, and a `0.40 mm` (`2 × 0.20 mm` PEI cross-ply) eclipse-like halo window (`R = 11.90..16.30 mm`) hugging the `Ø 22.0 mm` sphere rim.
  - **Compact Offset Nodal Flux-Nulling Hall Tower (`TOWER_OUTER_R = 8.40 mm`)**: Fits cleanly inside the `ID = 18.0 mm` 8-Bit ring (`0.60 mm` radial slip clearance) while preserving the proven `-3.92 mm` Y-offset `Ø 6×3 mm` bias magnet + centered `SS49E` geometry (**`+11.2 G` idle bias**, zero `3.3V` rail clipping, **`+241.5 mV` solid `Ø 22 mm` sphere swing**).
  - **Uncut `SYB-170` Mini Breadboard Flanking Bays**: Twin flat `36.0 × 48.0 mm` bays (`Z = 2.20 mm` floor, **`17.20 mm` headroom** inside `top_deck`) drop in an **uncut** peeled `SYB-170` (`35 × 45 × 8.5 mm`) breadboard on either flank beside the track, paired with the centered rear `ESP32-C3 SuperMini` cradle and walnut USB-C bezel.

---

## 2. Component Breakdown & Print Plates
| File | Print Dimensions (`X × Y × Z`) | Triangles | Volume | Print Orientation, Material & Role |
| :--- | :--- | ---: | ---: | :--- |
| [`pebbles_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/pebbles_a1_plates.3mf) | 3 Bambu Lab A1 Plates | — | `0.40 MiB` | **Preferred Slicer Project (Git-tracked)** — Pre-arranged Plate 1 (`top_deck` Face-Down, Arachne, 0 supports), Plate 2 (`base_plinth`), Plate 3 (optional test sphere). |
| [`top_deck.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/top_deck.stl) | `122.00 × 114.00 × 12.00 mm` | `16,382` | `100.77 cm³` | **Warm Bone-Ivory / Natural Warm White PLA** — Exported **Top-Face-Down (`Z_bed = 0`)** for Bambu Textured PEI! Center-top `30.0 × 0.60 mm` subtractive Maker Logo, single pipless track, `0.40 mm` 8-Bit halo window, `8` V-arch baffles, `17.20 mm` flanking breadboard vaults (`Supports = OFF`). |
| [`base_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/base_plinth.stl) | `122.00 × 114.00 × 14.15 mm` | `11,798` | `55.12 cm³` | **Matte Dark Walnut / Espresso / Charcoal PLA** — Prints flat on `Z_bed = 0` (`12,047 mm²` bed contact, `Supports = OFF`). Contoured `≤ 45°` floating cove, raised `Z = 10.40 mm` 8-Bit ring seat + labyrinth dam, `R = 8.40 mm` offset nodal Hall tower, central rear `ESP32-C3` cradle, twin flat `36 × 48 mm` uncut `SYB-170` bays, `(±46, ±42)` recessed `M3` bosses. |
| [`presence_marbles.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/presence_marbles.stl) | `49.00 × 44.75 × 11.00 mm` | `13,672` | `3.09 cm³` | **Optional Printable Test Sphere (`Ø 22.0 mm`)** — `2×` flat-equator hemispheres + `1×` alignment sleeve around a `Ø 16.0 mm` steel ball (`Supports = OFF`). *(Recommended primary spec: off-the-shelf solid `Ø 22.0 mm` chrome steel / magnetic hematite sphere.)* |
| [`model.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/model.stl) | `122.00 × 114.00 × 37.26 mm` | `33,798` | `161.46 cm³` | Full assembled v4.0 Solo Pebble reference (`1×` sphere rolled forward in Front Active Nest). |

### Off-the-Shelf Electronics & Hardware BOM *(Per Single Pebble — Double for a Pair)*
- **Presence Sphere (`1×`)**: **`Ø 22.0 mm` (`7/8"`) Solid High-Carbon Chrome Steel Bearing Ball (`GCr15 / EN-31 / SAE 52100`)** or **Magnetic Hematite Sphere** (`~44 g`, ferromagnetic; `+241.5 mV` Hall swing — **never** `SS 304/316` stainless!).
- **Wi-Fi MCU (`1×`)**: `ESP32-C3 SuperMini` (`18.0 × 22.5 mm` rear USB-C cradle).
- **Halo LED Ring (`1×`)**: Standard **`8-Bit WS2812B 5050` Circular RGB LED Ring** (`OD 32.0 mm`, `ID 18.0 mm`, `5V`, stocked on Robu.in).
- **Presence Sensor (`1×`)**: Bare 3-pin **`SS49E` / `49E` `TO-92`** Linear Analog Hall Sensor (`3.3V` supply; NOT `A3144`, NOT a PCB module).
- **Nodal Bias Magnet (`1×`)**: **`Ø 6.0 × 3.0 mm`** Cylindrical Neodymium (`N35–N52`) Magnet.
- **Solderless Junctions, Fasteners & Passives**: `1× SYB-170` mini breadboard (`35 × 45 × 8.5 mm`, foam peeled off) + flat solid-core `22 AWG` U-jumpers, `1× 330 Ω` (`0.25W`) resistor, `1× 470 µF` (`25V`) electrolytic capacitor, `4× M3 × 12 mm` socket/button Allen screws, `4× Ø 10 × 2–3 mm` self-adhesive silicone bumper feet.

---

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` Textured PEI plate, `0.40 mm` nozzle, `0.42 mm` line width, zero AMS required).
- **Slicer Settings** (pre-configured in [`pebbles_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/pebbles_a1_plates.3mf)):
  - [`top_deck.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/top_deck.stl): **Already oriented Top-Face-Down (`Z = 0`)**. Use **`0.20 mm` Standard**, **Wall Generator = Arachne**, **3 Wall Loops (`1.26 mm`)**, **15% Gyroid infill**, **Supports = OFF**. Use regular **Warm Bone-Ivory / Natural Warm White PLA** (avoid heavy opaque `TiO₂` Matte White).
  - [`base_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/base_plinth.stl): **`0.20 mm` Standard**, **3 Wall Loops**, **15% Gyroid infill**, **Supports = OFF**.

### Parameterized Clearances & Key Variables ([`build_pebbles.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/build_pebbles.py))
| Variable | Value | Engineering Rationale |
| :--- | :--- | :--- |
| `TRAY_W × TRAY_D × DECK_TOP_Z` | `122.0 × 114.0 × 22.0 mm` | Compact palm-sized squircle pebble (`36%` narrower, `40%` less filament than v3.2) |
| `RING_OD / RING_ID` | `32.0 / 18.0 mm` | Standard Robu.in `8-Bit WS2812 5050` ring (`R_led = 12.50 mm`, `NUM_HALO_VANES = 8`) |
| `HALO_DIFFUSER_THICK` | `0.40 mm` | Exact `2 × 0.20 mm` cross-ply PEI-flat layers (`R = 11.90..16.30 mm`, `0` pinholes) |
| `TOWER_OUTER_R` | `8.40 mm` | `0.60 mm` slip clearance inside `18.0 mm` ring ID; keeps `1.40 mm` wall around `-3.92 mm` magnet |
| `BREADBOARD_BAY` | `36.0 × 48.0 × 17.2 mm` | Drops in an **uncut** peeled `SYB-170` (`35 × 45 × 8.5 mm`) on either flank with `8.7 mm` jumper clearance |
| `FIT_CLEARANCE` | `0.22 mm` | Clean slip-fit across perimeter rabbet & interlocking optical labyrinth dam |

---

## 4. Verification: Collision, Printability, Physics, Mesh & Firmware Audits
1. **21-Pair OpenCASCADE Boolean Interference & 5-Station Kinematic Roll Simulation**:
   - `top_deck ∩ base_plinth`, `8-Bit WS2812` ring, `Ø 6×3 mm` magnet, `SS49E`, `magnet ∩ SS49E`, `ESP32-C3` PCB + USB-C, external `12.2 × 6.1 mm` USB-C cable overmold, **full uncut `35 × 45 × 16.0 mm` `SYB-170` breadboard + jumper envelope**, and all 5 kinematic sphere roll stations (`t = 0.00..1.00`): **`0.000000 mm³`** across every pair.
2. **Zero-Support Printability & Floating-Island Audit (`Supports = OFF`)**:
   - `top_deck.stl`: **`11,765.5 mm²`** `Z = 0` PEI contact (`3` faces), **`0` floating islands**, max `>46.5°` bridge span **`8.75 mm`** (`0` violations).
   - `base_plinth.stl`: **`12,046.7 mm²`** `Z = 0` contact, **`0` floating islands**, max bridge span **`1.76 mm`** (`0` violations).
3. **3D Kelvin-Inversion Magnetostatics Audit**:
   - Idle bias at `SS49E`: **`+11.2 G`** (`< 2%` of linear range — zero saturation).
   - Occupied swing (`Ø 22.0 mm` solid chrome steel): **`+166.5 G` (`+241.5 mV`, `4.0×` above firmware's `60 mV` calibration gate)**.
4. **Watertight 2-Manifold Mesh & `.3mf` Plate Audits**:
   - `top_deck.stl`, `base_plinth.stl`, `presence_marbles.stl`, `model.stl`: **100% Watertight (`PASS`)**, **`0` non-manifold edges**, fits Bambu A1 bed (`min margin 67.0 mm` in `pebbles_a1_plates.3mf`).
5. **Native C++17 Firmware Unit Verification (`-Wall -Wextra -Werror`)**:
   - Verified `HallSensorArray` 1-stone hysteresis & polarity, `BootGestureDetector` power-cut-safe 2-beat unlock, `QuickRollGestureDetector` double-roll ping vs triple-roll hug + cooldown, `HaloEngine` across all 9 lighting styles & all 8 quirks (`≤ 350 mA` current cap), `isHourInQuietWindow` across all 24 hours & midnight wraparound, `CloudSyncClient` E2EE ping/hug propagation & 8-peer routing, captive DNS bounds checking, OTA SSRF/anti-loop rules, and unsigned timestamp underflow regression.

### Visual Previews & Exploded Architecture
- **Physically Ray-Traced Subsurface Studio Render**: [`previews/studio_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/previews/studio_render.png)
- **Labeled 3D Exploded Diagram**: [`previews/exploded_diagram.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/previews/exploded_diagram.png)
- **Bambu Lab A1 `.3mf` Plate Contact Sheet**: [`previews/a1_3mf_plates_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/previews/a1_3mf_plates_sheet.png)
- **4-View Orthographic Diagnostics**: [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/previews/diagnostic_views.png) | [`previews/diagnostic_top_deck.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/previews/diagnostic_top_deck.png) | [`previews/diagnostic_base_plinth.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/previews/diagnostic_base_plinth.png)

---

## 5. Current Status & Iteration Log

### Iteration 1.0 — Initial Parametric Enclosure & Steel-Core Spheres (2026-11-19)
- Initial `140 × 124 × 25 mm` chamfered tray, rear pill trough, 3 front dimples, and `Ø 25 mm` steel-core spheres.

### Iteration 1.1 — Zero-Knowledge Cloudflare Relay & E2EE Pairing Firmware (2026-11-23)
- Implemented `AES-256-GCM` E2EE firmware ([`firmware/`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/firmware/)) and hibernating Durable Object relay ([`cloudflare_relay/`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/cloudflare_relay/)).

### Iteration 2.0 — Soft Pebble CAD & 12-Peer Multiplexed RGB Engine (2026-11-23)
- Added `R = 22 mm` XY corners, `R = 5 mm` top fillet, and `/v2/mux` single-TLS 12-peer RGB sector firmware.

### Iteration 3.0–3.2 — Commercial Gallery Overhaul, `0.40 mm` Halo, Maker's Mark & `.3mf` Packaging (2026-11-27 – 2026-12-03)
- Rebuilt to `184 × 108 × 22 mm` Top-Face-Down PEI printing (`0` supports, `0` floating islands), offset nodal Hall physics (`+11.2 G` idle / `+241.5 mV` solid steel swing), `0.40 mm` (`2`-layer) halo window, raised `Z = 10.40 mm` LED cradles, `45°` V-arch shadowless baffles, `30 × 0.60 mm` Center-Top subtractive Maker's Mark, `17.2 mm` cut-breadboard vaults, and Bambu A1 `.3mf` plate packaging.

### Iteration 4.0–4.1 — Solo Pebble Edition, `pebble.sparksnstrokes.com` OTA & Captive Portal Stability (2026-12-06 – 2026-12-27)
- Distilled from 3 marbles down to **1 centered stone** (`122 × 114 × 22 mm`), adapted for Indian `8-Bit WS2812` (`OD 32 / ID 18 mm`) rings + uncut `SYB-170` bays.
- Added `v4.1.0` rollback-safe HTTPS OTA (`ota_updater.cpp`), `0x13` push-check, `WIFI_POWER_8_5dBm` stability clamp for ESP32-C3 SuperMini clones, zero-`malloc` bounds-checked captive DNS responder, and fixed the `now_ms < last_activity_ms_` unsigned underflow `SW_RESET` bug (verified live on real phone + hardware!).

### Iteration 4.2 — Project Rename (`pebbles`), De-AI-fied 8-Peer Setup UI, 9 Styles, Expressive Quirks & Live Preview (2026-12-28)
- **Status**: Firmware `v4.2.0` + native unit tests + real-device portal E2E harness (`firmware/tools/test_portal_e2e.py`) **BUILT & VERIFIED — READY FOR OFFICE HARDWARE TEST**.
- Renamed project `projects/marble_tray/` → `projects/pebbles/` (`Pebble-XXXX`, default password `pebble-setup-99`, NVS `pebble_v4`, `pebbles_v4_merged.bin` / `pebbles_v4_app.bin`) while keeping cryptographic domain strings (`MT1-*`, `MarbleTray-v1-Salt`) wire-compatible with `cloudflare_relay/`.
- Rewrote the Setup Portal (`webui.h`) with plain human copy, Wi-Fi first, dynamic `+ Add Another Friend` up to all **8 peers**, shape-agnostic stone calibration (`Set Resting` away from the glowing ring / `Set Active` on the glowing ring), collapsible Night Mode & Security drawers, and **live hardware preview (`POST /api/preview`)** for all **9 lighting styles** and **8 quirks** (including Apricot-Orange → Lavender `Connect Swirl` and Triple-Roll `Hug Aurora`).

### Iteration 4.3 — 12 Full-Spectrum Configurable Quirks & Zero-Wipe NVS Migration (2026-12-30)
- **Status**: Firmware `v4.3.0` (`pebbles_v4_app.bin` for OTA, `pebbles_v4_merged.bin` for USB flash) **BUILT & VERIFIED**.
- Integrated all **12 full-spectrum quirks** (`Connect Swirl`, `Matcha & Mint Bloom`, `Sakura Blush Orbit`, `Seafoam Tide Wave`, `Cotton Candy Melt`, `Firefly Meadow`, `Rose Heartbeat`, `Starlight Shimmer`, `Pastel Hug Aurora`, `Soft Ping Comet`, `Morning Dew Sunrise`, `Cozy Ember Fade`) directly into `HaloEngine` (`halos.cpp`), keeping `NIGHT_DIM_DEMO` (`13`) for quiet-hours preview.
- Added per-event quirk assignment (`quirk_for_event[7]` for Cloud Connect, Friend Arrives, Double-Roll Ping, Triple-Roll Hug, Both Together, Morning Greeting, Turn-Off Fade; each selectable as `0 = Off` or `1..12`) in the Setup UI (`webui.h`) and Portal API (`GET/POST /api/config` `qmap` / `qm0..qm6`), plus a collapsible 12-quirk live preview gallery and inline Night Dim preview.
- Preserved exact `1572`-byte `v4.2.0` `"cfg"` NVS prefix (`static_assert`) and stored the 7-byte quirk map under a separate `"qmap"` NVS key so already-paired `v4.2.0` devices upgrade to `v4.3.0` (or roll back) with zero loss of Wi-Fi, friend pairings, or Hall calibration.

### Iteration 4.3.1 — Instant `/v2/mux` Connect Fix, Serialized OTA TLS, Setup UX & `room_hex` (2026-12-30)
- **Status**: Firmware `v4.3.1` (`pebbles_v4_app.bin` for OTA, `pebbles_v4_merged.bin` for USB flash) **BUILT & VERIFIED**.
- **Critical `/v2/mux` 10-minute boot blackout fix (`sync_client.cpp`)**: `WebSocketsClient::begin()` resets `_lastConnectionFail = 0` and `loop()` skips connecting while `(millis() - _lastConnectionFail) < _reconnectInterval`, so setting `setReconnectInterval(600000)` before `beginSslWithCA()` silently blocked `/v2/mux` for the first 10 minutes after every boot. Now sets `setReconnectInterval(0)` → runs `ws.loop()` immediately → restores `600000` so boot connects in ~3s while library auto-reconnects with stale HMACs remain blocked. Also fixed unsigned time-delta wraparound, added a 110s missing-pong reconnect watchdog, and added `[Sync]` serial diagnostics.
- **Single-TLS OTA reliability (`ota_updater.cpp`)**: Pauses `/v2/mux` WebSocket before `GET /v2/ota/manifest` (not just before binary download) so 320 KB RAM ESP32-C3 never holds two concurrent mbedTLS sessions, refreshed `next_check_ms_` using post-request `millis()`, added final TLS chunk read guard, and added `[OTA]` serial diagnostics.
- **First-time Setup UX fixes (`webui.h`, `portal.cpp`, `storage.cpp`, `main.cpp`)**:
  - `loadCfg(preserveForm, refreshPeers)` prevents pair/calibration actions from wiping unsaved Wi-Fi SSID or form edits, and `Save & Connect` guards against empty Wi-Fi SSID.
  - One-shot NVS `"skip_bg"` flag set on `Save & Connect` skips the 5s stone boot-gesture unlock window once on reboot so leaving the steel ball on the ring after `2. Set Active` boots directly into sync (physical `BOOT` button still enters Setup Mode).
  - Exposed non-secret 32-char lowercase `room_hex` in `GET /api/config`, `POST /api/pair/generate`, `POST /api/pair/import`, and copyable **Room ID** inputs on paired friend cards for per-pair revocable relay keys.
