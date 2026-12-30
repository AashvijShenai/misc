#include "halos.h"

#include <math.h>
#include <string.h>

#if defined(ARDUINO)
#include <Adafruit_NeoPixel.h>
namespace {
Adafruit_NeoPixel g_strip(marble_tray::TOTAL_LEDS, marble_tray::PIN_HALO_DATA, NEO_GRB + NEO_KHZ800);
}
#endif

namespace marble_tray {

namespace {

static constexpr float TWO_PI_F = 6.28318530718f;

uint8_t gamma22(float v01) {
    if (v01 <= 0.0f) return 0;
    if (v01 >= 1.0f) return 255;
    float g = powf(v01, 2.2f) * 255.0f + 0.5f;
    if (g > 255.0f) g = 255.0f;
    if (v01 > 0.006f && g < 1.0f) g = 1.0f;
    return static_cast<uint8_t>(g);
}

HaloEffectMode sanitizeEffect(uint8_t raw) {
    if (raw >= static_cast<uint8_t>(HaloEffectMode::COUNT)) {
        return HaloEffectMode::SLOW_BREATHE;
    }
    return static_cast<HaloEffectMode>(raw);
}

int singleTargetedPeer(const TrayConfig& cfg, uint8_t slot) {
    int found = -1;
    uint16_t mask = cfg.slot_peer_mask[slot];
    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        if (cfg.peers[p].enabled && ((mask >> p) & 0x01u)) {
            if (found != -1) return -1;
            found = static_cast<int>(p);
        }
    }
    return found;
}

float clamp01(float v) {
    return (v < 0.0f) ? 0.0f : ((v > 1.0f) ? 1.0f : v);
}

struct RGBf {
    float r;
    float g;
    float b;
};

float smoothstep01(float x) {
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

float quirkEdgeEnvelope(uint32_t elapsed_ms, uint32_t duration_ms, uint32_t fade_in = 220, uint32_t fade_out = 360) {
    float env = 1.0f;
    if (fade_in > 0 && elapsed_ms < fade_in) {
        env *= smoothstep01(static_cast<float>(elapsed_ms) / static_cast<float>(fade_in));
    }
    if (fade_out > 0 && elapsed_ms + fade_out > duration_ms) {
        float rem = (duration_ms > elapsed_ms) ? static_cast<float>(duration_ms - elapsed_ms) : 0.0f;
        env *= smoothstep01(rem / static_cast<float>(fade_out));
    }
    return env;
}

} // namespace

bool isHourInQuietWindow(bool enabled, uint8_t start_hour, uint8_t end_hour, int current_local_hour) {
    if (!enabled || current_local_hour < 0 || current_local_hour > 23) return false;
    if (start_hour == end_hour) return false;
    if (start_hour < end_hour) {
        return current_local_hour >= start_hour && current_local_hour < end_hour;
    }
    return current_local_hour >= start_hour || current_local_hour < end_hour;
}

void HaloEngine::begin() {
    memset(raw_linear_, 0, sizeof(raw_linear_));
    memset(pixels_, 0, sizeof(pixels_));
    connect_bloom_until_ms_ = 0;
    connect_bloom_quirk_    = HaloQuirk::NONE;
    local_ping_until_ms_    = 0;
    local_ping_quirk_       = HaloQuirk::NONE;
    sunrise_until_ms_       = 0;
    sunrise_quirk_          = HaloQuirk::NONE;
    together_sparkle_until_ = 0;
    together_sparkle_quirk_ = HaloQuirk::NONE;
    ember_fade_until_ms_    = 0;
    ember_fade_quirk_       = HaloQuirk::NONE;
    prev_any_peer_active_   = false;
    prev_any_lit_           = false;
#if defined(ARDUINO)
    g_strip.begin();
    g_strip.clear();
    g_strip.show();
#endif
}

void HaloEngine::triggerConnectBloom(uint32_t now_ms, const TrayConfig& cfg) {
    HaloQuirk q = cfg.quirkForEvent(QuirkEvent::ON_CLOUD_CONNECT);
    uint32_t dur = quirkDurationMs(q);
    if (q == HaloQuirk::NONE || dur == 0) {
        connect_bloom_until_ms_ = 0;
        connect_bloom_quirk_    = HaloQuirk::NONE;
        return;
    }
    connect_bloom_quirk_    = q;
    connect_bloom_start_ms_ = now_ms;
    connect_bloom_until_ms_ = now_ms + dur;
}

void HaloEngine::triggerLocalPingCue(uint32_t now_ms, bool is_hug, const TrayConfig& cfg) {
    HaloQuirk q = cfg.quirkForEvent(is_hug ? QuirkEvent::ON_TRIPLE_HUG : QuirkEvent::ON_DOUBLE_PING);
    uint32_t dur = quirkDurationMs(q);
    if (q == HaloQuirk::NONE || dur == 0) {
        local_ping_until_ms_ = 0;
        local_ping_quirk_    = HaloQuirk::NONE;
        return;
    }
    local_ping_quirk_    = q;
    local_ping_start_ms_ = now_ms;
    local_ping_until_ms_ = now_ms + dur;
}

void HaloEngine::triggerSunriseGreeting(uint32_t now_ms, const TrayConfig& cfg) {
    HaloQuirk q = cfg.quirkForEvent(QuirkEvent::ON_MORNING_GREETING);
    uint32_t dur = quirkDurationMs(q);
    if (q == HaloQuirk::NONE || dur == 0) {
        sunrise_until_ms_ = 0;
        sunrise_quirk_    = HaloQuirk::NONE;
        return;
    }
    sunrise_quirk_    = q;
    sunrise_start_ms_ = now_ms;
    sunrise_until_ms_ = now_ms + dur;
}

void HaloEngine::triggerTogetherSparkle(uint32_t now_ms, const TrayConfig& cfg) {
    HaloQuirk q = cfg.quirkForEvent(QuirkEvent::ON_TOGETHER_JOIN);
    uint32_t dur = quirkDurationMs(q);
    if (q == HaloQuirk::NONE || dur == 0) {
        together_sparkle_until_ = 0;
        together_sparkle_quirk_ = HaloQuirk::NONE;
        return;
    }
    together_sparkle_quirk_ = q;
    together_sparkle_start_ = now_ms;
    together_sparkle_until_ = now_ms + dur;
}

uint8_t HaloEngine::localHeartbeatPhaseQ8(uint32_t now_ms, uint8_t bpm) const {
    uint32_t safe_bpm = (bpm < 6) ? 6 : ((bpm > 40) ? 40 : bpm);
    uint32_t period_ms = 60000u / safe_bpm;
    uint32_t rem = now_ms % period_ms;
    return static_cast<uint8_t>((rem * 256u) / period_ms);
}

void HaloEngine::evaluateEffectPixel(
    HaloEffectMode mode,
    const uint8_t base_rgb[3],
    uint8_t led_idx,
    uint8_t phase_q8,
    uint32_t now_ms,
    uint8_t seed,
    float scale,
    float& out_r,
    float& out_g,
    float& out_b
) const {
    float br = base_rgb[0] / 255.0f;
    float bg = base_rgb[1] / 255.0f;
    float bb = base_rgb[2] / 255.0f;
    float phase_rad = (static_cast<float>(phase_q8) / 256.0f) * TWO_PI_F;
    float led_ang   = (static_cast<float>(led_idx) / static_cast<float>(LEDS_PER_RING)) * TWO_PI_F;

    switch (mode) {
        case HaloEffectMode::STEADY: {
            out_r = br * scale;
            out_g = bg * scale;
            out_b = bb * scale;
            return;
        }
        case HaloEffectMode::SLOW_BREATHE: {
            float w = 0.5f - 0.5f * cosf(phase_rad);
            float env = 0.24f + 0.76f * w;
            out_r = br * scale * env;
            out_g = bg * scale * env;
            out_b = bb * scale * env;
            return;
        }
        case HaloEffectMode::FAST_PULSE: {
            float fast_rad = (static_cast<float>(now_ms % 800u) / 800.0f) * TWO_PI_F;
            float w = 0.5f - 0.5f * cosf(fast_rad);
            float env = 0.10f + 0.90f * (w * w);
            out_r = br * scale * env;
            out_g = bg * scale * env;
            out_b = bb * scale * env;
            return;
        }
        case HaloEffectMode::ORBITAL_WAVE: {
            float spin = (static_cast<float>(now_ms % 2200u) / 2200.0f) * TWO_PI_F;
            float crest = 0.5f + 0.5f * cosf(led_ang - spin);
            float env = 0.16f + 0.84f * (crest * crest);
            out_r = br * scale * env;
            out_g = bg * scale * env;
            out_b = bb * scale * env;
            return;
        }
        case HaloEffectMode::DUAL_WAVE: {
            float spin = (static_cast<float>(now_ms % 2800u) / 2800.0f) * TWO_PI_F;
            float crest = 0.5f + 0.5f * cosf(2.0f * (led_ang - spin));
            float env = 0.18f + 0.82f * crest;
            out_r = br * scale * env;
            out_g = bg * scale * env;
            out_b = bb * scale * env;
            return;
        }
        case HaloEffectMode::SHIMMER: {
            float t = static_cast<float>(now_ms) * 0.0038f;
            float s1 = sinf(t + led_ang * 2.0f + static_cast<float>(seed) * 1.1f);
            float s2 = sinf(t * 1.73f - led_ang * 3.0f + 0.7f);
            float w = 0.5f + 0.25f * (s1 + s2);
            float env = 0.35f + 0.65f * w;
            out_r = br * scale * env;
            out_g = bg * scale * env;
            out_b = bb * scale * env;
            return;
        }
        case HaloEffectMode::CANDLELIGHT: {
            // Warm hearth flicker mixing 3 incommensurate frequencies
            float t = static_cast<float>(now_ms) * 0.0062f;
            float f1 = sinf(t + led_idx * 1.9f);
            float f2 = sinf(t * 2.37f - led_idx * 0.8f);
            float f3 = sinf(t * 0.43f + static_cast<float>(seed));
            float flick = 0.52f + 0.22f * f1 + 0.16f * f2 + 0.10f * f3;
            float env = clamp01(flick);
            // Slight warm ember tint toward apricot-amber on dips
            float warm = 0.25f * (1.0f - env);
            out_r = (br * (1.0f - warm) + 1.00f * warm) * scale * (0.28f + 0.72f * env);
            out_g = (bg * (1.0f - warm) + 0.36f * warm) * scale * (0.28f + 0.72f * env);
            out_b = (bb * (1.0f - warm) + 0.05f * warm) * scale * (0.28f + 0.72f * env);
            return;
        }
        case HaloEffectMode::FIREFLY_DRIFT: {
            // Soft dim base + two drifting golden-tinted firefly glints
            float t = static_cast<float>(now_ms) * 0.001f;
            float p1 = fmodf(t * 0.55f, 1.0f) * TWO_PI_F;
            float p2 = fmodf(1.0f - fmodf(t * 0.37f + 0.4f, 1.0f), 1.0f) * TWO_PI_F;
            float g1 = powf(0.5f + 0.5f * cosf(led_ang - p1), 6.0f) * (0.5f + 0.5f * sinf(t * 2.9f));
            float g2 = powf(0.5f + 0.5f * cosf(led_ang - p2), 6.0f) * (0.5f + 0.5f * cosf(t * 2.1f));
            float spark = clamp01(g1 + g2);
            float env = 0.18f + 0.82f * spark;
            out_r = (br * (1.0f - 0.35f * spark) + 1.00f * 0.35f * spark) * scale * env;
            out_g = (bg * (1.0f - 0.35f * spark) + 0.86f * 0.35f * spark) * scale * env;
            out_b = (bb * (1.0f - 0.35f * spark) + 0.45f * 0.35f * spark) * scale * env;
            return;
        }
        case HaloEffectMode::APRICOT_LAVENDER: {
            // Lush slow pastel drift between warm apricot (#ff8e42) and soft lavender (#b488ff)
            float spin = (static_cast<float>(now_ms % 5200u) / 5200.0f) * TWO_PI_F;
            float mix = 0.5f + 0.5f * cosf(led_ang - spin);
            float breathe = 0.78f + 0.22f * sinf(static_cast<float>(now_ms) * 0.0018f);
            float r_col = 1.00f * (1.0f - mix) + 0.68f * mix;
            float g_col = 0.48f * (1.0f - mix) + 0.44f * mix;
            float b_col = 0.14f * (1.0f - mix) + 1.00f * mix;
            out_r = r_col * scale * breathe;
            out_g = g_col * scale * breathe;
            out_b = b_col * scale * breathe;
            return;
        }
        default: {
            out_r = br * scale;
            out_g = bg * scale;
            out_b = bb * scale;
            return;
        }
    }
}

void HaloEngine::renderQuirkFrame(
    HaloQuirk quirk,
    const uint8_t accent_rgb[3],
    uint32_t elapsed_ms,
    float scale
) {
    RGBf px[LEDS_PER_RING];
    for (uint8_t i = 0; i < LEDS_PER_RING; ++i) px[i] = {0.0f, 0.0f, 0.0f};

    const uint32_t dur_ms = quirkDurationMs(quirk);
    if (quirk == HaloQuirk::NONE || dur_ms == 0u) {
        for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
            raw_linear_[k] = {0, 0, 0};
        }
        return;
    }

    const float t_sec = static_cast<float>(elapsed_ms) / 1000.0f;
    const float u = clamp01(static_cast<float>(elapsed_ms) / static_cast<float>(dur_ms));
    const float n_leds = static_cast<float>(LEDS_PER_RING);

    switch (quirk) {
        case HaloQuirk::CONNECT_SWIRL: { // 1. Apricot-Orange circle -> Lavender circle
            const RGBf apricot  = {255.0f, 134.0f,  58.0f};
            const RGBf lavender = {180.0f, 122.0f, 255.0f};
            if (elapsed_ms < 1650u) {
                float p = static_cast<float>(elapsed_ms) / 1650.0f;
                float head = p * n_leds;
                for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                    float d = head - static_cast<float>(i);
                    if (d < 0.0f) d += n_leds;
                    float tail = (d < 3.6f) ? powf(1.0f - d / 3.6f, 1.5f) : 0.0f;
                    float lit = (static_cast<float>(i) <= head) ? (0.14f + 0.86f * tail) : (0.12f * tail);
                    px[i] = scaleRGB(apricot, lit);
                }
            } else {
                float p = clamp01(static_cast<float>(elapsed_ms - 1650u) / 1750.0f);
                float head = p * n_leds;
                float fade = (p > 0.78f) ? smoothstep01((1.0f - p) / 0.22f) : 1.0f;
                for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                    float d = head - static_cast<float>(i);
                    if (d < 0.0f) d += n_leds;
                    float tail = (d < 4.0f) ? powf(1.0f - d / 4.0f, 1.4f) : 0.0f;
                    float blend = (static_cast<float>(i) <= head) ? 1.0f : 0.0f;
                    RGBf c = lerpRGB(scaleRGB(apricot, 0.28f), lavender, clamp01(blend + tail * 0.6f));
                    float inten = (blend > 0.5f) ? (0.45f + 0.55f * tail) : (0.28f + 0.45f * tail);
                    px[i] = scaleRGB(c, inten * fade);
                }
            }
            break;
        }

        case HaloQuirk::MATCHA_MINT_BLOOM: { // 2. Sage Green -> Fresh Mint outward bloom
            const RGBf matcha = { 74.0f, 215.0f, 112.0f};
            const RGBf mint   = {118.0f, 255.0f, 196.0f};
            float radius = smoothstep01(clamp01(u / 0.62f)) * 4.4f;
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 120, 550);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float dist = wrapDist(static_cast<float>(i), 0.0f, n_leds);
                float wave = smoothstep01((radius - dist + 0.85f) / 1.15f);
                float crest = expf(-powf(dist - radius, 2.0f) * 1.4f);
                RGBf c = lerpRGB(matcha, mint, clamp01(crest * 0.85f + u * 0.35f));
                px[i] = scaleRGB(c, clamp01(wave * 0.80f + crest * 0.35f) * env);
            }
            break;
        }

        case HaloQuirk::SAKURA_BLUSH_ORBIT: { // 3. Cherry Blossom Pink & Pearl twin petals
            const RGBf sakura = {255.0f,  98.0f, 174.0f};
            const RGBf pearl  = {255.0f, 198.0f, 224.0f};
            const RGBf bed    = { 85.0f,  26.0f,  52.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 300, 420);
            float p1 = fmodf(t_sec * 1.55f, n_leds);
            float p2 = fmodf(p1 + 4.0f, n_leds);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float d1 = wrapDist(static_cast<float>(i), p1, n_leds);
                float d2 = wrapDist(static_cast<float>(i), p2, n_leds);
                float g1 = expf(-d1 * d1 * 0.95f);
                float g2 = expf(-d2 * d2 * 0.95f);
                RGBf c = addRGB(bed, addRGB(scaleRGB(sakura, g1 * 0.92f), scaleRGB(pearl, g2 * 0.85f)));
                px[i] = scaleRGB(c, env);
            }
            break;
        }

        case HaloQuirk::SEAFOAM_TIDE_WAVE: { // 4. Aqua Teal & Soft Mint opposing ocean waves
            const RGBf aqua = { 28.0f, 224.0f, 220.0f};
            const RGBf foam = {132.0f, 255.0f, 206.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 320, 450);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / n_leds;
                float w1 = 0.5f + 0.5f * sinf(ang - t_sec * 2.4f);
                float w2 = 0.5f + 0.5f * sinf(ang * 2.0f + t_sec * 1.9f);
                float mix_t = clamp01(0.25f + 0.75f * (w1 * 0.6f + w2 * 0.4f));
                RGBf c = lerpRGB(aqua, foam, w2 * 0.72f);
                px[i] = scaleRGB(c, (0.24f + 0.76f * powf(mix_t, 1.3f)) * env);
            }
            break;
        }

        case HaloQuirk::COTTON_CANDY_MELT: { // 5. Blush Pink <-> Dreamy Lilac smooth pastel melt
            const RGBf pink  = {255.0f,  96.0f, 180.0f};
            const RGBf lilac = {164.0f, 118.0f, 255.0f};
            const RGBf sky   = {128.0f, 204.0f, 255.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 380, 480);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / n_leds;
                float blend = 0.5f + 0.5f * sinf(ang + t_sec * 1.45f);
                float breath = 0.72f + 0.28f * sinf(t_sec * 2.0f + ang * 0.5f);
                RGBf c = lerpRGB(pink, lilac, blend);
                float hint = 0.5f + 0.5f * sinf(t_sec * 1.1f - ang);
                c = lerpRGB(c, sky, hint * 0.22f);
                px[i] = scaleRGB(c, breath * env);
            }
            break;
        }

        case HaloQuirk::FIREFLY_MEADOW: { // 6. Meadow Green + warm golden/mint drifting fireflies
            const RGBf meadow = { 34.0f, 132.0f,  58.0f};
            const RGBf glow_y = {235.0f, 255.0f, 118.0f};
            const RGBf glow_m = {110.0f, 255.0f, 168.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 300, 450);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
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

        case HaloQuirk::ROSE_HEARTBEAT: { // 7. Warm Rose Pink lub-dub double-pulse
            const RGBf rose  = {255.0f,  74.0f, 138.0f};
            const RGBf blush = {255.0f, 152.0f, 192.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 180, 380);
            float cyc = fmodf(t_sec, 1.33f) / 1.33f;
            float b1 = expf(-powf((cyc - 0.16f) / 0.065f, 2.0f));
            float b2 = expf(-powf((cyc - 0.34f) / 0.085f, 2.0f)) * 0.82f;
            float pulse = clamp01(0.16f + 0.84f * fmaxf(b1, b2));
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / n_leds;
                float soft_var = 0.92f + 0.08f * sinf(ang + t_sec * 1.5f);
                RGBf c = lerpRGB(rose, blush, b2 * 0.55f);
                px[i] = scaleRGB(c, pulse * soft_var * env);
            }
            break;
        }

        case HaloQuirk::STARLIGHT_SHIMMER: { // 8. Periwinkle Sky & Ice Lavender twinkle
            const RGBf sky   = { 92.0f, 168.0f, 255.0f};
            const RGBf lav   = {182.0f, 142.0f, 255.0f};
            const RGBf pearl = {224.0f, 240.0f, 255.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 320, 460);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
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

        case HaloQuirk::PASTEL_HUG_AURORA: { // 9. Rose -> Lavender -> Fresh Mint slow wraparound
            const RGBf rose = {255.0f, 102.0f, 168.0f};
            const RGBf lav  = {174.0f, 122.0f, 255.0f};
            const RGBf mint = { 82.0f, 242.0f, 190.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 450, 600);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float pos = fmodf((static_cast<float>(i) / n_leds) + t_sec * 0.24f, 1.0f);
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

        case HaloQuirk::SOFT_PING_COMET: { // 10. Peach-Pink & Apricot-Cream twin comets
            const RGBf peach = {255.0f, 122.0f, 152.0f};
            const RGBf cream = {255.0f, 190.0f, 146.0f};
            float env = quirkEdgeEnvelope(elapsed_ms, dur_ms, 180, 420);
            float head1 = fmodf(t_sec * 5.2f, n_leds);
            float head2 = fmodf(head1 + 4.0f, n_leds);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float d1 = head1 - static_cast<float>(i);
                if (d1 < 0.0f) d1 += n_leds;
                float d2 = head2 - static_cast<float>(i);
                if (d2 < 0.0f) d2 += n_leds;
                float t1 = (d1 < 3.2f) ? powf(1.0f - d1 / 3.2f, 1.8f) : 0.0f;
                float t2 = (d2 < 3.2f) ? powf(1.0f - d2 / 3.2f, 1.8f) : 0.0f;
                RGBf c = addRGB(scaleRGB(peach, 0.14f + 0.86f * t1), scaleRGB(cream, 0.72f * t2));
                px[i] = scaleRGB(c, env);
            }
            break;
        }

        case HaloQuirk::MORNING_DEW_SUNRISE: { // 11. Butter Yellow -> Soft Peach -> Pale Sky swell
            const RGBf butter = {255.0f, 212.0f,  92.0f};
            const RGBf peach  = {255.0f, 148.0f, 134.0f};
            const RGBf sky    = {144.0f, 212.0f, 255.0f};
            float rise = smoothstep01(clamp01(u / 0.72f));
            float fade = (u > 0.80f) ? smoothstep01((1.0f - u) / 0.20f) : 1.0f;
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float ang = TWO_PI_F * static_cast<float>(i) / n_leds;
                float h = 0.5f - 0.5f * cosf(ang);
                RGBf low_c = lerpRGB(butter, peach, clamp01(rise * 0.9f));
                RGBf hi_c  = lerpRGB(peach, sky, clamp01((rise - 0.35f) / 0.65f));
                RGBf c = lerpRGB(low_c, hi_c, h);
                float lit = smoothstep01(clamp01(rise * 1.35f - h * 0.45f));
                px[i] = scaleRGB(c, (0.12f + 0.88f * lit) * fade);
            }
            break;
        }

        case HaloQuirk::COZY_EMBER_FADE: { // 12. Warm Candlelight -> Cooling Ruby-Amber Fade
            const RGBf flame = {255.0f, 166.0f,  78.0f};
            const RGBf ember = {230.0f,  78.0f,  34.0f};
            float env = (u < 0.08f) ? smoothstep01(u / 0.08f) : powf(1.0f - clamp01((u - 0.08f) / 0.92f), 1.35f);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                float fi = static_cast<float>(i);
                float flick = 0.78f
                    + 0.13f * sinf(t_sec * 5.8f + fi * 1.9f)
                    + 0.09f * cosf(t_sec * 9.1f - fi * 2.7f);
                RGBf c = lerpRGB(flame, ember, clamp01(u * 1.25f));
                px[i] = scaleRGB(c, clamp01(flick) * env);
            }
            break;
        }

        case HaloQuirk::NIGHT_DIM_DEMO: { // Preview-only Quiet Hours brightness check
            const RGBf acc = {
                static_cast<float>(accent_rgb[0]),
                static_cast<float>(accent_rgb[1]),
                static_cast<float>(accent_rgb[2]),
            };
            float w = 0.65f + 0.35f * sinf(static_cast<float>(elapsed_ms) * 0.0025f);
            for (uint8_t i = 0; i < LEDS_PER_RING; ++i) {
                px[i] = scaleRGB(acc, w);
            }
            break;
        }

        default:
            break;
    }

    for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
        raw_linear_[k] = {
            gamma22((px[k].r / 255.0f) * scale),
            gamma22((px[k].g / 255.0f) * scale),
            gamma22((px[k].b / 255.0f) * scale),
        };
    }
}

void HaloEngine::renderBootCue(BootGestureResult boot_state, uint32_t now_ms) {
    memset(raw_linear_, 0, sizeof(raw_linear_));

    if (boot_state == BootGestureResult::AWAITING_LIFT_CUE) {
        float pulse = 0.35f + 0.65f * (0.5f + 0.5f * sinf(now_ms * 0.012f));
        for (uint8_t i = 0; i < TOTAL_LEDS; ++i) {
            raw_linear_[i] = {
                gamma22(0.08f * pulse),
                gamma22(0.85f * pulse),
                gamma22(0.32f * pulse)
            };
        }
    } else {
        uint8_t head = static_cast<uint8_t>((now_ms / 110u) % LEDS_PER_RING);
        for (uint8_t r = 0; r < NUM_SLOTS; ++r) {
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                uint8_t dist = (head + LEDS_PER_RING - k) % LEDS_PER_RING;
                float amp = (dist == 0) ? 0.50f : (dist == 1 ? 0.24f : (dist == 2 ? 0.08f : 0.0f));
                raw_linear_[r * LEDS_PER_RING + k] = {
                    gamma22(1.0f * amp),
                    gamma22(0.55f * amp),
                    gamma22(0.12f * amp)
                };
            }
        }
    }

    applyCurrentCapAndGamma();
    flushToStrip();
}

void HaloEngine::renderSetupPortalCue(uint32_t now_ms, uint8_t live_slot_mask) {
    // Soft low-current (~25 mA) lavender-indigo breathing leaves maximum headroom for SoftAP Wi-Fi
    float breath = 0.08f + 0.14f * (0.5f + 0.5f * sinf(now_ms * 0.0035f));
    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        bool occupied = ((live_slot_mask >> s) & 0x01) != 0;
        for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
            if (occupied) {
                raw_linear_[s * LEDS_PER_RING + k] = {gamma22(0.05f), gamma22(0.28f), gamma22(0.14f)};
            } else {
                raw_linear_[s * LEDS_PER_RING + k] = {
                    gamma22(0.38f * breath),
                    gamma22(0.20f * breath),
                    gamma22(1.00f * breath)
                };
            }
        }
    }
    applyCurrentCapAndGamma();
    flushToStrip();
}

void HaloEngine::renderOtaProgress(uint8_t percent, bool in_quiet_hours) {
    if (percent > 100) percent = 100;
    float scale = in_quiet_hours ? 0.12f : 0.45f;
    float exact_leds = (static_cast<float>(percent) / 100.0f) * static_cast<float>(LEDS_PER_RING);

    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
            float fill = exact_leds - static_cast<float>(k);
            if (fill < 0.0f) fill = 0.0f;
            if (fill > 1.0f) fill = 1.0f;
            float amp = scale * (0.08f + 0.92f * fill);
            raw_linear_[s * LEDS_PER_RING + k] = {
                gamma22(0.06f * amp),
                gamma22(0.82f * amp),
                gamma22(1.00f * amp)
            };
        }
    }
    applyCurrentCapAndGamma();
    flushToStrip();
}

void HaloEngine::renderPreviewEffect(
    const TrayConfig& cfg,
    HaloEffectMode mode,
    const uint8_t rgb[3],
    uint32_t elapsed_ms,
    uint32_t now_ms
) {
    (void)elapsed_ms;
    float scale = clamp01(static_cast<float>(cfg.day_brightness_pct) / 100.0f);
    if (scale < 0.15f) scale = 0.45f;
    // Cap preview brightness gently in Setup Mode so SoftAP power stays rock-solid
    if (scale > 0.65f) scale = 0.65f;
    uint8_t phase_q8 = localHeartbeatPhaseQ8(now_ms, cfg.heartbeat_bpm);
    for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
        float r01, g01, b01;
        evaluateEffectPixel(mode, rgb, k, phase_q8, now_ms, 0, scale, r01, g01, b01);
        raw_linear_[k] = {gamma22(r01), gamma22(g01), gamma22(b01)};
    }
    applyCurrentCapAndGamma();
    flushToStrip();
}

void HaloEngine::renderPreviewQuirk(
    const TrayConfig& cfg,
    HaloQuirk quirk,
    const uint8_t rgb[3],
    uint32_t elapsed_ms
) {
    float scale = (quirk == HaloQuirk::NIGHT_DIM_DEMO)
        ? clamp01(static_cast<float>(cfg.quiet_brightness_pct) / 100.0f)
        : clamp01(static_cast<float>(cfg.day_brightness_pct) / 100.0f);
    if (quirk != HaloQuirk::NIGHT_DIM_DEMO && scale > 0.65f) scale = 0.65f;
    if (scale < 0.02f) scale = 0.02f;

    renderQuirkFrame(quirk, rgb, elapsed_ms, scale);
    applyCurrentCapAndGamma();
    flushToStrip();
}

void HaloEngine::renderMultiPeerPresence(
    const TrayConfig& cfg,
    uint8_t local_mask,
    const MultiPeerHaloView& peers_view,
    bool in_quiet_hours,
    bool cloud_offline_long,
    uint32_t now_ms
) {
    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        bool was_on = ((prev_local_mask_ >> s) & 0x01) != 0;
        bool now_on = ((local_mask >> s) & 0x01) != 0;
        if (!was_on && now_on && cloud_offline_long) {
            offline_notice_until_[s] = now_ms + 2400;
        }
    }
    bool local_just_entered = ((prev_local_mask_ & 0x01u) == 0) && ((local_mask & 0x01u) != 0);
    prev_local_mask_ = local_mask;

    float master_scale = in_quiet_hours
        ? (static_cast<float>(cfg.quiet_brightness_pct) / 100.0f)
        : (static_cast<float>(cfg.day_brightness_pct) / 100.0f);
    if (master_scale < 0.01f) master_scale = 0.01f;
    if (master_scale > 1.0f)  master_scale = 1.0f;

    HaloEffectMode local_mode    = sanitizeEffect(cfg.local_effect);
    HaloEffectMode peer_mode     = sanitizeEffect(cfg.peer_effect);
    HaloEffectMode together_mode = sanitizeEffect(cfg.together_effect);
    uint8_t local_phase_q8       = localHeartbeatPhaseQ8(now_ms, cfg.heartbeat_bpm);

    // Priority 0: Cloud Connect quirk
    if (connect_bloom_until_ms_ != 0 && connect_bloom_quirk_ != HaloQuirk::NONE &&
        static_cast<int32_t>(connect_bloom_until_ms_ - now_ms) > 0) {
        uint32_t el = (static_cast<int32_t>(now_ms - connect_bloom_start_ms_) > 0)
            ? (now_ms - connect_bloom_start_ms_) : 0u;
        renderQuirkFrame(connect_bloom_quirk_, cfg.slot_rgb[0], el, master_scale);
        applyCurrentCapAndGamma();
        flushToStrip();
        return;
    }

    // Priority 1: Morning Greeting quirk on first roll after night mode
    if (sunrise_until_ms_ != 0 && sunrise_quirk_ != HaloQuirk::NONE &&
        static_cast<int32_t>(sunrise_until_ms_ - now_ms) > 0) {
        uint32_t el = (static_cast<int32_t>(now_ms - sunrise_start_ms_) > 0)
            ? (now_ms - sunrise_start_ms_) : 0u;
        renderQuirkFrame(sunrise_quirk_, cfg.slot_rgb[0], el, master_scale);
        applyCurrentCapAndGamma();
        flushToStrip();
        return;
    }

    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        bool loc = ((local_mask >> s) & 0x01) != 0;

        if (offline_notice_until_[s] != 0 && static_cast<int32_t>(offline_notice_until_[s] - now_ms) > 0) {
            uint32_t rem_ms = offline_notice_until_[s] - now_ms;
            bool blink_on = ((rem_ms / 400u) % 2u) == 1u;
            float a = blink_on ? (0.55f * master_scale) : 0.04f;
            RGBPixel px = {gamma22(0.20f * a), gamma22(0.52f * a), gamma22(1.00f * a)};
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                raw_linear_[s * LEDS_PER_RING + k] = px;
            }
            continue;
        }

        // Priority 2: Incoming Double-Roll Ping or Triple-Roll Hug quirk
        int ping_peer = -1;
        HaloQuirk ping_q = HaloQuirk::NONE;
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            if (cfg.peers[p].enabled && peers_view.ping_active[p]) {
                HaloQuirk cand = cfg.quirkForEvent(
                    peers_view.ping_is_hug[p] ? QuirkEvent::ON_TRIPLE_HUG : QuirkEvent::ON_DOUBLE_PING
                );
                uint32_t dur = quirkDurationMs(cand);
                if (cand != HaloQuirk::NONE && dur > 0u && peers_view.ping_elapsed_ms[p] < dur) {
                    ping_peer = static_cast<int>(p);
                    ping_q = cand;
                    break;
                }
            }
        }
        if (ping_peer >= 0) {
            uint8_t p = static_cast<uint8_t>(ping_peer);
            renderQuirkFrame(ping_q, cfg.peers[p].color_rgb, peers_view.ping_elapsed_ms[p], master_scale);
            prev_any_lit_ = true;
            ember_fade_until_ms_ = 0;
            memcpy(last_lit_rgb_, cfg.peers[p].color_rgb, 3);
            continue;
        }

        // Priority 3: Local confirmation quirk when user triggers Double-Roll Ping or Triple-Roll Hug
        if (local_ping_until_ms_ != 0 && local_ping_quirk_ != HaloQuirk::NONE &&
            static_cast<int32_t>(local_ping_until_ms_ - now_ms) > 0) {
            uint32_t el = (static_cast<int32_t>(now_ms - local_ping_start_ms_) > 0)
                ? (now_ms - local_ping_start_ms_) : 0u;
            int p_single = singleTargetedPeer(cfg, s);
            const uint8_t* col = (p_single >= 0) ? cfg.peers[p_single].color_rgb : cfg.slot_rgb[s];
            renderQuirkFrame(local_ping_quirk_, col, el, master_scale * 0.75f);
            prev_any_lit_ = true;
            ember_fade_until_ms_ = 0;
            memcpy(last_lit_rgb_, col, 3);
            continue;
        }

        // Gather all enabled friends currently signaling
        uint8_t active_peers[MAX_PEERS_CAPACITY];
        uint8_t active_count = 0;
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            if (cfg.peers[p].enabled && ((peers_view.active_slot_mask[p] >> s) & 0x01u)) {
                active_peers[active_count++] = p;
            }
        }

        bool any_peer_now = (active_count > 0);
        if (any_peer_now && !prev_any_peer_active_) {
            peer_arrived_ms_ = now_ms;
        }
        // "Both Together" join quirk if user rolls on within 12s of a friend arriving!
        if (local_just_entered && any_peer_now &&
            static_cast<int32_t>(now_ms - peer_arrived_ms_) >= 0 &&
            static_cast<int32_t>(now_ms - peer_arrived_ms_) <= 12000) {
            triggerTogetherSparkle(now_ms, cfg);
        }
        prev_any_peer_active_ = any_peer_now;

        // Priority 4: "Both Together" join quirk
        if (together_sparkle_until_ != 0 && together_sparkle_quirk_ != HaloQuirk::NONE &&
            static_cast<int32_t>(together_sparkle_until_ - now_ms) > 0) {
            uint32_t el = (static_cast<int32_t>(now_ms - together_sparkle_start_) > 0)
                ? (now_ms - together_sparkle_start_) : 0u;
            renderQuirkFrame(together_sparkle_quirk_, cfg.together_rgb, el, master_scale);
            prev_any_lit_ = true;
            ember_fade_until_ms_ = 0;
            continue;
        }

        if (active_count > 0) {
            // Friend Arrives quirk when a friend first lights up
            HaloQuirk arr_q = cfg.quirkForEvent(QuirkEvent::ON_FRIEND_ARRIVES);
            uint32_t arr_dur = quirkDurationMs(arr_q);
            int32_t since_arrive = static_cast<int32_t>(now_ms - peer_arrived_ms_);
            if (arr_q != HaloQuirk::NONE && arr_dur > 0u && !loc && active_count == 1 &&
                since_arrive >= 0 && static_cast<uint32_t>(since_arrive) < arr_dur) {
                renderQuirkFrame(
                    arr_q,
                    cfg.peers[active_peers[0]].color_rgb,
                    static_cast<uint32_t>(since_arrive),
                    master_scale
                );
                prev_any_lit_ = true;
                ember_fade_until_ms_ = 0;
                memcpy(last_lit_rgb_, cfg.peers[active_peers[0]].color_rgb, 3);
                continue;
            }

            uint8_t rot_offset = (active_count > 1) ? static_cast<uint8_t>((now_ms / 650u) % LEDS_PER_RING) : 0u;
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                uint8_t shifted_k = static_cast<uint8_t>((k + rot_offset) % LEDS_PER_RING);
                uint8_t sector_idx = static_cast<uint8_t>((shifted_k * active_count) / LEDS_PER_RING);
                uint8_t p = active_peers[sector_idx];

                bool routed_to_p = ((cfg.slot_peer_mask[s] >> p) & 0x01u) != 0;
                float r01, g01, b01;

                if (loc && routed_to_p) {
                    uint8_t blend_rgb[3] = {
                        static_cast<uint8_t>((cfg.peers[p].color_rgb[0] * 65u + cfg.together_rgb[0] * 35u) / 100u),
                        static_cast<uint8_t>((cfg.peers[p].color_rgb[1] * 65u + cfg.together_rgb[1] * 35u) / 100u),
                        static_cast<uint8_t>((cfg.peers[p].color_rgb[2] * 65u + cfg.together_rgb[2] * 35u) / 100u)
                    };
                    evaluateEffectPixel(together_mode, blend_rgb, k, peers_view.synced_phase_q8[p], now_ms, p, master_scale, r01, g01, b01);
                } else {
                    evaluateEffectPixel(peer_mode, cfg.peers[p].color_rgb, k, peers_view.synced_phase_q8[p], now_ms, p, master_scale, r01, g01, b01);
                }
                raw_linear_[s * LEDS_PER_RING + k] = {gamma22(r01), gamma22(g01), gamma22(b01)};
            }
            prev_any_lit_ = true;
            ember_fade_until_ms_ = 0;
            memcpy(last_lit_rgb_, cfg.peers[active_peers[0]].color_rgb, 3);
        } else if (loc) {
            int p_single = singleTargetedPeer(cfg, s);
            const uint8_t* col = (p_single >= 0) ? cfg.peers[p_single].color_rgb : cfg.slot_rgb[s];
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                float r01, g01, b01;
                evaluateEffectPixel(local_mode, col, k, local_phase_q8, now_ms, s, master_scale * 0.50f, r01, g01, b01);
                raw_linear_[s * LEDS_PER_RING + k] = {gamma22(r01), gamma22(g01), gamma22(b01)};
            }
            prev_any_lit_ = true;
            ember_fade_until_ms_ = 0;
            memcpy(last_lit_rgb_, col, 3);
        } else {
            // Turn-Off Fade quirk when light turns off!
            if (prev_any_lit_) {
                prev_any_lit_ = false;
                HaloQuirk fade_q = cfg.quirkForEvent(QuirkEvent::ON_TURN_OFF_FADE);
                uint32_t fade_dur = quirkDurationMs(fade_q);
                if (fade_q != HaloQuirk::NONE && fade_dur > 0u) {
                    ember_fade_quirk_    = fade_q;
                    ember_fade_start_ms_ = now_ms;
                    ember_fade_until_ms_ = now_ms + fade_dur;
                } else {
                    ember_fade_quirk_    = HaloQuirk::NONE;
                    ember_fade_until_ms_ = 0;
                }
            }
            if (ember_fade_until_ms_ != 0 && ember_fade_quirk_ != HaloQuirk::NONE &&
                static_cast<int32_t>(ember_fade_until_ms_ - now_ms) > 0) {
                uint32_t el = (static_cast<int32_t>(now_ms - ember_fade_start_ms_) > 0)
                    ? (now_ms - ember_fade_start_ms_) : 0u;
                renderQuirkFrame(ember_fade_quirk_, last_lit_rgb_, el, master_scale);
            } else {
                for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                    raw_linear_[s * LEDS_PER_RING + k] = {0, 0, 0};
                }
            }
        }
    }

    applyCurrentCapAndGamma();
    flushToStrip();
}

uint16_t HaloEngine::estimatedMilliamps() const {
    uint32_t channel_sum = 0;
    for (uint8_t i = 0; i < TOTAL_LEDS; ++i) {
        channel_sum += pixels_[i].r + pixels_[i].g + pixels_[i].b;
    }
    uint32_t dyn_ma = (channel_sum * 18u + 127u) / 255u;
    return static_cast<uint16_t>(36u + dyn_ma);
}

void HaloEngine::applyCurrentCapAndGamma() {
    uint32_t channel_sum = 0;
    for (uint8_t i = 0; i < TOTAL_LEDS; ++i) {
        channel_sum += raw_linear_[i].r + raw_linear_[i].g + raw_linear_[i].b;
    }

    uint32_t max_dyn_ma = (MAX_USB_LED_MILLIAMPS > 36) ? (MAX_USB_LED_MILLIAMPS - 36) : 100;
    uint32_t max_channel_sum = (max_dyn_ma * 255u) / 18u;

    if (channel_sum <= max_channel_sum || channel_sum == 0) {
        memcpy(pixels_, raw_linear_, sizeof(pixels_));
        return;
    }

    for (uint8_t i = 0; i < TOTAL_LEDS; ++i) {
        pixels_[i].r = static_cast<uint8_t>((raw_linear_[i].r * max_channel_sum) / channel_sum);
        pixels_[i].g = static_cast<uint8_t>((raw_linear_[i].g * max_channel_sum) / channel_sum);
        pixels_[i].b = static_cast<uint8_t>((raw_linear_[i].b * max_channel_sum) / channel_sum);
    }
}

void HaloEngine::flushToStrip() {
#if defined(ARDUINO)
    for (uint8_t i = 0; i < TOTAL_LEDS; ++i) {
        g_strip.setPixelColor(i, g_strip.Color(pixels_[i].r, pixels_[i].g, pixels_[i].b));
    }
    g_strip.show();
#endif
}

} // namespace marble_tray
