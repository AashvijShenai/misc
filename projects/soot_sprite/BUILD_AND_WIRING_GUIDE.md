# Soot Sprite (Susuwatari) — v3.0 Sculpted Fluffy All-SG90 Hardware, Wiring & Build Guide

Complete maker handbook for the **v3.0 Sculpted Fluffy All-SG90 Prototype (`projects/soot_sprite/`)**.
Prints straight off your **Bambu Lab A1** with lush, organic Studio Ghibli soot tufts + **Fuzzy Skin** (**zero wool/glue required**!), huge soulful **`Ø 26 mm`** eyes with snap-in white catchlight sparkles, zero exposed faceplate screws, zero chin holes, and a sleek **`12 mm` seamless coaster plinth** that hides the entire 2-axis SG90 gimbal inside the belly.

Designed to be **ultra-simple to build and test** using your on-hand **ESP32-C3 SuperMini** + **`4×` standard SG90 servos** (**zero transistors, zero diodes, zero micro-servos** — just `~$3–$6` in extra sensors!).

---

## 1. Complete Hardware Bill of Materials (BOM)

### A. Stage 1 Ultra-Simple Electronics (`~$3–$6` new parts!)

| # | Component | Exact Spec / Model | Qty | Est. Cost | Role |
| :-: | :--- | :--- | :-: | :-: | :--- |
| 1 | **Microcontroller** | **ESP32-C3 SuperMini** (`22.5 × 18.0 mm`) | `1` | *$0 (on hand)* | Brain, 6× hardware PWM, I2C/SPI |
| 2 | **Servos (All 4 Identical!)** | **SG90** *(or MG90S)* micro servo (`22.5 × 12.0 × 22.5 mm`, w/ included nylon horns & M2 screws) | `4` | *$0 (on hand)* | `2×` Eye Pan (Left/Right) + `1×` Base Yaw (`±45°`) + `1×` Base Pitch (`±14°`) |
| 3 | **Hand Proximity Sensor** | **VL53L0X** I2C Time-of-Flight breakout (`GY-530`, `13.3 × 10.5 mm`) | `1` | `~$2.50` | Tucked stationary inside the coaster front rim → detects hand (`< 150 mm`) |
| 4 | **Candy Magnet Sensor** | **A3144** TO-92 digital Hall switch *(or KY-003 breakout)* | `1` | `~$0.50` | Tucked inside the coaster front rim at desk-candy height → detects Konpeito! |
| 5 | **Power Smoothing Cap** | **`470 µF` 6.3V–10V** electrolytic capacitor *(strongly recommended)* | `1` | `~$0.20` | Prevents ESP32-C3 brown-out resets when all 4 SG90s move together |
| 6 | **Jumpers & USB-C Brick** | Female–Female `2.54 mm` Dupont jumpers (`10 cm`) + `5V / 2A` USB-C brick | `1 set` | `~$2` | Plug-and-play desk power & wiring in the spacious rear tray! |

### B. Optional Upgrade Add-Ons (Skip for Stage 1 Testing!)

| Component | Exact Spec / Model | Est. Cost | Why Add It Later? |
| :--- | :--- | :-: | :--- |
| **ESP32-C3 SuperMini Expansion Board (`HW-566`)** | `37.8 × 22.6 × 11.7 mm` carrier w/ `2.54 mm` headers + JST-PH charger | `~$2.50` | Nearly 100% solderless Dupont plug-in + built-in USB-C LiPo charging (fits natively in tray) |
| **1S Rechargeable LiPo Battery** | **`600 mAh` 3.7V LiPo** (`≤ 40 × 25 × 7 mm`, JST-PH 2.0) | `~$4–$5` | Makes it cordless (clips onto twin upper tray shelves above `HW-566`) |
| **Waveshare `0.71"` Double-Eye IPS LCD** | `GC9D01`, `51.0 × 20.0 mm`, `SH1.0` 11-pin cable included | `~$10–$13` | Drops in from the **INSIDE** via **Plate 5 (`lcd_inner_cradle`)** behind the exact same fluffy eye sockets! |
| **10 mm Coin Vibration Motor** | `3V–3.7V` (`Ø 10 × 3 mm`) + `2N2222` + `1 kΩ` + `1N4148` | `~$1.50` | Optional tactile purring (empty cup already reserved on right flank of tray) |

### C. Fasteners, Magnets & Finishing

| Item | Spec | Qty | Purpose |
| :--- | :--- | :-: | :--- |
| **M2 × 6 mm Screws** | Self-tapping screws (included in SG90 bags!) | `8` | `4×` eye SG90 mounting ears + `4×` gimbal SG90 mounting ears (ZERO exposed exterior screws!) |
| **Neodymium Disc Magnet** | **`Ø 6 × 2 mm`** (N35 or N52) | `1` | Sealed inside the split pastel Konpeito star candy |
| **Desk Ballast Weight** | `M8` steel washers / hex nuts / small coins (`≤ Ø 18.5 mm`) | `10–14` | Loaded from the **underside** into twin `Ø 19 mm` pockets inside `c1_coaster_base` |
| **CA Glue / Hot Glue** | Superglue (pupils/catchlights/Konpeito) + hot glue (ballast/sensors) | `1` | Keeps pupils crisp and ballast coins silent |
| **Glossy Eye Polish *(optional)*** | `600→1500` grit sandpaper + 1 thin coat clear gloss nail polish / varnish | `1` | Gives the `Ø 26 mm` white eyeballs wet, glass-like studio puppet sheen! |

---

## 2. Wiring Guide & ESP32-C3 SuperMini Pinout

> [!IMPORTANT]
> **Power Tip for `4× SG90` Servos:**
> - Power the ESP32-C3 SuperMini from a **`5V / 2A` USB-C wall adapter** (not a weak 500 mA keyboard port) and wire all `4×` SG90 Red (`+V`) and Brown (`GND`) leads to `5V`/`GND` with the **`470 µF` capacitor** across `5V` (`+` long leg) and `GND` (`-` striped side).
> - Always power **`VL53L0X`** and **`A3144`** from **`3V3`** (3.3V)!

### Master ESP32-C3 SuperMini GPIO Pin Table (Zero Strapping Hazards)

| ESP32-C3 Pin | Stage 1 (All-SG90 Mech Eyes — Default) | Stage 1B (Waveshare `0.71"` Dual-LCD) | Notes |
| :---: | :--- | :--- | :--- |
| **`GPIO 0`** | **SG90 #1 Yaw Servo** (Orange/Yellow) | **SG90 #1 Yaw Servo** (unchanged) | Hardware PWM ch 0 (`±45°` + startle micro-shiver) |
| **`GPIO 1`** | **SG90 #2 Pitch Servo** (Orange/Yellow) | **SG90 #2 Pitch Servo** (unchanged) | Hardware PWM ch 1 (`±13.5°`) |
| **`GPIO 2`** | *(Spare)* | **LCD `DC`** (Data/Command) | Output-only; safe at boot |
| **`GPIO 3`** | **A3144 Hall Sensor `OUT`** (Pin 3) | **A3144 Hall Sensor `OUT`** (unchanged) | Internal `INPUT_PULLUP` (`LOW` = Konpeito!) |
| **`GPIO 4`** | **VL53L0X `SDA`** | **VL53L0X `SDA`** (unchanged) | I2C Data (`0x29`) |
| **`GPIO 5`** | **VL53L0X `SCL`** | **VL53L0X `SCL`** (unchanged) | I2C Clock |
| **`GPIO 6`** | **SG90 #3 Left Eye Servo** (Orange/Yellow) | **LCD `CLK`** (SPI2 SCLK) | Native SPI2 clock pin |
| **`GPIO 7`** | **SG90 #4 Right Eye Servo** (Orange/Yellow) | **LCD `DIN`** (SPI2 MOSI) | Native SPI2 MOSI pin |
| **`GPIO 8`** | *(Free — onboard LED)* | **LCD `RST1 + RST2`** (tied together) | Output reset pulse |
| **`GPIO 9`** | *(DO NOT USE — BOOT Button)* | *(DO NOT USE — BOOT Button)* | Kept free for USB-C flashing |
| **`GPIO 10`** | *(Spare)* | **LCD `CS1`** (Left Eye CS) | Native SPI2 CS |
| **`GPIO 20`** | *(Spare)* | **LCD `CS2`** (Right Eye CS) | Right Eye CS |
| **`GPIO 21`** | *(Spare — optional coin vibro later)* | *(Spare — optional coin vibro later)* | Uncomment `ENABLE_VIBRO_MOTOR` if added |
| **`5V`** | `4×` SG90 Red (`+V`) + `470 µF (+)` | `2×` Gimbal SG90 Red (`+V`) + `470 µF (+)` | Main actuator rail |
| **`3V3`** | VL53L0X `VIN`, A3144 Pin 1 | Same + LCD `VCC`, `BL1`, `BL2` | Clean 3.3V logic rail |
| **`GND`** | Common Ground (`470 µF (-)`, all servos & sensors) | Same + LCD `GND` | Tie every ground together |

### Ultra-Simple Stage 1 Wiring Diagram (Zero Transistors!)

```text
                    +-----------------------------------+
                    |       ESP32-C3 SuperMini          |
                    |  (or plugged into HW-566 Carrier) |
                    +-----------------------------------+
                      |    |    |    |    |    |    |   |   |
          +-----------+    |    |    |    |    |    |   |   +--- 5V --+--[470uF+]--+--> SG90 Red (+V) x4
          |                |    |    |    |    |    |   |             |            |
        GPIO0            GPIO1  |  GPIO6 GPIO7 |    |  GND -----------+--[470uF-]--+--> SG90 Brown (GND) x4
          |                |    |    |    |    |    |                              |
          v                v    |    v    v    |    +--- 3V3 ----------------------+--> VL53L0X VIN + A3144 Pin1
     [SG90 #1]        [SG90 #2] | [SG90 #3] [SG90 #4]                              |
     Base Yaw        Base Pitch | Left Eye  Right Eye                              +--> VL53L0X GND + A3144 Pin2
                                |
                         GPIO3--+---> [A3144 Hall Pin 3 (OUT)]  (In Coaster Front Rim: 1=3V3, 2=GND, 3=OUT)
                         GPIO4------> [VL53L0X SDA]             (In Coaster Front Rim behind optical slit)
                         GPIO5------> [VL53L0X SCL]

  --- OPTIONAL STAGE 1B SWAP: Waveshare 0.71" Double-Eye LCD (SH1.0 11-pin cable) ---
      VCC->3V3 | GND->GND | DIN->GPIO7 | CLK->GPIO6 | DC->GPIO2
      CS1->GPIO10 | CS2->GPIO20 | RST1+RST2->GPIO8 | BL1+BL2->3V3
```

---

## 3. Bambu Lab A1 Printing (`soot_sprite_a1_plates.3mf`)

See the dedicated **[PRINT_SETTINGS.md](PRINT_SETTINGS.md)** for the exact per-plate manual Bambu Studio checklist (including **Plate 1 Fuzzy Skin `Contour 0.15 mm / 0.35 mm`** — critical because Bambu Studio often drops imported Fuzzy Skin parameters!).

Quick summary of the **5 Plates**:
- **Plate 1 (Matte Black — Fuzzy Skin ON!):** Sculpted fluffy `upper_soot_body` + inverted `lower_soot_skirt` (`0.16 mm`, `10%` Gyroid, **zero external supports**!).
- **Plate 2 (Matte Black — Smooth, NO Fuzzy Skin):** Seamless-top `c1_coaster_base` (with flush underside `22 mm` Maker's Mark), gimbal, SG90 eye carrier, tray, chunky horn gears, pupils, arms, stubby feet & coal.
- **Plate 3 (Glossy White — `0.12 mm` Fine):** `2× Ø 26 mm` eyeballs + `4×` snap-in white catchlight sparkle dots (includes 2 spares!).
- **Plate 4 (Pastel Pink/Yellow/Mint):** Split magnetic Konpeito star candy (`konpeito_bottom` + `konpeito_top`).
- **Plate 5 *(Optional — Skip for Stage 1)*:** Internal `lcd_inner_cradle` for the Waveshare `0.71"` Double-Eye LCD.

---

## 4. Step-by-Step Assembly Guide

### Step 1 — Pre-Center ALL 4 SG90 Servos FIRST (CRITICAL!)
1. Flash [`firmware/soot_sprite.ino`](firmware/soot_sprite.ino) to your **ESP32-C3 SuperMini** (`Board: ESP32C3 Dev Module`, `Tools → USB CDC On Boot → Enabled`, install `ESP32Servo` + `Adafruit_VL53L0X`).
2. Plug in all 4 SG90s, open Serial Monitor (`115200` baud), and send **`c`** (`CALIBRATE_CENTER`). All 4 SG90s lock to exact **`90°` center**.

### Step 2 — Assemble Soulful `Ø 26 mm` Mechanical Eyes
1. *(Optional 5-min pro finish)* Wet-sand `eyeball_left/right` (`600 → 1500` grit) and brush 1 thin coat of clear gloss nail polish / varnish.
2. Snap a white **`catchlight`** dot into the upper-right socket of each black **`pupil`**, then snap each pupil into the front recess of `eyeball_left/right` (tiny drop of CA glue).
3. Mount `SG90 #3` & `SG90 #4` upright into `eye_carrier_mech` with their **output shafts toward the INNER center (`X = ±11.5 mm`)**, feeding cables down through the twin cutouts, and secure with `4× M2` servo screws.
4. Gently flex `eye_carrier_mech`'s upper bridge ~1 mm to drop each eyeball's lower pin into its cup and upper stem through the top journal bore, pointing both pupils straight ahead (`-Y`).
5. Press a **standard nylon SG90 single-arm horn** (trimmed to ~11 mm) into the underside slot of `servo_gear_left` and `servo_gear_right`. With both eye SG90s centered at `90°`, seat the gears onto the shafts so each center tooth meshes cleanly into the eyeball sector gear's center valley, and tighten the center horn screws!

### Step 3 — Load Coaster Base (Underside) & Assemble 2-Axis Gimbal
1. **Underside Ballast & Stationary Sensors:** Flip `c1_coaster_base` upside down (leaving the seamless top deck spotless!).
   - Press `VL53L0X` into the front underside pocket facing out the optical slit (`X = 0`) and `A3144` right beside it (`X = +12.5 mm`, flat text face forward `-Y`), routing their 4+3 thin Dupont wires straight back through the internal wire tunnel to the center shaft! (Dab of hot glue holds them snugly.)
   - Stack 5–7 `M8` steel washers, hex nuts, or small coins (`≤ Ø 18.5 mm`) into each of the two underside `Ø 19 mm` pockets (seal with hot glue so they sit flush inside `Z >= 0`!).
2. **Yaw Servo (`SG90 #1`):** Drop upright into the center pocket (shaft toward front `-Y`), feed wire out rear `+Y` slot, secure with `2× M2` screws.
3. **Yaw Turntable & Pitch Servo (`SG90 #2`):** Press the standard **SG90 double-arm horn** into `c1_yaw_turntable`, lock straight forward (`-Y`) onto `SG90 #1`. Slide `SG90 #2` horizontally into the cradle (shaft pointing `+X`), fasten with `2× M2` screws.
4. **Pitch Dock (`c1_pitch_dock`):** Press an **SG90 single-arm horn** (pointing upward) into the right arm recess (`+X`), flex the left passive trunnion pin into the left bearing bore, align level at `90°`, and tighten onto `SG90 #2`.

### Step 4 — Twist-Lock Body, Connect Electronics & Snap Limbs
1. Snap `foot_left` and `foot_right` into the two front underside sockets of `lower_soot_skirt` (tiny drop of CA glue).
2. Route the coaster sensor leads (`VL53L0X` + `A3144`) and `SG90 #1/#2` cables cleanly up through the hollow center of `c1_pitch_dock` and through the wide slots in `core_electronics_tray`.
3. **Bayonet Twist-Lock:** Lower `lower_soot_skirt` onto `c1_pitch_dock` (aligning the 3 lugs with the 3 open notches) and **twist `30°` clockwise** until it hits the positive stops!
4. Seat `core_electronics_tray` and `eye_carrier_mech` inside the equator, place your **ESP32-C3 SuperMini** (or `HW-566` board) into the rear cradle (USB-C facing rear `+Y` slot), plug in all Dupont jumpers + `470 µF` cap, and test live via Serial Monitor (`k` = Konpeito cross-eye, `s` = startled recoil + shiver, `r` = autonomous)!
5. Lower the sculpted fluffy `upper_soot_body` onto `lower_soot_skirt`'s alignment lip so the `Ø 26 mm` glossy eyes emerge seamlessly through the fluffy eye-framing tufts, press `arm_left` and `arm_right` into the hidden side cheek sockets, and glue the `6 × 2 mm` magnet inside `konpeito_bottom` + `konpeito_top`!

---

## 5. Iterative Upgrade Roadmap
- **v3.0 (Current — Sculpted Fluffy All-SG90):** Instant Studio Ghibli shelf appeal right off the Bambu A1 with parts on hand (`4× SG90` + `ESP32-C3 SuperMini`).
- **v3.1 Optional Swaps (Same Sculpted Shell!):** Print **Plate 5 (`lcd_inner_cradle`)** to drop in the Waveshare `0.71"` Double-Eye LCD behind the exact same circular soot sockets, or plug in a `600 mAh` LiPo + `HW-566` for cordless operation.
- **v4.0 Compact Shrink & C3 Shadow-Seeking Rover:** Once personality tuning is dialed in, shrink down with `3.7g` micro servos and twist-lock the bayonet dome onto an autonomous N20 hidden-wheel rover base!
