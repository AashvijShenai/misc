#pragma once

#include <stdint.h>
#include "config_types.h"
#include "halos.h"
#include "sensors.h"
#include "storage.h"

namespace marble_tray {

class SetupPortal {
public:
    void begin(TrayConfig& cfg, ConfigStore& store, HallSensorArray& sensors);
    // Returns false when 15-minute idle timeout expires or user clicks "Save & Reboot"
    bool loop(uint32_t now_ms, HaloEngine& halos);

private:
    bool checkPinAuthorized();
    void touchActivity(uint32_t now_ms);

    TrayConfig*      cfg_     = nullptr;
    ConfigStore*     store_   = nullptr;
    HallSensorArray* sensors_ = nullptr;
    uint32_t         last_activity_ms_ = 0;
    uint32_t         last_sensor_ms_   = 0;
    uint32_t         reboot_at_ms_     = 0;
    bool             active_           = false;
};

} // namespace marble_tray
