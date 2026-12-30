#pragma once

#include <stdint.h>
#include "config_types.h"
#include "crypto.h"
#include "halos.h"
#include "storage.h"

namespace marble_tray {

class CloudSyncClient {
public:
    static constexpr uint32_t REMOTE_PING_DURATION_MS = 8000;
    static constexpr uint32_t REMOTE_HUG_DURATION_MS  = 10000;

    bool begin(const TrayConfig& cfg, ConfigStore& store);
    void loop(
        uint32_t now_ms,
        uint8_t raw_local_slot_mask,
        bool in_quiet_hours,
        uint8_t local_phase_q8,
        uint8_t local_ping_seq = 0,
        bool local_ping_is_hug = false
    );

    // Populate active slot masks (filtered by auto_rest_minutes), phase-locked heartbeats & ping ripples
    void buildHaloView(uint32_t now_ms, uint8_t local_phase_q8, MultiPeerHaloView& out_view) const;

    bool    isPeerOnline(uint8_t peer_idx) const;
    uint8_t peerRemoteMask(uint8_t peer_idx) const;
    bool    isCloudOfflineLong(uint32_t now_ms) const;
    bool    hasVerifiedCloudSinceBoot() const { return cloud_verified_since_boot_; }
    bool    consumeConnectBloomEvent();
    bool    consumeOtaCheckRequest();
    void    pauseSocketsForOta();
    int     currentLocalHour() const;

    // Multiplexed `/v2/mux` (`0x11` / `0x12`) and direct `/v1/room` (`0x01` / `0x02`) frame ingestion
    bool    ingestMuxBinaryFrame(const uint8_t* data, size_t len, uint32_t now_ms, uint8_t local_phase_q8);
    bool    ingestPeerDirectFrame(uint8_t peer_idx, const uint8_t* data, size_t len, uint32_t now_ms, uint8_t local_phase_q8);

private:
    struct PeerRuntime {
        bool          active              = false;
        uint8_t       pool_idx            = 0xFF;
        char          peer_role           = 'B';
        uint8_t       k_e2ee[32]          = {};
        uint8_t       room_raw[16]        = {};
        char          room_hex[33]        = {};
        ReplayTracker replay;
        uint32_t      tx_seq              = 0;
        uint8_t       last_sent_wire_mask = 0xFF;
        uint32_t      last_state_tx_ms    = 0;
        uint8_t       remote_slot_mask    = 0;
        uint8_t       last_remote_ping    = 0;
        bool          has_remote_ping     = false;
        bool          remote_ping_is_hug  = false;
        uint32_t      remote_ping_start_ms= 0;
        uint32_t      remote_ping_until_ms= 0;
        uint32_t      remote_rx_ms        = 0;
        bool          has_remote_state    = false;
        bool          peer_online         = false;
        int16_t       phase_offset_q8     = 0;
    };

    struct MuxSocketSlot {
        bool     in_use                 = false;
        char     worker_host[65]        = {};
        uint8_t  primary_peer_idx       = 0;
        bool     connected              = false;
        bool     connecting             = false;
        bool     extra_rooms_subscribed = false;
        uint32_t last_attempt_ms        = 0;
        uint32_t backoff_ms             = 2000;
        uint8_t  fail_streak            = 0;
        uint32_t last_ping_ms           = 0;
        uint32_t last_rx_ms             = 0;
    };

    static uint8_t encodeWireMask(uint8_t eff_mask, uint8_t ping_seq, bool is_hug = false) {
        return static_cast<uint8_t>((eff_mask & 0x07u) | ((ping_seq & 0x07u) << 3) | (is_hug ? 0x40u : 0x00u));
    }

    int  findPeerByRoomRaw(const uint8_t room_raw[16]) const;
    void stepWifi(uint32_t now_ms);
    void openMuxSocket(uint8_t mux_idx, uint32_t now_ms, uint32_t now_utc);
    void sendMuxSubscriptions(uint8_t mux_idx, uint32_t now_utc);
    void sendPeerMuxState(uint8_t peer_idx, uint32_t now_ms, uint32_t now_utc, uint8_t wire_mask, bool quiet, uint8_t local_phase_q8);
    void stepPeerHttpFallback(uint8_t peer_idx, uint32_t now_ms, uint32_t now_utc, uint8_t wire_mask, bool quiet, uint8_t local_phase_q8);

    const TrayConfig* cfg_                 = nullptr;
    ConfigStore*      store_               = nullptr;
    PeerRuntime       rt_[MAX_PEERS_CAPACITY];
    MuxSocketSlot     pool_[MAX_POOLED_MUX_SOCKETS];

    uint32_t          boot_epoch_          = 1;
    bool              epoch_ntp_upgraded_  = false;
    uint8_t           active_wifi_slot_    = 0;
    uint32_t          last_wifi_attempt_ms_= 0;
    bool              ntp_started_         = false;
    uint32_t          last_cloud_ok_ms_    = 0;
    bool              cloud_verified_since_boot_ = false;
    bool              connect_bloom_pending_     = false;
    bool              ota_check_requested_       = false;
    uint32_t          last_http_poll_ms_   = 0;
    uint8_t           http_rr_peer_        = 0;
};

} // namespace marble_tray
