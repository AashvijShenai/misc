#include "storage.h"

#include <stddef.h>
#include <stdio.h>
#include <string.h>

#if defined(ARDUINO)
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#endif

namespace marble_tray {

namespace {
static constexpr uint32_t CFG_MAGIC     = 0x50454234; // "PEB4" (v4.2/v4.3 compatible NVS schema)
static constexpr char     NVS_NS[]      = "pebble_v4";
// Keep "cfg" byte-for-byte identical to v4.2.0 so OTA upgrades & rollbacks never wipe pairings/Wi-Fi.
static constexpr size_t   V42_CFG_BYTES = offsetof(TrayConfig, quirk_for_event);
static_assert(V42_CFG_BYTES == 1572, "v4.2.0 TrayConfig NVS prefix must stay exactly 1572 bytes");
} // namespace

bool ConfigStore::begin() {
#if defined(ARDUINO)
    uint64_t mac = ESP.getEfuseMac();
    uint16_t tail = static_cast<uint16_t>((mac >> 32) ^ (mac & 0xFFFFu));
    snprintf(ap_ssid_, sizeof(ap_ssid_), "Pebble-%04X", tail);
#endif
    return true;
}

std::string ConfigStore::setupApSsid() const {
    return std::string(ap_ssid_);
}

bool ConfigStore::load(TrayConfig& out_cfg) {
    out_cfg.setDefaults("pebble-setup-99");
#if defined(ARDUINO)
    Preferences prefs;
    if (!prefs.begin(NVS_NS, true)) {
        return false;
    }
    uint32_t magic = prefs.getUInt("magic", 0);
    size_t blob_len = prefs.getBytesLength("cfg");
    bool ok = false;
    if (magic == CFG_MAGIC && blob_len == V42_CFG_BYTES) {
        ok = (prefs.getBytes("cfg", &out_cfg, V42_CFG_BYTES) == V42_CFG_BYTES);
    }
    if (ok && prefs.getBytesLength("qmap") == NUM_QUIRK_EVENTS) {
        uint8_t qtmp[NUM_QUIRK_EVENTS] = {};
        if (prefs.getBytes("qmap", qtmp, NUM_QUIRK_EVENTS) == NUM_QUIRK_EVENTS) {
            for (uint8_t i = 0; i < NUM_QUIRK_EVENTS; ++i) {
                if (qtmp[i] <= ASSIGNABLE_QUIRK_COUNT) {
                    out_cfg.quirk_for_event[i] = qtmp[i];
                }
            }
        }
    }
    prefs.end();

    out_cfg.wifi_ssid1[sizeof(out_cfg.wifi_ssid1) - 1] = '\0';
    out_cfg.wifi_pass1[sizeof(out_cfg.wifi_pass1) - 1] = '\0';
    out_cfg.wifi_ssid2[sizeof(out_cfg.wifi_ssid2) - 1] = '\0';
    out_cfg.wifi_pass2[sizeof(out_cfg.wifi_pass2) - 1] = '\0';
    out_cfg.ap_password[sizeof(out_cfg.ap_password) - 1] = '\0';
    out_cfg.setup_pin[sizeof(out_cfg.setup_pin) - 1] = '\0';
    out_cfg.posix_tz[sizeof(out_cfg.posix_tz) - 1] = '\0';

    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        out_cfg.peers[p].nickname[sizeof(out_cfg.peers[p].nickname) - 1] = '\0';
        out_cfg.peers[p].worker_host[sizeof(out_cfg.peers[p].worker_host) - 1] = '\0';
    }
    for (uint8_t s = 0; s < NUM_SLOTS; ++s) {
        out_cfg.slot_label[s][sizeof(out_cfg.slot_label[s]) - 1] = '\0';
    }
    if (strlen(out_cfg.ap_password) < 8) {
        snprintf(out_cfg.ap_password, sizeof(out_cfg.ap_password), "pebble-setup-99");
    }
    return ok;
#else
    return false;
#endif
}

bool ConfigStore::save(const TrayConfig& cfg) {
#if defined(ARDUINO)
    Preferences prefs;
    if (!prefs.begin(NVS_NS, false)) {
        return false;
    }
    bool ok = (prefs.putBytes("cfg", &cfg, V42_CFG_BYTES) == V42_CFG_BYTES) &&
              (prefs.putBytes("qmap", cfg.quirk_for_event, NUM_QUIRK_EVENTS) == NUM_QUIRK_EVENTS) &&
              (prefs.putUInt("magic", CFG_MAGIC) == sizeof(uint32_t));
    prefs.end();
    return ok;
#else
    (void)cfg;
    return true;
#endif
}

bool ConfigStore::isUnprovisioned(const TrayConfig& cfg) const {
    return (strlen(cfg.wifi_ssid1) == 0) || !cfg.hasAnyPairedPeer();
}

uint32_t ConfigStore::nextBootEpoch(uint32_t current_unix_ts) {
#if defined(ARDUINO)
    Preferences prefs;
    if (!prefs.begin(NVS_NS, false)) {
        return (current_unix_ts > 1) ? current_unix_ts : 1;
    }
    uint32_t prev = prefs.getUInt("boot_ep", 100);
    uint32_t next = prev + 1;
    if (current_unix_ts > next) {
        next = current_unix_ts;
    }
    prefs.putUInt("boot_ep", next);
    prefs.end();
    return next;
#else
    return (current_unix_ts > 1) ? current_unix_ts : 1;
#endif
}

void ConfigStore::setSkipBootGestureOnce() {
#if defined(ARDUINO)
    Preferences prefs;
    if (!prefs.begin(NVS_NS, false)) return;
    prefs.putBool("skip_bg", true);
    prefs.end();
#endif
}

bool ConfigStore::consumeSkipBootGestureOnce() {
#if defined(ARDUINO)
    Preferences prefs;
    if (!prefs.begin(NVS_NS, false)) return false;
    bool skip = prefs.getBool("skip_bg", false);
    if (skip) {
        prefs.putBool("skip_bg", false);
    }
    prefs.end();
    return skip;
#else
    return false;
#endif
}

} // namespace marble_tray
