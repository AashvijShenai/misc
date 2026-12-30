#include "sync_client.h"

#include <stdio.h>
#include <string.h>
#include <time.h>
#include "ca_bundle.h"

#if defined(ARDUINO)
#include <Arduino.h>
#include <HTTPClient.h>
#include <WebSocketsClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>

namespace {
WebSocketsClient g_mux_ws[marble_tray::MAX_POOLED_MUX_SOCKETS];
marble_tray::CloudSyncClient* g_sync_instance = nullptr;
} // namespace
#endif

namespace marble_tray {

namespace {
static constexpr uint32_t WIFI_RETRY_MS         = 12000;
static constexpr uint32_t NAT_PING_INTERVAL_MS  = 45000;
static constexpr uint32_t PONG_TIMEOUT_MS       = 110000; // > 2 missed 45s pings => force reconnect
static constexpr uint32_t HANDSHAKE_TIMEOUT_MS  = 14000;
static constexpr uint32_t STATE_REFRESH_MS      = 60000;
static constexpr uint32_t HTTP_FALLBACK_POLL_MS = 12000;
static constexpr uint32_t OFFLINE_NOTICE_AFTER  = 90000;
static constexpr time_t   MIN_VALID_UTC_EPOCH   = 1700000000;
} // namespace

bool CloudSyncClient::begin(const TrayConfig& cfg, ConfigStore& store) {
    cfg_ = &cfg;
    store_ = &store;
    boot_epoch_ = store.nextBootEpoch(0);
    epoch_ntp_upgraded_ = false;
    cloud_verified_since_boot_ = false;
    connect_bloom_pending_ = false;
    ota_check_requested_ = false;

    for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
        pool_[m] = MuxSocketSlot{};
    }

    bool any_ok = false;
    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        rt_[p] = PeerRuntime{};
        const PeerProfile& prof = cfg.peers[p];
        if (!prof.enabled || prof.worker_host[0] == '\0') continue;

        if (!derivePairSubkeysEx(prof.master_key, rt_[p].k_e2ee, rt_[p].room_raw, rt_[p].room_hex)) {
            continue;
        }
        rt_[p].active = true;
        rt_[p].peer_role = (prof.role == 'A') ? 'B' : 'A';
        any_ok = true;

        // Assign to an existing `/v2/mux` socket sharing the same `worker_host`, or claim a free pool slot!
        uint8_t assigned = 0xFF;
        for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
            if (pool_[m].in_use && strcmp(pool_[m].worker_host, prof.worker_host) == 0) {
                assigned = m;
                break;
            }
        }
        if (assigned == 0xFF) {
            for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
                if (!pool_[m].in_use) {
                    pool_[m].in_use = true;
                    snprintf(pool_[m].worker_host, sizeof(pool_[m].worker_host), "%s", prof.worker_host);
                    pool_[m].primary_peer_idx = p;
                    assigned = m;
                    break;
                }
            }
        }
        rt_[p].pool_idx = assigned; // 0..1 -> real-time /v2/mux WSS; 0xFF -> HTTPS REST fallback if >2 distinct hosts
    }

#if defined(ARDUINO)
    g_sync_instance = this;
    WiFi.persistent(false);
    WiFi.mode(WIFI_STA);
    WiFi.setSleep(false);
    WiFi.setAutoReconnect(true);
#if !defined(TRAY_TARGET_ESP32DEV)
    WiFi.setTxPower(WIFI_POWER_8_5dBm);
#endif
#endif
    return any_ok;
}

int CloudSyncClient::findPeerByRoomRaw(const uint8_t room_raw[16]) const {
    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        if (rt_[p].active && memcmp(rt_[p].room_raw, room_raw, 16) == 0) {
            return static_cast<int>(p);
        }
    }
    return -1;
}

int CloudSyncClient::currentLocalHour() const {
    time_t now = time(nullptr);
    if (now < MIN_VALID_UTC_EPOCH) return -1;
    struct tm tm_local;
    localtime_r(&now, &tm_local);
    return tm_local.tm_hour;
}

bool CloudSyncClient::isPeerOnline(uint8_t peer_idx) const {
    return (peer_idx < MAX_PEERS_CAPACITY && rt_[peer_idx].active) ? rt_[peer_idx].peer_online : false;
}

uint8_t CloudSyncClient::peerRemoteMask(uint8_t peer_idx) const {
    return (peer_idx < MAX_PEERS_CAPACITY && rt_[peer_idx].active) ? rt_[peer_idx].remote_slot_mask : 0;
}

bool CloudSyncClient::isCloudOfflineLong(uint32_t now_ms) const {
    for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
        if (pool_[m].in_use && pool_[m].connected) return false;
    }
    return static_cast<int32_t>(now_ms - last_cloud_ok_ms_) >= static_cast<int32_t>(OFFLINE_NOTICE_AFTER);
}

bool CloudSyncClient::consumeConnectBloomEvent() {
    if (!connect_bloom_pending_) return false;
    connect_bloom_pending_ = false;
    return true;
}

bool CloudSyncClient::consumeOtaCheckRequest() {
    if (!ota_check_requested_) return false;
    ota_check_requested_ = false;
    return true;
}

void CloudSyncClient::pauseSocketsForOta() {
    for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
        if (!pool_[m].in_use) continue;
#if defined(ARDUINO)
        g_mux_ws[m].setReconnectInterval(600000);
        g_mux_ws[m].disconnect();
#endif
        pool_[m].connected = false;
        pool_[m].connecting = false;
        pool_[m].extra_rooms_subscribed = false;
        pool_[m].last_attempt_ms = 0;
        pool_[m].backoff_ms = 2000;
    }
}

void CloudSyncClient::buildHaloView(uint32_t now_ms, uint8_t local_phase_q8, MultiPeerHaloView& out_view) const {
    memset(&out_view, 0, sizeof(out_view));
    if (!cfg_) return;

    uint32_t rest_limit_sec = static_cast<uint32_t>(cfg_->auto_rest_minutes) * 60u;

    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        if (!rt_[p].active) continue;
        bool expired = false;
        if (cfg_->auto_rest_minutes > 0 && rt_[p].has_remote_state) {
            uint32_t age_sec = (now_ms >= rt_[p].remote_rx_ms) ? ((now_ms - rt_[p].remote_rx_ms) / 1000u) : 0;
            expired = (age_sec > rest_limit_sec);
        }
        out_view.active_slot_mask[p] = expired ? 0 : rt_[p].remote_slot_mask;
        if (rt_[p].remote_ping_until_ms != 0 && static_cast<int32_t>(rt_[p].remote_ping_until_ms - now_ms) > 0) {
            out_view.ping_active[p] = true;
            out_view.ping_is_hug[p] = rt_[p].remote_ping_is_hug;
            out_view.ping_elapsed_ms[p] = (static_cast<int32_t>(now_ms - rt_[p].remote_ping_start_ms) > 0)
                ? (now_ms - rt_[p].remote_ping_start_ms)
                : 0u;
        } else {
            out_view.ping_active[p] = false;
            out_view.ping_is_hug[p] = false;
            out_view.ping_elapsed_ms[p] = 0;
        }

        if (cfg_->peers[p].role == 'A') {
            out_view.synced_phase_q8[p] = local_phase_q8;
        } else {
            out_view.synced_phase_q8[p] = static_cast<uint8_t>(
                (static_cast<int>(local_phase_q8) + rt_[p].phase_offset_q8) & 0xFF
            );
        }
    }
}

bool CloudSyncClient::ingestPeerDirectFrame(
    uint8_t peer_idx,
    const uint8_t* data,
    size_t len,
    uint32_t now_ms,
    uint8_t local_phase_q8
) {
    if (peer_idx >= MAX_PEERS_CAPACITY || !rt_[peer_idx].active || !data || len == 0) {
        return false;
    }
    PeerRuntime& pr = rt_[peer_idx];

    if (data[0] == FRAME_TYPE_PEER_PRESENCE && len == 3) {
        if (data[1] == static_cast<uint8_t>(pr.peer_role)) {
            pr.peer_online = (data[2] == 0x01);
            return true;
        }
        return false;
    }

    if (data[0] == FRAME_TYPE_ENCRYPTED_STATE && len == ENCRYPTED_STATE_FRAME_LEN) {
        PlainTrayState pt{};
        if (!decryptStateFrame(pr.k_e2ee, pr.room_hex, pr.peer_role, data, len, pr.replay, pt)) {
            return false;
        }
        pr.remote_slot_mask = static_cast<uint8_t>(pt.slot_mask & ALL_SLOTS_MASK);
        uint8_t rx_ping = static_cast<uint8_t>((pt.slot_mask >> 3) & 0x07u);
        bool rx_hug = (pt.slot_mask & 0x40u) != 0;
        if (!pr.has_remote_ping) {
            // Baseline gesture counter on first frame after boot so historical snapshots never false-trigger
            pr.last_remote_ping = rx_ping;
            pr.has_remote_ping = true;
        } else if (rx_ping != pr.last_remote_ping) {
            pr.last_remote_ping = rx_ping;
            if (rx_ping != 0) {
                pr.remote_ping_is_hug   = rx_hug;
                pr.remote_ping_start_ms = now_ms;
                pr.remote_ping_until_ms = now_ms + (rx_hug ? REMOTE_HUG_DURATION_MS : REMOTE_PING_DURATION_MS);
            }
        }
        pr.remote_rx_ms = now_ms;
        pr.has_remote_state = true;
        last_cloud_ok_ms_ = now_ms;
        pr.phase_offset_q8 = static_cast<int16_t>(pt.heartbeat_phase_q8) - static_cast<int16_t>(local_phase_q8);
        return true;
    }

    return false;
}

bool CloudSyncClient::ingestMuxBinaryFrame(
    const uint8_t* data,
    size_t len,
    uint32_t now_ms,
    uint8_t local_phase_q8
) {
    if (!data || len < 1) return false;

    // 0. Server-pushed immediate OTA manifest check (`[0x13]` broadcast or `[0x13 | room_raw(16)]` targeted)
    if (data[0] == MUX_OP_OTA_CHECK) {
        if (len == 1) {
            ota_check_requested_ = true;
            return true;
        }
        if (len == 17 && findPeerByRoomRaw(&data[1]) >= 0) {
            ota_check_requested_ = true;
            return true;
        }
        return false;
    }

    if (len < 19) return false;

    // 1. `/v2/mux` Routed Encrypted State Envelope (`0x11 | room_raw(16) | encrypted_frame(44)` = 61B)
    if (data[0] == MUX_OP_STATE && len == MUX_STATE_FRAME_LEN) {
        int p = findPeerByRoomRaw(&data[1]);
        if (p < 0) return false;
        return ingestPeerDirectFrame(static_cast<uint8_t>(p), &data[17], ENCRYPTED_STATE_FRAME_LEN, now_ms, local_phase_q8);
    }

    // 2. `/v2/mux` Routed Peer Presence Envelope (`0x12 | room_raw(16) | peer_role(1) | online(1)` = 19B)
    if (data[0] == MUX_OP_PRESENCE && len == MUX_PRESENCE_FRAME_LEN) {
        int p = findPeerByRoomRaw(&data[1]);
        if (p < 0) return false;
        uint8_t inner[3] = {FRAME_TYPE_PEER_PRESENCE, data[17], data[18]};
        return ingestPeerDirectFrame(static_cast<uint8_t>(p), inner, 3, now_ms, local_phase_q8);
    }

    return false;
}

void CloudSyncClient::stepWifi(uint32_t now_ms) {
#if defined(ARDUINO)
    if (WiFi.status() == WL_CONNECTED) {
        if (!ntp_started_) {
            configTzTime(cfg_->posix_tz, "time.cloudflare.com", "pool.ntp.org", "time.google.com");
            ntp_started_ = true;
        }
        return;
    }

    for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
        pool_[m].connected = false;
        pool_[m].connecting = false;
    }
    if (last_wifi_attempt_ms_ != 0 && (now_ms - last_wifi_attempt_ms_) < WIFI_RETRY_MS) {
        return;
    }
    last_wifi_attempt_ms_ = now_ms;

    bool has_second = (strlen(cfg_->wifi_ssid2) > 0);
    const char* ssid = (active_wifi_slot_ == 0 || !has_second) ? cfg_->wifi_ssid1 : cfg_->wifi_ssid2;
    const char* pass = (active_wifi_slot_ == 0 || !has_second) ? cfg_->wifi_pass1 : cfg_->wifi_pass2;
    if (has_second) active_wifi_slot_ ^= 1u;

    if (strlen(ssid) > 0) {
        WiFi.begin(ssid, pass);
#if !defined(TRAY_TARGET_ESP32DEV)
        WiFi.setTxPower(WIFI_POWER_8_5dBm);
#endif
    }
#else
    (void)now_ms;
#endif
}

void CloudSyncClient::openMuxSocket(uint8_t mux_idx, uint32_t now_ms, uint32_t now_utc) {
#if defined(ARDUINO)
    MuxSocketSlot& ms = pool_[mux_idx];
    uint8_t p0 = ms.primary_peer_idx;
    const PeerProfile& prof0 = cfg_->peers[p0];
    const PeerRuntime& pr0   = rt_[p0];

    char sig_hex[65];
    if (!computeEdgeGateSignature(prof0.gate_key, pr0.room_hex, prof0.role, now_utc, sig_hex)) {
        return;
    }

    char headers[340];
    snprintf(
        headers, sizeof(headers),
        "X-Tray-Mux-Room: %s\r\n"
        "X-Tray-Mux-Role: %c\r\n"
        "X-Tray-Timestamp: %u\r\n"
        "X-Tray-Auth: %s\r\n"
        "X-Tray-FW: %s\r\n"
        "X-Tray-RSSI: %d\r\n"
        "X-Tray-Uptime: %u",
        pr0.room_hex, prof0.role, static_cast<unsigned int>(now_utc), sig_hex,
        FW_VERSION, static_cast<int>(WiFi.RSSI()), static_cast<unsigned int>(now_ms / 1000u)
    );

    WebSocketsClient& ws = g_mux_ws[mux_idx];
    ws.setReconnectInterval(600000);
    ws.disconnect();
    ws.setExtraHeaders(headers);

    ws.onEvent([mux_idx](WStype_t type, uint8_t* payload, size_t length) {
        if (!g_sync_instance) return;
        uint32_t t_ms = millis();
        MuxSocketSlot& slot = g_sync_instance->pool_[mux_idx];

        switch (type) {
            case WStype_CONNECTED:
                g_mux_ws[mux_idx].setReconnectInterval(600000);
                slot.connected              = true;
                slot.connecting             = false;
                slot.extra_rooms_subscribed = false;
                slot.backoff_ms             = 2000;
                slot.fail_streak            = 0;
                slot.last_ping_ms           = t_ms;
                slot.last_rx_ms             = t_ms;
                g_sync_instance->last_cloud_ok_ms_ = t_ms;
                Serial.printf("[Sync] Mux[%u] connected (%s) heap=%u\n",
                              static_cast<unsigned>(mux_idx), slot.worker_host,
                              static_cast<unsigned>(ESP.getFreeHeap()));
                if (!g_sync_instance->cloud_verified_since_boot_) {
                    g_sync_instance->connect_bloom_pending_ = true;
                }
                g_sync_instance->cloud_verified_since_boot_ = true;
                for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
                    if (g_sync_instance->rt_[p].active && g_sync_instance->rt_[p].pool_idx == mux_idx) {
                        g_sync_instance->rt_[p].last_sent_wire_mask = 0xFF;
                        g_sync_instance->rt_[p].replay.onReconnect();
                    }
                }
                break;

            case WStype_DISCONNECTED:
                g_mux_ws[mux_idx].setReconnectInterval(600000);
                slot.connected              = false;
                slot.connecting             = false;
                slot.extra_rooms_subscribed = false;
                if (slot.fail_streak < 10) slot.fail_streak++;
                Serial.printf("[Sync] Mux[%u] disconnected (%.*s) streak=%u heap=%u\n",
                              static_cast<unsigned>(mux_idx),
                              static_cast<int>(payload ? length : 0),
                              payload ? reinterpret_cast<const char*>(payload) : "",
                              static_cast<unsigned>(slot.fail_streak),
                              static_cast<unsigned>(ESP.getFreeHeap()));
                break;

            case WStype_BIN: {
                slot.last_rx_ms = t_ms;
                uint8_t loc_ph = static_cast<uint8_t>(((t_ms % 4285u) * 256u) / 4285u);
                g_sync_instance->ingestMuxBinaryFrame(payload, length, t_ms, loc_ph);
                break;
            }

            case WStype_TEXT:
                slot.last_rx_ms = t_ms;
                if (length == 4 && memcmp(payload, "pong", 4) == 0) {
                    g_sync_instance->last_cloud_ok_ms_ = t_ms;
                }
                break;

            case WStype_PING:
            case WStype_PONG:
                slot.last_rx_ms = t_ms;
                g_sync_instance->last_cloud_ok_ms_ = t_ms;
                break;

            default:
                break;
        }
    });

    Serial.printf("[Sync] Mux[%u] connecting wss://%s/v2/mux (room=%.8s.. role=%c rssi=%d heap=%u)\n",
                  static_cast<unsigned>(mux_idx), ms.worker_host, pr0.room_hex, prof0.role,
                  static_cast<int>(WiFi.RSSI()), static_cast<unsigned>(ESP.getFreeHeap()));

    // WebSocketsClient::begin() resets _lastConnectionFail = 0 and loop() gates on
    // `(millis() - _lastConnectionFail) < _reconnectInterval`. Use 0ms for this single
    // connect attempt, execute loop() immediately, then restore 600s so the library
    // never auto-reconnects with a stale HMAC timestamp while our backoff owns retries.
    ms.connecting = true;
    ms.connected = false;
    ms.extra_rooms_subscribed = false;
    ws.setReconnectInterval(0);
    ws.beginSslWithCA(ms.worker_host, 443, "/v2/mux", CLOUDFLARE_CA_BUNDLE_PEM, "");
    ws.loop();
    ws.setReconnectInterval(600000);

    uint32_t post_ms = millis();
    ms.last_attempt_ms = (post_ms == 0u) ? 1u : post_ms;
    if (ms.backoff_ms < 30000) ms.backoff_ms *= 2;
#else
    (void)mux_idx; (void)now_ms; (void)now_utc;
#endif
}

void CloudSyncClient::sendMuxSubscriptions(uint8_t mux_idx, uint32_t now_utc) {
#if defined(ARDUINO)
    MuxSocketSlot& ms = pool_[mux_idx];
    WebSocketsClient& ws = g_mux_ws[mux_idx];
    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        if (!rt_[p].active || rt_[p].pool_idx != mux_idx || p == ms.primary_peer_idx) continue;
        const PeerProfile& prof = cfg_->peers[p];
        uint8_t sub[MUX_SUBSCRIBE_FRAME_LEN];
        if (buildMuxSubscribeFrame(prof.gate_key, rt_[p].room_raw, rt_[p].room_hex, prof.role, now_utc, sub)) {
            ws.sendBIN(sub, sizeof(sub));
        }
    }
    ms.extra_rooms_subscribed = true;
#else
    (void)mux_idx; (void)now_utc;
#endif
}

void CloudSyncClient::sendPeerMuxState(
    uint8_t peer_idx,
    uint32_t now_ms,
    uint32_t now_utc,
    uint8_t wire_mask,
    bool quiet,
    uint8_t local_phase_q8
) {
#if defined(ARDUINO)
    PeerRuntime& pr = rt_[peer_idx];
    const PeerProfile& prof = cfg_->peers[peer_idx];
    if (pr.pool_idx >= MAX_POOLED_MUX_SOCKETS || !pool_[pr.pool_idx].connected) return;

    PlainTrayState st{
        static_cast<uint8_t>((wire_mask & 0x7Fu) | (quiet ? 0x80u : 0x00u)),
        local_phase_q8,
        now_utc
    };
    uint8_t inner[ENCRYPTED_STATE_FRAME_LEN];
    ++pr.tx_seq;
    if (!encryptStateFrame(pr.k_e2ee, pr.room_hex, prof.role, boot_epoch_, pr.tx_seq, st, inner)) {
        return;
    }

    uint8_t mux_pkt[MUX_STATE_FRAME_LEN];
    wrapMuxStateEnvelope(pr.room_raw, inner, mux_pkt);
    if (g_mux_ws[pr.pool_idx].sendBIN(mux_pkt, sizeof(mux_pkt))) {
        pr.last_sent_wire_mask = wire_mask;
        pr.last_state_tx_ms = now_ms;
        last_cloud_ok_ms_ = now_ms;
    }
#else
    (void)peer_idx; (void)now_ms; (void)now_utc; (void)wire_mask; (void)quiet; (void)local_phase_q8;
#endif
}

void CloudSyncClient::stepPeerHttpFallback(
    uint8_t peer_idx,
    uint32_t now_ms,
    uint32_t now_utc,
    uint8_t wire_mask,
    bool quiet,
    uint8_t local_phase_q8
) {
#if defined(ARDUINO)
    PeerRuntime& pr = rt_[peer_idx];
    const PeerProfile& prof = cfg_->peers[peer_idx];

    char sig_hex[65];
    if (!computeEdgeGateSignature(prof.gate_key, pr.room_hex, prof.role, now_utc, sig_hex)) return;

    WiFiClientSecure client;
    client.setCACert(CLOUDFLARE_CA_BUNDLE_PEM);
    client.setTimeout(5);

    char url[140];
    snprintf(url, sizeof(url), "https://%s/v1/room/%s?role=%c", prof.worker_host, pr.room_hex, prof.role);

    if (wire_mask != pr.last_sent_wire_mask) {
        PlainTrayState st{
            static_cast<uint8_t>((wire_mask & 0x7Fu) | (quiet ? 0x80u : 0x00u)),
            local_phase_q8,
            now_utc
        };
        uint8_t inner[ENCRYPTED_STATE_FRAME_LEN];
        ++pr.tx_seq;
        if (encryptStateFrame(pr.k_e2ee, pr.room_hex, prof.role, boot_epoch_, pr.tx_seq, st, inner)) {
            HTTPClient http;
            if (http.begin(client, url)) {
                http.addHeader("X-Tray-Timestamp", String(now_utc));
                http.addHeader("X-Tray-Auth", sig_hex);
                http.addHeader("Content-Type", "application/octet-stream");
                int code = http.PUT(inner, sizeof(inner));
                if (code == 204 || code == 200) {
                    pr.last_sent_wire_mask = wire_mask;
                    pr.last_state_tx_ms = now_ms;
                    last_cloud_ok_ms_ = now_ms;
                }
                http.end();
            }
        }
    }

    HTTPClient http;
    if (http.begin(client, url)) {
        const char* hdrs[] = {"X-Peer-Online"};
        http.collectHeaders(hdrs, 1);
        http.addHeader("X-Tray-Timestamp", String(now_utc));
        http.addHeader("X-Tray-Auth", sig_hex);
        int code = http.GET();
        if (code == 200) {
            pr.peer_online = (http.header("X-Peer-Online") == "1");
            String body = http.getString();
            if (body.length() == static_cast<unsigned int>(ENCRYPTED_STATE_FRAME_LEN)) {
                pr.replay.onReconnect();
                ingestPeerDirectFrame(
                    peer_idx,
                    reinterpret_cast<const uint8_t*>(body.c_str()),
                    ENCRYPTED_STATE_FRAME_LEN,
                    now_ms,
                    local_phase_q8
                );
            }
            last_cloud_ok_ms_ = now_ms;
            cloud_verified_since_boot_ = true;
        } else if (code == 204) {
            last_cloud_ok_ms_ = now_ms;
            cloud_verified_since_boot_ = true;
        }
        http.end();
    }
#else
    (void)peer_idx; (void)now_ms; (void)now_utc; (void)wire_mask; (void)quiet; (void)local_phase_q8;
#endif
}

void CloudSyncClient::loop(
    uint32_t now_ms,
    uint8_t raw_local_slot_mask,
    bool in_quiet_hours,
    uint8_t local_phase_q8,
    uint8_t local_ping_seq,
    bool local_ping_is_hug
) {
    if (!cfg_ || !cfg_->hasAnyPairedPeer()) return;

    stepWifi(now_ms);

#if defined(ARDUINO)
    if (WiFi.status() != WL_CONNECTED) return;

    time_t now_t = time(nullptr);
    if (now_t < MIN_VALID_UTC_EPOCH) return;
    uint32_t now_utc = static_cast<uint32_t>(now_t);

    if (!epoch_ntp_upgraded_ && store_) {
        boot_epoch_ = store_->nextBootEpoch(now_utc);
        epoch_ntp_upgraded_ = true;
    }

    // Check if any pooled socket is mid-TLS-handshake so we stagger handshakes cleanly
    bool any_handshake_busy = false;
    for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
        if (!pool_[m].in_use) continue;
        g_mux_ws[m].loop();
        uint32_t t_now = millis();
        if (pool_[m].connecting &&
            static_cast<int32_t>(t_now - pool_[m].last_attempt_ms) < static_cast<int32_t>(HANDSHAKE_TIMEOUT_MS)) {
            any_handshake_busy = true;
        }
    }

    for (uint8_t m = 0; m < MAX_POOLED_MUX_SOCKETS; ++m) {
        MuxSocketSlot& ms = pool_[m];
        if (!ms.in_use) continue;

        uint32_t t_now = millis();
        if (!ms.connected) {
            bool stuck = ms.connecting &&
                         static_cast<int32_t>(t_now - ms.last_attempt_ms) >= static_cast<int32_t>(HANDSHAKE_TIMEOUT_MS);
            bool ready = !ms.connecting && !any_handshake_busy &&
                         (ms.last_attempt_ms == 0 ||
                          static_cast<int32_t>(t_now - ms.last_attempt_ms) >= static_cast<int32_t>(ms.backoff_ms));
            if (stuck && ms.fail_streak < 10) {
                ms.fail_streak++;
            }
            if (ready || stuck) {
                openMuxSocket(m, t_now, now_utc);
                any_handshake_busy = true;
            }
            continue;
        }

        if (!ms.extra_rooms_subscribed) {
            sendMuxSubscriptions(m, now_utc);
        }

        // Half-open TCP / silent isolate eviction watchdog: reconnect if no pong or frame for >110s
        if (static_cast<int32_t>(t_now - ms.last_rx_ms) >= static_cast<int32_t>(PONG_TIMEOUT_MS)) {
            Serial.printf("[Sync] Mux[%u] silent >%us (missed pongs) -> reconnecting\n",
                          static_cast<unsigned>(m), static_cast<unsigned>(PONG_TIMEOUT_MS / 1000u));
            g_mux_ws[m].setReconnectInterval(600000);
            g_mux_ws[m].disconnect();
            ms.connected = false;
            ms.connecting = false;
            ms.extra_rooms_subscribed = false;
            ms.last_attempt_ms = (t_now == 0u) ? 1u : t_now;
            continue;
        }

        if (static_cast<int32_t>(t_now - ms.last_ping_ms) >= static_cast<int32_t>(NAT_PING_INTERVAL_MS)) {
            g_mux_ws[m].sendTXT("ping");
            ms.last_ping_ms = t_now;
        }
    }

    // Transmit per-peer routed marble masks + double-roll ping counter immediately on change or every 60s
    for (uint8_t p = 0; p < MAX_PEERS_CAPACITY; ++p) {
        if (!rt_[p].active) continue;
        uint8_t eff_mask = cfg_->effectiveLocalMaskForPeer(p, raw_local_slot_mask);
        uint8_t peer_ping = ((cfg_->slot_peer_mask[0] >> p) & 0x01u) ? local_ping_seq : 0u;
        bool peer_hug = (peer_ping != 0) && local_ping_is_hug;
        uint8_t wire_mask = encodeWireMask(eff_mask, peer_ping, peer_hug);
        uint8_t m = rt_[p].pool_idx;
        if (m < MAX_POOLED_MUX_SOCKETS && pool_[m].connected) {
            if (wire_mask != rt_[p].last_sent_wire_mask ||
                static_cast<int32_t>(now_ms - rt_[p].last_state_tx_ms) >= static_cast<int32_t>(STATE_REFRESH_MS)) {
                sendPeerMuxState(p, now_ms, now_utc, wire_mask, in_quiet_hours, local_phase_q8);
            }
        }
    }

    // Round-robin HTTPS fallback for any peer whose WSS pool is blocked (fail_streak >= 3) or overflow (>2 hosts)
    if ((now_ms - last_http_poll_ms_) >= HTTP_FALLBACK_POLL_MS) {
        for (uint8_t step = 0; step < MAX_PEERS_CAPACITY; ++step) {
            uint8_t p = static_cast<uint8_t>((http_rr_peer_ + step) % MAX_PEERS_CAPACITY);
            if (!rt_[p].active) continue;
            uint8_t m = rt_[p].pool_idx;
            bool needs_http = (m >= MAX_POOLED_MUX_SOCKETS) || (!pool_[m].connected && pool_[m].fail_streak >= 3);
            if (needs_http) {
                last_http_poll_ms_ = now_ms;
                http_rr_peer_ = static_cast<uint8_t>((p + 1) % MAX_PEERS_CAPACITY);
                uint8_t eff_mask = cfg_->effectiveLocalMaskForPeer(p, raw_local_slot_mask);
                uint8_t peer_ping = ((cfg_->slot_peer_mask[0] >> p) & 0x01u) ? local_ping_seq : 0u;
                bool peer_hug = (peer_ping != 0) && local_ping_is_hug;
                uint8_t wire_mask = encodeWireMask(eff_mask, peer_ping, peer_hug);
                stepPeerHttpFallback(p, now_ms, now_utc, wire_mask, in_quiet_hours, local_phase_q8);
                break;
            }
        }
    }
#else
    (void)now_ms; (void)raw_local_slot_mask; (void)in_quiet_hours; (void)local_phase_q8; (void)local_ping_seq; (void)local_ping_is_hug;
#endif
}

} // namespace marble_tray
