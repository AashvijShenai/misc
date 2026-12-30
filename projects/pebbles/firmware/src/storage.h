#pragma once

#include <stdint.h>
#include <string>
#include "config_types.h"

namespace marble_tray {

class ConfigStore {
public:
    bool begin();
    bool load(TrayConfig& out_cfg);
    bool save(const TrayConfig& cfg);

    // Returns true if neither Wi-Fi SSID nor Pair Token has been provisioned yet
    bool isUnprovisioned(const TrayConfig& cfg) const;

    // Strictly monotonic boot epoch stored in NVS (prevents AES-GCM nonce reuse & replay across reboots)
    uint32_t nextBootEpoch(uint32_t current_unix_ts);

    // One-shot flag set on Setup Portal "Save & Connect" so leaving the stone on the ring
    // right after "2. Set Active" boots straight into sync instead of re-triggering Setup Mode.
    void setSkipBootGestureOnce();
    bool consumeSkipBootGestureOnce();

    // Deterministic device-specific Setup SSID ("Pebble-XXXX")
    std::string setupApSsid() const;

private:
    char ap_ssid_[24] = "Pebble-Setup";
};

} // namespace marble_tray
