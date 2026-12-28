#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string>

namespace marble_tray {

static constexpr uint8_t FRAME_TYPE_ENCRYPTED_STATE = 0x01;
static constexpr uint8_t FRAME_TYPE_PEER_PRESENCE   = 0x02;
static constexpr size_t  ENCRYPTED_STATE_FRAME_LEN  = 44;

// `/v2/mux` single-TLS multiplexed opcodes & envelope sizes (1..8 peers on 1 socket!)
static constexpr uint8_t MUX_OP_SUBSCRIBE           = 0x10;
static constexpr uint8_t MUX_OP_STATE               = 0x11;
static constexpr uint8_t MUX_OP_PRESENCE            = 0x12;
static constexpr uint8_t MUX_OP_OTA_CHECK           = 0x13; // [0x13] or [0x13 | room_raw(16)] -> trigger immediate OTA manifest check
static constexpr size_t  MUX_SUBSCRIBE_FRAME_LEN    = 54;   // [0x10 | role(1) | room_raw(16) | ts_be32(4) | hmac(32)]
static constexpr size_t  MUX_STATE_FRAME_LEN        = 61;   // [0x11 | room_raw(16) | encrypted_frame(44)]
static constexpr size_t  MUX_PRESENCE_FRAME_LEN     = 19;   // [0x12 | room_raw(16) | peer_role(1) | online(1)]

struct PlainTrayState {
    uint8_t  slot_mask;          // bits 0..2 = Left/Center/Right, bit 7 = sender in quiet hours
    uint8_t  heartbeat_phase_q8; // 0..255 -> 0..2*pi phase lock for "Together" heartbeat
    uint32_t unix_ts;            // Sender UTC timestamp (seconds)
};

struct DecodedPairToken {
    char     target_role;        // 'A' or 'B'
    uint8_t  master_key[32];
    uint8_t  gate_key[32];
    char     worker_host[65];
};

struct ReplayTracker {
    uint32_t last_boot_epoch  = 0;
    uint32_t last_seq         = 0;
    bool     allow_equal_once = true;

    void onReconnect() { allow_equal_once = true; }

    bool checkAndAdvance(uint32_t boot_epoch, uint32_t seq) {
        if (boot_epoch > last_boot_epoch ||
            (boot_epoch == last_boot_epoch && seq > last_seq)) {
            last_boot_epoch = boot_epoch;
            last_seq = seq;
            allow_equal_once = false;
            return true;
        }
        if (allow_equal_once && boot_epoch == last_boot_epoch && seq == last_seq && boot_epoch > 0) {
            allow_equal_once = false;
            return true;
        }
        return false;
    }
};

void fillRandomBytes(uint8_t* out, size_t len);
std::string normalizeWorkerHost(const std::string& raw);
bool deriveGateKeyFromSecret(const std::string& raw_secret, uint8_t out_gate_key[32]);

// RFC 5869 HKDF-SHA256 key separation (outputs both 16-byte binary room_raw and 32-char hex room_id)
bool derivePairSubkeysEx(
    const uint8_t master_key[32],
    uint8_t out_k_e2ee[32],
    uint8_t out_room_raw[16],
    char out_room_id_hex[33]
);

bool derivePairSubkeys(
    const uint8_t master_key[32],
    uint8_t out_k_e2ee[32],
    char out_room_id_hex[33]
);

bool computeEdgeGateHmacBytes(
    const uint8_t gate_key[32],
    const char* room_id_hex,
    char role,
    uint32_t unix_ts,
    uint8_t out_mac[32]
);

bool computeEdgeGateSignature(
    const uint8_t gate_key[32],
    const char* room_id_hex,
    char role,
    uint32_t unix_ts,
    char out_sig_hex[65]
);

// Build 54-byte `/v2/mux` room subscription frame (`0x10`)
bool buildMuxSubscribeFrame(
    const uint8_t gate_key[32],
    const uint8_t room_raw[16],
    const char* room_id_hex,
    char role,
    uint32_t unix_ts,
    uint8_t out_frame[MUX_SUBSCRIBE_FRAME_LEN]
);

// Wrap a 44-byte AES-256-GCM state frame into a 61-byte `/v2/mux` routed envelope (`0x11`)
void wrapMuxStateEnvelope(
    const uint8_t room_raw[16],
    const uint8_t inner_frame[ENCRYPTED_STATE_FRAME_LEN],
    uint8_t out_mux[MUX_STATE_FRAME_LEN]
);

bool encryptStateFrame(
    const uint8_t k_e2ee[32],
    const char room_id_hex[33],
    char sender_role,
    uint32_t boot_epoch,
    uint32_t seq,
    const PlainTrayState& state,
    uint8_t out_frame[ENCRYPTED_STATE_FRAME_LEN]
);

bool decryptStateFrame(
    const uint8_t k_e2ee[32],
    const char room_id_hex[33],
    char expected_peer_role,
    const uint8_t* frame,
    size_t frame_len,
    ReplayTracker& replay,
    PlainTrayState& out_state
);

std::string encodePairToken(
    char target_role,
    const uint8_t master_key[32],
    const uint8_t gate_key[32],
    const std::string& worker_host
);

bool decodePairToken(const std::string& token, DecodedPairToken& out);

} // namespace marble_tray
