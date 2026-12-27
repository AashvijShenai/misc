#include "sensors.h"

#include <algorithm>
#include <math.h>

#if defined(ARDUINO)
#include <Arduino.h>
#endif

namespace marble_tray {

namespace {
static constexpr uint32_t DEBOUNCE_MS          = 180; // Crisp tactile response for quick double-roll gestures
static constexpr float    HYST_ON_RATIO        = 0.62f;
static constexpr float    HYST_OFF_RATIO       = 0.36f;
static constexpr float    DRIFT_SAFE_ZONE      = 0.18f;
static constexpr float    MIN_ABS_SPAN_MV      = 75.0f; // Minimum 75mV full-scale swing safety floor
static constexpr float    UNCAL_TRIGGER_ON_MV  = 95.0f; // Polarity-agnostic pre-calibration threshold
static constexpr float    UNCAL_TRIGGER_OFF_MV = 55.0f;
static constexpr float    DRIFT_SLEW_MV_PER_S  = 0.06f; // Tracks slow 24C->36C ambient drift, never marbles
} // namespace

void HallSensorArray::begin(const TrayConfig& cfg) {
#if defined(ARDUINO)
    analogReadResolution(12);
    for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
        pinMode(PIN_HALL_PINS[i], INPUT);
        analogSetPinAttenuation(PIN_HALL_PINS[i], ADC_11db);
    }
    pinMode(PIN_BOOT_BUTTON, INPUT_PULLUP);
#endif
    applyCalibration(cfg);
    seeded_ = false;
}

void HallSensorArray::applyCalibration(const TrayConfig& cfg) {
    cal_valid_ = cfg.cal_valid;
    for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
        baseline_mv_[i] = static_cast<float>(cfg.empty_mv[i]);
        float span = static_cast<float>(cfg.occupied_mv[i]) - static_cast<float>(cfg.empty_mv[i]);
        if (fabsf(span) < MIN_ABS_SPAN_MV) {
            span = (span >= 0.0f) ? MIN_ABS_SPAN_MV : -MIN_ABS_SPAN_MV;
        }
        signed_span_mv_[i] = span;
    }
}

void HallSensorArray::pollHardware(uint32_t now_ms) {
#if defined(ARDUINO)
    uint16_t mv[NUM_SLOTS] = {};
    for (uint8_t ch = 0; ch < NUM_SLOTS; ++ch) {
        // 16x oversample + drop 2 lowest & 2 highest samples to reject Wi-Fi TX spikes
        uint16_t samples[16];
        for (int k = 0; k < 16; ++k) {
            samples[k] = static_cast<uint16_t>(analogReadMilliVolts(PIN_HALL_PINS[ch]));
        }
        std::sort(samples, samples + 16);
        uint32_t sum = 0;
        for (int k = 2; k < 14; ++k) sum += samples[k];
        mv[ch] = static_cast<uint16_t>((sum + 6) / 12);
    }
    updateFromMillivolts(mv, now_ms);
#else
    (void)now_ms;
#endif
}

void HallSensorArray::updateFromMillivolts(const uint16_t raw_mv[NUM_SLOTS], uint32_t now_ms) {
    if (!seeded_) {
        for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
            filtered_mv_[i] = raw_mv[i];
            if (!cal_valid_) {
                baseline_mv_[i] = static_cast<float>(raw_mv[i]);
            }
        }
        last_drift_ms_ = now_ms;
        seeded_ = true;
    }

    float dt_sec = (now_ms >= last_drift_ms_) ? ((now_ms - last_drift_ms_) * 0.001f) : 0.0f;
    last_drift_ms_ = now_ms;

    for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
        filtered_mv_[i] = static_cast<uint16_t>((filtered_mv_[i] + raw_mv[i] + 1) / 2);
        float cur = static_cast<float>(filtered_mv_[i]);

        bool currently_on = ((committed_mask_ >> i) & 0x01) != 0;
        bool want_on = currently_on;
        float norm_travel = 0.0f;

        if (cal_valid_) {
            norm_travel = (cur - baseline_mv_[i]) / signed_span_mv_[i];
            if (!currently_on && norm_travel >= HYST_ON_RATIO) {
                want_on = true;
            } else if (currently_on && norm_travel <= HYST_OFF_RATIO) {
                want_on = false;
            }
        } else {
            float abs_delta = fabsf(cur - baseline_mv_[i]);
            norm_travel = abs_delta / UNCAL_TRIGGER_ON_MV;
            if (!currently_on && abs_delta >= UNCAL_TRIGGER_ON_MV) {
                want_on = true;
            } else if (currently_on && abs_delta <= UNCAL_TRIGGER_OFF_MV) {
                want_on = false;
            }
        }

        if (want_on != raw_above_[i]) {
            raw_above_[i] = want_on;
            last_edge_ms_[i] = now_ms;
        } else if (want_on != currently_on && (now_ms - last_edge_ms_[i]) >= DEBOUNCE_MS) {
            if (want_on) {
                committed_mask_ |= static_cast<uint8_t>(1u << i);
            } else {
                committed_mask_ &= static_cast<uint8_t>(~(1u << i));
            }
        }

        if (!currently_on && !want_on && fabsf(norm_travel) < DRIFT_SAFE_ZONE && dt_sec > 0.0f) {
            float err = cur - baseline_mv_[i];
            float max_step = DRIFT_SLEW_MV_PER_S * dt_sec;
            if (err > max_step) err = max_step;
            if (err < -max_step) err = -max_step;
            baseline_mv_[i] += err;
        }
    }
}

void BootGestureDetector::begin(uint32_t boot_ms, bool unprovisioned, bool boot_btn_pressed) {
    boot_ms_ = boot_ms;
    all_active_since_ms_ = 0;
    green_cue_start_ms_ = 0;
    lift_since_ms_ = 0;
    in_lift_phase_ = false;
    immediate_setup_ = unprovisioned || boot_btn_pressed;
    finished_ = immediate_setup_;
    final_result_ = immediate_setup_ ? BootGestureResult::ENTER_SETUP_AP : BootGestureResult::IN_PROGRESS;
}

BootGestureResult BootGestureDetector::step(uint8_t current_slot_mask, bool boot_btn_pressed, uint32_t now_ms) {
    if (finished_) return final_result_;

    if (boot_btn_pressed) {
        finished_ = true;
        final_result_ = BootGestureResult::ENTER_SETUP_AP;
        return final_result_;
    }

    if (!in_lift_phase_) {
        // Beat 1: Look for marble rolled into Front Active Nest during [0, 5000ms]
        if ((current_slot_mask & ALL_SLOTS_MASK) == ALL_SLOTS_MASK) {
            if (all_active_since_ms_ == 0) {
                all_active_since_ms_ = (now_ms == 0) ? 1 : now_ms;
            } else if ((now_ms - all_active_since_ms_) >= 400) {
                in_lift_phase_ = true;
                green_cue_start_ms_ = now_ms;
                lift_since_ms_ = 0;
                return BootGestureResult::AWAITING_LIFT_CUE;
            }
        } else {
            all_active_since_ms_ = 0;
        }

        if ((now_ms - boot_ms_) >= 5000) {
            finished_ = true;
            final_result_ = BootGestureResult::NORMAL_SYNC;
            return final_result_;
        }
        return BootGestureResult::IN_PROGRESS;
    }

    // Beat 2: Ring flashes emerald for 3.5s -> user rolls marble back to Rear Home to prove human intent!
    if ((current_slot_mask & ALL_SLOTS_MASK) != ALL_SLOTS_MASK) {
        if (lift_since_ms_ == 0) {
            lift_since_ms_ = (now_ms == 0) ? 1 : now_ms;
        } else if ((now_ms - lift_since_ms_) >= 250) {
            finished_ = true;
            final_result_ = BootGestureResult::ENTER_SETUP_AP;
            return final_result_;
        }
    } else {
        lift_since_ms_ = 0;
    }

    if ((now_ms - green_cue_start_ms_) >= 3500) {
        finished_ = true;
        final_result_ = BootGestureResult::NORMAL_SYNC;
        return final_result_;
    }

    return BootGestureResult::AWAITING_LIFT_CUE;
}

void QuickRollGestureDetector::reset(uint8_t initial_mask) {
    prev_active_     = (initial_mask & 0x01u) != 0;
    armed_from_roll_ = false;
    last_rise_ms_    = 0;
    last_ping_ms_    = 0;
    ping_seq_        = 0;
}

bool QuickRollGestureDetector::step(uint8_t current_slot_mask, uint32_t now_ms) {
    bool active = (current_slot_mask & 0x01u) != 0;
    bool triggered = false;

    if (active && !prev_active_) {
        bool within_window = armed_from_roll_ && (now_ms >= last_rise_ms_) &&
                             ((now_ms - last_rise_ms_) <= DOUBLE_ROLL_WINDOW_MS);
        bool cooldown_ok = (last_ping_ms_ == 0) || (now_ms >= last_ping_ms_ + PING_COOLDOWN_MS);

        if (within_window && cooldown_ok) {
            // Advance 3-bit ping sequence (`1..7`, skipping 0 so any non-zero change is unmistakable)
            ping_seq_ = static_cast<uint8_t>((ping_seq_ % 7u) + 1u);
            last_ping_ms_ = now_ms;
            armed_from_roll_ = false;
            triggered = true;
        } else {
            armed_from_roll_ = true;
            last_rise_ms_ = now_ms;
        }
    } else if (armed_from_roll_ && (now_ms >= last_rise_ms_) &&
               ((now_ms - last_rise_ms_) > DOUBLE_ROLL_WINDOW_MS)) {
        armed_from_roll_ = false;
    }

    prev_active_ = active;
    return triggered;
}

} // namespace marble_tray
