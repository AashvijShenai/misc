-- Pebbles Fleet Registry, Revocable Pair Keys, Chunked OTA Storage & Audit Log
-- Strict zero-knowledge boundary: NO master_key, NO K_e2ee, NO presence payloads,
-- NO end-user PII, NO Wi-Fi credentials, and NO raw client IP addresses.

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

-- Default to closed allowlist (0). Toggle to '1' only briefly during initial desk bring-up
-- with the global WORKER_GATE_SECRET, then lock back to '0' before shipping units.
INSERT OR IGNORE INTO settings (key, value) VALUES ('allow_open_registration', '0');

-- Per-pair revocable gate keys bound strictly to one 32-hex room_hex.
-- `gate_key_hex` is SHA-256(trim(pair_passphrase)) (64 lowercase hex), never returned after creation.
-- Waitlist/revocation: setting revoked = 1 immediately blocks the room with 401 without affecting any other Pebble.
CREATE TABLE IF NOT EXISTS pair_keys (
  room_hex TEXT PRIMARY KEY,
  gate_key_hex TEXT NOT NULL,
  label TEXT NOT NULL DEFAULT '',
  revoked INTEGER NOT NULL DEFAULT 0,
  created_utc INTEGER NOT NULL
);

-- 1 row per physical Pebble slot (room_hex, role).
CREATE TABLE IF NOT EXISTS devices (
  room_hex TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('A', 'B')),
  label TEXT NOT NULL DEFAULT '',
  ota_channel TEXT NOT NULL DEFAULT 'stable' CHECK (ota_channel IN ('canary', 'stable', 'paused')),
  online INTEGER NOT NULL DEFAULT 0,
  fw_version TEXT NOT NULL DEFAULT '',
  rssi_dbm INTEGER,
  uptime_sec INTEGER,
  reconnect_count INTEGER NOT NULL DEFAULT 0,
  sync_event_count INTEGER NOT NULL DEFAULT 0,
  first_seen_utc INTEGER NOT NULL,
  last_seen_utc INTEGER NOT NULL,
  PRIMARY KEY (room_hex, role)
);

CREATE INDEX IF NOT EXISTS idx_devices_channel ON devices (ota_channel);
CREATE INDEX IF NOT EXISTS idx_devices_last_seen ON devices (last_seen_utc DESC);

-- Owner-uploaded ESP32-C3 app firmware releases (`pebbles_v4_app.bin` only).
CREATE TABLE IF NOT EXISTS releases (
  version TEXT PRIMARY KEY,
  channel TEXT NOT NULL CHECK (channel IN ('canary', 'stable')),
  sha256 TEXT NOT NULL,
  size INTEGER NOT NULL,
  force INTEGER NOT NULL DEFAULT 0,
  notes TEXT NOT NULL DEFAULT '',
  chunk_count INTEGER NOT NULL,
  ready INTEGER NOT NULL DEFAULT 0,
  created_utc INTEGER NOT NULL
);

-- Raw firmware bytes split into 64 KB chunks (keeps every row well under D1's 1 MB row limit
-- and avoids needing R2 / credit-card activation on Cloudflare Free Tier).
CREATE TABLE IF NOT EXISTS release_chunks (
  version TEXT NOT NULL,
  chunk_index INTEGER NOT NULL,
  data BLOB NOT NULL,
  PRIMARY KEY (version, chunk_index),
  FOREIGN KEY (version) REFERENCES releases (version) ON DELETE CASCADE
);

-- Read-only audit trail of every owner mutation in /admin.
CREATE TABLE IF NOT EXISTS admin_audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  timestamp_utc INTEGER NOT NULL,
  actor_email TEXT NOT NULL,
  action TEXT NOT NULL,
  target TEXT NOT NULL DEFAULT '',
  detail TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_audit_ts ON admin_audit_log (timestamp_utc DESC);
