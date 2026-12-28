#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string>

#include "config_types.h"
#include "halos.h"

namespace marble_tray {

struct OtaManifest {
    char     version[24] = {};   // e.g. "4.2.0"
    char     url[200]    = {};   // Relative path ("/v2/ota/download?ver=4.2.0") or same-host https:// URL
    char     sha256[65]  = {};   // 64 lowercase hex chars
    uint32_t size        = 0;    // Expected app .bin byte length (1..1,900,000)
    bool     force       = false; // Allow intentional downgrade / re-flash if true
};

enum class OtaCheckOutcome : uint8_t {
    NOT_DUE         = 0,
    UP_TO_DATE      = 1, // Server returned 204/404 or same/older version
    TRANSIENT_ERR   = 2, // Wi-Fi/TLS/HTTP error -> retry after backoff
    INVALID_PAYLOAD = 3, // Malformed JSON, unsafe URL, bad size, or SHA-256 mismatch
    APPLIED_REBOOT  = 4, // Flashed and verified -> rebooting into new partition
};

// Pure helpers (unit-tested natively on host and compiled on ESP32-C3)
bool parseSemver(const char* ver, int& major, int& minor, int& patch);
int  compareSemver(const char* a, const char* b);
bool isValidHex64(const char* hex);
bool parseOtaManifestJson(const char* json, OtaManifest& out);
bool resolveAndValidateOtaUrl(
    const char* allowed_host,
    const char* raw_url,
    char* out_full_url,
    size_t out_cap
);
bool shouldApplyOtaManifest(const char* current_fw, const OtaManifest& m);
bool constantTimeHexEquals64(const char a[65], const char b[65]);

class OtaUpdater {
public:
    static constexpr uint32_t INITIAL_CHECK_DELAY_MS    = 45000;            // 45s after DAILY_SYNC starts
    static constexpr uint32_t POLL_INTERVAL_MS          = 6UL * 3600000UL;  // Every 6 hours
    static constexpr uint32_t ERROR_RETRY_MS            = 15UL * 60000UL;   // 15m retry on transient failure
    static constexpr uint32_t ROLLBACK_WATCHDOG_MS      = 180000;           // 3m to prove Wi-Fi + Relay health
    static constexpr uint32_t MAX_APP_BIN_SIZE          = 1900000;          // Fits min_spiffs.csv 1.9 MB OTA slot

    void begin(uint32_t sync_start_ms);

    // Anti-brick bootloader rollback verification (ESP-IDF CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y):
    //   - Once cloud_verified == true, permanently marks running OTA partition valid.
    //   - If still PENDING_VERIFY after ROLLBACK_WATCHDOG_MS (180s), rolls back and reboots automatically!
    void stepRollbackGuard(uint32_t now_ms, bool cloud_verified);

    // Schedule an immediate check (e.g. triggered by MUX_OP_OTA_CHECK 0x13 from dashboard)
    void requestImmediateCheck();

    bool isCheckDue(uint32_t now_ms) const;

    // Fetch manifest; if an update applies, invoke `before_download_cb` (to close WSS & free TLS heap),
    // stream .bin over pinned TLS, verify SHA-256, render cyan progress arc, and reboot on success.
    OtaCheckOutcome checkAndApply(
        const TrayConfig& cfg,
        uint32_t now_ms,
        bool in_quiet_hours,
        HaloEngine& halos,
        void (*before_download_cb)(void* ctx),
        void* cb_ctx
    );

    bool isPendingVerify() const { return pending_verify_; }

private:
    uint32_t sync_start_ms_     = 0;
    uint32_t next_check_ms_     = 0;
    bool     immediate_pending_ = false;
    bool     pending_verify_    = false;
    bool     rollback_settled_  = false;
};

} // namespace marble_tray
