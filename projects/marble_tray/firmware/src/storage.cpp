#include "storage.h"

#include <stdio.h>
#include <string.h>

#if defined(ARDUINO)
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#endif

namespace marble_tray {

namespace {
static constexpr uint32_t CFG_MAGIC = 0x4D545234; // "MTR4" (v4.0 Solo Pebble 8-Bit + Animation Modes schema)
static constexpr char     NVS_NS[]  = "mtray_v4";
} // namespace

bool ConfigStore::begin() {
#if defined(ARDUINO)
    uint64_t mac = ESP.getEfuseMac();
    uint16_t tail = static_cast<uint16_t>((mac >> 32) ^ (mac & 0xFFFFu));
    snprintf(ap_ssid_, sizeof(ap_ssid_), "MarbleTray-%04X", tail);
#endif
    return true;
}

std::string ConfigStore::setupApSsid() const {
    return std::string(ap_ssid_);
}

bool ConfigStore::load(TrayConfig& out_cfg) {
    out_cfg.setDefaults("marble-setup-99");
#if defined(ARDUINO)
    Preferences prefs;
    if (!prefs.begin(NVS_NS, true)) {
        return false;
    }
    uint32_t magic = prefs.getUInt("magic", 0);
    size_t blob_len = prefs.getBytesLength("cfg");
    bool ok = false;
    if (magic == CFG_MAGIC && blob_len == sizeof(TrayConfig)) {
        ok = (prefs.getBytes("cfg", &out_cfg, sizeof(TrayConfig)) == sizeof(TrayConfig));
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
        snprintf(out_cfg.ap_password, sizeof(out_cfg.ap_password), "marble-setup-99");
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
    bool ok = (prefs.putBytes("cfg", &cfg, sizeof(TrayConfig)) == sizeof(TrayConfig)) &&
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

} // namespace marble_tray
