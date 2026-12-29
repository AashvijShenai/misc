// Standalone 12-Quirk Full-Spectrum LED Showcase for Pebbles (ESP32-C3 SuperMini + 8-Bit WS2812B)
// Zero Wi-Fi or phone needed: plug into any USB power bank or laptop to demo all 12 quirks!
//   - Auto-cycles Quirks 1..12 with an exact 2.0s completely-off pause between each quirk.
//   - Onboard BOOT button (GPIO9):
//       * Short press: skip immediately to next quirk
//       * Hold >= 700ms: lock/unlock repeat on the current quirk (for closer inspection)

#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <math.h>
#include <stdint.h>

namespace {

constexpr int      PIN_HALO_DATA    = 6;
constexpr int      PIN_BOOT_BUTTON  = 9;
constexpr uint8_t  NUM_LEDS         = 8;
constexpr uint32_t PAUSE_OFF_MS     = 2000;
constexpr uint16_t MAX_CURRENT_MA   = 320;
constexpr float    MASTER_SCALE     = 0.78f;
constexpr float    TWO_PI_F         = 6.2831853f;

Adafruit_NeoPixel g_strip(NUM_LEDS, PIN_HALO_DATA, NEO_GRB + NEO_KHZ800);

struct RGBf {
    float r;
    float g;
    float b;
};

struct QuirkDef {
    const char* name;
    const char* palette;
    uint32_t    duration_ms;
};

constexpr QuirkDef QUIRKS[] = {
    {"Connect Swirl",       "Apricot -> Lavender",              3400},
    {"Matcha & Mint Bloom", "Sage Green -> Soft Mint",          2800},
    {"Sakura Blush Orbit",  "Cherry Blossom Pink & Pearl",      4200},
    {"Seafoam Tide Wave",   "Aqua Teal & Mint Foam",            4500},
    {"Cotton Candy Melt",   "Blush Pink <-> Dreamy Lilac",      4500},
    {"Firefly Meadow",      "Meadow Green & Warm Dewdrop",      4500},
    {"Rose Heartbeat",      "Warm Rose Pink Double-Pulse",      4000},
    {"Starlight Shimmer",   "Periwinkle Sky & Ice Lavender",    4500},
    {"Pastel Hug Aurora",   "Rose -> Lavender -> Fresh Mint",   5500},
    {"Soft Ping Comet",     "Peach-Pink & Apricot Cream",       4000},
    {"Morning Dew Sunrise", "Butter Yellow -> Peach -> Sky",    4500},
    {"Cozy Ember Fade",     "Warm Candlelight -> Cooling Glow", 3500},
};
constexpr uint8_t NUM_QUIRKS = sizeof(QUIRKS) / sizeof(QUIRKS[0]);

float clamp01(float x) {
    if (x < 0.0f) return 0.0f;
    if (x > 1.0f) return 1.0f;
    return x;
}

float smoothstep(float x) {
    x = clamp01(x);
    return x * x * (3.0f - 2.0f * x);
}

RGBf lerpRGB(const RGBf& a, const RGBf& b, float t) {
    t = clamp01(t);
    return {
        a.r + (b.r - a.r) * t,
        a.g + (b.g - a.g) * t,
        a.b + (b.b - a.b) * t,
    };
}

RGBf scaleRGB(const RGBf& c, float s) {
    return {c.r * s, c.g * s, c.b * s};
}

RGBf addRGB(const RGBf& a, const RGBf& b) {
    return {a.r + b.r, a.g + b.g, a.b + b.b};
}

float wrapDist(float a, float b, float period) {
    float d = fabsf(a - b);
    if (d > period * 0.5f) d = period - d;
    return d;
}

uint8_t gamma22(float linear_0_255) {
    if (linear_0_255 <= 0.5f) return 0;
    float norm = clamp01(linear_0_255 / 255.0f);
    float g = powf(norm, 2.2f) * 255.0f;
    int v = static_cast<int>(g + 0.5f);
    if (v <= 0) return 1; // Preserve lowest visible glow
    return (v > 255) ? 255 : static_cast<uint8_t>(v);
}

void flushFrame(const RGBf raw[NUM_LEDS]) {
    uint8_t out_r[NUM_LEDS], out_g[NUM_LEDS], out_b[NUM_LEDS];
    uint32_t sum_ch = 0;
    for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        out_r[i] = gamma22(raw[i].r * MASTER_SCALE);
        out_g[i] = gamma22(raw[i].g * MASTER_SCALE);
        out_b[i] = gamma22(raw[i].b * MASTER_SCALE);
        sum_ch += out_r[i] + out_g[i] + out_b[i];
    }
    // ~20 mA per full 255 channel
    uint32_t est_ma = (sum_ch * 20u) / 255u;
    float cap = 1.0f;
    if (est_ma > MAX_CURRENT_MA && est_ma > 0) {
        cap = static_cast<float>(MAX_CURRENT_MA) / static_cast<float>(est_ma);
    }
    for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        g_strip.setPixelColor(
            i,
            static_cast<uint8_t>(out_r[i] * cap),
            static_cast<uint8_t>(out_g[i] * cap),
            static_cast<uint8_t>(out_b[i] * cap)
        );
    }
    g_strip.show();
}

void clearStrip() {
    g_strip.clear();
    g_strip.show();
}

// Smooth overall entry/exit envelope so quirks breathe softly in & out of the 2s dark pause
float edgeEnvelope(uint32_t elapsed_ms, uint32_t duration_ms, uint32_t fade_in = 220, uint32_t fade_out = 360) {
    float env = 1.0f;
    if (fade_in > 0 && elapsed_ms < fade_in) {
        env *= smoothstep(static_cast<float>(elapsed_ms) / static_cast<float>(fade_in));
    }
    if (fade_out > 0 && elapsed_ms + fade_out > duration_ms) {
        float rem = (duration_ms > elapsed_ms) ? static_cast<float>(duration_ms - elapsed_ms) : 0.0f;
        env *= smoothstep(rem / static_cast<float>(fade_out));
    }
    return env;
}

void renderQuirk(uint8_t idx, uint32_t el_ms, uint32_t dur_ms, RGBf px[NUM_LEDS]) {
    for (uint8_t i = 0; i < NUM_LEDS; ++i) px[i] = {0, 0, 0};
    const float t_sec = static_cast<float>(el_ms) / 1000.0f;
    const float u = clamp01(static_cast<float>(el_ms) / static_cast<float>(dur_ms));

    switch (idx) {
        case 0: { // 1. Connect Swirl: Apricot-Orange circle -> Lavender circle
            const RGBf apricot  = {255.0f, 134.0f,  58.0f};
            const RGBf lavender = {180.0f, 122.0f, 255.0f};
            if (el_ms < 1650u) {
                float p = static_cast<float>(el_ms) / 1650.0f;
                float head = p * static_cast<float>(NUM_LEDS);
                for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                    float d = head - static_cast<float>(i);
                    if (d < 0.0f) d += static_cast<float>(NUM_LEDS);
                    float tail = (d < 3.6f) ? powf(1.0f - d / 3.6f, 1.5f) : 0.0f;
                    float lit = (static_cast<float>(i) <= head) ? (0.14f + 0.86f * tail) : (0.12f * tail);
                    px[i] = scaleRGB(apricot, lit);
                }
            } else {
                float p = clamp01(static_cast<float>(el_ms - 1650u) / 1750.0f);
                float head = p * static_cast<float>(NUM_LEDS);
                float fade = (p > 0.78f) ? smoothstep((1.0f - p) / 0.22f) : 1.0f;
                for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                    float d = head - static_cast<float>(i);
                    if (d < 0.0f) d += static_cast<float>(NUM_LEDS);
                    float tail = (d < 4.0f) ? powf(1.0f - d / 4.0f, 1.4f) : 0.0f;
                    float blend = (static_cast<float>(i) <= head) ? 1.0f : 0.0f;
                    RGBf c = lerpRGB(scaleRGB(apricot, 0.28f), lavender, clamp01(blend + tail * 0.6f));
                    float inten = (blend > 0.5f) ? (0.45f + 0.55f * tail) : (0.28f + 0.45f * tail);
                    px[i] = scaleRGB(c, inten * fade);
                }
            }
            break;
        }

        case 1: { // 2. Matcha & Mint Bloom (Sage Green -> Fresh Mint outward bloom)
            const RGBf matcha = { 74.0f, 215.0f, 112.0f};
            const RGBf mint   = {118.0f, 255.0f, 196.0f};
            float radius = smoothstep(clamp01(u / 0.62f)) * 4.4f;
            float env = edgeEnvelope(el_ms, dur_ms, 120, 550);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float dist = wrapDist(static_cast<float>(i), 0.0f, static_cast<float>(NUM_LEDS));
                float wave = smoothstep((radius - dist + 0.85f) / 1.15f);
                float crest = expf(-powf(dist - radius, 2.0f) * 1.4f);
                RGBf c = lerpRGB(matcha, mint, clamp01(crest * 0.85f + u * 0.35f));
                px[i] = scaleRGB(c, clamp01(wave * 0.80f + crest * 0.35f) * env);
            }
            break;
        }

        case 2: { // 3. Sakura Blush Orbit (Cherry Blossom Pink & Pearl-Cream twin petals)
            const RGBf sakura = {255.0f,  98.0f, 174.0f};
            const RGBf pearl  = {255.0f, 198.0f, 224.0f};
            const RGBf bed    = { 85.0f,  26.0f,  52.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 300, 420);
            float p1 = fmodf(t_sec * 1.55f, static_cast<float>(NUM_LEDS));
            float p2 = fmodf(p1 + 4.0f, static_cast<float>(NUM_LEDS));
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float d1 = wrapDist(static_cast<float>(i), p1, static_cast<float>(NUM_LEDS));
                float d2 = wrapDist(static_cast<float>(i), p2, static_cast<float>(NUM_LEDS));
                float g1 = expf(-d1 * d1 * 0.95f);
                float g2 = expf(-d2 * d2 * 0.95f);
                RGBf c = addRGB(bed, addRGB(scaleRGB(sakura, g1 * 0.92f), scaleRGB(pearl, g2 * 0.85f)));
                px[i] = scaleRGB(c, env);
            }
            break;
        }

        case 3: { // 4. Seafoam Tide Wave (Aqua Teal & Soft Mint opposing ocean waves)
            const RGBf aqua = { 28.0f, 224.0f, 220.0f};
            const RGBf foam = {132.0f, 255.0f, 206.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 320, 450);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / static_cast<float>(NUM_LEDS);
                float w1 = 0.5f + 0.5f * sinf(ang - t_sec * 2.4f);
                float w2 = 0.5f + 0.5f * sinf(ang * 2.0f + t_sec * 1.9f);
                float mix_t = clamp01(0.25f + 0.75f * (w1 * 0.6f + w2 * 0.4f));
                RGBf c = lerpRGB(aqua, foam, w2 * 0.72f);
                px[i] = scaleRGB(c, (0.24f + 0.76f * powf(mix_t, 1.3f)) * env);
            }
            break;
        }

        case 4: { // 5. Cotton Candy Melt (Blush Pink <-> Dreamy Lilac smooth pastel melt)
            const RGBf pink  = {255.0f,  96.0f, 180.0f};
            const RGBf lilac = {164.0f, 118.0f, 255.0f};
            const RGBf sky   = {128.0f, 204.0f, 255.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 380, 480);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / static_cast<float>(NUM_LEDS);
                float blend = 0.5f + 0.5f * sinf(ang + t_sec * 1.45f);
                float breath = 0.72f + 0.28f * sinf(t_sec * 2.0f + ang * 0.5f);
                RGBf c = lerpRGB(pink, lilac, blend);
                float hint = 0.5f + 0.5f * sinf(t_sec * 1.1f - ang);
                c = lerpRGB(c, sky, hint * 0.22f);
                px[i] = scaleRGB(c, breath * env);
            }
            break;
        }

        case 5: { // 6. Firefly Meadow (Soft Meadow Green + warm golden/mint drifting fireflies)
            const RGBf meadow = { 34.0f, 132.0f,  58.0f};
            const RGBf glow_y = {235.0f, 255.0f, 118.0f};
            const RGBf glow_m = {110.0f, 255.0f, 168.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 300, 450);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float fi = static_cast<float>(i);
                float sp1 = powf(0.5f + 0.5f * sinf(t_sec * 2.6f + fi * 1.7f), 4.0f);
                float sp2 = powf(0.5f + 0.5f * sinf(t_sec * 1.9f - fi * 2.3f + 1.1f), 4.0f);
                RGBf c = scaleRGB(meadow, 0.45f + 0.15f * sinf(t_sec * 1.2f + fi));
                c = addRGB(c, scaleRGB(glow_y, sp1 * 0.85f));
                c = addRGB(c, scaleRGB(glow_m, sp2 * 0.70f));
                px[i] = scaleRGB(c, env);
            }
            break;
        }

        case 6: { // 7. Rose Heartbeat (Cute lub-dub double-pulse in Warm Rose Pink)
            const RGBf rose  = {255.0f,  74.0f, 138.0f};
            const RGBf blush = {255.0f, 152.0f, 192.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 180, 380);
            // 1.33s heartbeat cycle -> ~3 crisp lub-dubs in 4.0s
            float cyc = fmodf(t_sec, 1.33f) / 1.33f;
            float b1 = expf(-powf((cyc - 0.16f) / 0.065f, 2.0f));
            float b2 = expf(-powf((cyc - 0.34f) / 0.085f, 2.0f)) * 0.82f;
            float pulse = clamp01(0.16f + 0.84f * fmaxf(b1, b2));
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / static_cast<float>(NUM_LEDS);
                float soft_var = 0.92f + 0.08f * sinf(ang + t_sec * 1.5f);
                RGBf c = lerpRGB(rose, blush, b2 * 0.55f);
                px[i] = scaleRGB(c, pulse * soft_var * env);
            }
            break;
        }

        case 7: { // 8. Starlight Shimmer (Periwinkle Sky & Ice Lavender twinkling shimmer)
            const RGBf sky   = { 92.0f, 168.0f, 255.0f};
            const RGBf lav   = {182.0f, 142.0f, 255.0f};
            const RGBf pearl = {224.0f, 240.0f, 255.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 320, 460);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float fi = static_cast<float>(i);
                float base_t = 0.5f + 0.5f * sinf(t_sec * 1.3f + fi * 0.9f);
                float tw1 = powf(0.5f + 0.5f * sinf(t_sec * 3.7f + fi * 2.1f), 3.0f);
                float tw2 = powf(0.5f + 0.5f * cosf(t_sec * 2.8f - fi * 1.6f), 4.0f);
                RGBf c = lerpRGB(sky, lav, base_t);
                c = lerpRGB(c, pearl, tw2 * 0.65f);
                px[i] = scaleRGB(c, (0.34f + 0.66f * clamp01(tw1 * 0.7f + tw2 * 0.55f)) * env);
            }
            break;
        }

        case 8: { // 9. Pastel Hug Aurora (Rose -> Lavender -> Fresh Mint slow wraparound)
            const RGBf rose = {255.0f, 102.0f, 168.0f};
            const RGBf lav  = {174.0f, 122.0f, 255.0f};
            const RGBf mint = { 82.0f, 242.0f, 190.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 450, 600);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float pos = fmodf((static_cast<float>(i) / static_cast<float>(NUM_LEDS)) + t_sec * 0.24f, 1.0f);
                RGBf c;
                if (pos < 0.333f) {
                    c = lerpRGB(rose, lav, pos / 0.333f);
                } else if (pos < 0.666f) {
                    c = lerpRGB(lav, mint, (pos - 0.333f) / 0.333f);
                } else {
                    c = lerpRGB(mint, rose, (pos - 0.666f) / 0.334f);
                }
                float swell = 0.72f + 0.28f * sinf(t_sec * 2.2f + static_cast<float>(i) * 0.78f);
                px[i] = scaleRGB(c, swell * env);
            }
            break;
        }

        case 9: { // 10. Soft Ping Comet (Gentler Peach-Pink & Apricot-Cream twin comets)
            const RGBf peach = {255.0f, 122.0f, 152.0f};
            const RGBf cream = {255.0f, 190.0f, 146.0f};
            float env = edgeEnvelope(el_ms, dur_ms, 180, 420);
            float head1 = fmodf(t_sec * 5.2f, static_cast<float>(NUM_LEDS));
            float head2 = fmodf(head1 + 4.0f, static_cast<float>(NUM_LEDS));
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float d1 = head1 - static_cast<float>(i);
                if (d1 < 0.0f) d1 += static_cast<float>(NUM_LEDS);
                float d2 = head2 - static_cast<float>(i);
                if (d2 < 0.0f) d2 += static_cast<float>(NUM_LEDS);
                float t1 = (d1 < 3.2f) ? powf(1.0f - d1 / 3.2f, 1.8f) : 0.0f;
                float t2 = (d2 < 3.2f) ? powf(1.0f - d2 / 3.2f, 1.8f) : 0.0f;
                RGBf c = addRGB(scaleRGB(peach, 0.14f + 0.86f * t1), scaleRGB(cream, 0.72f * t2));
                px[i] = scaleRGB(c, env);
            }
            break;
        }

        case 10: { // 11. Morning Dew Sunrise (Butter Yellow -> Soft Peach -> Pale Sky swell)
            const RGBf butter = {255.0f, 212.0f,  92.0f};
            const RGBf peach  = {255.0f, 148.0f, 134.0f};
            const RGBf sky    = {144.0f, 212.0f, 255.0f};
            float rise = smoothstep(clamp01(u / 0.72f));
            float fade = (u > 0.80f) ? smoothstep((1.0f - u) / 0.20f) : 1.0f;
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / static_cast<float>(NUM_LEDS);
                float h = 0.5f - 0.5f * cosf(ang); // 0 at bottom, 1 at top
                RGBf low_c = lerpRGB(butter, peach, clamp01(rise * 0.9f));
                RGBf hi_c  = lerpRGB(peach, sky, clamp01((rise - 0.35f) / 0.65f));
                RGBf c = lerpRGB(low_c, hi_c, h);
                float lit = smoothstep(clamp01(rise * 1.35f - h * 0.45f));
                px[i] = scaleRGB(c, (0.12f + 0.88f * lit) * fade);
            }
            break;
        }

        case 11: { // 12. Cozy Ember Fade (Warm Candlelight -> Cooling Ruby-Amber Fade)
            const RGBf flame = {255.0f, 166.0f,  78.0f};
            const RGBf ember = {230.0f,  78.0f,  34.0f};
            float env = (u < 0.08f) ? smoothstep(u / 0.08f) : powf(1.0f - clamp01((u - 0.08f) / 0.92f), 1.35f);
            for (uint8_t i = 0; i < NUM_LEDS; ++i) {
                float fi = static_cast<float>(i);
                float flick = 0.78f
                    + 0.13f * sinf(t_sec * 5.8f + fi * 1.9f)
                    + 0.09f * cosf(t_sec * 9.1f - fi * 2.7f);
                RGBf c = lerpRGB(flame, ember, clamp01(u * 1.25f));
                px[i] = scaleRGB(c, clamp01(flick) * env);
            }
            break;
        }
    }
}

uint8_t  g_quirk_idx       = 0;
bool     g_in_pause        = false;
bool     g_repeat_locked   = false;
uint32_t g_phase_start_ms  = 0;
uint32_t g_last_frame_ms   = 0;

// Button debounce / short vs long press state
bool     g_btn_down        = false;
uint32_t g_btn_down_ms     = 0;
bool     g_btn_long_fired  = false;

void announceQuirk(uint8_t idx) {
    Serial.printf("\n[Showcase] #%u/%u: %s (%s) — %.1fs%s\n",
                  static_cast<unsigned>(idx + 1),
                  static_cast<unsigned>(NUM_QUIRKS),
                  QUIRKS[idx].name,
                  QUIRKS[idx].palette,
                  static_cast<float>(QUIRKS[idx].duration_ms) / 1000.0f,
                  g_repeat_locked ? " [REPEAT LOCKED]" : "");
}

void flashLockAck() {
    RGBf px[NUM_LEDS];
    for (uint8_t i = 0; i < NUM_LEDS; ++i) px[i] = {180.0f, 200.0f, 255.0f};
    flushFrame(px);
    delay(110);
    clearStrip();
    delay(90);
}

void pollButton(uint32_t now_ms) {
    bool pressed = (digitalRead(PIN_BOOT_BUTTON) == LOW);
    if (pressed && !g_btn_down) {
        g_btn_down = true;
        g_btn_down_ms = now_ms;
        g_btn_long_fired = false;
    } else if (pressed && g_btn_down && !g_btn_long_fired && (now_ms - g_btn_down_ms) >= 700u) {
        g_btn_long_fired = true;
        g_repeat_locked = !g_repeat_locked;
        Serial.printf("[Showcase] Repeat Lock %s on #%u (%s)\n",
                      g_repeat_locked ? "ENABLED" : "DISABLED",
                      static_cast<unsigned>(g_quirk_idx + 1),
                      QUIRKS[g_quirk_idx].name);
        flashLockAck();
        g_in_pause = false;
        g_phase_start_ms = millis();
    } else if (!pressed && g_btn_down) {
        uint32_t held = now_ms - g_btn_down_ms;
        g_btn_down = false;
        if (!g_btn_long_fired && held >= 40u) {
            g_quirk_idx = static_cast<uint8_t>((g_quirk_idx + 1) % NUM_QUIRKS);
            g_in_pause = false;
            g_phase_start_ms = now_ms;
            announceQuirk(g_quirk_idx);
        }
    }
}

} // namespace

void setup() {
    Serial.begin(115200);
    pinMode(PIN_BOOT_BUTTON, INPUT_PULLUP);
    g_strip.begin();
    clearStrip();
    delay(350);

    Serial.println("\n========================================================");
    Serial.println("  PEBBLES — 12-Quirk Full-Spectrum LED Showcase");
    Serial.println("  2.0s dark pause between quirks | BOOT: tap=skip, hold=lock");
    Serial.println("========================================================");
    for (uint8_t i = 0; i < NUM_QUIRKS; ++i) {
        Serial.printf("  %2u. %-20s  [%s]\n",
                      static_cast<unsigned>(i + 1),
                      QUIRKS[i].name,
                      QUIRKS[i].palette);
    }

    g_quirk_idx = 0;
    g_in_pause = false;
    g_phase_start_ms = millis();
    announceQuirk(g_quirk_idx);
}

void loop() {
    uint32_t now_ms = millis();
    pollButton(now_ms);

    if (g_in_pause) {
        if ((now_ms - g_phase_start_ms) >= PAUSE_OFF_MS) {
            if (!g_repeat_locked) {
                g_quirk_idx = static_cast<uint8_t>((g_quirk_idx + 1) % NUM_QUIRKS);
            }
            g_in_pause = false;
            g_phase_start_ms = now_ms;
            announceQuirk(g_quirk_idx);
        }
        delay(8);
        return;
    }

    uint32_t dur = QUIRKS[g_quirk_idx].duration_ms;
    uint32_t el = now_ms - g_phase_start_ms;
    if (el >= dur) {
        clearStrip();
        g_in_pause = true;
        g_phase_start_ms = now_ms;
        Serial.println("[Showcase] --- 2.0s off ---");
        return;
    }

    if ((now_ms - g_last_frame_ms) >= 16u) {
        g_last_frame_ms = now_ms;
        RGBf px[NUM_LEDS];
        renderQuirk(g_quirk_idx, el, dur, px);
        flushFrame(px);
    }
}
