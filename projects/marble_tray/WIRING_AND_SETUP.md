# Paired Presence Pebble (`v4.0 Solo 8-Bit`) — Wiring, Deployment & Pairing Guide

## 1. Electronics Bench Wiring (`ESP32-C3 SuperMini` — Only 6 Signal/Power Wires!)

```mermaid
flowchart LR
    subgraph USB["5V USB-C Power"]
        MCU["ESP32-C3 SuperMini<br/>(Rear 18.4 mm Cradle)"]
    end

    subgraph BB["Uncut SYB-170 Breadboard (Right or Left Flank Bay)"]
        CAP["470 µF 25V Cap<br/>(5V ↔ GND, laid flat)"]
        RES["330 Ω Resistor<br/>(GPIO6 -> DIN)"]
    end

    subgraph HALO["1× 8-Bit WS2812B Ring (OD 32 / ID 18 mm)"]
        R1["8-LED Ring<br/>(LEDs 0..7)"]
    end

    subgraph SENSOR["1× SS49E Linear Hall Sensor (3.3V Rail)"]
        H0["Center SS49E (TO-92)<br/>(+ Ø6×3 Bias Magnet)"]
    end

    MCU -- "5V & GND" --> CAP --> R1
    MCU -- "GPIO6" --> RES -- "DIN" --> R1
    MCU -- "3V3 & GND" --> H0
    H0 -- "OUT -> GPIO1 (ADC1)" --> MCU
```

### Pinout Reference Table
| Component | Pin | `ESP32-C3 SuperMini` *(Default)* | `ESP32 DevKit` *(Alt Env)* | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Active Nest `SS49E`** | `Pin 1 (VCC)` / `Pin 2 (GND)` / `Pin 3 (OUT)` | `3V3` / `GND` / **`GPIO1`** | `3V3` / `GND` / `GPIO32` | Looking at the **flat printed face** of the bare `TO-92` chip with legs pointing down: Left = `VCC (3.3V)`, Middle = `GND`, Right = `OUT`. |
| **`8-Bit WS2812B` Ring** | `5V` / `GND` / `DIN` | `5V` / `GND` / **`GPIO6`** *(via `330 Ω`)* | `5V` / `GND` / `GPIO27` | Place the `470 µF` (`25V`) capacitor across `5V` and `GND` on the breadboard (bend leads 90° so it lies flat). |
| **Setup Failsafe Button** | Tactile `BOOT` | Onboard **`GPIO9`** | Onboard `GPIO0` | Accessible if ever needed before final assembly. |

### Physical Assembly Order in [`base_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/base_plinth.stl) *(v4.0 Solo Pebble)*
1. **Press-Fit Offset Flux-Nulling Magnet (`1× Ø 6 × 3 mm`)**: Press the neodymium disc magnet into the circular front pocket (`Y = -24.92 mm`, `Z = 8.95..11.95 mm`) inside the central `R = 8.40 mm` tower. Polarity (North-up vs South-up) does not matter — the `-3.92 mm` Y-offset keeps idle bias at `+11.2 G` (zero `3.3V` clipping) and firmware calibrates signed travel automatically.
2. **Seat Linear Hall Sensor (`1× SS49E`)**: Bend the three leads of the `SS49E` `90°` downward into the rear lead slot so the flat `TO-92` body rests horizontally in its `4.80 × 3.35 mm` upper seat (`Z = 12.05..13.70 mm`), and tuck its 3 thin wires through the `Z = 8.20..10.40 mm` under-ring `+Y` channel toward the breadboard bay.
3. **Mount `8-Bit WS2812B` Ring (`OD 32 / ID 18 mm`)**: Tack 3 short `26–28 AWG` wire leads to the `5V`, `GND`, and `DIN` pads on the back of the ring, then drop it over the `Ø 16.8 mm` tower onto the raised `Z = 10.40 mm` shelf inside the optical labyrinth dam, exiting the wires out the `+Y` dam notch.
4. **Seat `ESP32-C3 SuperMini` & Uncut `SYB-170` Breadboard**: Slide the `ESP32-C3 SuperMini` onto the central rear stepped ledges (`Z = 3.60 mm`, `Y = +28.6..+51.5 mm`) until its USB-C port sits flush behind the `1.68 mm` rear bulkhead. Peel the foam tape off your `SYB-170` (`35 × 45 × 8.5 mm`) mini breadboard, drop it flat into either **`36.0 × 48.0 mm` flank bay** (`X = ±[18.5..54.5], Y = -24..+24 mm`, directly under `top_deck`'s **`17.20 mm` headroom vaults**), and connect `5V`, `3V3`, `GND`, `GPIO1`, `GPIO6` + `330 Ω` resistor + flat-laid `470 µF` capacitor using pre-bent solid-core `22 AWG` U-jumpers.
5. **Close Stone Deck, Fasten & Apply Silicone Feet**: Flip [`top_deck.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/top_deck.stl) right-side up from its Top-Face-Down Textured PEI print orientation, seat its perimeter rabbet and 8-vane labyrinth groove onto `base_plinth`, fasten from underneath with **`4× M3 × 12 mm`** Allen screws at `(±46.0, ±42.0) mm`, press **`4× Ø 10 × 2–3 mm` self-adhesive silicone feet** over the corner counterbores, and drop the **`1× Ø 22.0 mm` solid chrome steel / magnetic hematite sphere** into the track!

---

## 2. Deploy Your Zero-Knowledge Cloudflare Relay (One-Time, `$0/mo` Free Tier)

From [`projects/marble_tray/cloudflare_relay/`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/cloudflare_relay/):

```bash
cd ~/playground/3d/projects/marble_tray/cloudflare_relay
npm install
npx wrangler login
npx wrangler deploy
npx wrangler secret put WORKER_GATE_SECRET
```

- **100% Free Plan (`$0/mo`)**: `wrangler.toml` uses SQLite Durable Objects (`new_sqlite_classes`) and edge-handled `setWebSocketAutoResponse("ping", "pong")` so NAT keepalives never wake the hibernating Durable Object.

---

## 3. Flash Both Pebbles & Provision on Your Desk

1. **Build & Upload Firmware** from [`projects/marble_tray/firmware/`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/):
   ```bash
   cd ~/playground/3d/projects/marble_tray/firmware
   pio run -e esp32c3_supermini -t upload
   ```
2. **First-Boot Automatic Setup AP**:
   - An unprovisioned pebble boots straight into Setup Mode (halo breathes soft indigo-violet) and broadcasts Wi-Fi **`MarbleTray-XXXX`** (initial WPA2 password: `marble-setup-99`).
   - Connect on your phone/laptop and open **`http://192.168.4.1`**.
3. **15-Second Solo Hall Calibration (Do on Both Pebbles)**:
   - Park the steel sphere in the **Rear Home Nest** and tap **`1. Capture Empty`**.
   - Roll the sphere forward into the **Front Active Nest** (watch the live millivolt bar jump by `~+240 mV`!) and tap **`2. Capture Occupied`**.
4. **Cryptographic Pairing (`MT1` Token)**:
   - On Pebble A, enter your `*.workers.dev` hostname and `WORKER_GATE_SECRET`, pick your friend's name & **24-bit signature RGB color**, and click **`Generate MT1 Token`**.
   - Paste that token into Pebble B under **`Import Partner Token`**.
5. **Choose Animations, Ping Gesture & Wi-Fi**:
   - Under **Section 4**, independently pick animations for **Friend Present**, **"Together" Mode**, and **My Own Marble**:
     - `Steady Glow (No Blink)`
     - `Slow Breathe` (adjustable `8–30 BPM`)
     - `Fast Pulse / Blink`
     - `Orbital Wave`
     - `Dual Tide Waves`
     - `Aurora Shimmer`
   - Keep **Quick Double-Roll Ping Gesture** enabled: rolling the marble **forward → back → forward within `2.8 s`** triggers an **8-second fast orbital ripple ping** on your friend's pebble!
   - Enter Wi-Fi credentials, timezone (`IST-5:30`), Quiet Hours, and click **`Save & Reboot into Locked Sync Mode`**.

---

## 4. Re-Entering Setup Mode Later (For Your Friend's Home Wi-Fi)

- **Power-Cut-Safe Two-Beat Solo Marble Unlock** (no tools or opening the case needed):
  1. Plug in USB-C power while watching the amber boot sweep (`0–5 s`) and **roll the marble forward into the Front Active Nest**.
  2. Within `0.5 s`, the 8-LED halo pulses **emerald green** — **roll the marble back to the Rear Home Nest within `3.5 seconds`** to confirm human intent!
  3. The halo turns breathing indigo-violet (`MarbleTray-XXXX` @ `http://192.168.4.1` opens for `15 minutes` so your friend can enter their home Wi-Fi SSID & password, then auto-locks).
  - *(Power-cut safe: if a BESCOM outage occurs while the marble was already resting forward, nobody rolls it back during the 3.5 s green window, so the pebble automatically resumes normal encrypted sync!)*
