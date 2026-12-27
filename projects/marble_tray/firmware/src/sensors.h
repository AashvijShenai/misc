#pragma once

#include <stdint.h>
#include "config_types.h"

namespace marble_tray {

enum class BootGestureResult : uint8_t {
    IN_PROGRESS       = 0, // Still inside 5s boot window (or waiting for 2nd-beat marble roll-back)
    AWAITING_LIFT_CUE = 1, // Marble active -> flash emerald, waiting for user to roll marble back!
    NORMAL_SYNC       = 2, // Proceed to normal daily zero-port cloud sync
    ENTER_SETUP_AP    = 3, // Confirmed 2-beat gesture (or unprovisioned / BOOT button held) -> launch WPA2 Setup AP
};

class HallSensorArray {
public:
    void begin(const TrayConfig& cfg);
    void applyCalibration(const TrayConfig& cfg);

    // Hardware poll (16x oversampled trimmed-mean eFuse-calibrated mV on ESP32-C3)
    void pollHardware(uint32_t now_ms);

    // Pure sample injection entry point (used by pollHardware and native host unit tests)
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

// Power-cut-safe two-beat Solo Marble Boot Gesture detector:
//   Beat 1 (0..5000ms): Roll the marble into the Front Active Nest (`mask == ALL_SLOTS_MASK` >= 400ms).
//   Beat 2 (next 3500ms): Ring flashes emerald; roll the marble back to Rear Home (`mask != ALL_SLOTS_MASK` >= 250ms) -> ENTER_SETUP_AP!
//   If the marble simply sat untouched through a power cut -> resumes NORMAL_SYNC automatically.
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

// Quick Double-Roll Ping Gesture detector for Solo Pebble:
//   Rolling the marble forward -> back -> forward within `DOUBLE_ROLL_WINDOW_MS` (2800ms)
//   increments `pingSeq()` (`1..7`, wrapping cleanly) to send a playful ripple ping to your friend!
class QuickRollGestureDetector {
public:
    static constexpr uint32_t DOUBLE_ROLL_WINDOW_MS = 2800;
    static constexpr uint32_t PING_COOLDOWN_MS      = 4000;

    void reset(uint8_t initial_mask = 0);
    // Returns true on the exact frame a new double-roll ping triggers.
    bool step(uint8_t current_slot_mask, uint32_t now_ms);
    uint8_t pingSeq() const { return ping_seq_; }

private:
    bool     prev_active_     = false;
    bool     armed_from_roll_ = false;
    uint32_t last_rise_ms_    = 0;
    uint32_t last_ping_ms_    = 0;
    uint8_t  ping_seq_        = 0;
};

} // namespace marble_tray
