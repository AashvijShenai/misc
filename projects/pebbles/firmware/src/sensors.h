#pragma once

#include <stdint.h>
#include "config_types.h"

namespace marble_tray {

enum class BootGestureResult : uint8_t {
    IN_PROGRESS       = 0,
    AWAITING_LIFT_CUE = 1,
    NORMAL_SYNC       = 2,
    ENTER_SETUP_AP    = 3,
};

enum class RollGestureEvent : uint8_t {
    NONE        = 0,
    DOUBLE_PING = 1, // 2 rolls onto the glowing ring within 2.8s -> Ping Ripple
    TRIPLE_HUG  = 2, // 3 rolls onto the glowing ring within 4.2s -> Apricot-Rose-Lavender Hug Aurora
};

class HallSensorArray {
public:
    void begin(const TrayConfig& cfg);
    void applyCalibration(const TrayConfig& cfg);

    void pollHardware(uint32_t now_ms);
    void updateFromMillivolts(const uint16_t raw_mv[NUM_SLOTS], uint32_t now_ms);

    uint8_t  slotMask() const { return committed_mask_; }
    bool     isOccupied(uint8_t slot) const { return (slot < NUM_SLOTS) && (((committed_mask_ >> slot) & 0x01) != 0); }
    uint16_t latestMillivolts(uint8_t slot) const { return (slot < NUM_SLOTS) ? filtered_mv_[slot] : 0; }
    uint16_t trackedBaselineMillivolts(uint8_t slot) const {
        return (slot < NUM_SLOTS) ? static_cast<uint16_t>(baseline_mv_[slot] + 0.5f) : 0;
    }

private:
    bool     cal_valid_ = false;
    float    baseline_mv_[NUM_SLOTS] = {1650.0f};
    float    signed_span_mv_[NUM_SLOTS] = {250.0f};
    uint16_t filtered_mv_[NUM_SLOTS] = {1650};

    bool     raw_above_[NUM_SLOTS] = {false};
    uint32_t last_edge_ms_[NUM_SLOTS] = {0};
    uint8_t  committed_mask_ = 0;
    uint32_t last_drift_ms_ = 0;
    bool     seeded_ = false;
};

// Power-cut-safe two-beat Setup Unlock:
//   Beat 1 (0..5000ms): Move stone onto the glowing ring (>= 400ms).
//   Beat 2 (next 3500ms): Ring flashes green; move stone away (>= 250ms) -> ENTER_SETUP_AP!
class BootGestureDetector {
public:
    void begin(uint32_t boot_ms, bool unprovisioned, bool boot_btn_pressed);
    BootGestureResult step(uint8_t current_slot_mask, bool boot_btn_pressed, uint32_t now_ms);

private:
    uint32_t boot_ms_ = 0;
    uint32_t all_active_since_ms_ = 0;
    uint32_t green_cue_start_ms_ = 0;
    uint32_t lift_since_ms_ = 0;
    bool     immediate_setup_ = false;
    bool     in_lift_phase_ = false;
    bool     finished_ = false;
    BootGestureResult final_result_ = BootGestureResult::NORMAL_SYNC;
};

// Detects both Double-Roll (Ping Ripple) and Triple-Roll (Warm Hug Aurora):
//   - 2 active entries within 2.8s -> DOUBLE_PING (emitted after 950ms settle if no 3rd entry arrives, OR immediately on 3rd!)
//   - 3 active entries within 4.2s -> TRIPLE_HUG immediately!
class QuickRollGestureDetector {
public:
    static constexpr uint32_t DOUBLE_ROLL_WINDOW_MS = 2800;
    static constexpr uint32_t TRIPLE_SETTLE_MS      = 950;
    static constexpr uint32_t PING_COOLDOWN_MS      = 4000;

    void reset(uint8_t initial_mask = 0);
    RollGestureEvent step(uint8_t current_slot_mask, uint32_t now_ms);

    uint8_t gestureSeq() const { return gesture_seq_; }      // 1..7 (0 before first gesture)
    bool    lastWasHug() const { return last_was_hug_; }     // Encoded in bit 6 of PlainTrayState::slot_mask

private:
    bool     prev_active_     = false;
    uint8_t  rise_count_      = 0;
    uint32_t first_rise_ms_   = 0;
    uint32_t last_rise_ms_    = 0;
    uint32_t last_emit_ms_    = 0;
    uint8_t  gesture_seq_     = 0;
    bool     last_was_hug_    = false;
};

} // namespace marble_tray
