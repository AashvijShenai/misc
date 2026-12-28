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
    local_ping_until_ms_ = 0;
    local_ping_start_ms_ = 0;
#if defined(ARDUINO)
    g_strip.begin();
    g_strip.clear();
    g_strip.show();
#endif
}

void HaloEngine::triggerLocalPingCue(uint32_t now_ms) {
    local_ping_start_ms_ = now_ms;
    local_ping_until_ms_ = now_ms + 2400u;
}

uint8_t HaloEngine::localHeartbeatPhaseQ8(uint32_t now_ms, uint8_t bpm) const {
    uint32_t safe_bpm = (bpm < 6) ? 6 : ((bpm > 40) ? 40 : bpm);
    uint32_t period_ms = 60000u / safe_bpm;
    uint32_t rem = now_ms % period_ms;
    return static_cast<uint8_t>((rem * 256u) / period_ms);
}

float HaloEngine::evaluateEffectEnvelope(
    HaloEffectMode mode,
    uint8_t led_idx,
    uint8_t phase_q8,
    uint32_t now_ms,
    uint8_t seed
) const {
    float phase_rad = (static_cast<float>(phase_q8) / 256.0f) * TWO_PI_F;
    float led_ang   = (static_cast<float>(led_idx) / static_cast<float>(LEDS_PER_RING)) * TWO_PI_F;

    switch (mode) {
        case HaloEffectMode::STEADY:
            // Pure calm steady glow (no blink)
            return 1.0f;

        case HaloEffectMode::SLOW_BREATHE: {
            // Smooth slow breathing synced to `phase_q8` (`heartbeat_bpm`)
            float w = 0.5f - 0.5f * cosf(phase_rad);
            return 0.24f + 0.76f * w;
        }

        case HaloEffectMode::FAST_PULSE: {
            // Crisp lively fast blink/pulse (~75 BPM, 800 ms cycle)
            float fast_rad = (static_cast<float>(now_ms % 800u) / 800.0f) * TWO_PI_F;
            float w = 0.5f - 0.5f * cosf(fast_rad);
            return 0.10f + 0.90f * (w * w);
        }

        case HaloEffectMode::ORBITAL_WAVE: {
            // Smooth travelling wave orbiting continuously around the 8 LEDs (~2.2 s/rev)
            float spin = (static_cast<float>(now_ms % 2200u) / 2200.0f) * TWO_PI_F;
            float crest = 0.5f + 0.5f * cosf(led_ang - spin);
            return 0.16f + 0.84f * (crest * crest);
        }

        case HaloEffectMode::DUAL_WAVE: {
            // Two symmetric opposite crests sweeping gracefully around the sphere (~2.8 s/rev)
            float spin = (static_cast<float>(now_ms % 2800u) / 2800.0f) * TWO_PI_F;
            float crest = 0.5f + 0.5f * cosf(2.0f * (led_ang - spin));
            return 0.18f + 0.82f * crest;
        }

        case HaloEffectMode::SHIMMER: {
            // Organic aurora / candle shimmer with distinct per-LED harmonic phase
            float t = static_cast<float>(now_ms) * 0.0038f;
            float s1 = sinf(t + led_ang * 2.0f + static_cast<float>(seed) * 1.1f);
            float s2 = sinf(t * 1.73f - led_ang * 3.0f + 0.7f);
            float w = 0.5f + 0.25f * (s1 + s2);
            return 0.35f + 0.65f * w;
        }

        default:
            return 1.0f;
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
    // Soft low-current (~25 mA) indigo-violet breathing leaves maximum 3.3V/5V headroom for SoftAP Wi-Fi bursts
    float breath = 0.08f + 0.14f * (0.5f + 0.5f * sinf(now_ms * 0.0035f));
    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        bool occupied = ((live_slot_mask >> s) & 0x01) != 0;
        for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
            if (occupied) {
                raw_linear_[s * LEDS_PER_RING + k] = {gamma22(0.05f), gamma22(0.28f), gamma22(0.14f)};
            } else {
                raw_linear_[s * LEDS_PER_RING + k] = {
                    gamma22(0.32f * breath),
                    gamma22(0.18f * breath),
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

    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        bool loc = ((local_mask >> s) & 0x01) != 0;

        if (offline_notice_until_[s] > now_ms) {
            uint32_t rem_ms = offline_notice_until_[s] - now_ms;
            bool blink_on = ((rem_ms / 400u) % 2u) == 1u;
            float a = blink_on ? (0.55f * master_scale) : 0.04f;
            RGBPixel px = {gamma22(0.20f * a), gamma22(0.52f * a), gamma22(1.00f * a)};
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                raw_linear_[s * LEDS_PER_RING + k] = px;
            }
            continue;
        }

        // Priority 1: Incoming Quick Double-Roll Ping Ripple from any enabled peer!
        int ping_peer = -1;
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            if (cfg.peers[p].enabled && peers_view.ping_active[p]) {
                ping_peer = static_cast<int>(p);
                break;
            }
        }
        if (ping_peer >= 0) {
            uint8_t p = static_cast<uint8_t>(ping_peer);
            float pr = cfg.peers[p].color_rgb[0] / 255.0f;
            float pg = cfg.peers[p].color_rgb[1] / 255.0f;
            float pb = cfg.peers[p].color_rgb[2] / 255.0f;
            uint32_t el = peers_view.ping_elapsed_ms[p];
            // Fast double-comet ripple spinning at 550 ms/rev + bright white-gold sparkle crest
            float spin = (static_cast<float>(el % 550u) / 550.0f) * TWO_PI_F;
            float flash = 0.55f + 0.45f * (0.5f + 0.5f * sinf(static_cast<float>(el) * 0.018f));
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                float ang = (static_cast<float>(k) / static_cast<float>(LEDS_PER_RING)) * TWO_PI_F;
                float wave = 0.5f + 0.5f * cosf(2.0f * (ang - spin));
                float amp = master_scale * (0.14f + 0.86f * wave * wave * flash);
                float whiten = 0.30f * wave * wave;
                float r01 = (pr * (1.0f - whiten) + 1.0f * whiten) * amp;
                float g01 = (pg * (1.0f - whiten) + 0.95f * whiten) * amp;
                float b01 = (pb * (1.0f - whiten) + 0.85f * whiten) * amp;
                raw_linear_[s * LEDS_PER_RING + k] = {gamma22(r01), gamma22(g01), gamma22(b01)};
            }
            continue;
        }

        // Priority 2: Brief local ripple confirmation when user sends a quick double-roll ping
        if (local_ping_until_ms_ > now_ms) {
            uint32_t el = now_ms - local_ping_start_ms_;
            int p_single = singleTargetedPeer(cfg, s);
            const uint8_t* col = (p_single >= 0) ? cfg.peers[p_single].color_rgb : cfg.slot_rgb[s];
            float spin = (static_cast<float>(el % 600u) / 600.0f) * TWO_PI_F;
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                float ang = (static_cast<float>(k) / static_cast<float>(LEDS_PER_RING)) * TWO_PI_F;
                float wave = 0.5f + 0.5f * cosf(ang - spin);
                float amp = master_scale * (0.20f + 0.70f * wave * wave);
                raw_linear_[s * LEDS_PER_RING + k] = {
                    gamma22((col[0] / 255.0f) * amp),
                    gamma22((col[1] / 255.0f) * amp),
                    gamma22((col[2] / 255.0f) * amp)
                };
            }
            continue;
        }

        // Gather all enabled peers currently signaling slot `s`
        uint8_t active_peers[MAX_PEERS_CAPACITY];
        uint8_t active_count = 0;
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            if (cfg.peers[p].enabled && ((peers_view.active_slot_mask[p] >> s) & 0x01u)) {
                active_peers[active_count++] = p;
            }
        }

        if (active_count > 0) {
            uint8_t rot_offset = (active_count > 1) ? static_cast<uint8_t>((now_ms / 650u) % LEDS_PER_RING) : 0u;

            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                uint8_t shifted_k = static_cast<uint8_t>((k + rot_offset) % LEDS_PER_RING);
                uint8_t sector_idx = static_cast<uint8_t>((shifted_k * active_count) / LEDS_PER_RING);
                uint8_t p = active_peers[sector_idx];

                float pr = cfg.peers[p].color_rgb[0] / 255.0f;
                float pg = cfg.peers[p].color_rgb[1] / 255.0f;
                float pb = cfg.peers[p].color_rgb[2] / 255.0f;

                bool routed_to_p = ((cfg.slot_peer_mask[s] >> p) & 0x01u) != 0;
                float r01, g01, b01;

                if (loc && routed_to_p) {
                    // Both marbles active together -> run configurable `together_effect` with warm gold blend!
                    float env = evaluateEffectEnvelope(together_mode, k, peers_view.synced_phase_q8[p], now_ms, p);
                    float tr = cfg.together_rgb[0] / 255.0f;
                    float tg = cfg.together_rgb[1] / 255.0f;
                    float tb = cfg.together_rgb[2] / 255.0f;

                    float amp = master_scale * env;
                    float mix = 0.35f * env;
                    r01 = (pr * (1.0f - mix) + tr * mix) * amp;
                    g01 = (pg * (1.0f - mix) + tg * mix) * amp;
                    b01 = (pb * (1.0f - mix) + tb * mix) * amp;
                } else {
                    // Friend's marble active alone -> run configurable `peer_effect`!
                    float env = evaluateEffectEnvelope(peer_mode, k, peers_view.synced_phase_q8[p], now_ms, p);
                    float amp = master_scale * env;
                    r01 = pr * amp;
                    g01 = pg * amp;
                    b01 = pb * amp;
                }

                raw_linear_[s * LEDS_PER_RING + k] = {gamma22(r01), gamma22(g01), gamma22(b01)};
            }
        } else if (loc) {
            // Only your own marble active -> 50% confirmation aura using configurable `local_effect`!
            int p_single = singleTargetedPeer(cfg, s);
            const uint8_t* col = (p_single >= 0) ? cfg.peers[p_single].color_rgb : cfg.slot_rgb[s];
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                float env = evaluateEffectEnvelope(local_mode, k, local_phase_q8, now_ms, s);
                float amp = master_scale * 0.50f * env;
                raw_linear_[s * LEDS_PER_RING + k] = {
                    gamma22((col[0] / 255.0f) * amp),
                    gamma22((col[1] / 255.0f) * amp),
                    gamma22((col[2] / 255.0f) * amp)
                };
            }
        } else {
            for (uint8_t k = 0; k < LEDS_PER_RING; ++k) {
                raw_linear_[s * LEDS_PER_RING + k] = {0, 0, 0};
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
