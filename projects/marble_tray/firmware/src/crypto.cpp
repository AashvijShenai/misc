#include "crypto.h"

#include <ctype.h>
#include <stdio.h>
#include <string.h>
#include <vector>

#if defined(ESP_PLATFORM)
#include <esp_random.h>
#include <mbedtls/gcm.h>
#include <mbedtls/md.h>
#else
#include <openssl/evp.h>
#include <openssl/hmac.h>
#include <openssl/rand.h>
#include <openssl/sha.h>
#endif

namespace marble_tray {

namespace {

static constexpr uint8_t TOKEN_VERSION = 0x01;
static constexpr char    HKDF_SALT[]   = "MarbleTray-v1-Salt";
static constexpr char    INFO_E2EE[]   = "marble-tray-v1-aes256gcm";
static constexpr char    INFO_ROOM[]   = "marble-tray-v1-room-id";

void writeBE32(uint8_t* p, uint32_t v) {
    p[0] = static_cast<uint8_t>((v >> 24) & 0xFF);
    p[1] = static_cast<uint8_t>((v >> 16) & 0xFF);
    p[2] = static_cast<uint8_t>((v >>  8) & 0xFF);
    p[3] = static_cast<uint8_t>( v        & 0xFF);
}

uint32_t readBE32(const uint8_t* p) {
    return (static_cast<uint32_t>(p[0]) << 24) |
           (static_cast<uint32_t>(p[1]) << 16) |
           (static_cast<uint32_t>(p[2]) <<  8) |
            static_cast<uint32_t>(p[3]);
}

void bytesToLowerHex(const uint8_t* in, size_t len, char* out) {
    static const char HEX[] = "0123456789abcdef";
    for (size_t i = 0; i < len; ++i) {
        out[i * 2]     = HEX[(in[i] >> 4) & 0x0F];
        out[i * 2 + 1] = HEX[in[i] & 0x0F];
    }
    out[len * 2] = '\0';
}

bool sha256Bytes(const uint8_t* data, size_t len, uint8_t out[32]) {
#if defined(ESP_PLATFORM)
    const mbedtls_md_info_t* md = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    if (!md) return false;
    return mbedtls_md(md, data, len, out) == 0;
#else
    return SHA256(data, len, out) != nullptr;
#endif
}

bool hmacSha256(
    const uint8_t* key, size_t key_len,
    const uint8_t* msg, size_t msg_len,
    uint8_t out[32]
) {
#if defined(ESP_PLATFORM)
    const mbedtls_md_info_t* md = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    if (!md) return false;
    return mbedtls_md_hmac(md, key, key_len, msg, msg_len, out) == 0;
#else
    unsigned int out_len = 0;
    return HMAC(EVP_sha256(), key, static_cast<int>(key_len), msg, msg_len, out, &out_len) != nullptr &&
           out_len == 32;
#endif
}

bool hkdfExpand32(const uint8_t prk[32], const char* info, uint8_t out_block[32]) {
    size_t info_len = strlen(info);
    std::vector<uint8_t> buf(info_len + 1);
    memcpy(buf.data(), info, info_len);
    buf[info_len] = 0x01;
    return hmacSha256(prk, 32, buf.data(), buf.size(), out_block);
}

bool aes256GcmEncrypt(
    const uint8_t key[32],
    const uint8_t iv[12],
    const uint8_t* aad, size_t aad_len,
    const uint8_t* pt, size_t pt_len,
    uint8_t* ct,
    uint8_t tag[16]
) {
#if defined(ESP_PLATFORM)
    mbedtls_gcm_context ctx;
    mbedtls_gcm_init(&ctx);
    int rc = mbedtls_gcm_setkey(&ctx, MBEDTLS_CIPHER_ID_AES, key, 256);
    if (rc == 0) {
        rc = mbedtls_gcm_crypt_and_tag(
            &ctx, MBEDTLS_GCM_ENCRYPT, pt_len,
            iv, 12, aad, aad_len, pt, ct, 16, tag
        );
    }
    mbedtls_gcm_free(&ctx);
    return rc == 0;
#else
    EVP_CIPHER_CTX* ctx = EVP_CIPHER_CTX_new();
    if (!ctx) return false;
    int len = 0;
    bool ok = EVP_EncryptInit_ex(ctx, EVP_aes_256_gcm(), nullptr, nullptr, nullptr) == 1 &&
              EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_SET_IVLEN, 12, nullptr) == 1 &&
              EVP_EncryptInit_ex(ctx, nullptr, nullptr, key, iv) == 1 &&
              EVP_EncryptUpdate(ctx, nullptr, &len, aad, static_cast<int>(aad_len)) == 1 &&
              EVP_EncryptUpdate(ctx, ct, &len, pt, static_cast<int>(pt_len)) == 1 &&
              EVP_EncryptFinal_ex(ctx, ct + len, &len) == 1 &&
              EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_GET_TAG, 16, tag) == 1;
    EVP_CIPHER_CTX_free(ctx);
    return ok;
#endif
}

bool aes256GcmDecrypt(
    const uint8_t key[32],
    const uint8_t iv[12],
    const uint8_t* aad, size_t aad_len,
    const uint8_t* ct, size_t ct_len,
    const uint8_t tag[16],
    uint8_t* pt
) {
#if defined(ESP_PLATFORM)
    mbedtls_gcm_context ctx;
    mbedtls_gcm_init(&ctx);
    int rc = mbedtls_gcm_setkey(&ctx, MBEDTLS_CIPHER_ID_AES, key, 256);
    if (rc == 0) {
        rc = mbedtls_gcm_auth_decrypt(
            &ctx, ct_len, iv, 12, aad, aad_len, tag, 16, ct, pt
        );
    }
    mbedtls_gcm_free(&ctx);
    return rc == 0;
#else
    EVP_CIPHER_CTX* ctx = EVP_CIPHER_CTX_new();
    if (!ctx) return false;
    int len = 0;
    bool ok = EVP_DecryptInit_ex(ctx, EVP_aes_256_gcm(), nullptr, nullptr, nullptr) == 1 &&
              EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_SET_IVLEN, 12, nullptr) == 1 &&
              EVP_DecryptInit_ex(ctx, nullptr, nullptr, key, iv) == 1 &&
              EVP_DecryptUpdate(ctx, nullptr, &len, aad, static_cast<int>(aad_len)) == 1 &&
              EVP_DecryptUpdate(ctx, pt, &len, ct, static_cast<int>(ct_len)) == 1 &&
              EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_SET_TAG, 16, const_cast<uint8_t*>(tag)) == 1 &&
              EVP_DecryptFinal_ex(ctx, pt + len, &len) == 1;
    EVP_CIPHER_CTX_free(ctx);
    return ok;
#endif
}

std::string base64UrlEncode(const uint8_t* data, size_t len) {
    static const char B64U[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    std::string out;
    out.reserve(((len + 2) / 3) * 4);
    for (size_t i = 0; i < len; i += 3) {
        uint32_t v = static_cast<uint32_t>(data[i]) << 16;
        if (i + 1 < len) v |= static_cast<uint32_t>(data[i + 1]) << 8;
        if (i + 2 < len) v |= static_cast<uint32_t>(data[i + 2]);
        out.push_back(B64U[(v >> 18) & 0x3F]);
        out.push_back(B64U[(v >> 12) & 0x3F]);
        if (i + 1 < len) out.push_back(B64U[(v >> 6) & 0x3F]);
        if (i + 2 < len) out.push_back(B64U[v & 0x3F]);
    }
    return out;
}

int b64UrlVal(char c) {
    if (c >= 'A' && c <= 'Z') return c - 'A';
    if (c >= 'a' && c <= 'z') return c - 'a' + 26;
    if (c >= '0' && c <= '9') return c - '0' + 52;
    if (c == '-') return 62;
    if (c == '_') return 63;
    return -1;
}

bool base64UrlDecode(const std::string& s, std::vector<uint8_t>& out) {
    out.clear();
    if (s.size() % 4 == 1) return false;
    uint32_t buf = 0;
    int bits = 0;
    for (char c : s) {
        if (c == '=') break;
        int v = b64UrlVal(c);
        if (v < 0) return false;
        buf = (buf << 6) | static_cast<uint32_t>(v);
        bits += 6;
        if (bits >= 8) {
            bits -= 8;
            out.push_back(static_cast<uint8_t>((buf >> bits) & 0xFF));
        }
    }
    return true;
}

std::string trimAscii(const std::string& s) {
    size_t a = 0;
    while (a < s.size() && isspace(static_cast<unsigned char>(s[a]))) ++a;
    size_t b = s.size();
    while (b > a && isspace(static_cast<unsigned char>(s[b - 1]))) --b;
    return s.substr(a, b - a);
}

} // namespace

void fillRandomBytes(uint8_t* out, size_t len) {
#if defined(ESP_PLATFORM)
    esp_fill_random(out, len);
#else
    RAND_bytes(out, static_cast<int>(len));
#endif
}

std::string normalizeWorkerHost(const std::string& raw) {
    std::string s = trimAscii(raw);
    for (char& c : s) c = static_cast<char>(tolower(static_cast<unsigned char>(c)));
    const char* prefixes[] = {"https://", "http://", "wss://", "ws://"};
    for (const char* p : prefixes) {
        size_t plen = strlen(p);
        if (s.compare(0, plen, p) == 0) {
            s.erase(0, plen);
            break;
        }
    }
    size_t slash = s.find('/');
    if (slash != std::string::npos) {
        s.erase(slash);
    }
    return s;
}

bool deriveGateKeyFromSecret(const std::string& raw_secret, uint8_t out_gate_key[32]) {
    std::string trimmed = trimAscii(raw_secret);
    if (trimmed.size() < 8) return false;
    return sha256Bytes(
        reinterpret_cast<const uint8_t*>(trimmed.data()),
        trimmed.size(),
        out_gate_key
    );
}

bool derivePairSubkeysEx(
    const uint8_t master_key[32],
    uint8_t out_k_e2ee[32],
    uint8_t out_room_raw[16],
    char out_room_id_hex[33]
) {
    uint8_t prk[32];
    if (!hmacSha256(
            reinterpret_cast<const uint8_t*>(HKDF_SALT),
            strlen(HKDF_SALT),
            master_key,
            32,
            prk)) {
        return false;
    }
    if (!hkdfExpand32(prk, INFO_E2EE, out_k_e2ee)) {
        memset(prk, 0, sizeof(prk));
        return false;
    }
    uint8_t room_block[32];
    if (!hkdfExpand32(prk, INFO_ROOM, room_block)) {
        memset(prk, 0, sizeof(prk));
        return false;
    }
    memcpy(out_room_raw, room_block, 16);
    bytesToLowerHex(room_block, 16, out_room_id_hex);
    memset(prk, 0, sizeof(prk));
    memset(room_block, 0, sizeof(room_block));
    return true;
}

bool derivePairSubkeys(
    const uint8_t master_key[32],
    uint8_t out_k_e2ee[32],
    char out_room_id_hex[33]
) {
    uint8_t raw[16];
    return derivePairSubkeysEx(master_key, out_k_e2ee, raw, out_room_id_hex);
}

bool computeEdgeGateHmacBytes(
    const uint8_t gate_key[32],
    const char* room_id_hex,
    char role,
    uint32_t unix_ts,
    uint8_t out_mac[32]
) {
    if (!room_id_hex || strlen(room_id_hex) != 32 || (role != 'A' && role != 'B')) {
        return false;
    }
    char canonical[96];
    int n = snprintf(
        canonical, sizeof(canonical),
        "MT1-GATE|%s|%c|%u",
        room_id_hex, role, static_cast<unsigned int>(unix_ts)
    );
    if (n <= 0 || static_cast<size_t>(n) >= sizeof(canonical)) return false;

    return hmacSha256(
        gate_key, 32,
        reinterpret_cast<const uint8_t*>(canonical),
        static_cast<size_t>(n),
        out_mac
    );
}

bool computeEdgeGateSignature(
    const uint8_t gate_key[32],
    const char* room_id_hex,
    char role,
    uint32_t unix_ts,
    char out_sig_hex[65]
) {
    uint8_t mac[32];
    if (!computeEdgeGateHmacBytes(gate_key, room_id_hex, role, unix_ts, mac)) {
        return false;
    }
    bytesToLowerHex(mac, 32, out_sig_hex);
    return true;
}

bool buildMuxSubscribeFrame(
    const uint8_t gate_key[32],
    const uint8_t room_raw[16],
    const char* room_id_hex,
    char role,
    uint32_t unix_ts,
    uint8_t out_frame[MUX_SUBSCRIBE_FRAME_LEN]
) {
    uint8_t mac[32];
    if (!computeEdgeGateHmacBytes(gate_key, room_id_hex, role, unix_ts, mac)) {
        return false;
    }
    out_frame[0] = MUX_OP_SUBSCRIBE;
    out_frame[1] = static_cast<uint8_t>(role);
    memcpy(&out_frame[2], room_raw, 16);
    writeBE32(&out_frame[18], unix_ts);
    memcpy(&out_frame[22], mac, 32);
    return true;
}

void wrapMuxStateEnvelope(
    const uint8_t room_raw[16],
    const uint8_t inner_frame[ENCRYPTED_STATE_FRAME_LEN],
    uint8_t out_mux[MUX_STATE_FRAME_LEN]
) {
    out_mux[0] = MUX_OP_STATE;
    memcpy(&out_mux[1], room_raw, 16);
    memcpy(&out_mux[17], inner_frame, ENCRYPTED_STATE_FRAME_LEN);
}

bool encryptStateFrame(
    const uint8_t k_e2ee[32],
    const char room_id_hex[33],
    char sender_role,
    uint32_t boot_epoch,
    uint32_t seq,
    const PlainTrayState& state,
    uint8_t out_frame[ENCRYPTED_STATE_FRAME_LEN]
) {
    if ((sender_role != 'A' && sender_role != 'B') || strlen(room_id_hex) != 32) {
        return false;
    }

    out_frame[0] = FRAME_TYPE_ENCRYPTED_STATE;
    out_frame[1] = static_cast<uint8_t>(sender_role);
    writeBE32(&out_frame[2], boot_epoch);
    writeBE32(&out_frame[6], seq);

    uint8_t rand2[2];
    fillRandomBytes(rand2, 2);
    uint8_t* nonce = &out_frame[10];
    nonce[0] = static_cast<uint8_t>(sender_role);
    nonce[1] = 0x01;
    writeBE32(&nonce[2], boot_epoch);
    writeBE32(&nonce[6], seq);
    nonce[10] = rand2[0];
    nonce[11] = rand2[1];

    uint8_t pt[6];
    pt[0] = state.slot_mask;
    pt[1] = state.heartbeat_phase_q8;
    writeBE32(&pt[2], state.unix_ts);

    uint8_t aad[42];
    memcpy(aad, room_id_hex, 32);
    memcpy(aad + 32, out_frame, 10);

    return aes256GcmEncrypt(
        k_e2ee, nonce,
        aad, sizeof(aad),
        pt, sizeof(pt),
        &out_frame[22],
        &out_frame[28]
    );
}

bool decryptStateFrame(
    const uint8_t k_e2ee[32],
    const char room_id_hex[33],
    char expected_peer_role,
    const uint8_t* frame,
    size_t frame_len,
    ReplayTracker& replay,
    PlainTrayState& out_state
) {
    if (!frame || frame_len != ENCRYPTED_STATE_FRAME_LEN || strlen(room_id_hex) != 32) {
        return false;
    }
    if (frame[0] != FRAME_TYPE_ENCRYPTED_STATE) return false;
    if (frame[1] != static_cast<uint8_t>(expected_peer_role)) return false;

    uint32_t boot_epoch = readBE32(&frame[2]);
    uint32_t seq        = readBE32(&frame[6]);

    uint8_t aad[42];
    memcpy(aad, room_id_hex, 32);
    memcpy(aad + 32, frame, 10);

    uint8_t pt[6];
    if (!aes256GcmDecrypt(
            k_e2ee,
            &frame[10],
            aad, sizeof(aad),
            &frame[22], 6,
            &frame[28],
            pt)) {
        return false;
    }

    if (!replay.checkAndAdvance(boot_epoch, seq)) {
        return false;
    }

    out_state.slot_mask          = pt[0];
    out_state.heartbeat_phase_q8 = pt[1];
    out_state.unix_ts            = readBE32(&pt[2]);
    return true;
}

std::string encodePairToken(
    char target_role,
    const uint8_t master_key[32],
    const uint8_t gate_key[32],
    const std::string& worker_host
) {
    std::string host = normalizeWorkerHost(worker_host);
    if ((target_role != 'A' && target_role != 'B') || host.empty() || host.size() > 64) {
        return "";
    }

    std::vector<uint8_t> raw;
    raw.reserve(67 + host.size() + 4);
    raw.push_back(TOKEN_VERSION);
    raw.push_back(static_cast<uint8_t>(target_role));
    raw.insert(raw.end(), master_key, master_key + 32);
    raw.insert(raw.end(), gate_key, gate_key + 32);
    raw.push_back(static_cast<uint8_t>(host.size()));
    raw.insert(raw.end(), host.begin(), host.end());

    uint8_t digest[32];
    if (!sha256Bytes(raw.data(), raw.size(), digest)) return "";
    raw.insert(raw.end(), digest, digest + 4);

    return std::string("MT1-") + base64UrlEncode(raw.data(), raw.size());
}

bool decodePairToken(const std::string& token, DecodedPairToken& out) {
    std::string s = trimAscii(token);
    if (s.size() < 20 || s.compare(0, 4, "MT1-") != 0) return false;

    std::vector<uint8_t> raw;
    if (!base64UrlDecode(s.substr(4), raw)) return false;
    if (raw.size() < 67 + 1 + 4) return false;

    size_t body_len = raw.size() - 4;
    uint8_t digest[32];
    if (!sha256Bytes(raw.data(), body_len, digest)) return false;
    uint8_t diff = 0;
    for (size_t i = 0; i < 4; ++i) diff |= (raw[body_len + i] ^ digest[i]);
    if (diff != 0) return false;

    if (raw[0] != TOKEN_VERSION) return false;
    char role = static_cast<char>(raw[1]);
    if (role != 'A' && role != 'B') return false;

    uint8_t host_len = raw[66];
    if (host_len == 0 || host_len > 64 || (67u + host_len) != body_len) return false;

    memset(&out, 0, sizeof(out));
    out.target_role = role;
    memcpy(out.master_key, &raw[2], 32);
    memcpy(out.gate_key, &raw[34], 32);
    memcpy(out.worker_host, &raw[67], host_len);
    out.worker_host[host_len] = '\0';

    for (size_t i = 0; i < host_len; ++i) {
        char c = out.worker_host[i];
        bool ok = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                  c == '.' || c == '-' || c == ':';
        if (!ok) return false;
    }
    return true;
}

} // namespace marble_tray
