#pragma once

#include <stddef.h>
#include <stdint.h>
#include "config_types.h"
#include "halos.h"
#include "sensors.h"
#include "storage.h"

namespace marble_tray {

// Pure bounds-checked RFC 1035 captive-portal DNS responder (zero malloc; safe on EDNS0, AAAA, HTTPS & malformed packets)
size_t buildCaptiveDnsResponse(
    const uint8_t* req,
    size_t req_len,
    const uint8_t reply_ip[4],
    uint8_t* out,
    size_t out_cap
);

class SetupPortal {
public:
    void begin(TrayConfig& cfg, ConfigStore& store, HallSensorArray& sensors);
    void touchActivity(uint32_t now_ms);
    // Returns false when 15-minute idle timeout expires or user clicks "Save & Reboot"
    bool loop(uint32_t now_ms, HaloEngine& halos);

private:
    bool checkPinAuthorized();

    TrayConfig*      cfg_     = nullptr;
    ConfigStore*     store_   = nullptr;
    HallSensorArray* sensors_ = nullptr;
    uint32_t         last_activity_ms_ = 0;
    uint32_t         last_sensor_ms_   = 0;
    uint32_t         reboot_at_ms_     = 0;
    bool             active_           = false;
};

} // namespace marble_tray
