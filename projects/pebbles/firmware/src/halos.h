#pragma once

#include <stdint.h>
#include "config_types.h"
#include "sensors.h"

namespace marble_tray {

struct RGBPixel {
    uint8_t r;
    uint8_t g;
    uint8_t b;
};

struct MultiPeerHaloView {
    uint8_t  active_slot_mask[MAX_PEERS_CAPACITY]; // bit 0 = Solo stone active
    uint8_t  synced_phase_q8[MAX_PEERS_CAPACITY];  // Phase-locked breathing phase per friend
    bool     ping_active[MAX_PEERS_CAPACITY];      // True after peer sends double-roll Ping or triple-roll Hug
    bool     ping_is_hug[MAX_PEERS_CAPACITY];      // True = Triple-Roll Hug Aurora, False = Double-Roll Ping Ripple
    uint32_t ping_elapsed_ms[MAX_PEERS_CAPACITY];  // Elapsed ms since gesture started
};

class HaloEngine {
public:
    void begin();

    uint8_t localHeartbeatPhaseQ8(uint32_t now_ms, uint8_t bpm) const;

    // One-shot quirk triggers (respect per-event quirk mapping in TrayConfig)
    void triggerConnectBloom(uint32_t now_ms, const TrayConfig& cfg);
    void triggerLocalPingCue(uint32_t now_ms, bool is_hug, const TrayConfig& cfg);
    void triggerSunriseGreeting(uint32_t now_ms, const TrayConfig& cfg);
    void triggerTogetherSparkle(uint32_t now_ms, const TrayConfig& cfg);

    void renderBootCue(BootGestureResult boot_state, uint32_t now_ms);
    void renderSetupPortalCue(uint32_t now_ms, uint8_t live_slot_mask);
    void renderOtaProgress(uint8_t percent, bool in_quiet_hours);

    // Live interactive preview renderer for Setup Mode (renders any effect or quirk on the physical 8 LEDs!)
    void renderPreviewEffect(
        const TrayConfig& cfg,
        HaloEffectMode mode,
        const uint8_t rgb[3],
        uint32_t elapsed_ms,
        uint32_t now_ms
    );
    void renderPreviewQuirk(
        const TrayConfig& cfg,
        HaloQuirk quirk,
        const uint8_t rgb[3],
        uint32_t elapsed_ms
    );

    void renderMultiPeerPresence(
        const TrayConfig& cfg,
        uint8_t local_mask,
        const MultiPeerHaloView& peers_view,
        bool in_quiet_hours,
        bool cloud_offline_long,
        uint32_t now_ms
    );

    const RGBPixel* frameBuffer() const { return pixels_; }
    uint16_t estimatedMilliamps() const;
    void flushToStrip();

private:
    void evaluateEffectPixel(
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
    ) const;

    void renderQuirkFrame(
        HaloQuirk quirk,
        const uint8_t accent_rgb[3],
        uint32_t elapsed_ms,
        float scale
    );

    void applyCurrentCapAndGamma();
    RGBPixel raw_linear_[TOTAL_LEDS] = {};
    RGBPixel pixels_[TOTAL_LEDS]     = {};
    uint8_t  prev_local_mask_        = 0;
    uint32_t offline_notice_until_[NUM_SLOTS] = {};

    // Organic transition & quirk timers
    uint32_t  connect_bloom_start_ms_  = 0;
    uint32_t  connect_bloom_until_ms_  = 0;
    HaloQuirk connect_bloom_quirk_     = HaloQuirk::NONE;
    uint32_t  local_ping_start_ms_     = 0;
    uint32_t  local_ping_until_ms_     = 0;
    HaloQuirk local_ping_quirk_        = HaloQuirk::NONE;
    uint32_t  sunrise_start_ms_        = 0;
    uint32_t  sunrise_until_ms_        = 0;
    HaloQuirk sunrise_quirk_           = HaloQuirk::NONE;
    uint32_t  together_sparkle_start_  = 0;
    uint32_t  together_sparkle_until_  = 0;
    HaloQuirk together_sparkle_quirk_  = HaloQuirk::NONE;

    // Arrival bloom & turn-off fade-out state
    bool      prev_any_peer_active_    = false;
    uint32_t  peer_arrived_ms_         = 0;
    bool      prev_any_lit_            = false;
    uint32_t  ember_fade_start_ms_     = 0;
    uint32_t  ember_fade_until_ms_     = 0;
    HaloQuirk ember_fade_quirk_        = HaloQuirk::NONE;
    uint8_t   last_lit_rgb_[3]         = {255, 132, 66};
};

bool isHourInQuietWindow(bool enabled, uint8_t start_hour, uint8_t end_hour, int current_local_hour);

} // namespace marble_tray
