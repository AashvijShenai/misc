#include "ota_updater.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "ca_bundle.h"
#include "crypto.h"

#if defined(ARDUINO)
#include <Arduino.h>
#include <HTTPClient.h>
#include <Update.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <esp_ota_ops.h>
#include <mbedtls/md.h>
#endif

namespace marble_tray {

namespace {

constexpr time_t MIN_VALID_UTC_EPOCH = 1700000000;

bool extractJsonString(const char* json, const char* key, char* out, size_t out_cap) {
    if (!json || !key || !out || out_cap < 2) return false;
    char pattern[48];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p += strlen(pattern);
    while (*p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) ++p;
    if (*p != ':') return false;
    ++p;
    while (*p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) ++p;
    if (*p != '"') return false;
    ++p;

    size_t n = 0;
    while (*p && *p != '"') {
        if (*p == '\\' && *(p + 1) != '\0') {
            ++p; // Unescape simple JSON escapes (e.g. \/)
        }
        if (n + 1 >= out_cap) return false;
        out[n++] = *p++;
    }
    if (*p != '"') return false;
    out[n] = '\0';
    return n > 0;
}

bool extractJsonUint32(const char* json, const char* key, uint32_t& out_val) {
    if (!json || !key) return false;
    char pattern[48];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p += strlen(pattern);
    while (*p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) ++p;
    if (*p != ':') return false;
    ++p;
    while (*p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) ++p;
    if (!isdigit(static_cast<unsigned char>(*p))) return false;
    char* endp = nullptr;
    unsigned long v = strtoul(p, &endp, 10);
    if (endp == p) return false;
    out_val = static_cast<uint32_t>(v);
    return true;
}

bool extractJsonBool(const char* json, const char* key, bool& out_val) {
    if (!json || !key) return false;
    char pattern[48];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p += strlen(pattern);
    while (*p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) ++p;
    if (*p != ':') return false;
    ++p;
    while (*p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) ++p;
    if (strncmp(p, "true", 4) == 0) {
        out_val = true;
        return true;
    }
    if (strncmp(p, "false", 5) == 0) {
        out_val = false;
        return true;
    }
    return false;
}

} // namespace

bool parseSemver(const char* ver, int& major, int& minor, int& patch) {
    if (!ver || ver[0] == '\0') return false;
    if (ver[0] == 'v' || ver[0] == 'V') ++ver;
    int a = 0, b = 0, c = 0;
    char trailing = '\0';
    int n = sscanf(ver, "%d.%d.%d%c", &a, &b, &c, &trailing);
    if (n != 3 || a < 0 || b < 0 || c < 0) return false;
    major = a;
    minor = b;
    patch = c;
    return true;
}

int compareSemver(const char* a, const char* b) {
    int a1, a2, a3, b1, b2, b3;
    if (!parseSemver(a, a1, a2, a3) || !parseSemver(b, b1, b2, b3)) return 0;
    if (a1 != b1) return (a1 > b1) ? 1 : -1;
    if (a2 != b2) return (a2 > b2) ? 1 : -1;
    if (a3 != b3) return (a3 > b3) ? 1 : -1;
    return 0;
}

bool isValidHex64(const char* hex) {
    if (!hex || strlen(hex) != 64) return false;
    for (int i = 0; i < 64; ++i) {
        if (!isxdigit(static_cast<unsigned char>(hex[i]))) return false;
    }
    return true;
}

bool constantTimeHexEquals64(const char a[65], const char b[65]) {
    uint8_t diff = 0;
    for (int i = 0; i < 64; ++i) {
        char ca = static_cast<char>(tolower(static_cast<unsigned char>(a[i])));
        char cb = static_cast<char>(tolower(static_cast<unsigned char>(b[i])));
        diff |= static_cast<uint8_t>(ca ^ cb);
    }
    return diff == 0;
}

bool parseOtaManifestJson(const char* json, OtaManifest& out) {
    out = OtaManifest{};
    if (!json || json[0] == '\0') return false;

    if (!extractJsonString(json, "version", out.version, sizeof(out.version))) return false;
    int ma, mi, pa;
    if (!parseSemver(out.version, ma, mi, pa)) return false;

    if (!extractJsonString(json, "url", out.url, sizeof(out.url))) {
        if (!extractJsonString(json, "path", out.url, sizeof(out.url))) return false;
    }

    if (!extractJsonString(json, "sha256", out.sha256, sizeof(out.sha256))) return false;
    if (!isValidHex64(out.sha256)) return false;
    for (int i = 0; i < 64; ++i) {
        out.sha256[i] = static_cast<char>(tolower(static_cast<unsigned char>(out.sha256[i])));
    }

    uint32_t sz = 0;
    if (!extractJsonUint32(json, "size", sz)) return false;
    if (sz < 4096 || sz > OtaUpdater::MAX_APP_BIN_SIZE) return false;
    out.size = sz;

    bool force_flag = false;
    if (extractJsonBool(json, "force", force_flag)) {
        out.force = force_flag;
    }
    return true;
}

bool resolveAndValidateOtaUrl(
    const char* allowed_host,
    const char* raw_url,
    char* out_full_url,
    size_t out_cap
) {
    if (!allowed_host || allowed_host[0] == '\0' || !raw_url || raw_url[0] == '\0' || !out_full_url || out_cap < 16) {
        return false;
    }
    // Reject whitespace or control chars
    for (size_t i = 0; raw_url[i] != '\0'; ++i) {
        if (static_cast<unsigned char>(raw_url[i]) <= 0x20) return false;
    }

    // Relative path on the paired Cloudflare host (recommended)
    if (raw_url[0] == '/' && raw_url[1] != '/') {
        int n = snprintf(out_full_url, out_cap, "https://%s%s", allowed_host, raw_url);
        return n > 0 && static_cast<size_t>(n) < out_cap;
    }

    // Full HTTPS URL — MUST strictly match `allowed_host` (no plaintext HTTP, no cross-host SSRF!)
    if (strncmp(raw_url, "https://", 8) != 0) return false;
    const char* host_start = raw_url + 8;
    const char* slash = strchr(host_start, '/');
    if (!slash) return false;
    size_t host_len = static_cast<size_t>(slash - host_start);
    if (host_len != strlen(allowed_host)) return false;
    for (size_t i = 0; i < host_len; ++i) {
        if (tolower(static_cast<unsigned char>(host_start[i])) !=
            tolower(static_cast<unsigned char>(allowed_host[i]))) {
            return false;
        }
    }
    int n = snprintf(out_full_url, out_cap, "%s", raw_url);
    return n > 0 && static_cast<size_t>(n) < out_cap;
}

bool shouldApplyOtaManifest(const char* current_fw, const OtaManifest& m) {
    int cmp = compareSemver(m.version, current_fw);
    if (cmp > 0) return true;
    if (cmp != 0 && m.force) return true; // Explicit owner rollback / pin when `force: true`
    return false;
}

void OtaUpdater::begin(uint32_t sync_start_ms) {
    sync_start_ms_ = sync_start_ms;
    next_check_ms_ = sync_start_ms + INITIAL_CHECK_DELAY_MS;
    immediate_pending_ = false;
    rollback_settled_ = false;
    pending_verify_ = false;

#if defined(ARDUINO)
    const esp_partition_t* running = esp_ota_get_running_partition();
    esp_ota_img_states_t ota_state = ESP_OTA_IMG_UNDEFINED;
    if (running && esp_ota_get_state_partition(running, &ota_state) == ESP_OK) {
        pending_verify_ = (ota_state == ESP_OTA_IMG_PENDING_VERIFY);
        if (pending_verify_) {
            Serial.printf("[OTA] Running unverified firmware %s (rollback guard armed: %us)\n",
                          FW_VERSION, static_cast<unsigned>(ROLLBACK_WATCHDOG_MS / 1000u));
        }
    }
#endif
}

void OtaUpdater::stepRollbackGuard(uint32_t now_ms, bool cloud_verified) {
    if (!pending_verify_ || rollback_settled_) return;

#if defined(ARDUINO)
    if (cloud_verified) {
        esp_err_t err = esp_ota_mark_app_valid_cancel_rollback();
        rollback_settled_ = true;
        pending_verify_ = false;
        Serial.printf("[OTA] Cloud health verified -> Firmware %s committed permanently (err=%d)\n",
                      FW_VERSION, static_cast<int>(err));
        return;
    }

    if ((now_ms - sync_start_ms_) >= ROLLBACK_WATCHDOG_MS) {
        Serial.println("[OTA] Cloud health check timed out after 180s -> Rolling back to previous firmware!");
        Serial.flush();
        esp_ota_mark_app_invalid_rollback_and_reboot();
    }
#else
    (void)now_ms;
    if (cloud_verified) {
        rollback_settled_ = true;
        pending_verify_ = false;
    }
#endif
}

void OtaUpdater::requestImmediateCheck() {
    immediate_pending_ = true;
}

bool OtaUpdater::isCheckDue(uint32_t now_ms) const {
    if (immediate_pending_) return true;
    return static_cast<int32_t>(now_ms - next_check_ms_) >= 0;
}

OtaCheckOutcome OtaUpdater::checkAndApply(
    const TrayConfig& cfg,
    uint32_t now_ms,
    bool in_quiet_hours,
    HaloEngine& halos,
    void (*before_download_cb)(void* ctx),
    void* cb_ctx
) {
    if (!isCheckDue(now_ms)) return OtaCheckOutcome::NOT_DUE;

    // Pick first enabled peer to source the paired relay host + edge gate credentials
    int primary_peer = -1;
    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        if (cfg.peers[p].enabled && cfg.peers[p].worker_host[0] != '\0') {
            primary_peer = static_cast<int>(p);
            break;
        }
    }
    if (primary_peer < 0) {
        immediate_pending_ = false;
        next_check_ms_ = now_ms + POLL_INTERVAL_MS;
        return OtaCheckOutcome::UP_TO_DATE;
    }

#if defined(ARDUINO)
    if (WiFi.status() != WL_CONNECTED) return OtaCheckOutcome::NOT_DUE;
    time_t now_t = time(nullptr);
    if (now_t < MIN_VALID_UTC_EPOCH) return OtaCheckOutcome::NOT_DUE;
    uint32_t now_utc = static_cast<uint32_t>(now_t);

    immediate_pending_ = false;

    const PeerProfile& prof = cfg.peers[primary_peer];
    uint8_t k_dummy[32];
    char room_hex[33];
    if (!derivePairSubkeys(prof.master_key, k_dummy, room_hex)) {
        next_check_ms_ = now_ms + POLL_INTERVAL_MS;
        return OtaCheckOutcome::INVALID_PAYLOAD;
    }
    memset(k_dummy, 0, sizeof(k_dummy));

    char sig_hex[65];
    if (!computeEdgeGateSignature(prof.gate_key, room_hex, prof.role, now_utc, sig_hex)) {
        next_check_ms_ = now_ms + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    char manifest_url[220];
    snprintf(
        manifest_url, sizeof(manifest_url),
        "https://%s/v2/ota/manifest?room=%s&role=%c&fw=%s",
        prof.worker_host, room_hex, prof.role, FW_VERSION
    );

    // 1. Pause active WebSocket TLS buffers BEFORE opening manifest HTTPS so 320 KB RAM ESP32-C3
    // never holds two simultaneous mbedTLS sessions (manifest only runs at t=45s, every 6h, or on 0x13).
    if (before_download_cb) {
        before_download_cb(cb_ctx);
        delay(50);
    }

    Serial.printf("[OTA] Checking manifest (%s, heap=%u)\n",
                  prof.worker_host, static_cast<unsigned>(ESP.getFreeHeap()));

    // Refresh timestamp & HMAC after closing WSS
    now_utc = static_cast<uint32_t>(time(nullptr));
    if (!computeEdgeGateSignature(prof.gate_key, room_hex, prof.role, now_utc, sig_hex)) {
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    String body;
    int http_code = -1;
    {
        WiFiClientSecure client;
        client.setCACert(CLOUDFLARE_CA_BUNDLE_PEM);
        client.setTimeout(8);

        HTTPClient http;
        http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
        if (!http.begin(client, manifest_url)) {
            next_check_ms_ = millis() + ERROR_RETRY_MS;
            return OtaCheckOutcome::TRANSIENT_ERR;
        }
        http.addHeader("X-Tray-Timestamp", String(now_utc));
        http.addHeader("X-Tray-Auth", sig_hex);
        http.addHeader("X-Tray-FW", FW_VERSION);
        http.addHeader("X-Tray-RSSI", String(WiFi.RSSI()));
        http_code = http.GET();
        if (http_code == 200) {
            body = http.getString();
        }
        http.end();
    }

    Serial.printf("[OTA] Manifest HTTP %d (heap=%u)\n",
                  http_code, static_cast<unsigned>(ESP.getFreeHeap()));

    // 204 (No update) or 404 (OTA endpoint not yet built on server) -> cleanly wait 6 hours
    if (http_code == 204 || http_code == 404) {
        next_check_ms_ = millis() + POLL_INTERVAL_MS;
        return OtaCheckOutcome::UP_TO_DATE;
    }
    if (http_code != 200) {
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    OtaManifest manifest;
    if (!parseOtaManifestJson(body.c_str(), manifest)) {
        Serial.println("[OTA] Rejected malformed manifest JSON");
        next_check_ms_ = millis() + POLL_INTERVAL_MS;
        return OtaCheckOutcome::INVALID_PAYLOAD;
    }

    if (!shouldApplyOtaManifest(FW_VERSION, manifest)) {
        next_check_ms_ = millis() + POLL_INTERVAL_MS;
        return OtaCheckOutcome::UP_TO_DATE;
    }

    char dl_url[256];
    if (!resolveAndValidateOtaUrl(prof.worker_host, manifest.url, dl_url, sizeof(dl_url))) {
        Serial.println("[OTA] Rejected unsafe/cross-host OTA URL");
        next_check_ms_ = millis() + POLL_INTERVAL_MS;
        return OtaCheckOutcome::INVALID_PAYLOAD;
    }

    Serial.printf("[OTA] Update available: %s -> %s (%u bytes). Downloading...\n",
                  FW_VERSION, manifest.version, static_cast<unsigned>(manifest.size));

    // 2. Stream ~1.1 MB app binary (WSS sockets are already paused above)
    halos.renderOtaProgress(5, in_quiet_hours);

    // Refresh timestamp & HMAC for download request
    now_utc = static_cast<uint32_t>(time(nullptr));
    computeEdgeGateSignature(prof.gate_key, room_hex, prof.role, now_utc, sig_hex);

    WiFiClientSecure dl_client;
    dl_client.setCACert(CLOUDFLARE_CA_BUNDLE_PEM);
    dl_client.setTimeout(15);

    HTTPClient dl_http;
    dl_http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
    if (!dl_http.begin(dl_client, dl_url)) {
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }
    dl_http.addHeader("X-Tray-Timestamp", String(now_utc));
    dl_http.addHeader("X-Tray-Auth", sig_hex);
    dl_http.addHeader("X-Tray-FW", FW_VERSION);

    int dl_code = dl_http.GET();
    if (dl_code != 200) {
        Serial.printf("[OTA] Download failed: HTTP %d\n", dl_code);
        dl_http.end();
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    int content_len = dl_http.getSize();
    if (content_len > 0 && static_cast<uint32_t>(content_len) != manifest.size) {
        Serial.printf("[OTA] Content-Length mismatch (%d != %u)\n", content_len, static_cast<unsigned>(manifest.size));
        dl_http.end();
        next_check_ms_ = millis() + POLL_INTERVAL_MS;
        return OtaCheckOutcome::INVALID_PAYLOAD;
    }

    if (!Update.begin(manifest.size, U_FLASH)) {
        Serial.println("[OTA] Update.begin() failed (insufficient OTA partition space)");
        dl_http.end();
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    WiFiClient* stream = dl_http.getStreamPtr();
    const mbedtls_md_info_t* md_info = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    mbedtls_md_context_t md_ctx;
    mbedtls_md_init(&md_ctx);
    if (!md_info || mbedtls_md_setup(&md_ctx, md_info, 0) != 0 || mbedtls_md_starts(&md_ctx) != 0) {
        mbedtls_md_free(&md_ctx);
        Update.abort();
        dl_http.end();
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    uint8_t buf[1024];
    uint32_t written = 0;
    uint8_t last_pct = 5;
    uint32_t last_rx_ms = millis();
    bool ok = true;

    while (written < manifest.size) {
        size_t avail = stream->available();
        if (avail == 0) {
            if (!dl_http.connected()) {
                delay(5);
                if (stream->available() == 0) {
                    ok = false;
                    break;
                }
                continue;
            }
            if ((millis() - last_rx_ms) > 12000) {
                ok = false;
                break;
            }
            delay(2);
            continue;
        }
        size_t to_read = (avail > sizeof(buf)) ? sizeof(buf) : avail;
        if (written + to_read > manifest.size) {
            to_read = manifest.size - written;
        }
        int got = stream->readBytes(buf, to_read);
        if (got <= 0) {
            ok = false;
            break;
        }
        last_rx_ms = millis();

        if (Update.write(buf, static_cast<size_t>(got)) != static_cast<size_t>(got)) {
            ok = false;
            break;
        }
        mbedtls_md_update(&md_ctx, buf, static_cast<size_t>(got));
        written += static_cast<uint32_t>(got);

        uint8_t pct = static_cast<uint8_t>((written * 100ULL) / manifest.size);
        if (pct >= last_pct + 5 || pct == 100) {
            last_pct = pct;
            halos.renderOtaProgress(pct, in_quiet_hours);
        }
    }

    uint8_t digest[32];
    mbedtls_md_finish(&md_ctx, digest);
    mbedtls_md_free(&md_ctx);
    dl_http.end();

    if (!ok || written != manifest.size) {
        Serial.printf("[OTA] Stream aborted at %u/%u bytes\n",
                      static_cast<unsigned>(written), static_cast<unsigned>(manifest.size));
        Update.abort();
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    char calc_hex[65];
    for (int i = 0; i < 32; ++i) {
        snprintf(&calc_hex[i * 2], 3, "%02x", digest[i]);
    }
    calc_hex[64] = '\0';

    if (!constantTimeHexEquals64(calc_hex, manifest.sha256)) {
        Serial.printf("[OTA] SHA-256 MISMATCH! expected=%s got=%s -> Aborting!\n",
                      manifest.sha256, calc_hex);
        Update.abort();
        next_check_ms_ = millis() + POLL_INTERVAL_MS;
        return OtaCheckOutcome::INVALID_PAYLOAD;
    }

    if (!Update.end(true)) {
        Serial.println("[OTA] Update.end(true) failed");
        Update.abort();
        next_check_ms_ = millis() + ERROR_RETRY_MS;
        return OtaCheckOutcome::TRANSIENT_ERR;
    }

    Serial.printf("[OTA] Verified %s (SHA-256 OK). Rebooting into new partition...\n", manifest.version);
    Serial.flush();
    delay(200);
    ESP.restart();
    return OtaCheckOutcome::APPLIED_REBOOT;
#else
    (void)in_quiet_hours;
    (void)halos;
    (void)before_download_cb;
    (void)cb_ctx;
    immediate_pending_ = false;
    next_check_ms_ = now_ms + POLL_INTERVAL_MS;
    return OtaCheckOutcome::UP_TO_DATE;
#endif
}

} // namespace marble_tray
