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
    local_ping_until_ms_    = 0;
    sunrise_until_ms_       = 0;
    together_sparkle_until_ = 0;
    ember_fade_until_ms_    = 0;
    prev_any_peer_active_   = false;
    prev_any_lit_           = false;
#if defined(ARDUINO)
    g_strip.begin();
    g_strip.clear();
    g_strip.show();
#endif
}

void HaloEngine::triggerConnectBloom(uint32_t now_ms) {
    connect_bloom_start_ms_ = now_ms;
    connect_bloom_until_ms_ = now_ms + 3200u; // 1.6s Apricot circle + 1.6s Lavender circle
}

void HaloEngine::triggerLocalPingCue(uint32_t now_ms, bool is_hug) {
    local_ping_start_ms_ = now_ms;
    local_ping_until_ms_ = now_ms + (is_hug ? 4200u : 2400u);
    local_ping_is_hug_   = is_hug;
}

void HaloEngine::triggerSunriseGreeting(uint32_t now_ms) {
    sunrise_start_ms_ = now_ms;
    sunrise_until_ms_ = now_ms + 3200u;
}

void HaloEngine::triggerTogetherSparkle(uint32_t now_ms) {
    together_sparkle_start_ = now_ms;
    together_sparkle_until_ = now_ms + 2600u;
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
    float ar = accent_rgb[0] / 255.0f;
    float ag = accent_rgb[1] / 255.0f;
    float ab = accent_rgb[2] / 255.0f;

    for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
        float ang = (static_cast<float>(k) / static_cast<float>(LEDS_PER_RING)) * TWO_PI_F;
        float r01 = 0.0f, g01 = 0.0f, b01 = 0.0f;

        switch (quirk) {
            case HaloQuirk::CONNECT_BLOOM: {
                // Circle 1 (0..1600ms): Warm Apricot-Orange sweep around the ring
                // Circle 2 (1600..3200ms): Soft Lavender sweep around the ring
                bool second_lap = (elapsed_ms >= 1600u);
                float u = second_lap
                    ? clamp01(static_cast<float>(elapsed_ms - 1600u) / 1600.0f)
                    : clamp01(static_cast<float>(elapsed_ms) / 1600.0f);
                float head_pos = u * static_cast<float>(LEDS_PER_RING);
                float dist = head_pos - static_cast<float>(k);
                // Smooth comet head + trailing ribbon that fades cleanly at the end of each lap
                float trail = 0.0f;
                if (dist >= -0.6f && dist <= 5.5f) {
                    if (dist < 0.0f) {
                        trail = 1.0f + dist / 0.6f; // soft leading edge
                    } else {
                        trail = clamp01(1.0f - dist / 5.5f);
                        trail = trail * trail;
                    }
                }
                float fade_tail = (u > 0.78f) ? clamp01((1.0f - u) / 0.22f) : 1.0f;
                float amp = scale * trail * fade_tail;
                if (!second_lap) {
                    // Warm Apricot Orange (#ff8c42)
                    r01 = 1.00f * amp;
                    g01 = 0.46f * amp;
                    b01 = 0.12f * amp;
                } else {
                    // Soft Lavender (#b58aff)
                    r01 = 0.66f * amp;
                    g01 = 0.40f * amp;
                    b01 = 1.00f * amp;
                }
                break;
            }
            case HaloQuirk::ARRIVAL_BLOOM: {
                // Ink-in-water symmetric bloom from top LED (0 -> 1,7 -> 2,6 -> 3,5 -> 4) over 1.2s
                float u = clamp01(static_cast<float>(elapsed_ms) / 1200.0f);
                uint8_t step_dist = (k <= 4) ? k : static_cast<uint8_t>(LEDS_PER_RING - k);
                float threshold = static_cast<float>(step_dist) / 4.5f;
                float bloom = clamp01((u - threshold) / 0.35f);
                float overshoot = 1.0f + 0.25f * sinf(bloom * 3.14159f);
                float amp = scale * clamp01(bloom * overshoot);
                r01 = ar * amp;
                g01 = ag * amp;
                b01 = ab * amp;
                break;
            }
            case HaloQuirk::PING_RIPPLE: {
                // Energetic double-comet ripple spinning at 550ms/rev
                float spin = (static_cast<float>(elapsed_ms % 550u) / 550.0f) * TWO_PI_F;
                float flash = 0.55f + 0.45f * (0.5f + 0.5f * sinf(static_cast<float>(elapsed_ms) * 0.018f));
                float wave = 0.5f + 0.5f * cosf(2.0f * (ang - spin));
                float amp = scale * (0.14f + 0.86f * wave * wave * flash);
                float whiten = 0.30f * wave * wave;
                r01 = (ar * (1.0f - whiten) + 1.00f * whiten) * amp;
                g01 = (ag * (1.0f - whiten) + 0.95f * whiten) * amp;
                b01 = (ab * (1.0f - whiten) + 0.85f * whiten) * amp;
                break;
            }
            case HaloQuirk::HUG_AURORA: {
                // Secret Triple-Roll Hug: lush slow apricot -> warm rose -> soft lavender ribbon
                float spin = (static_cast<float>(elapsed_ms % 3200u) / 3200.0f) * TWO_PI_F;
                float breathe = 0.45f + 0.55f * (0.5f + 0.5f * sinf(static_cast<float>(elapsed_ms) * 0.0026f));
                float phase = fmodf((ang - spin + TWO_PI_F * 4.0f) / TWO_PI_F, 1.0f);
                float cr, cg, cb;
                if (phase < 0.333f) {
                    float t = phase / 0.333f; // Apricot -> Rose
                    cr = 1.00f; cg = 0.48f * (1.0f - t) + 0.28f * t; cb = 0.14f * (1.0f - t) + 0.52f * t;
                } else if (phase < 0.666f) {
                    float t = (phase - 0.333f) / 0.333f; // Rose -> Lavender
                    cr = 1.00f * (1.0f - t) + 0.64f * t; cg = 0.28f * (1.0f - t) + 0.42f * t; cb = 0.52f * (1.0f - t) + 1.00f * t;
                } else {
                    float t = (phase - 0.666f) / 0.334f; // Lavender -> Apricot
                    cr = 0.64f * (1.0f - t) + 1.00f * t; cg = 0.42f * (1.0f - t) + 0.48f * t; cb = 1.00f * (1.0f - t) + 0.14f * t;
                }
                r01 = cr * scale * breathe;
                g01 = cg * scale * breathe;
                b01 = cb * scale * breathe;
                break;
            }
            case HaloQuirk::TOGETHER_SPARKLE: {
                // Two golden-apricot sparks race from opposite sides and bloom warmly
                float u = clamp01(static_cast<float>(elapsed_ms) / 2600.0f);
                float spin = u * TWO_PI_F * 2.0f;
                float s1 = powf(0.5f + 0.5f * cosf(ang - spin), 4.0f);
                float s2 = powf(0.5f + 0.5f * cosf(ang + spin), 4.0f);
                float bloom = (u > 0.6f) ? ((u - 0.6f) / 0.4f) : 0.0f;
                float amp = scale * clamp01(0.18f + 0.82f * (s1 + s2 + bloom * 0.7f));
                r01 = 1.00f * amp;
                g01 = (0.64f + 0.22f * bloom) * amp;
                b01 = (0.18f + 0.30f * bloom) * amp;
                break;
            }
            case HaloQuirk::SUNRISE_GREETING: {
                // Deep hearth amber -> golden apricot -> soft rose morning swell (3.2s)
                float u = clamp01(static_cast<float>(elapsed_ms) / 3200.0f);
                float bell = sinf(u * 3.14159f);
                float r_c = 1.00f;
                float g_c = 0.22f + 0.46f * u;
                float b_c = 0.04f + 0.34f * (u * u);
                float amp = scale * (0.12f + 0.88f * bell);
                r01 = r_c * amp;
                g01 = g_c * amp;
                b01 = b_c * amp;
                break;
            }
            case HaloQuirk::EMBER_FADE: {
                // Cooling ember fade-out over 2.4s
                float u = clamp01(static_cast<float>(elapsed_ms) / 2400.0f);
                float rem = (1.0f - u) * (1.0f - u);
                float cool = u;
                float amp = scale * 0.55f * rem;
                r01 = (ar * (1.0f - 0.5f * cool) + 1.00f * 0.5f * cool) * amp;
                g01 = ag * (1.0f - 0.65f * cool) * amp;
                b01 = ab * (1.0f - 0.85f * cool) * amp;
                break;
            }
            case HaloQuirk::NIGHT_DIM_DEMO: {
                float w = 0.65f + 0.35f * sinf(static_cast<float>(elapsed_ms) * 0.0025f);
                r01 = ar * scale * w;
                g01 = ag * scale * w;
                b01 = ab * scale * w;
                break;
            }
            default:
                break;
        }
        raw_linear_[k] = {gamma22(r01), gamma22(g01), gamma22(b01)};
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

    // Priority 0: Apricot-Orange -> Lavender Connection Swirl on cloud connect
    if (connect_bloom_until_ms_ != 0 && static_cast<int32_t>(connect_bloom_until_ms_ - now_ms) > 0) {
        uint32_t el = (static_cast<int32_t>(now_ms - connect_bloom_start_ms_) > 0)
            ? (now_ms - connect_bloom_start_ms_) : 0u;
        renderQuirkFrame(HaloQuirk::CONNECT_BLOOM, cfg.slot_rgb[0], el, master_scale);
        applyCurrentCapAndGamma();
        flushToStrip();
        return;
    }

    // Priority 1: Morning Sunrise Greeting on first roll after night mode
    if (sunrise_until_ms_ != 0 && static_cast<int32_t>(sunrise_until_ms_ - now_ms) > 0) {
        uint32_t el = (static_cast<int32_t>(now_ms - sunrise_start_ms_) > 0)
            ? (now_ms - sunrise_start_ms_) : 0u;
        renderQuirkFrame(HaloQuirk::SUNRISE_GREETING, cfg.slot_rgb[0], el, master_scale);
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

        // Priority 2: Incoming Double-Roll Ping Ripple or Triple-Roll Hug Aurora
        int ping_peer = -1;
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            if (cfg.peers[p].enabled && peers_view.ping_active[p]) {
                ping_peer = static_cast<int>(p);
                break;
            }
        }
        if (ping_peer >= 0) {
            uint8_t p = static_cast<uint8_t>(ping_peer);
            HaloQuirk q = peers_view.ping_is_hug[p] ? HaloQuirk::HUG_AURORA : HaloQuirk::PING_RIPPLE;
            renderQuirkFrame(q, cfg.peers[p].color_rgb, peers_view.ping_elapsed_ms[p], master_scale);
            prev_any_lit_ = true;
            memcpy(last_lit_rgb_, cfg.peers[p].color_rgb, 3);
            continue;
        }

        // Priority 3: Local confirmation swirl when user triggers Double-Roll Ping or Triple-Roll Hug
        if (local_ping_until_ms_ != 0 && static_cast<int32_t>(local_ping_until_ms_ - now_ms) > 0) {
            uint32_t el = (static_cast<int32_t>(now_ms - local_ping_start_ms_) > 0)
                ? (now_ms - local_ping_start_ms_) : 0u;
            int p_single = singleTargetedPeer(cfg, s);
            const uint8_t* col = (p_single >= 0) ? cfg.peers[p_single].color_rgb : cfg.slot_rgb[s];
            HaloQuirk q = local_ping_is_hug_ ? HaloQuirk::HUG_AURORA : HaloQuirk::PING_RIPPLE;
            renderQuirkFrame(q, col, el, master_scale * 0.75f);
            prev_any_lit_ = true;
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
        // "I'm Here Too!" Sparkle if user rolls on within 12s of a friend arriving!
        if (local_just_entered && any_peer_now &&
            static_cast<int32_t>(now_ms - peer_arrived_ms_) >= 0 &&
            static_cast<int32_t>(now_ms - peer_arrived_ms_) <= 12000) {
            triggerTogetherSparkle(now_ms);
        }
        prev_any_peer_active_ = any_peer_now;

        // Priority 4: "I'm Here Too!" Golden Convergence Spin
        if (together_sparkle_until_ != 0 && static_cast<int32_t>(together_sparkle_until_ - now_ms) > 0) {
            uint32_t el = (static_cast<int32_t>(now_ms - together_sparkle_start_) > 0)
                ? (now_ms - together_sparkle_start_) : 0u;
            renderQuirkFrame(HaloQuirk::TOGETHER_SPARKLE, cfg.together_rgb, el, master_scale);
            prev_any_lit_ = true;
            continue;
        }

        if (active_count > 0) {
            // Smooth 1.2s arrival ink-in-water bloom when friend first lights up
            int32_t since_arrive = static_cast<int32_t>(now_ms - peer_arrived_ms_);
            if (!loc && active_count == 1 && since_arrive >= 0 && since_arrive < 1200) {
                renderQuirkFrame(
                    HaloQuirk::ARRIVAL_BLOOM,
                    cfg.peers[active_peers[0]].color_rgb,
                    static_cast<uint32_t>(since_arrive),
                    master_scale
                );
                prev_any_lit_ = true;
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
            memcpy(last_lit_rgb_, col, 3);
        } else {
            // Smooth 2.4s cooling hearth ember fade when light turns off!
            if (prev_any_lit_) {
                prev_any_lit_ = false;
                ember_fade_start_ms_ = now_ms;
                ember_fade_until_ms_ = now_ms + 2400u;
            }
            if (ember_fade_until_ms_ != 0 && static_cast<int32_t>(ember_fade_until_ms_ - now_ms) > 0) {
                uint32_t el = (static_cast<int32_t>(now_ms - ember_fade_start_ms_) > 0)
                    ? (now_ms - ember_fade_start_ms_) : 0u;
                renderQuirkFrame(HaloQuirk::EMBER_FADE, last_lit_rgb_, el, master_scale);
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
