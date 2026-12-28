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

    // Deterministic device-specific Setup SSID ("MarbleTray-XXXX")
    std::string setupApSsid() const;

private:
    char ap_ssid_[24] = "MarbleTray-Setup";
};

} // namespace marble_tray
