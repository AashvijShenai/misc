#include "portal.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "crypto.h"
#include "webui.h"

namespace {
static constexpr uint32_t PORTAL_IDLE_TIMEOUT_MS = 15UL * 60UL * 1000UL;
} // namespace

#if defined(ARDUINO)
#include <Arduino.h>
#include <Update.h>
#include <WebServer.h>
#include <WiFi.h>
#include <WiFiUdp.h>

namespace {
WiFiUDP g_dns_udp;
uint8_t g_ap_ip_bytes[4] = {192, 168, 4, 1};
WebServer g_http(80);

void parseHexColor(const String& hex, uint8_t out_rgb[3]) {
    if (hex.length() == 7 && hex[0] == '#') {
        long v = strtol(hex.c_str() + 1, nullptr, 16);
        out_rgb[0] = static_cast<uint8_t>((v >> 16) & 0xFF);
        out_rgb[1] = static_cast<uint8_t>((v >>  8) & 0xFF);
        out_rgb[2] = static_cast<uint8_t>( v        & 0xFF);
    }
}

String jsonEscape(const char* s) {
    String out;
    for (size_t i = 0; s[i] != '\0'; ++i) {
        char c = s[i];
        if (c == '"' || c == '\\') out += '\\';
        if (static_cast<unsigned char>(c) >= 0x20) out += c;
    }
    return out;
}

bool constantTimePinEquals(const char* expected, const String& provided) {
    size_t elen = strlen(expected);
    if (elen == 0) return true;
    size_t plen = provided.length();
    uint8_t diff = static_cast<uint8_t>(elen ^ plen);
    for (size_t i = 0; i < elen; ++i) {
        char pc = (i < plen) ? provided[i] : 0;
        diff |= static_cast<uint8_t>(expected[i] ^ pc);
    }
    return diff == 0;
}
} // namespace
#endif

namespace marble_tray {

size_t buildCaptiveDnsResponse(
    const uint8_t* req,
    size_t req_len,
    const uint8_t reply_ip[4],
    uint8_t* out,
    size_t out_cap
) {
    if (!req || !out || !reply_ip || req_len < 12 || out_cap < 512) return 0;

    // Must be a standard DNS query (QR=0, Opcode=0) with at least 1 question
    if ((req[2] & 0xF8u) != 0x00u) return 0;
    uint16_t qdcount = static_cast<uint16_t>((req[4] << 8) | req[5]);
    if (qdcount == 0) return 0;

    // Walk QName labels with strict bounds checks (reject compression pointers or overlong names)
    size_t pos = 12;
    bool found_zero = false;
    while (pos < req_len) {
        uint8_t lab = req[pos];
        if (lab == 0) {
            ++pos;
            found_zero = true;
            break;
        }
        if ((lab & 0xC0u) != 0) return 0;
        if (pos + 1 + lab >= req_len) return 0;
        if ((pos - 12) + 1 + lab > 254) return 0;
        pos += 1 + lab;
    }
    if (!found_zero || pos + 4 > req_len) return 0;

    size_t q_end = pos + 4;
    if (q_end + 16 > out_cap) return 0;

    uint16_t qtype  = static_cast<uint16_t>((req[pos] << 8) | req[pos + 1]);
    uint16_t qclass = static_cast<uint16_t>((req[pos + 2] << 8) | req[pos + 3]);
    bool is_a_in = (qtype == 1u && qclass == 1u);

    memcpy(out, req, q_end);
    out[2]  = static_cast<uint8_t>(0x84u | (req[2] & 0x01u)); // QR=1, AA=1, preserve RD
    out[3]  = 0x00u;                                          // NOERROR
    out[4]  = 0x00u; out[5]  = 0x01u;                         // QDCount = 1
    out[6]  = 0x00u; out[7]  = is_a_in ? 0x01u : 0x00u;       // ANCount = 1 (A/IN) or 0 (AAAA/HTTPS/other)
    out[8]  = 0x00u; out[9]  = 0x00u;                         // NSCount = 0
    out[10] = 0x00u; out[11] = 0x00u;                         // ARCount = 0 (cleanly strips EDNS0 OPT)

    if (!is_a_in) {
        return q_end;
    }

    uint8_t* ans = out + q_end;
    ans[0]  = 0xC0u; ans[1]  = 0x0Cu; // Pointer to QName at offset 12
    ans[2]  = 0x00u; ans[3]  = 0x01u; // Type A
    ans[4]  = 0x00u; ans[5]  = 0x01u; // Class IN
    ans[6]  = 0x00u; ans[7]  = 0x00u; ans[8] = 0x00u; ans[9] = 0x3Cu; // TTL 60s
    ans[10] = 0x00u; ans[11] = 0x04u; // RDLength 4
    ans[12] = reply_ip[0];
    ans[13] = reply_ip[1];
    ans[14] = reply_ip[2];
    ans[15] = reply_ip[3];
    return q_end + 16;
}

bool SetupPortal::checkPinAuthorized() {
#if defined(ARDUINO)
    if (!cfg_ || strlen(cfg_->setup_pin) == 0) return true;
    String hdr = g_http.header("X-Setup-Pin");
    if (constantTimePinEquals(cfg_->setup_pin, hdr)) return true;
    g_http.send(403, "application/json", "{\"error\":\"Invalid Setup PIN\"}");
    return false;
#else
    return true;
#endif
}

void SetupPortal::touchActivity(uint32_t now_ms) {
    last_activity_ms_ = now_ms;
}

void SetupPortal::begin(TrayConfig& cfg, ConfigStore& store, HallSensorArray& sensors) {
    cfg_ = &cfg;
    store_ = &store;
    sensors_ = &sensors;
    active_ = true;
    reboot_at_ms_ = 0;
    preview_active_ = false;
    preview_until_ms_ = 0;
    last_preview_ms_ = 0;

#if defined(ARDUINO)
    last_activity_ms_ = millis();
    last_sensor_ms_ = 0;

    WiFi.onEvent([](WiFiEvent_t event, WiFiEventInfo_t info) {
        if (event == ARDUINO_EVENT_WIFI_AP_STACONNECTED) {
            Serial.println("[Portal] Client joined SoftAP");
        } else if (event == ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED) {
            IPAddress ip(info.wifi_ap_staipassigned.ip.addr);
            Serial.printf("[Portal] DHCP IP assigned: %s\n", ip.toString().c_str());
        } else if (event == ARDUINO_EVENT_WIFI_AP_STADISCONNECTED) {
            Serial.println("[Portal] Client left SoftAP");
        }
    });

    WiFi.persistent(false);
    WiFi.disconnect(true, true);
    WiFi.mode(WIFI_AP);
    delay(100);
    WiFi.setSleep(false);
#if !defined(TRAY_TARGET_ESP32DEV)
    // ESP32-C3 SuperMini LDO/ceramic antenna stability clamp (8.5 dBm avoids LDO brownouts during bursts)
    WiFi.setTxPower(WIFI_POWER_8_5dBm);
#endif

    std::string ssid = store.setupApSsid();
    bool ap_ok = WiFi.softAP(ssid.c_str(), cfg.ap_password, 1, 0, 4);
    delay(150);
#if !defined(TRAY_TARGET_ESP32DEV)
    WiFi.setTxPower(WIFI_POWER_8_5dBm);
#endif
    IPAddress ap_ip = WiFi.softAPIP();
    g_ap_ip_bytes[0] = ap_ip[0];
    g_ap_ip_bytes[1] = ap_ip[1];
    g_ap_ip_bytes[2] = ap_ip[2];
    g_ap_ip_bytes[3] = ap_ip[3];
    Serial.printf("[Portal] SoftAP=%s SSID=%s IP=%s CH=1 TX=8.5dBm\n",
                  ap_ok ? "OK" : "FAIL", ssid.c_str(), ap_ip.toString().c_str());

    g_dns_udp.begin(53);

    const char* header_keys[] = {"X-Setup-Pin"};
    g_http.collectHeaders(header_keys, 1);

    auto servePortalRoot = [this]() {
        touchActivity(millis());
        Serial.printf("[HTTP] GET %s -> 200 portal HTML\n", g_http.uri().c_str());
        g_http.sendHeader("Cache-Control", "no-store");
        g_http.send_P(200, "text/html", SETUP_PORTAL_HTML);
    };

    auto redirectToPortal = [this]() {
        touchActivity(millis());
        Serial.printf("[HTTP] %s -> 302 captive redirect\n", g_http.uri().c_str());
        g_http.sendHeader("Cache-Control", "no-store");
        g_http.sendHeader("Location", "http://192.168.4.1/", true);
        g_http.send(302, "text/plain", "");
    };

    g_http.on("/", HTTP_GET, servePortalRoot);
    g_http.on("/favicon.ico", HTTP_GET, [this]() {
        touchActivity(millis());
        g_http.send(204, "text/plain", "");
    });

    // Explicit Android, iOS, macOS, and Windows captive-portal detection endpoints
    g_http.on("/generate_204", HTTP_GET, redirectToPortal);
    g_http.on("/gen_204", HTTP_GET, redirectToPortal);
    g_http.on("/hotspot-detect.html", HTTP_GET, redirectToPortal);
    g_http.on("/library/test/success.html", HTTP_GET, redirectToPortal);
    g_http.on("/connecttest.txt", HTTP_GET, redirectToPortal);
    g_http.on("/ncsi.txt", HTTP_GET, redirectToPortal);
    g_http.on("/fwlink", HTTP_GET, redirectToPortal);
    g_http.on("/redirect", HTTP_GET, redirectToPortal);
    g_http.on("/canonical.html", HTTP_GET, redirectToPortal);
    g_http.on("/success.txt", HTTP_GET, redirectToPortal);

    g_http.onNotFound(redirectToPortal);

    g_http.on("/api/live", HTTP_GET, [this]() {
        char buf[160];
        snprintf(
            buf, sizeof(buf),
            "{\"mask\":%u,\"mv\":[%u],\"emp\":[%u],\"occ\":[%u]}",
            sensors_->slotMask(),
            sensors_->latestMillivolts(0),
            cfg_->empty_mv[0],
            cfg_->occupied_mv[0]
        );
        g_http.sendHeader("Cache-Control", "no-store");
        g_http.send(200, "application/json", buf);
    });

    // Read non-secret configuration for all 8 peer slots
    g_http.on("/api/config", HTTP_GET, [this]() {
        touchActivity(millis());

        String json;
        json.reserve(2400);
        json += "{";
        json += "\"fw\":\"" + String(FW_VERSION) + "\",";
        json += "\"pin_required\":" + String(strlen(cfg_->setup_pin) > 0 ? "true" : "false") + ",";
        json += "\"cal_valid\":" + String(cfg_->cal_valid ? "true" : "false") + ",";
        json += "\"peers\":[";
        for (uint8_t p = 0; p < UI_ACTIVE_PEERS; ++p) {
            if (p) json += ",";
            const PeerProfile& pf = cfg_->peers[p];
            char room_fp[10] = "none";
            char full_room[33] = "";
            if (pf.enabled) {
                uint8_t dummy_k[32];
                if (derivePairSubkeys(pf.master_key, dummy_k, full_room)) {
                    memcpy(room_fp, full_room, 8);
                    room_fp[8] = '\0';
                } else {
                    full_room[0] = '\0';
                }
                memset(dummy_k, 0, sizeof(dummy_k));
            }
            json += "{";
            json += "\"enabled\":" + String(pf.enabled ? "true" : "false") + ",";
            json += "\"role\":\"" + String(pf.role) + "\",";
            json += "\"room_fp\":\"" + String(room_fp) + "\",";
            json += "\"room_hex\":\"" + String(full_room) + "\",";
            json += "\"name\":\"" + jsonEscape(pf.nickname) + "\",";
            json += "\"host\":\"" + jsonEscape(pf.worker_host) + "\",";
            json += "\"color\":[" + String(pf.color_rgb[0]) + "," +
                                    String(pf.color_rgb[1]) + "," +
                                    String(pf.color_rgb[2]) + "]";
            json += "}";
        }
        json += "],";
        json += "\"ssid1\":\"" + jsonEscape(cfg_->wifi_ssid1) + "\",";
        json += "\"ssid2\":\"" + jsonEscape(cfg_->wifi_ssid2) + "\",";
        json += "\"slot_rgb\":[";
        for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
            if (i) json += ",";
            json += "[" + String(cfg_->slot_rgb[i][0]) + "," +
                          String(cfg_->slot_rgb[i][1]) + "," +
                          String(cfg_->slot_rgb[i][2]) + "]";
        }
        json += "],\"slot_label\":[";
        for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
            if (i) json += ",";
            json += "\"" + jsonEscape(cfg_->slot_label[i]) + "\"";
        }
        json += "],\"slot_mask\":[" + String(cfg_->slot_peer_mask[0]) + "],";
        json += "\"together_rgb\":[" + String(cfg_->together_rgb[0]) + "," +
                                       String(cfg_->together_rgb[1]) + "," +
                                       String(cfg_->together_rgb[2]) + "],";
        json += "\"bpm\":" + String(cfg_->heartbeat_bpm) + ",";
        json += "\"day_bri\":" + String(cfg_->day_brightness_pct) + ",";
        json += "\"fx_loc\":" + String(cfg_->local_effect) + ",";
        json += "\"fx_peer\":" + String(cfg_->peer_effect) + ",";
        json += "\"fx_tog\":" + String(cfg_->together_effect) + ",";
        json += "\"ping_en\":" + String(cfg_->ping_gesture_enabled ? "true" : "false") + ",";
        json += "\"tz\":\"" + jsonEscape(cfg_->posix_tz) + "\",";
        json += "\"q_en\":" + String(cfg_->quiet_enabled ? "true" : "false") + ",";
        json += "\"q_start\":" + String(cfg_->quiet_start_hour) + ",";
        json += "\"q_end\":" + String(cfg_->quiet_end_hour) + ",";
        json += "\"q_bri\":" + String(cfg_->quiet_brightness_pct) + ",";
        json += "\"rest_min\":" + String(cfg_->auto_rest_minutes) + ",";
        json += "\"qmap\":[";
        for (uint8_t i = 0; i < NUM_QUIRK_EVENTS; ++i) {
            if (i) json += ",";
            json += String(cfg_->quirk_for_event[i]);
        }
        json += "]";
        json += "}";
        g_http.sendHeader("Cache-Control", "no-store");
        g_http.send(200, "application/json", json);
    });

    g_http.on("/api/config", HTTP_POST, [this]() {
        touchActivity(millis());
        if (!checkPinAuthorized()) return;

        // Validate Setup Wi-Fi password before mutating any config fields
        String ap_pass = g_http.arg("ap_pass");
        if (ap_pass.length() > 0 && ap_pass.length() < 8) {
            g_http.send(400, "text/plain", "Setup Wi-Fi password must be at least 8 characters.");
            return;
        }

        if (g_http.hasArg("ssid1")) {
            snprintf(cfg_->wifi_ssid1, sizeof(cfg_->wifi_ssid1), "%s", g_http.arg("ssid1").c_str());
        }
        if (g_http.arg("pass1").length() > 0) {
            snprintf(cfg_->wifi_pass1, sizeof(cfg_->wifi_pass1), "%s", g_http.arg("pass1").c_str());
        }
        if (g_http.hasArg("ssid2")) {
            snprintf(cfg_->wifi_ssid2, sizeof(cfg_->wifi_ssid2), "%s", g_http.arg("ssid2").c_str());
        }
        if (g_http.arg("pass2").length() > 0) {
            snprintf(cfg_->wifi_pass2, sizeof(cfg_->wifi_pass2), "%s", g_http.arg("pass2").c_str());
        }

        for (uint8_t p = 0; p < UI_ACTIVE_PEERS; ++p) {
            char key_n[8], key_c[8];
            snprintf(key_n, sizeof(key_n), "pn%u", static_cast<unsigned>(p));
            snprintf(key_c, sizeof(key_c), "pc%u", static_cast<unsigned>(p));
            String nk = g_http.arg(key_n);
            if (nk.length() > 0) {
                snprintf(cfg_->peers[p].nickname, sizeof(cfg_->peers[p].nickname), "%s", nk.c_str());
            }
            if (g_http.hasArg(key_c)) {
                parseHexColor(g_http.arg(key_c), cfg_->peers[p].color_rgb);
            }
        }

        if (g_http.hasArg("c0")) parseHexColor(g_http.arg("c0"), cfg_->slot_rgb[0]);
        if (g_http.hasArg("ctog")) parseHexColor(g_http.arg("ctog"), cfg_->together_rgb);

        if (g_http.arg("l0").length() > 0) {
            snprintf(cfg_->slot_label[0], sizeof(cfg_->slot_label[0]), "%s", g_http.arg("l0").c_str());
        }

        if (g_http.hasArg("m0")) {
            int mv = g_http.arg("m0").toInt();
            cfg_->slot_peer_mask[0] = static_cast<uint16_t>((mv > 0 && mv <= ALL_PEERS_MASK) ? mv : ALL_PEERS_MASK);
        }

        if (g_http.hasArg("bpm")) {
            cfg_->heartbeat_bpm = static_cast<uint8_t>(constrain(g_http.arg("bpm").toInt(), 8, 30));
        }
        if (g_http.hasArg("day_bri")) {
            cfg_->day_brightness_pct = static_cast<uint8_t>(constrain(g_http.arg("day_bri").toInt(), 5, 100));
        }

        const int max_fx = static_cast<int>(HaloEffectMode::COUNT) - 1;
        if (g_http.hasArg("fx_loc")) {
            cfg_->local_effect = static_cast<uint8_t>(constrain(g_http.arg("fx_loc").toInt(), 0, max_fx));
        }
        if (g_http.hasArg("fx_peer")) {
            cfg_->peer_effect = static_cast<uint8_t>(constrain(g_http.arg("fx_peer").toInt(), 0, max_fx));
        }
        if (g_http.hasArg("fx_tog")) {
            cfg_->together_effect = static_cast<uint8_t>(constrain(g_http.arg("fx_tog").toInt(), 0, max_fx));
        }
        if (g_http.hasArg("ping_en")) {
            cfg_->ping_gesture_enabled = (g_http.arg("ping_en") != "0");
        }
        for (uint8_t i = 0; i < NUM_QUIRK_EVENTS; ++i) {
            char key_q[8];
            snprintf(key_q, sizeof(key_q), "qm%u", static_cast<unsigned>(i));
            if (g_http.hasArg(key_q)) {
                cfg_->quirk_for_event[i] = static_cast<uint8_t>(
                    constrain(g_http.arg(key_q).toInt(), 0, static_cast<int>(ASSIGNABLE_QUIRK_COUNT))
                );
            }
        }

        if (g_http.arg("tz").length() > 0) {
            snprintf(cfg_->posix_tz, sizeof(cfg_->posix_tz), "%s", g_http.arg("tz").c_str());
        }
        if (g_http.hasArg("q_en")) {
            cfg_->quiet_enabled = (g_http.arg("q_en") == "1");
        }
        if (g_http.hasArg("q_start")) {
            cfg_->quiet_start_hour = static_cast<uint8_t>(constrain(g_http.arg("q_start").toInt(), 0, 23));
        }
        if (g_http.hasArg("q_end")) {
            cfg_->quiet_end_hour = static_cast<uint8_t>(constrain(g_http.arg("q_end").toInt(), 0, 23));
        }
        if (g_http.hasArg("q_bri")) {
            cfg_->quiet_brightness_pct = static_cast<uint8_t>(constrain(g_http.arg("q_bri").toInt(), 1, 30));
        }
        if (g_http.hasArg("rest_min")) {
            cfg_->auto_rest_minutes = static_cast<uint16_t>(constrain(g_http.arg("rest_min").toInt(), 0, 1440));
        }

        if (ap_pass.length() >= 8) {
            snprintf(cfg_->ap_password, sizeof(cfg_->ap_password), "%s", ap_pass.c_str());
        }

        String new_pin = g_http.arg("new_pin");
        if (new_pin == "-") {
            cfg_->setup_pin[0] = '\0';
        } else if (new_pin.length() > 0) {
            snprintf(cfg_->setup_pin, sizeof(cfg_->setup_pin), "%s", new_pin.c_str());
        }

        store_->save(*cfg_);
        if (g_http.arg("reboot") == "1") {
            store_->setSkipBootGestureOnce();
            reboot_at_ms_ = millis() + 800;
            g_http.send(200, "text/plain", "Saved! Restarting your Pebble now...");
        } else {
            g_http.send(200, "text/plain", "Settings saved.");
        }
    });

    // Live 5-second light style or quirk preview right on the physical 8-LED ring!
    g_http.on("/api/preview", HTTP_POST, [this]() {
        uint32_t t = millis();
        touchActivity(t);
        if (!checkPinAuthorized()) return;

        uint8_t col[3] = {cfg_->slot_rgb[0][0], cfg_->slot_rgb[0][1], cfg_->slot_rgb[0][2]};
        if (g_http.arg("color").length() == 7) {
            parseHexColor(g_http.arg("color"), col);
        }
        memcpy(preview_rgb_, col, 3);

        if (g_http.hasArg("quirk")) {
            int q = g_http.arg("quirk").toInt();
            if (q <= 0 || q >= static_cast<int>(HaloQuirk::COUNT)) {
                g_http.send(400, "text/plain", "Unknown quirk id");
                return;
            }
            preview_is_quirk_ = true;
            preview_id_ = static_cast<uint8_t>(q);
            uint32_t dur = quirkDurationMs(static_cast<HaloQuirk>(q));
            if (dur == 0u) dur = 4500u;
            preview_start_ms_ = t;
            preview_until_ms_ = t + dur;
            preview_active_ = true;
            g_http.send(200, "text/plain", "Previewing on your Pebble...");
            return;
        }

        if (g_http.hasArg("fx")) {
            int fx = g_http.arg("fx").toInt();
            if (fx < 0 || fx >= static_cast<int>(HaloEffectMode::COUNT)) {
                g_http.send(400, "text/plain", "Unknown effect id");
                return;
            }
            preview_is_quirk_ = false;
            preview_id_ = static_cast<uint8_t>(fx);
            preview_start_ms_ = t;
            preview_until_ms_ = t + 5000u;
            preview_active_ = true;
            g_http.send(200, "text/plain", "Previewing on your Pebble...");
            return;
        }

        preview_active_ = false;
        g_http.send(200, "text/plain", "Preview stopped.");
    });

    g_http.on("/api/calibrate", HTTP_POST, [this]() {
        touchActivity(millis());
        if (!checkPinAuthorized()) return;

        sensors_->pollHardware(millis());
        String step = g_http.arg("step");
        if (step == "empty") {
            for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
                cfg_->empty_mv[i] = sensors_->latestMillivolts(i);
            }
            store_->save(*cfg_);
            g_http.send(200, "text/plain", "Resting position saved! Now move the stone onto the glowing ring and tap Set Active.");
            return;
        }
        if (step == "occupied") {
            for (uint8_t i = 0; i < NUM_SLOTS; ++i) {
                uint16_t occ = sensors_->latestMillivolts(i);
                int diff = static_cast<int>(occ) - static_cast<int>(cfg_->empty_mv[i]);
                if (abs(diff) < 60) {
                    g_http.send(400, "text/plain", "Signal change was too small (< 60 mV) — make sure the steel stone is resting on the glowing ring.");
                    return;
                }
                cfg_->occupied_mv[i] = occ;
            }
            cfg_->cal_valid = true;
            store_->save(*cfg_);
            sensors_->applyCalibration(*cfg_);
            g_http.send(200, "text/plain", "Sensor calibrated and saved!");
            return;
        }
        g_http.send(400, "text/plain", "Unknown calibration step");
    });

    // Generate fresh 256-bit Master Key for Peer Slot `peer` (`0..11`)
    g_http.on("/api/pair/generate", HTTP_POST, [this]() {
        touchActivity(millis());
        if (!checkPinAuthorized()) return;

        int peer_idx = g_http.arg("peer").toInt();
        if (peer_idx < 0 || peer_idx >= static_cast<int>(MAX_PEERS_CAPACITY)) {
            g_http.send(400, "application/json", "{\"error\":\"Invalid peer slot\"}");
            return;
        }

        PeerProfile& pf = cfg_->peers[peer_idx];
        std::string host = normalizeWorkerHost(g_http.arg("host").c_str());
        if (host.empty() && pf.worker_host[0] != '\0') host = pf.worker_host;
        if (host.empty() || host.size() > 64) {
            g_http.send(400, "application/json", "{\"error\":\"Enter valid Cloudflare Worker hostname\"}");
            return;
        }

        uint8_t gate_k[32];
        std::string gate_raw = g_http.arg("gate").c_str();
        if (!gate_raw.empty()) {
            if (!deriveGateKeyFromSecret(gate_raw, gate_k)) {
                g_http.send(400, "application/json", "{\"error\":\"Gate secret must be >= 8 characters\"}");
                return;
            }
        } else if (pf.enabled) {
            memcpy(gate_k, pf.gate_key, 32);
        } else {
            g_http.send(400, "application/json", "{\"error\":\"Enter Cloudflare WORKER_GATE_SECRET\"}");
            return;
        }

        uint8_t master_k[32];
        fillRandomBytes(master_k, sizeof(master_k));

        std::string partner_tok = encodePairToken('B', master_k, gate_k, host);
        if (partner_tok.empty()) {
            g_http.send(500, "application/json", "{\"error\":\"Token generation failed\"}");
            return;
        }

        char full_room[33] = "";
        uint8_t dummy_k[32];
        if (!derivePairSubkeys(master_k, dummy_k, full_room)) {
            full_room[0] = '\0';
        }
        memset(dummy_k, 0, sizeof(dummy_k));

        pf.enabled = true;
        pf.role = 'A';
        snprintf(pf.worker_host, sizeof(pf.worker_host), "%s", host.c_str());
        if (g_http.arg("name").length() > 0) {
            snprintf(pf.nickname, sizeof(pf.nickname), "%s", g_http.arg("name").c_str());
        }
        parseHexColor(g_http.arg("color"), pf.color_rgb);
        memcpy(pf.master_key, master_k, 32);
        memcpy(pf.gate_key, gate_k, 32);
        store_->save(*cfg_);

        memset(master_k, 0, sizeof(master_k));
        memset(gate_k, 0, sizeof(gate_k));

        String resp = "{\"partner_token\":\"" + String(partner_tok.c_str()) +
                      "\",\"room_hex\":\"" + String(full_room) + "\"}";
        g_http.sendHeader("Cache-Control", "no-store");
        g_http.send(200, "application/json", resp);
    });

    // Import MT1 Partner Token into Peer Slot `peer` (`0..11`)
    g_http.on("/api/pair/import", HTTP_POST, [this]() {
        touchActivity(millis());
        if (!checkPinAuthorized()) return;

        int peer_idx = g_http.arg("peer").toInt();
        if (peer_idx < 0 || peer_idx >= static_cast<int>(MAX_PEERS_CAPACITY)) {
            g_http.send(400, "application/json", "{\"error\":\"Invalid peer slot\"}");
            return;
        }

        DecodedPairToken dec;
        if (!decodePairToken(g_http.arg("token").c_str(), dec)) {
            g_http.send(400, "application/json", "{\"error\":\"Invalid or corrupted MT1 token\"}");
            return;
        }

        char full_room[33] = "";
        uint8_t dummy_k[32];
        if (!derivePairSubkeys(dec.master_key, dummy_k, full_room)) {
            full_room[0] = '\0';
        }
        memset(dummy_k, 0, sizeof(dummy_k));

        PeerProfile& pf = cfg_->peers[peer_idx];
        pf.enabled = true;
        pf.role = dec.target_role;
        snprintf(pf.worker_host, sizeof(pf.worker_host), "%s", dec.worker_host);
        if (g_http.arg("name").length() > 0) {
            snprintf(pf.nickname, sizeof(pf.nickname), "%s", g_http.arg("name").c_str());
        }
        parseHexColor(g_http.arg("color"), pf.color_rgb);
        memcpy(pf.master_key, dec.master_key, 32);
        memcpy(pf.gate_key, dec.gate_key, 32);
        store_->save(*cfg_);
        memset(&dec, 0, sizeof(dec));

        String resp = "{\"role\":\"" + String(pf.role) +
                      "\",\"room_hex\":\"" + String(full_room) + "\"}";
        g_http.sendHeader("Cache-Control", "no-store");
        g_http.send(200, "application/json", resp);
    });

    // Unpair a specific Peer Slot (wipes keys cleanly from NVS)
    g_http.on("/api/pair/unpair", HTTP_POST, [this]() {
        touchActivity(millis());
        if (!checkPinAuthorized()) return;

        int peer_idx = g_http.arg("peer").toInt();
        if (peer_idx < 0 || peer_idx >= static_cast<int>(MAX_PEERS_CAPACITY)) {
            g_http.send(400, "text/plain", "Invalid peer slot");
            return;
        }
        PeerProfile& pf = cfg_->peers[peer_idx];
        pf.enabled = false;
        pf.worker_host[0] = '\0';
        memset(pf.master_key, 0, sizeof(pf.master_key));
        memset(pf.gate_key, 0, sizeof(pf.gate_key));
        store_->save(*cfg_);
        g_http.send(200, "text/plain", "Peer unpaired and keys wiped.");
    });

    g_http.on(
        "/api/ota", HTTP_POST,
        [this]() {
            if (!checkPinAuthorized()) return;
            bool ok = !Update.hasError();
            g_http.send(ok ? 200 : 500, "text/plain", ok ? "OTA success! Rebooting..." : "OTA flash failed.");
            if (ok) reboot_at_ms_ = millis() + 800;
        },
        [this]() {
            touchActivity(millis());
            if (cfg_ && strlen(cfg_->setup_pin) > 0 &&
                !constantTimePinEquals(cfg_->setup_pin, g_http.header("X-Setup-Pin"))) {
                return;
            }
            HTTPUpload& up = g_http.upload();
            if (up.status == UPLOAD_FILE_START) {
                Update.begin(UPDATE_SIZE_UNKNOWN);
            } else if (up.status == UPLOAD_FILE_WRITE) {
                Update.write(up.buf, up.currentSize);
            } else if (up.status == UPLOAD_FILE_END) {
                Update.end(true);
            }
        }
    );

    g_http.begin();
#endif
}

bool SetupPortal::loop(uint32_t now_ms, HaloEngine& halos) {
    if (!active_) return false;
#if defined(ARDUINO)
    // Drain up to 4 queued DNS UDP queries per pass with zero-malloc bounds-checked responder
    for (int p = 0; p < 4; ++p) {
        int pkt_len = g_dns_udp.parsePacket();
        if (pkt_len <= 0) break;
        if (pkt_len > 512) {
            g_dns_udp.flush();
            continue;
        }
        uint8_t req[512];
        uint8_t resp[512];
        int got = g_dns_udp.read(req, static_cast<size_t>(pkt_len));
        if (got >= 12) {
            size_t out_len = buildCaptiveDnsResponse(req, static_cast<size_t>(got), g_ap_ip_bytes, resp, sizeof(resp));
            if (out_len > 0) {
                g_dns_udp.beginPacket(g_dns_udp.remoteIP(), g_dns_udp.remotePort());
                g_dns_udp.write(resp, out_len);
                g_dns_udp.endPacket();
            }
        }
    }
    g_http.handleClient();

    // Re-read millis() AFTER handleClient() since HTTP handlers advance last_activity_ms_ = millis()!
    uint32_t cur_ms = millis();
    if (preview_active_) {
        if (static_cast<int32_t>(preview_until_ms_ - cur_ms) <= 0) {
            preview_active_ = false;
            last_sensor_ms_ = 0; // Immediately resume calm setup glow
        } else if (last_preview_ms_ == 0 || static_cast<int32_t>(cur_ms - last_preview_ms_) >= 25) {
            last_preview_ms_ = cur_ms;
            uint32_t el = (static_cast<int32_t>(cur_ms - preview_start_ms_) > 0)
                ? (cur_ms - preview_start_ms_) : 0u;
            if (preview_is_quirk_) {
                halos.renderPreviewQuirk(*cfg_, static_cast<HaloQuirk>(preview_id_), preview_rgb_, el);
            } else {
                halos.renderPreviewEffect(*cfg_, static_cast<HaloEffectMode>(preview_id_), preview_rgb_, el, cur_ms);
            }
        }
    }

    if (last_sensor_ms_ == 0 || static_cast<int32_t>(cur_ms - last_sensor_ms_) >= 100) {
        last_sensor_ms_ = cur_ms;
        sensors_->pollHardware(cur_ms);
        if (!preview_active_) {
            halos.renderSetupPortalCue(cur_ms, sensors_->slotMask());
        }
    }

    if (reboot_at_ms_ != 0 && static_cast<int32_t>(cur_ms - reboot_at_ms_) >= 0) {
        Serial.println("[Portal] Rebooting into locked sync mode...");
        WiFi.softAPdisconnect(true);
        ESP.restart();
        return false;
    }
    if (static_cast<int32_t>(cur_ms - last_activity_ms_) >= static_cast<int32_t>(PORTAL_IDLE_TIMEOUT_MS)) {
        Serial.println("[Portal] 15m idle timeout -> rebooting");
        WiFi.softAPdisconnect(true);
        ESP.restart();
        return false;
    }
#else
    (void)halos;
    if (static_cast<int32_t>(now_ms - last_activity_ms_) >= static_cast<int32_t>(PORTAL_IDLE_TIMEOUT_MS)) {
        active_ = false;
        return false;
    }
#endif
    return true;
}

} // namespace marble_tray
