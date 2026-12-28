#pragma once

#include <stdint.h>
#include <stdio.h>
#include <string.h>

namespace marble_tray {

static constexpr const char* FW_VERSION          = "4.2.0";
static constexpr const char* DEFAULT_RELAY_HOST  = "pebble.sparksnstrokes.com";

static constexpr uint8_t  NUM_SLOTS              = 1;   // v4.2 Solo Pebble: 1 weighted Ø 22 mm stone
static constexpr uint8_t  LEDS_PER_RING          = 8;   // Standard 8-Bit WS2812B 5050 ring (OD 32 mm / ID 18 mm)
static constexpr uint8_t  TOTAL_LEDS             = NUM_SLOTS * LEDS_PER_RING;
static constexpr uint8_t  ALL_SLOTS_MASK         = static_cast<uint8_t>((1u << NUM_SLOTS) - 1u); // 0x01
static constexpr uint8_t  MAX_PEERS_CAPACITY     = 8;   // Up to 8 paired friends splitting the 8-LED ring
static constexpr uint8_t  UI_ACTIVE_PEERS        = 8;   // All 8 slots exposed dynamically via "+ Add Friend"
static constexpr uint8_t  MAX_POOLED_MUX_SOCKETS = 2;   // Up to 2 distinct relay hosts pooled concurrently
static constexpr uint16_t ALL_PEERS_MASK         = 0x00FFu;
static constexpr uint16_t MAX_USB_LED_MILLIAMPS  = 350; // Ice-cold PLA thermal budget on 5V USB

// Selectable ambient lighting styles (configurable per state in Setup UI)
enum class HaloEffectMode : uint8_t {
    STEADY           = 0, // Calm steady glow (no blink)
    SLOW_BREATHE     = 1, // Soft slow breathing at `heartbeat_bpm`
    FAST_PULSE       = 2, // Lively rhythmic pulse (~75 BPM)
    ORBITAL_WAVE     = 3, // Smooth wave orbiting around the 8 LEDs
    DUAL_WAVE        = 4, // Opposing symmetric tide waves
    SHIMMER          = 5, // Soft twinkling harmonic shimmer
    CANDLELIGHT      = 6, // Warm organic hearth / candle flicker
    FIREFLY_DRIFT    = 7, // Gentle drifting firefly sparks
    APRICOT_LAVENDER = 8, // Slow pastel melt between warm apricot and soft lavender
    COUNT            = 9,
};

// Expressive one-shot LED quirks (auto-triggered in daily sync & previewable live in Setup UI)
enum class HaloQuirk : uint8_t {
    NONE             = 0,
    CONNECT_BLOOM    = 1, // Apricot-orange circle followed by lavender circle on cloud connect
    ARRIVAL_BLOOM    = 2, // Ink-in-water outward bloom when a friend arrives
    PING_RIPPLE      = 3, // Double-roll fast double-comet ripple
    HUG_AURORA       = 4, // Triple-roll slow apricot-rose-lavender aurora hug
    TOGETHER_SPARKLE = 5, // Golden convergence spin when both roll on within 12s
    SUNRISE_GREETING = 6, // Soft morning sunrise swell on first roll after night mode
    EMBER_FADE       = 7, // Gentle cooling hearth fade-out when light turns off
    NIGHT_DIM_DEMO   = 8, // Setup preview of quiet-hours dim level
    COUNT            = 9,
};

// Strapping-safe ADC1 & RMT GPIO assignment
#if defined(TRAY_TARGET_ESP32DEV)
static constexpr int PIN_HALL_PINS[NUM_SLOTS] = {32};
static constexpr int PIN_HALO_DATA            = 27;
static constexpr int PIN_BOOT_BUTTON          = 0;
#else
// Default: ESP32-C3 SuperMini (avoids GPIO2/8/9 strapping conflicts & avoids ADC2/GPIO5)
static constexpr int PIN_HALL_PINS[NUM_SLOTS] = {1}; // ADC1_CH1 (GPIO1)
static constexpr int PIN_HALO_DATA            = 6;   // Hardware RMT channel (GPIO6)
static constexpr int PIN_BOOT_BUTTON          = 9;   // Onboard BOOT button (active LOW)
#endif

struct PeerProfile {
    bool    enabled;
    char    role;             // 'A' or 'B' within this specific 2-party room
    char    nickname[20];     // e.g. "Aanya", "Mom"
    uint8_t color_rgb[3];     // Custom 24-bit light color for this friend
    char    worker_host[65];  // e.g. "pebble.sparksnstrokes.com"
    uint8_t master_key[32];   // 256-bit secret unique to this pair
    uint8_t gate_key[32];     // SHA-256(WORKER_GATE_SECRET) for this peer's relay
};

struct TrayConfig {
    // 1. Primary + Backup Wi-Fi
    char wifi_ssid1[33];
    char wifi_pass1[65];
    char wifi_ssid2[33];
    char wifi_pass2[65];

    // 2. Local Setup Security
    char ap_password[33];
    char setup_pin[17];

    // 3. Up to 8 Independent Friend Pairings
    PeerProfile peers[MAX_PEERS_CAPACITY];

    // 4. Outgoing Routing Bitmask, Colors & Lighting Styles
    uint16_t slot_peer_mask[NUM_SLOTS];
    uint8_t  slot_rgb[NUM_SLOTS][3];
    char     slot_label[NUM_SLOTS][28];
    uint8_t  together_rgb[3];
    uint8_t  day_brightness_pct;           // 5..100
    uint8_t  heartbeat_bpm;                // 8..30 breaths per minute

    uint8_t  local_effect;                 // HaloEffectMode for your own stone
    uint8_t  peer_effect;                  // HaloEffectMode when a friend lights up
    uint8_t  together_effect;              // HaloEffectMode when both are active together
    bool     ping_gesture_enabled;         // Enables double-roll Ping & triple-roll Hug gestures

    // 5. Timezone, Night Mode (Quiet Hours) & Auto-Rest
    char     posix_tz[40];                 // Default "IST-5:30"
    bool     quiet_enabled;
    uint8_t  quiet_start_hour;             // 0..23
    uint8_t  quiet_end_hour;               // 0..23
    uint8_t  quiet_brightness_pct;         // 1..30
    uint16_t auto_rest_minutes;            // 0 = stay lit until stone is moved away

    // 6. Sensor Calibration (millivolts)
    bool     cal_valid;
    uint16_t empty_mv[NUM_SLOTS];
    uint16_t occupied_mv[NUM_SLOTS];

    bool hasAnyPairedPeer() const {
        for (uint8_t i = 0; i < MAX_PEERS_CAPACITY; ++i) {
            if (peers[i].enabled && peers[i].worker_host[0] != '\0') return true;
        }
        return false;
    }

    uint8_t effectiveLocalMaskForPeer(uint8_t peer_idx, uint8_t raw_local_mask) const {
        if (peer_idx >= MAX_PEERS_CAPACITY || !peers[peer_idx].enabled) return 0;
        uint16_t bit = static_cast<uint16_t>(1u << peer_idx);
        uint8_t out = 0;
        for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
            if (((raw_local_mask >> s) & 0x01u) && (slot_peer_mask[s] & bit)) {
                out |= static_cast<uint8_t>(1u << s);
            }
        }
        return out;
    }

    void setDefaults(const char* default_ap_pass = "pebble-setup-99") {
        memset(this, 0, sizeof(*this));
        snprintf(ap_password, sizeof(ap_password), "%s", default_ap_pass);

        static const uint8_t PALETTE[MAX_PEERS_CAPACITY][3] = {
            {255, 132,  66}, // Friend 1: Warm Apricot
            {178, 128, 255}, // Friend 2: Soft Lavender
            { 46, 210, 196}, // Friend 3: Seafoam Teal
            {255, 102, 148}, // Friend 4: Rose Quartz
            {112, 220, 124}, // Friend 5: Sage Leaf
            { 88, 168, 255}, // Friend 6: Dusk Blue
            {255, 198,  72}, // Friend 7: Honey Gold
            {255, 138, 108}, // Friend 8: Terracotta
        };
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            peers[p].enabled = false;
            peers[p].role = 'A';
            snprintf(peers[p].nickname, sizeof(peers[p].nickname), "Friend %u", static_cast<unsigned>(p + 1));
            peers[p].color_rgb[0] = PALETTE[p][0];
            peers[p].color_rgb[1] = PALETTE[p][1];
            peers[p].color_rgb[2] = PALETTE[p][2];
        }

        for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
            slot_peer_mask[s] = ALL_PEERS_MASK;
        }

        slot_rgb[0][0] = 255; slot_rgb[0][1] = 132; slot_rgb[0][2] = 66;
        snprintf(slot_label[0], sizeof(slot_label[0]), "Thinking of you");

        together_rgb[0] = 255; together_rgb[1] = 178; together_rgb[2] = 96;
        day_brightness_pct = 75;
        heartbeat_bpm = 14;

        local_effect         = static_cast<uint8_t>(HaloEffectMode::STEADY);
        peer_effect          = static_cast<uint8_t>(HaloEffectMode::SLOW_BREATHE);
        together_effect      = static_cast<uint8_t>(HaloEffectMode::ORBITAL_WAVE);
        ping_gesture_enabled = true;

        snprintf(posix_tz, sizeof(posix_tz), "IST-5:30");
        quiet_enabled = true;
        quiet_start_hour = 23;
        quiet_end_hour = 7;
        quiet_brightness_pct = 5;
        auto_rest_minutes = 0;

        cal_valid = false;
        for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
            empty_mv[i] = 1650;
            occupied_mv[i] = 1900;
        }
    }
};

} // namespace marble_tray
