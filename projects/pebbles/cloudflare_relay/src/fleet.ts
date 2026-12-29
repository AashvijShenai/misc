import { compareSemver } from "./firmware.js";
import type {
  AuditLogRow,
  DeviceRole,
  DeviceRow,
  DeviceTelemetry,
  OtaChannel,
  PairKeyRow,
  PublicPairKey,
  ReleaseChannel,
  ReleaseRow,
} from "./types.js";

export function nowUtcSec(): number {
  return Math.floor(Date.now() / 1000);
}

export function sanitizeTelemetry(request: Request): DeviceTelemetry {
  const fwRaw = (request.headers.get("X-Tray-FW") ?? "").trim();
  const fwVersion = /^[0-9A-Za-z._-]{1,24}$/.test(fwRaw) ? fwRaw : undefined;

  const rssiRaw = request.headers.get("X-Tray-RSSI");
  let rssiDbm: number | null | undefined = undefined;
  if (rssiRaw !== null && /^-?\d{1,3}$/.test(rssiRaw.trim())) {
    const n = Number(rssiRaw.trim());
    if (n >= -120 && n <= 0) rssiDbm = n;
  }

  const upRaw = request.headers.get("X-Tray-Uptime");
  let uptimeSec: number | null | undefined = undefined;
  if (upRaw !== null && /^\d{1,9}$/.test(upRaw.trim())) {
    const n = Number(upRaw.trim());
    if (n >= 0 && n <= 315_360_000) uptimeSec = n;
  }

  return { fwVersion, rssiDbm, uptimeSec };
}

export function sanitizeLabel(raw: unknown, maxLen = 80): string {
  if (typeof raw !== "string") return "";
  return raw.replace(/[\u0000-\u001F\u007F]/g, "").trim().slice(0, maxLen);
}

// ---------- Settings ----------

export async function isOpenRegistrationEnabled(db: D1Database): Promise<boolean> {
  const row = await db
    .prepare("SELECT value FROM settings WHERE key = 'allow_open_registration'")
    .first<{ value: string }>();
  return row?.value === "1";
}

export async function setOpenRegistration(db: D1Database, enabled: boolean): Promise<void> {
  await db
    .prepare(
      `INSERT INTO settings (key, value) VALUES ('allow_open_registration', ?)
       ON CONFLICT(key) DO UPDATE SET value = excluded.value`
    )
    .bind(enabled ? "1" : "0")
    .run();
}

// ---------- Pair Keys ----------

export async function getPairKey(db: D1Database, roomHex: string): Promise<PairKeyRow | null> {
  return db
    .prepare("SELECT room_hex, gate_key_hex, label, revoked, created_utc FROM pair_keys WHERE room_hex = ?")
    .bind(roomHex)
    .first<PairKeyRow>();
}

export async function listPublicPairKeys(db: D1Database): Promise<PublicPairKey[]> {
  const res = await db
    .prepare("SELECT room_hex, label, revoked, created_utc FROM pair_keys ORDER BY created_utc DESC")
    .all<{ room_hex: string; label: string; revoked: number; created_utc: number }>();
  return (res.results ?? []).map((r) => ({
    room_hex: r.room_hex,
    label: r.label,
    revoked: r.revoked !== 0,
    created_utc: r.created_utc,
  }));
}

export async function upsertPairKey(
  db: D1Database,
  roomHex: string,
  gateKeyHex: string,
  label: string
): Promise<void> {
  await db
    .prepare(
      `INSERT INTO pair_keys (room_hex, gate_key_hex, label, revoked, created_utc)
       VALUES (?, ?, ?, 0, ?)
       ON CONFLICT(room_hex) DO UPDATE SET
         gate_key_hex = excluded.gate_key_hex,
         label = CASE WHEN excluded.label <> '' THEN excluded.label ELSE pair_keys.label END,
         revoked = 0`
    )
    .bind(roomHex, gateKeyHex, label, nowUtcSec())
    .run();
}

export async function setPairKeyRevoked(
  db: D1Database,
  roomHex: string,
  revoked: boolean
): Promise<boolean> {
  const res = await db
    .prepare("UPDATE pair_keys SET revoked = ? WHERE room_hex = ?")
    .bind(revoked ? 1 : 0, roomHex)
    .run();
  return (res.meta?.changes ?? 0) > 0;
}

export async function deletePairKey(db: D1Database, roomHex: string): Promise<boolean> {
  const res = await db.prepare("DELETE FROM pair_keys WHERE room_hex = ?").bind(roomHex).run();
  return (res.meta?.changes ?? 0) > 0;
}

// ---------- Devices ----------

export async function getDevice(
  db: D1Database,
  roomHex: string,
  role: DeviceRole
): Promise<DeviceRow | null> {
  return db
    .prepare("SELECT * FROM devices WHERE room_hex = ? AND role = ?")
    .bind(roomHex, role)
    .first<DeviceRow>();
}

export async function listDevices(db: D1Database): Promise<DeviceRow[]> {
  const res = await db
    .prepare("SELECT * FROM devices ORDER BY last_seen_utc DESC, room_hex ASC, role ASC")
    .all<DeviceRow>();
  return res.results ?? [];
}

async function canInsertDevice(db: D1Database, maxDevices: number): Promise<boolean> {
  if (maxDevices <= 0) return true;
  const row = await db.prepare("SELECT COUNT(*) AS cnt FROM devices").first<{ cnt: number }>();
  return (Number(row?.cnt) || 0) < maxDevices;
}

export async function recordDeviceConnect(
  db: D1Database,
  roomHex: string,
  role: DeviceRole,
  telemetry: DeviceTelemetry,
  incrementReconnect: boolean,
  maxDevices: number
): Promise<void> {
  const now = nowUtcSec();
  const existing = await getDevice(db, roomHex, role);
  if (existing) {
    await db
      .prepare(
        `UPDATE devices SET
           online = 1,
           fw_version = COALESCE(?, fw_version),
           rssi_dbm = COALESCE(?, rssi_dbm),
           uptime_sec = COALESCE(?, uptime_sec),
           reconnect_count = reconnect_count + ?,
           last_seen_utc = ?
         WHERE room_hex = ? AND role = ?`
      )
      .bind(
        telemetry.fwVersion ?? null,
        telemetry.rssiDbm ?? null,
        telemetry.uptimeSec ?? null,
        incrementReconnect ? 1 : 0,
        now,
        roomHex,
        role
      )
      .run();
    return;
  }

  if (!(await canInsertDevice(db, maxDevices))) return;

  await db
    .prepare(
      `INSERT OR IGNORE INTO devices (
         room_hex, role, label, ota_channel, online,
         fw_version, rssi_dbm, uptime_sec, reconnect_count, sync_event_count,
         first_seen_utc, last_seen_utc
       ) VALUES (?, ?, '', 'stable', 1, ?, ?, ?, ?, 0, ?, ?)`
    )
    .bind(
      roomHex,
      role,
      telemetry.fwVersion ?? "",
      telemetry.rssiDbm ?? null,
      telemetry.uptimeSec ?? null,
      incrementReconnect ? 1 : 0,
      now,
      now
    )
    .run();
}

export async function recordDeviceDisconnect(
  db: D1Database,
  roomHex: string,
  role: DeviceRole
): Promise<void> {
  await db
    .prepare("UPDATE devices SET online = 0, last_seen_utc = ? WHERE room_hex = ? AND role = ?")
    .bind(nowUtcSec(), roomHex, role)
    .run();
}

export async function addDeviceSyncEvents(
  db: D1Database,
  roomHex: string,
  role: DeviceRole,
  delta: number
): Promise<void> {
  if (delta <= 0) return;
  await db
    .prepare(
      `UPDATE devices SET
         sync_event_count = sync_event_count + ?,
         last_seen_utc = ?
       WHERE room_hex = ? AND role = ?`
    )
    .bind(Math.floor(delta), nowUtcSec(), roomHex, role)
    .run();
}

export async function recordDeviceOtaPoll(
  db: D1Database,
  roomHex: string,
  role: DeviceRole,
  telemetry: DeviceTelemetry,
  maxDevices: number
): Promise<DeviceRow | null> {
  const now = nowUtcSec();
  const existing = await getDevice(db, roomHex, role);
  if (existing) {
    await db
      .prepare(
        `UPDATE devices SET
           fw_version = COALESCE(?, fw_version),
           rssi_dbm = COALESCE(?, rssi_dbm),
           last_seen_utc = ?
         WHERE room_hex = ? AND role = ?`
      )
      .bind(telemetry.fwVersion ?? null, telemetry.rssiDbm ?? null, now, roomHex, role)
      .run();
    return {
      ...existing,
      fw_version: telemetry.fwVersion ?? existing.fw_version,
      rssi_dbm: telemetry.rssiDbm ?? existing.rssi_dbm,
      last_seen_utc: now,
    };
  }

  if (!(await canInsertDevice(db, maxDevices))) return null;

  await db
    .prepare(
      `INSERT OR IGNORE INTO devices (
         room_hex, role, label, ota_channel, online,
         fw_version, rssi_dbm, uptime_sec, reconnect_count, sync_event_count,
         first_seen_utc, last_seen_utc
       ) VALUES (?, ?, '', 'stable', 0, ?, ?, NULL, 0, 0, ?, ?)`
    )
    .bind(roomHex, role, telemetry.fwVersion ?? "", telemetry.rssiDbm ?? null, now, now)
    .run();
  return getDevice(db, roomHex, role);
}

export async function updateDeviceMeta(
  db: D1Database,
  roomHex: string,
  role: DeviceRole,
  patch: { label?: string; ota_channel?: OtaChannel }
): Promise<boolean> {
  const sets: string[] = [];
  const binds: unknown[] = [];
  if (patch.label !== undefined) {
    sets.push("label = ?");
    binds.push(patch.label);
  }
  if (patch.ota_channel !== undefined) {
    sets.push("ota_channel = ?");
    binds.push(patch.ota_channel);
  }
  if (sets.length === 0) return false;
  binds.push(roomHex, role);
  const res = await db
    .prepare(`UPDATE devices SET ${sets.join(", ")} WHERE room_hex = ? AND role = ?`)
    .bind(...binds)
    .run();
  return (res.meta?.changes ?? 0) > 0;
}

// ---------- Releases ----------

export async function listReleases(db: D1Database): Promise<ReleaseRow[]> {
  const res = await db.prepare("SELECT * FROM releases WHERE ready = 1").all<ReleaseRow>();
  return (res.results ?? []).sort((a, b) => compareSemver(b.version, a.version));
}

export async function getRelease(db: D1Database, version: string): Promise<ReleaseRow | null> {
  return db.prepare("SELECT * FROM releases WHERE version = ?").bind(version).first<ReleaseRow>();
}

export async function getTargetReleaseForChannel(
  db: D1Database,
  channel: OtaChannel
): Promise<ReleaseRow | null> {
  if (channel === "paused") return null;
  const all = await listReleases(db);
  const eligible =
    channel === "canary"
      ? all.filter((r) => r.channel === "canary" || r.channel === "stable")
      : all.filter((r) => r.channel === "stable");
  if (eligible.length === 0) return null;

  // Prefer explicit `force` rollback on the exact channel first, then newest `force`, then highest semver.
  const exactForced = eligible
    .filter((r) => r.force !== 0 && r.channel === channel)
    .sort((a, b) => b.created_utc - a.created_utc);
  if (exactForced.length > 0) return exactForced[0];

  const anyForced = eligible
    .filter((r) => r.force !== 0)
    .sort((a, b) => b.created_utc - a.created_utc);
  if (anyForced.length > 0) return anyForced[0];

  return eligible[0];
}

export async function insertRelease(
  db: D1Database,
  row: Omit<ReleaseRow, "created_utc">
): Promise<void> {
  await db
    .prepare(
      `INSERT INTO releases (version, channel, sha256, size, force, notes, chunk_count, ready, created_utc)
       VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)`
    )
    .bind(
      row.version,
      row.channel,
      row.sha256,
      row.size,
      row.force,
      row.notes,
      row.chunk_count,
      nowUtcSec()
    )
    .run();
}

export async function markReleaseReady(db: D1Database, version: string): Promise<void> {
  await db.prepare("UPDATE releases SET ready = 1 WHERE version = ?").bind(version).run();
}

export async function updateRelease(
  db: D1Database,
  version: string,
  patch: { channel?: ReleaseChannel; force?: boolean; notes?: string }
): Promise<boolean> {
  const sets: string[] = [];
  const binds: unknown[] = [];
  if (patch.channel !== undefined) {
    sets.push("channel = ?");
    binds.push(patch.channel);
  }
  if (patch.force !== undefined) {
    sets.push("force = ?");
    binds.push(patch.force ? 1 : 0);
  }
  if (patch.notes !== undefined) {
    sets.push("notes = ?");
    binds.push(patch.notes);
  }
  if (sets.length === 0) return false;
  binds.push(version);
  const res = await db
    .prepare(`UPDATE releases SET ${sets.join(", ")} WHERE version = ?`)
    .bind(...binds)
    .run();
  return (res.meta?.changes ?? 0) > 0;
}

export async function deleteRelease(db: D1Database, version: string): Promise<boolean> {
  // Delete chunks explicitly as well as relying on ON DELETE CASCADE (PRAGMA foreign_keys safety).
  await db.prepare("DELETE FROM release_chunks WHERE version = ?").bind(version).run();
  const res = await db.prepare("DELETE FROM releases WHERE version = ?").bind(version).run();
  return (res.meta?.changes ?? 0) > 0;
}

// ---------- Audit Log ----------

export async function recordAudit(
  db: D1Database,
  actorEmail: string,
  action: string,
  target = "",
  detail = ""
): Promise<void> {
  await db
    .prepare(
      `INSERT INTO admin_audit_log (timestamp_utc, actor_email, action, target, detail)
       VALUES (?, ?, ?, ?, ?)`
    )
    .bind(nowUtcSec(), actorEmail, action, target.slice(0, 120), detail.slice(0, 240))
    .run();
}

export async function listAuditLogs(db: D1Database, limit = 100): Promise<AuditLogRow[]> {
  const capped = Math.max(1, Math.min(250, Math.floor(limit)));
  const res = await db
    .prepare("SELECT * FROM admin_audit_log ORDER BY timestamp_utc DESC, id DESC LIMIT ?")
    .bind(capped)
    .all<AuditLogRow>();
  return res.results ?? [];
}
