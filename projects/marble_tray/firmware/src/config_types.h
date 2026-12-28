#pragma once

#include <stdint.h>
#include <stdio.h>
#include <string.h>

namespace marble_tray {

static constexpr const char* FW_VERSION          = "4.1.0";
static constexpr const char* DEFAULT_RELAY_HOST  = "pebble.sparksnstrokes.com";

static constexpr uint8_t  NUM_SLOTS              = 1;   // v4.1 Solo Pebble: 1 weighted Ø 22 mm presence marble
static constexpr uint8_t  LEDS_PER_RING          = 8;   // Standard 8-Bit WS2812B 5050 ring (OD 32 mm / ID 18 mm)
static constexpr uint8_t  TOTAL_LEDS             = NUM_SLOTS * LEDS_PER_RING;
static constexpr uint8_t  ALL_SLOTS_MASK         = static_cast<uint8_t>((1u << NUM_SLOTS) - 1u); // 0x01
static constexpr uint8_t  MAX_PEERS_CAPACITY     = 8;   // Matches 8 addressable RGB LEDs per ring
static constexpr uint8_t  UI_ACTIVE_PEERS        = 2;   // Exposed in Setup UI today (unlocking 3..8 requires zero NVS reset)
static constexpr uint8_t  MAX_POOLED_MUX_SOCKETS = 2;   // Up to 2 distinct Cloudflare Worker hosts pooled concurrently
static constexpr uint16_t ALL_PEERS_MASK         = 0x00FFu;
static constexpr uint16_t MAX_USB_LED_MILLIAMPS  = 350; // Ice-cold PLA thermal budget on 5V USB

// Selectable Software Lighting Animations (configurable per state in Setup Web UI!)
enum class HaloEffectMode : uint8_t {
    STEADY       = 0, // No blink — calm continuous glow
    SLOW_BREATHE = 1, // Soft slow sine breathing at `heartbeat_bpm`
    FAST_PULSE   = 2, // Energetic fast rhythmic pulse (~75 BPM)
    ORBITAL_WAVE = 3, // Smooth travelling light wave orbiting around the 8 LEDs
    DUAL_WAVE    = 4, // Opposing symmetric twin waves sweeping around the sphere
    SHIMMER      = 5, // Organic aurora / candle-like per-LED shimmer
    COUNT        = 6,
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
    char    nickname[20];     // e.g. "Friend", "Partner"
    uint8_t color_rgb[3];     // Custom 24-bit signature halo color for this peer
    char    worker_host[65];  // e.g. "marble-tray-relay.acct.workers.dev"
    uint8_t master_key[32];   // 256-bit secret unique to this pair -> isolated K_e2ee & Room_ID
    uint8_t gate_key[32];     // SHA-256(WORKER_GATE_SECRET) for this peer's Worker
};

struct TrayConfig {
    // 1. Dual Wi-Fi Profiles (Home + Hotspot/Travel fallback)
    char wifi_ssid1[33];
    char wifi_pass1[65];
    char wifi_ssid2[33];
    char wifi_pass2[65];

    // 2. Local Setup Portal Security
    char ap_password[33];
    char setup_pin[17];

    // 3. Up to 8 Independent Zero-Knowledge Peer Links (2 exposed in Setup UI)
    PeerProfile peers[MAX_PEERS_CAPACITY];

    // 4. Outgoing Routing Bitmask, Colors & Software Animation Modes
    uint16_t slot_peer_mask[NUM_SLOTS];
    uint8_t  slot_rgb[NUM_SLOTS][3];       // Local aura fallback color when broadcasting
    char     slot_label[NUM_SLOTS][28];
    uint8_t  together_rgb[3];
    uint8_t  day_brightness_pct;           // 5..100
    uint8_t  heartbeat_bpm;                // 8..30 breaths per minute (default 14)

    uint8_t  local_effect;                 // HaloEffectMode when only your own marble is forward
    uint8_t  peer_effect;                  // HaloEffectMode when friend's marble is forward
    uint8_t  together_effect;              // HaloEffectMode when both marbles are forward together
    bool     ping_gesture_enabled;         // Quick forward->back->forward double-roll sends 8s ripple ping!

    // 5. Timezone, Quiet Hours & Auto-Rest
    char     posix_tz[40];                 // Default "IST-5:30"
    bool     quiet_enabled;
    uint8_t  quiet_start_hour;             // 0..23
    uint8_t  quiet_end_hour;               // 0..23
    uint8_t  quiet_brightness_pct;         // 1..30
    uint16_t auto_rest_minutes;            // 0 = stay lit while marble stays

    // 6. SS49E Flux-Concentrator Sensor Calibration (millivolts)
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

    void setDefaults(const char* default_ap_pass = "marble-setup-99") {
        memset(this, 0, sizeof(*this));
        snprintf(ap_password, sizeof(ap_password), "%s", default_ap_pass);

        static const uint8_t PALETTE[MAX_PEERS_CAPACITY][3] = {
            {255, 108,  42}, // Peer 1: Warm Coral-Amber
            { 28, 212, 196}, // Peer 2: Ocean Teal
            {186, 104, 255}, // Peer 3: Soft Lavender
            {102, 224, 112}, // Peer 4: Spring Sage
            {255,  82, 138}, // Peer 5: Rose Quartz
            { 76, 158, 255}, // Peer 6: Sky Cobalt
            {255, 198,  52}, // Peer 7: Marigold Gold
            {255, 128,  96}, // Peer 8: Peach Terracotta
        };
        for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
            peers[p].enabled = false;
            peers[p].role = 'A';
            snprintf(peers[p].nickname, sizeof(peers[p].nickname), "Peer %u", static_cast<unsigned>(p + 1));
            peers[p].color_rgb[0] = PALETTE[p][0];
            peers[p].color_rgb[1] = PALETTE[p][1];
            peers[p].color_rgb[2] = PALETTE[p][2];
        }

        for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
            slot_peer_mask[s] = ALL_PEERS_MASK;
        }

        slot_rgb[0][0] = 255; slot_rgb[0][1] = 108; slot_rgb[0][2] = 42;
        snprintf(slot_label[0], sizeof(slot_label[0]), "Thinking of you");

        together_rgb[0] = 255; together_rgb[1] = 168; together_rgb[2] = 88;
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
