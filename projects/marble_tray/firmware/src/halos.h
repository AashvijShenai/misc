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
    uint8_t  active_slot_mask[MAX_PEERS_CAPACITY]; // bit 0 = Solo marble present (filtered by auto_rest)
    uint8_t  synced_phase_q8[MAX_PEERS_CAPACITY];  // Phase-locked breathing phase per peer
    bool     ping_active[MAX_PEERS_CAPACITY];      // True for 8s after peer sends a quick double-roll ping!
    uint32_t ping_elapsed_ms[MAX_PEERS_CAPACITY];  // Milliseconds since ping started (for smooth ripple animation)
};

class HaloEngine {
public:
    void begin();

    uint8_t localHeartbeatPhaseQ8(uint32_t now_ms, uint8_t bpm) const;

    // Trigger a brief (2.4s) local confirmation ripple when the user performs a quick double-roll ping
    void triggerLocalPingCue(uint32_t now_ms);

    void renderBootCue(BootGestureResult boot_state, uint32_t now_ms);
    void renderSetupPortalCue(uint32_t now_ms, uint8_t live_slot_mask);
    void renderOtaProgress(uint8_t percent, bool in_quiet_hours);

    // Solo Pebble 8-LED multi-effect renderer:
    //   - Supports 6 configurable modes: STEADY, SLOW_BREATHE, FAST_PULSE, ORBITAL_WAVE, DUAL_WAVE, SHIMMER
    //   - Renders energetic orbital ripple on incoming/outgoing double-roll Ping gestures
    //   - Splits the 8-LED ring into smooth sectors if multiple peers signal concurrently
    //   - Enforces <= 350 mA global USB current limit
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
    float evaluateEffectEnvelope(
        HaloEffectMode mode,
        uint8_t led_idx,
        uint8_t phase_q8,
        uint32_t now_ms,
        uint8_t seed
    ) const;

    void applyCurrentCapAndGamma();
    RGBPixel raw_linear_[TOTAL_LEDS] = {};
    RGBPixel pixels_[TOTAL_LEDS]     = {};
    uint8_t  prev_local_mask_        = 0;
    uint32_t offline_notice_until_[NUM_SLOTS] = {};
    uint32_t local_ping_until_ms_    = 0;
    uint32_t local_ping_start_ms_    = 0;
};

bool isHourInQuietWindow(bool enabled, uint8_t start_hour, uint8_t end_hour, int current_local_hour);

} // namespace marble_tray
