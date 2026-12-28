#include <Arduino.h>
#include <esp_system.h>

#include "config_types.h"
#include "halos.h"
#include "ota_updater.h"
#include "portal.h"
#include "sensors.h"
#include "storage.h"
#include "sync_client.h"

namespace {

using namespace marble_tray;

ConfigStore              g_store;
TrayConfig               g_cfg;
HallSensorArray          g_sensors;
BootGestureDetector      g_boot_gesture;
QuickRollGestureDetector g_ping_gesture;
HaloEngine               g_halos;
SetupPortal              g_portal;
CloudSyncClient          g_sync;
OtaUpdater               g_ota;

enum class RunMode : uint8_t {
    BOOT_WINDOW = 0,
    SETUP_AP    = 1,
    DAILY_SYNC  = 2,
};

RunMode  g_mode = RunMode::BOOT_WINDOW;
uint32_t g_last_frame_ms = 0;

const char* resetReasonStr(esp_reset_reason_t r) {
    switch (r) {
        case ESP_RST_POWERON:  return "POWERON";
        case ESP_RST_SW:       return "SW_RESET";
        case ESP_RST_PANIC:    return "PANIC";
        case ESP_RST_INT_WDT:  return "INT_WDT";
        case ESP_RST_TASK_WDT: return "TASK_WDT";
        case ESP_RST_WDT:      return "WDT";
        case ESP_RST_BROWNOUT: return "BROWNOUT";
        default:               return "OTHER";
    }
}

void pauseSyncBeforeOtaDownload(void* ctx) {
    if (ctx) {
        static_cast<CloudSyncClient*>(ctx)->pauseSocketsForOta();
    }
}

} // namespace

void setup() {
    Serial.begin(115200);
    delay(250);
    esp_reset_reason_t rr = esp_reset_reason();
    Serial.printf("\n[MarblePebble v%s] Boot reset_reason=%s (%d)\n",
                  FW_VERSION, resetReasonStr(rr), static_cast<int>(rr));
    g_store.begin();
    g_store.load(g_cfg);

    g_sensors.begin(g_cfg);
    g_halos.begin();

    uint32_t t0 = millis();
    for (int i = 0; i < 4; ++i) {
        g_sensors.pollHardware(t0);
        delay(5);
    }

    bool boot_btn = (digitalRead(marble_tray::PIN_BOOT_BUTTON) == LOW);
    bool unprov   = g_store.isUnprovisioned(g_cfg);
    g_boot_gesture.begin(millis(), unprov, boot_btn);
}

void loop() {
    uint32_t now_ms = millis();

    if (g_mode == RunMode::BOOT_WINDOW) {
        g_sensors.pollHardware(now_ms);
        bool boot_btn = (digitalRead(marble_tray::PIN_BOOT_BUTTON) == LOW);
        auto res = g_boot_gesture.step(g_sensors.slotMask(), boot_btn, now_ms);

        if (res == marble_tray::BootGestureResult::ENTER_SETUP_AP) {
            Serial.printf("[MarblePebble v%s] Entering WPA2 Setup Portal (%s @ 192.168.4.1)\n",
                          FW_VERSION, g_store.setupApSsid().c_str());
            g_portal.begin(g_cfg, g_store, g_sensors);
            g_mode = RunMode::SETUP_AP;
            return;
        }
        if (res == marble_tray::BootGestureResult::NORMAL_SYNC) {
            Serial.printf("[MarblePebble v%s] Boot window complete -> Starting E2EE Solo Pebble Sync\n",
                          FW_VERSION);
            g_ping_gesture.reset(g_sensors.slotMask());
            g_sync.begin(g_cfg, g_store);
            g_ota.begin(now_ms);
            g_mode = RunMode::DAILY_SYNC;
            return;
        }

        if ((now_ms - g_last_frame_ms) >= 16) {
            g_last_frame_ms = now_ms;
            g_halos.renderBootCue(res, now_ms);
        }
        delay(4);
        return;
    }

    if (g_mode == RunMode::SETUP_AP) {
        // Pump DNS & HTTP continuously (< 1 ms latency); SetupPortal internally paces Hall/LEDs at 100 ms
        g_portal.loop(now_ms, g_halos);
        delay(1);
        return;
    }

    // DAILY_SYNC: Poll sensor, detect Quick Double-Roll Ping gesture & run 60 FPS 8-LED animation loop
    g_sensors.pollHardware(now_ms);
    uint8_t cur_mask = g_sensors.slotMask();

    if (g_cfg.ping_gesture_enabled && g_ping_gesture.step(cur_mask, now_ms)) {
        Serial.printf("[MarblePebble] Double-roll ping triggered (seq=%u)\n", g_ping_gesture.pingSeq());
        g_halos.triggerLocalPingCue(now_ms);
    }

    uint8_t local_phase = g_halos.localHeartbeatPhaseQ8(now_ms, g_cfg.heartbeat_bpm);
    bool quiet = marble_tray::isHourInQuietWindow(
        g_cfg.quiet_enabled,
        g_cfg.quiet_start_hour,
        g_cfg.quiet_end_hour,
        g_sync.currentLocalHour()
    );

    uint8_t tx_ping = g_cfg.ping_gesture_enabled ? g_ping_gesture.pingSeq() : 0u;
    g_sync.loop(now_ms, cur_mask, quiet, local_phase, tx_ping);

    // Anti-brick OTA rollback guard & periodic/push-triggered HTTPS OTA check
    g_ota.stepRollbackGuard(now_ms, g_sync.hasVerifiedCloudSinceBoot());
    if (g_sync.consumeOtaCheckRequest()) {
        g_ota.requestImmediateCheck();
    }
    if (g_ota.isCheckDue(now_ms)) {
        g_ota.checkAndApply(g_cfg, now_ms, quiet, g_halos, pauseSyncBeforeOtaDownload, &g_sync);
    }

    if ((now_ms - g_last_frame_ms) >= 16) {
        g_last_frame_ms = now_ms;
        marble_tray::MultiPeerHaloView peer_view{};
        g_sync.buildHaloView(now_ms, local_phase, peer_view);
        g_halos.renderMultiPeerPresence(
            g_cfg,
            cur_mask,
            peer_view,
            quiet,
            g_sync.isCloudOfflineLong(now_ms),
            now_ms
        );
    }
    delay(2);
}
