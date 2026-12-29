export type DeviceRole = "A" | "B";
export type OtaChannel = "canary" | "stable" | "paused";
export type ReleaseChannel = "canary" | "stable";

export interface Env {
  TRAY_ROOMS: DurableObjectNamespace;
  DB: D1Database;
  WORKER_GATE_SECRET?: string;
  CF_ACCESS_TEAM_DOMAIN?: string;
  CF_ACCESS_AUD?: string;
  OWNER_EMAIL?: string;
  ENVIRONMENT?: string;
  MAX_DEVICES?: string;
  DEV_ADMIN_BYPASS_EMAIL?: string;
}

export interface PairKeyRow {
  room_hex: string;
  gate_key_hex: string;
  label: string;
  revoked: number;
  created_utc: number;
}

export interface PublicPairKey {
  room_hex: string;
  label: string;
  revoked: boolean;
  created_utc: number;
}

export interface DeviceRow {
  room_hex: string;
  role: DeviceRole;
  label: string;
  ota_channel: OtaChannel;
  online: number;
  fw_version: string;
  rssi_dbm: number | null;
  uptime_sec: number | null;
  reconnect_count: number;
  sync_event_count: number;
  first_seen_utc: number;
  last_seen_utc: number;
}

export interface ReleaseRow {
  version: string;
  channel: ReleaseChannel;
  sha256: string;
  size: number;
  force: number;
  notes: string;
  chunk_count: number;
  created_utc: number;
}

export interface AuditLogRow {
  id: number;
  timestamp_utc: number;
  actor_email: string;
  action: string;
  target: string;
  detail: string;
}

export interface DeviceTelemetry {
  fwVersion?: string;
  rssiDbm?: number | null;
  uptimeSec?: number | null;
}
