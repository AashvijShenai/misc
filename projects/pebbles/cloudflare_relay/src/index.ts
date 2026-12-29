/**
 * Zero-Knowledge E2EE Presence Relay, Fleet Registry & Owner-Only OTA Server (`pebble.sparksnstrokes.com`)
 *
 * Strict Two-Plane Isolation:
 *   - Device Plane: /v2/mux, /v1/room/:roomId, /v2/ota/manifest, /v2/ota/download, /healthz
 *       Authenticated via stateless HMAC-SHA256 (`X-Tray-Auth`, ±120s) against per-pair revocable keys
 *       (or global `WORKER_GATE_SECRET` only when `allow_open_registration` is explicitly enabled).
 *   - Owner Ops Plane: /admin, /admin/app.js, /api/admin/*
 *       Locked behind Cloudflare Zero Trust Access AND fail-closed in-Worker RS256 JWKS verification,
 *       plus `Sec-Fetch-Site` + `Origin` CSRF checks and strict CSP.
 *   - Everything Else: bare `404 Not Found` (`X-Robots-Tag: noindex, nofollow`, zero branding/redirects).
 */

import { ADMIN_HTML, ADMIN_JS } from "./admin_ui.js";
import {
  ADMIN_SECURITY_HEADERS,
  HEX64_RE,
  ROOM_HEX_RE,
  adminJson,
  authenticateDeviceBytes,
  authenticateDeviceHeaders,
  bareNotFound,
  bareUnauthorized,
  bytesToLowerHex,
  deriveGateKeyBytes,
  hexToBytes,
  isValidRole,
  sha256Hex,
  verifyAdminCsrf,
  verifyAdminRequest,
} from "./auth.js";
import {
  MAX_APP_BIN_SIZE,
  RELEASE_CHUNK_SIZE,
  compareSemver,
  loadReleaseBytes,
  parseSemver,
  storeReleaseChunks,
  validateEsp32C3AppBinary,
} from "./firmware.js";
import {
  addDeviceSyncEvents,
  deletePairKey,
  deleteRelease,
  getDevice,
  getRelease,
  getTargetReleaseForChannel,
  insertRelease,
  isOpenRegistrationEnabled,
  listAuditLogs,
  listDevices,
  listPublicPairKeys,
  listReleases,
  markReleaseReady,
  recordAudit,
  recordDeviceConnect,
  recordDeviceDisconnect,
  recordDeviceOtaPoll,
  sanitizeLabel,
  sanitizeTelemetry,
  setOpenRegistration,
  setPairKeyRevoked,
  updateDeviceMeta,
  updateRelease,
  upsertPairKey,
} from "./fleet.js";
import type { DeviceRole, Env, OtaChannel, ReleaseChannel } from "./types.js";

const FRAME_ENCRYPTED_STATE = 0x01;
const FRAME_PEER_PRESENCE = 0x02;
const ENCRYPTED_STATE_LEN = 44;

// `/v2/mux` multiplexed binary opcodes (immutable v4.2.0 firmware contract):
const MUX_OP_SUBSCRIBE = 0x10; // [0x10 | role(1B) | room_raw(16B) | ts_be32(4B) | hmac(32B)] = 54B
const MUX_OP_STATE = 0x11;     // [0x11 | room_raw(16B) | encrypted_frame(44B)]              = 61B
const MUX_OP_PRESENCE = 0x12;  // [0x12 | room_raw(16B) | peer_role(1B) | online(1B)]        = 19B
const MUX_OP_OTA_CHECK = 0x13; // [0x13] (1B) or [0x13 | room_raw(16B)] (17B)
const MUX_SUBSCRIBE_LEN = 54;
const MUX_STATE_LEN = 61;
const MAX_MUX_ROOMS = 12;

// Anti-flood & D1 write-coalescing guards
const MAX_STATE_FRAMES_PER_SEC = 5;
const SYNC_FLUSH_INTERVAL_MS = 30_000;
const MAX_ADMIN_JSON_BYTES = 16_384;
const MAX_UPLOAD_BODY_BYTES = MAX_APP_BIN_SIZE + 131_072;

const DEVICE_NO_STORE_HEADERS: Record<string, string> = {
  "Cache-Control": "no-store",
  "X-Robots-Tag": "noindex, nofollow",
  "X-Content-Type-Options": "nosniff",
};

function getMaxDevices(env: Env): number {
  const n = Number(env.MAX_DEVICES);
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : 100;
}

async function readAdminJson(request: Request): Promise<Record<string, unknown> | null> {
  const ct = (request.headers.get("Content-Type") ?? "").toLowerCase();
  if (!ct.includes("application/json")) return null;
  const cl = Number(request.headers.get("Content-Length") ?? "0");
  if (Number.isFinite(cl) && cl > MAX_ADMIN_JSON_BYTES) return null;
  try {
    const text = await request.text();
    if (text.length > MAX_ADMIN_JSON_BYTES) return null;
    const parsed = JSON.parse(text);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

interface BoundRoom {
  roomHex: string;
  role: DeviceRole;
  roomRaw: Uint8Array;
  doWs: WebSocket;
  pendingSync: number;
  lastFlushMs: number;
}

async function handleMuxUpgrade(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
  if (request.headers.get("Upgrade")?.toLowerCase() !== "websocket") {
    return new Response("Upgrade Required", { status: 426, headers: DEVICE_NO_STORE_HEADERS });
  }

  const initRoom = request.headers.get("X-Tray-Mux-Room") ?? "";
  const initRole = request.headers.get("X-Tray-Mux-Role") ?? "";

  const auth = await authenticateDeviceHeaders(env, initRoom, initRole, request);
  if (!auth.ok || !isValidRole(initRole)) {
    return bareUnauthorized();
  }

  const telemetry = sanitizeTelemetry(request);
  const maxDevices = getMaxDevices(env);

  const pair = new WebSocketPair();
  const [clientWs, edgeWs] = Object.values(pair);
  edgeWs.accept();

  const boundRooms = new Map<string, BoundRoom>();
  let windowStartMs = Date.now();
  let windowCount = 0;

  const flushSync = (bound: BoundRoom, force = false) => {
    const now = Date.now();
    if (bound.pendingSync <= 0) return;
    if (!force && now - bound.lastFlushMs < SYNC_FLUSH_INTERVAL_MS) return;
    const delta = bound.pendingSync;
    bound.pendingSync = 0;
    bound.lastFlushMs = now;
    ctx.waitUntil(addDeviceSyncEvents(env.DB, bound.roomHex, bound.role, delta).catch(() => {}));
  };

  const attachRoom = async (roomId: string, role: DeviceRole, isPrimary: boolean) => {
    const existing = boundRooms.get(roomId);
    if (existing) {
      flushSync(existing, true);
      try { existing.doWs.close(1000, "Re-subscribed"); } catch {}
      boundRooms.delete(roomId);
    }
    if (boundRooms.size >= MAX_MUX_ROOMS) return;

    const roomRaw = hexToBytes(roomId);
    if (!roomRaw || roomRaw.byteLength !== 16) return;

    const stub = env.TRAY_ROOMS.get(env.TRAY_ROOMS.idFromName(roomId));
    const doResp = await stub.fetch(`https://do.internal/v1/room/${roomId}?role=${role}`, {
      headers: { Upgrade: "websocket" },
    });
    const doWs = doResp.webSocket;
    if (!doWs) return;
    doWs.accept();

    doWs.addEventListener("message", (ev) => {
      if (typeof ev.data === "string") return;
      const inner = new Uint8Array(ev.data as ArrayBuffer);
      if (inner.byteLength === ENCRYPTED_STATE_LEN && inner[0] === FRAME_ENCRYPTED_STATE) {
        const out = new Uint8Array(MUX_STATE_LEN);
        out[0] = MUX_OP_STATE;
        out.set(roomRaw, 1);
        out.set(inner, 17);
        try { edgeWs.send(out); } catch {}
      } else if (inner.byteLength === 3 && inner[0] === FRAME_PEER_PRESENCE) {
        const out = new Uint8Array(19);
        out[0] = MUX_OP_PRESENCE;
        out.set(roomRaw, 1);
        out[17] = inner[1];
        out[18] = inner[2];
        try { edgeWs.send(out); } catch {}
      } else if (inner[0] === MUX_OP_OTA_CHECK && (inner.byteLength === 1 || inner.byteLength === 17)) {
        try { edgeWs.send(inner); } catch {}
      }
    });

    doWs.addEventListener("close", (ev) => {
      if (ev.code === 1008) {
        try { edgeWs.close(1008, "Revoked"); } catch {}
      }
    });

    boundRooms.set(roomId, {
      roomHex: roomId,
      role,
      roomRaw,
      doWs,
      pendingSync: 0,
      lastFlushMs: Date.now(),
    });

    ctx.waitUntil(
      recordDeviceConnect(env.DB, roomId, role, isPrimary ? telemetry : {}, isPrimary, maxDevices).catch(
        () => {}
      )
    );
  };

  await attachRoom(initRoom, initRole, true);

  edgeWs.addEventListener("message", async (ev) => {
    // Reply to keepalive ping directly at the edge without touching DO or D1.
    if (typeof ev.data === "string") {
      if (ev.data === "ping") {
        try { edgeWs.send("pong"); } catch {}
      }
      return;
    }

    const buf = new Uint8Array(ev.data as ArrayBuffer);
    if (buf.byteLength < 1) return;

    if (buf[0] === MUX_OP_SUBSCRIBE && buf.byteLength === MUX_SUBSCRIBE_LEN) {
      const roleChar = String.fromCharCode(buf[1]);
      if (!isValidRole(roleChar)) return;
      const roomHex = bytesToLowerHex(buf.subarray(2, 18));
      const view = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
      const tsSec = view.getUint32(18, false);
      const sigBytes = buf.subarray(22, 54);

      const subAuth = await authenticateDeviceBytes(env, roomHex, roleChar, tsSec, sigBytes);
      if (subAuth.ok) {
        await attachRoom(roomHex, roleChar, false);
      }
      return;
    }

    if (buf[0] === MUX_OP_STATE && buf.byteLength === MUX_STATE_LEN) {
      const now = Date.now();
      if (now - windowStartMs >= 1000) {
        windowStartMs = now;
        windowCount = 0;
      }
      if (windowCount >= MAX_STATE_FRAMES_PER_SEC) return;
      windowCount += 1;

      const roomHex = bytesToLowerHex(buf.subarray(1, 17));
      const bound = boundRooms.get(roomHex);
      if (!bound) return;
      const inner = buf.subarray(17, 61);
      if (inner[0] !== FRAME_ENCRYPTED_STATE || inner[1] !== bound.role.charCodeAt(0)) return;
      try {
        bound.doWs.send(inner);
        bound.pendingSync += 1;
        flushSync(bound, false);
      } catch {}
    }
  });

  let cleaned = false;
  const cleanupAll = () => {
    if (cleaned) return;
    cleaned = true;
    for (const b of boundRooms.values()) {
      flushSync(b, true);
      ctx.waitUntil(recordDeviceDisconnect(env.DB, b.roomHex, b.role).catch(() => {}));
      try { b.doWs.close(1000, "Mux closed"); } catch {}
    }
    boundRooms.clear();
  };

  edgeWs.addEventListener("close", cleanupAll);
  edgeWs.addEventListener("error", cleanupAll);

  return new Response(null, { status: 101, webSocket: clientWs });
}

async function handleOtaManifest(request: Request, env: Env, url: URL): Promise<Response> {
  if (request.method !== "GET") {
    return new Response("Method Not Allowed", { status: 405, headers: DEVICE_NO_STORE_HEADERS });
  }

  const room = url.searchParams.get("room") ?? "";
  const role = url.searchParams.get("role") ?? "";
  const fwParam = (url.searchParams.get("fw") ?? "").trim();

  const auth = await authenticateDeviceHeaders(env, room, role, request);
  if (!auth.ok || !isValidRole(role)) return bareUnauthorized();

  const telemetry = sanitizeTelemetry(request);
  const currentFw = telemetry.fwVersion || (/^[0-9A-Za-z._-]{1,24}$/.test(fwParam) ? fwParam : "");
  const device = await recordDeviceOtaPoll(
    env.DB,
    room,
    role,
    { fwVersion: currentFw || undefined, rssiDbm: telemetry.rssiDbm },
    getMaxDevices(env)
  );

  const channel: OtaChannel = device?.ota_channel ?? "stable";
  const release = await getTargetReleaseForChannel(env.DB, channel);
  if (!release) {
    return new Response(null, { status: 204, headers: DEVICE_NO_STORE_HEADERS });
  }

  if (currentFw && release.version === currentFw) {
    return new Response(null, { status: 204, headers: DEVICE_NO_STORE_HEADERS });
  }
  if (currentFw && parseSemver(currentFw) && compareSemver(release.version, currentFw) < 0 && !release.force) {
    return new Response(null, { status: 204, headers: DEVICE_NO_STORE_HEADERS });
  }

  // Include room & role in the relative download URL because ota_updater.cpp only sends
  // X-Tray-Timestamp, X-Tray-Auth, and X-Tray-FW headers on the follow-up binary GET.
  const payload = {
    version: release.version,
    url: `/v2/ota/download?ver=${encodeURIComponent(release.version)}&room=${room}&role=${role}`,
    sha256: release.sha256,
    size: release.size,
    force: release.force !== 0,
  };

  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: {
      ...DEVICE_NO_STORE_HEADERS,
      "Content-Type": "application/json; charset=utf-8",
    },
  });
}

async function handleOtaDownload(request: Request, env: Env, url: URL): Promise<Response> {
  if (request.method !== "GET") {
    return new Response("Method Not Allowed", { status: 405, headers: DEVICE_NO_STORE_HEADERS });
  }

  const ver = (url.searchParams.get("ver") ?? "").trim();
  const room = url.searchParams.get("room") ?? "";
  const role = url.searchParams.get("role") ?? "";

  if (!parseSemver(ver)) return bareNotFound();

  const auth = await authenticateDeviceHeaders(env, room, role, request);
  if (!auth.ok || !isValidRole(role)) return bareUnauthorized();

  // Only serve the version actively targeted for this device's channel (blocks scraping arbitrary versions / paused units).
  const device = await getDevice(env.DB, room, role);
  const channel: OtaChannel = device?.ota_channel ?? "stable";
  const target = await getTargetReleaseForChannel(env.DB, channel);
  if (!target || target.version !== ver) {
    return bareNotFound();
  }

  const bytes = await loadReleaseBytes(env.DB, target.version, target.chunk_count, target.size);
  if (!bytes) {
    return new Response("Firmware unavailable", { status: 500, headers: DEVICE_NO_STORE_HEADERS });
  }
  return new Response(bytes, {
    status: 200,
    headers: {
      ...DEVICE_NO_STORE_HEADERS,
      "Content-Type": "application/octet-stream",
      "Content-Encoding": "identity",
      "Content-Length": String(target.size),
    },
  });
}

// ---------- Owner Operations Plane (/admin & /api/admin/*) ----------

async function handleAdmin(request: Request, env: Env, url: URL): Promise<Response> {
  const admin = await verifyAdminRequest(request, env);
  if (!admin.ok) {
    return new Response("Forbidden", { status: 403, headers: ADMIN_SECURITY_HEADERS });
  }

  const method = request.method.toUpperCase();
  const path = url.pathname;

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method) && !verifyAdminCsrf(request, admin.isDevBypass)) {
    return adminJson({ error: "CSRF check failed." }, 403);
  }

  if (method === "GET" && (path === "/admin" || path === "/admin/")) {
    return new Response(ADMIN_HTML, {
      status: 200,
      headers: { ...ADMIN_SECURITY_HEADERS, "Content-Type": "text/html; charset=utf-8" },
    });
  }

  if (method === "GET" && path === "/admin/app.js") {
    return new Response(ADMIN_JS, {
      status: 200,
      headers: { ...ADMIN_SECURITY_HEADERS, "Content-Type": "application/javascript; charset=utf-8" },
    });
  }

  if (method === "GET" && path === "/api/admin/overview") {
    const [allowOpenRegistration, devices, pairKeys, releases, audit] = await Promise.all([
      isOpenRegistrationEnabled(env.DB),
      listDevices(env.DB),
      listPublicPairKeys(env.DB),
      listReleases(env.DB),
      listAuditLogs(env.DB, 100),
    ]);
    return adminJson({
      ownerEmail: admin.email,
      allowOpenRegistration,
      maxDevices: getMaxDevices(env),
      devices,
      pairKeys,
      releases,
      audit,
    });
  }

  if (method === "GET" && path === "/api/admin/devices") {
    return adminJson({ devices: await listDevices(env.DB) });
  }

  if (method === "PATCH" && path === "/api/admin/settings") {
    const body = await readAdminJson(request);
    if (!body || typeof body.allow_open_registration !== "boolean") {
      return adminJson({ error: "Expected boolean allow_open_registration." }, 400);
    }
    await setOpenRegistration(env.DB, body.allow_open_registration);
    await recordAudit(
      env.DB,
      admin.email,
      "settings_updated",
      "allow_open_registration",
      String(body.allow_open_registration)
    );
    return adminJson({ ok: true, allow_open_registration: body.allow_open_registration });
  }

  if (method === "POST" && path === "/api/admin/pair-keys") {
    const body = await readAdminJson(request);
    if (!body) return adminJson({ error: "Invalid JSON body." }, 400);

    const roomHex = typeof body.room_hex === "string" ? body.room_hex.trim().toLowerCase() : "";
    if (!ROOM_HEX_RE.test(roomHex)) {
      return adminJson({ error: "room_hex must be 32 lowercase hex characters." }, 400);
    }
    const label = sanitizeLabel(body.label, 80);

    let gateKeyHex = "";
    if (body.use_global_secret === true) {
      if (!env.WORKER_GATE_SECRET) {
        return adminJson({ error: "WORKER_GATE_SECRET is not configured." }, 400);
      }
      const keyBytes = await deriveGateKeyBytes(env.WORKER_GATE_SECRET);
      if (!keyBytes) return adminJson({ error: "WORKER_GATE_SECRET is invalid." }, 400);
      gateKeyHex = bytesToLowerHex(keyBytes);
    } else if (typeof body.gate_key_hex === "string" && body.gate_key_hex.trim()) {
      const candidate = body.gate_key_hex.trim().toLowerCase();
      if (!HEX64_RE.test(candidate)) {
        return adminJson({ error: "gate_key_hex must be 64 lowercase hex characters." }, 400);
      }
      gateKeyHex = candidate;
    } else if (typeof body.passphrase === "string") {
      const pass = body.passphrase.trim();
      if (pass.startsWith("MT1-")) {
        return adminJson(
          { error: "Do not send MT1- pairing tokens to the server; send only the pair gate passphrase." },
          400
        );
      }
      const keyBytes = await deriveGateKeyBytes(pass);
      if (!keyBytes) {
        return adminJson({ error: "Passphrase must be at least 8 characters." }, 400);
      }
      gateKeyHex = bytesToLowerHex(keyBytes);
    } else {
      return adminJson({ error: "Provide passphrase, gate_key_hex, or use_global_secret." }, 400);
    }

    await upsertPairKey(env.DB, roomHex, gateKeyHex, label);
    await recordAudit(
      env.DB,
      admin.email,
      "pair_key_registered",
      roomHex,
      body.use_global_secret ? "pinned global secret" : "dedicated pair key"
    );
    return adminJson({ ok: true, room_hex: roomHex }, 201);
  }

  const pkMatch = /^\/api\/admin\/pair-keys\/([0-9a-f]{32})$/.exec(path);
  if (pkMatch) {
    const roomHex = pkMatch[1];
    if (method === "PATCH") {
      const body = await readAdminJson(request);
      if (!body || typeof body.revoked !== "boolean") {
        return adminJson({ error: "Expected boolean revoked." }, 400);
      }
      const changed = await setPairKeyRevoked(env.DB, roomHex, body.revoked);
      if (!changed) return adminJson({ error: "Pair key not found." }, 404);
      if (body.revoked) {
        const stub = env.TRAY_ROOMS.get(env.TRAY_ROOMS.idFromName(roomHex));
        await stub.fetch("https://do.internal/internal/disconnect", { method: "POST" }).catch(() => {});
        await Promise.all([
          recordDeviceDisconnect(env.DB, roomHex, "A"),
          recordDeviceDisconnect(env.DB, roomHex, "B"),
        ]);
      }
      await recordAudit(
        env.DB,
        admin.email,
        body.revoked ? "pair_key_revoked" : "pair_key_restored",
        roomHex
      );
      return adminJson({ ok: true });
    }
    if (method === "DELETE") {
      const deleted = await deletePairKey(env.DB, roomHex);
      if (!deleted) return adminJson({ error: "Pair key not found." }, 404);
      const stub = env.TRAY_ROOMS.get(env.TRAY_ROOMS.idFromName(roomHex));
      await stub.fetch("https://do.internal/internal/disconnect", { method: "POST" }).catch(() => {});
      await recordAudit(env.DB, admin.email, "pair_key_deleted", roomHex);
      return adminJson({ ok: true });
    }
  }

  const devMatch = /^\/api\/admin\/devices\/([0-9a-f]{32})\/([AB])$/.exec(path);
  if (devMatch && method === "PATCH") {
    const [, roomHex, role] = devMatch;
    const body = await readAdminJson(request);
    if (!body) return adminJson({ error: "Invalid JSON body." }, 400);

    const patch: { label?: string; ota_channel?: OtaChannel } = {};
    if (body.label !== undefined) patch.label = sanitizeLabel(body.label, 80);
    if (body.ota_channel !== undefined) {
      if (body.ota_channel !== "canary" && body.ota_channel !== "stable" && body.ota_channel !== "paused") {
        return adminJson({ error: "ota_channel must be canary, stable, or paused." }, 400);
      }
      patch.ota_channel = body.ota_channel;
    }

    const updated = await updateDeviceMeta(env.DB, roomHex, role as DeviceRole, patch);
    if (!updated) return adminJson({ error: "Device not found." }, 404);

    if (patch.label !== undefined) {
      await recordAudit(env.DB, admin.email, "label_updated", `${roomHex}:${role}`, patch.label);
    }
    if (patch.ota_channel !== undefined) {
      await recordAudit(env.DB, admin.email, "channel_changed", `${roomHex}:${role}`, patch.ota_channel);
    }
    return adminJson({ ok: true });
  }

  if (method === "POST" && path === "/api/admin/releases") {
    const cl = Number(request.headers.get("Content-Length") ?? "0");
    if (Number.isFinite(cl) && cl > MAX_UPLOAD_BODY_BYTES) {
      return adminJson({ error: "Upload exceeds maximum firmware payload size." }, 413);
    }

    let fd: FormData;
    try {
      fd = await request.formData();
    } catch {
      return adminJson({ error: "Expected multipart/form-data upload." }, 400);
    }

    const version = String(fd.get("version") ?? "").trim();
    if (!parseSemver(version)) {
      return adminJson({ error: "version must be semantic MAJOR.MINOR.PATCH (e.g. 4.3.0)." }, 400);
    }

    const channelRaw = String(fd.get("channel") ?? "canary").trim();
    if (channelRaw !== "canary" && channelRaw !== "stable") {
      return adminJson({ error: "channel must be canary or stable." }, 400);
    }
    const channel: ReleaseChannel = channelRaw;
    const notes = sanitizeLabel(fd.get("notes") ?? "", 240);
    const force = String(fd.get("force") ?? "") === "true" || String(fd.get("force") ?? "") === "1";

    const file = fd.get("file") as unknown as Blob | string | null;
    if (!file || typeof file === "string" || typeof file.arrayBuffer !== "function") {
      return adminJson({ error: "Missing firmware file field." }, 400);
    }

    if (await getRelease(env.DB, version)) {
      return adminJson({ error: `Release ${version} already exists.` }, 409);
    }

    const bytes = new Uint8Array(await file.arrayBuffer());
    const check = validateEsp32C3AppBinary(bytes);
    if (!check.ok) {
      return adminJson({ error: check.error }, 400);
    }

    const sha256 = await sha256Hex(bytes);
    const chunkCount = Math.ceil(bytes.byteLength / RELEASE_CHUNK_SIZE);
    await insertRelease(env.DB, {
      version,
      channel,
      sha256,
      size: bytes.byteLength,
      force: force ? 1 : 0,
      notes,
      chunk_count: chunkCount,
    });
    try {
      await storeReleaseChunks(env.DB, version, bytes);
      await markReleaseReady(env.DB, version);
    } catch (err) {
      await deleteRelease(env.DB, version).catch(() => {});
      throw err;
    }

    await recordAudit(
      env.DB,
      admin.email,
      "release_uploaded",
      version,
      `channel=${channel} size=${bytes.byteLength} force=${force}`
    );
    return adminJson(
      { ok: true, release: { version, channel, sha256, size: bytes.byteLength, force } },
      201
    );
  }

  const relMatch = /^\/api\/admin\/releases\/([^/]+)$/.exec(path);
  if (relMatch) {
    const version = decodeURIComponent(relMatch[1]).trim();
    if (!parseSemver(version)) return adminJson({ error: "Invalid semver." }, 400);

    if (method === "PATCH") {
      const body = await readAdminJson(request);
      if (!body) return adminJson({ error: "Invalid JSON body." }, 400);
      const patch: { channel?: ReleaseChannel; force?: boolean; notes?: string } = {};
      if (body.channel !== undefined) {
        if (body.channel !== "canary" && body.channel !== "stable") {
          return adminJson({ error: "channel must be canary or stable." }, 400);
        }
        patch.channel = body.channel;
      }
      if (typeof body.force === "boolean") patch.force = body.force;
      if (typeof body.notes === "string") patch.notes = sanitizeLabel(body.notes, 240);

      const updated = await updateRelease(env.DB, version, patch);
      if (!updated) return adminJson({ error: "Release not found." }, 404);
      await recordAudit(env.DB, admin.email, "release_promoted", version, JSON.stringify(patch));
      return adminJson({ ok: true });
    }

    if (method === "DELETE") {
      const deleted = await deleteRelease(env.DB, version);
      if (!deleted) return adminJson({ error: "Release not found." }, 404);
      await recordAudit(env.DB, admin.email, "release_deleted", version);
      return adminJson({ ok: true });
    }
  }

  if (method === "POST" && path === "/api/admin/ota/push") {
    const body = await readAdminJson(request);
    if (!body) return adminJson({ error: "Invalid JSON body." }, 400);

    const scope = body.scope;
    const targets: Array<{ room_hex: string; role: DeviceRole | "all" }> = [];

    if (scope === "device") {
      const room = typeof body.room_hex === "string" ? body.room_hex.trim().toLowerCase() : "";
      const role = typeof body.role === "string" ? body.role : "";
      if (!ROOM_HEX_RE.test(room) || !isValidRole(role)) {
        return adminJson({ error: "Invalid room_hex or role." }, 400);
      }
      targets.push({ room_hex: room, role });
    } else if (scope === "room") {
      const room = typeof body.room_hex === "string" ? body.room_hex.trim().toLowerCase() : "";
      if (!ROOM_HEX_RE.test(room)) return adminJson({ error: "Invalid room_hex." }, 400);
      targets.push({ room_hex: room, role: "all" });
    } else if (scope === "channel") {
      const channel = body.channel;
      if (channel !== "canary" && channel !== "stable") {
        return adminJson({ error: "channel must be canary or stable." }, 400);
      }
      const [devices, keys] = await Promise.all([listDevices(env.DB), listPublicPairKeys(env.DB)]);
      const revoked = new Set(keys.filter((k) => k.revoked).map((k) => k.room_hex));
      for (const d of devices) {
        if (d.ota_channel === channel && !revoked.has(d.room_hex)) {
          targets.push({ room_hex: d.room_hex, role: d.role });
        }
      }
    } else {
      return adminJson({ error: "scope must be device, room, or channel." }, 400);
    }

    let socketsPushed = 0;
    for (const t of targets) {
      const stub = env.TRAY_ROOMS.get(env.TRAY_ROOMS.idFromName(t.room_hex));
      const res = await stub
        .fetch(`https://do.internal/internal/ota-push?room=${t.room_hex}&role=${t.role}`, {
          method: "POST",
        })
        .catch(() => null);
      if (res?.ok) {
        const j = (await res.json().catch(() => ({ pushed: 0 }))) as { pushed?: number };
        socketsPushed += Number(j.pushed) || 0;
      }
    }

    await recordAudit(
      env.DB,
      admin.email,
      "ota_push_triggered",
      String(scope === "channel" ? body.channel : body.room_hex ?? ""),
      `targets=${targets.length} pushed=${socketsPushed}`
    );
    return adminJson({ ok: true, targets: targets.length, socketsPushed });
  }

  return adminJson({ error: "Not Found" }, 404);
}

// ---------- Main Worker Entrypoint ----------

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    const path = url.pathname;

    if (path === "/healthz" && request.method === "GET") {
      return new Response("ok", {
        status: 200,
        headers: { ...DEVICE_NO_STORE_HEADERS, "Content-Type": "text/plain; charset=utf-8" },
      });
    }

    // Owner Operations Plane (strictly isolated, fail-closed)
    if (path === "/admin" || path.startsWith("/admin/") || path.startsWith("/api/admin/")) {
      return handleAdmin(request, env, url);
    }

    // Device Plane
    if (path === "/v2/mux") {
      return handleMuxUpgrade(request, env, ctx);
    }

    if (path === "/v2/ota/manifest") {
      return handleOtaManifest(request, env, url);
    }

    if (path === "/v2/ota/download") {
      return handleOtaDownload(request, env, url);
    }

    const roomMatch = /^\/v1\/room\/([0-9a-f]{32})$/.exec(path);
    if (roomMatch) {
      const roomId = roomMatch[1];
      const role = url.searchParams.get("role") ?? "";
      if (!ROOM_HEX_RE.test(roomId) || !isValidRole(role)) {
        return new Response("Bad Request", { status: 400, headers: DEVICE_NO_STORE_HEADERS });
      }
      const auth = await authenticateDeviceHeaders(env, roomId, role, request);
      if (!auth.ok) return bareUnauthorized();

      const stub = env.TRAY_ROOMS.get(env.TRAY_ROOMS.idFromName(roomId));
      const resp = await stub.fetch(request);
      if (request.method === "PUT" && resp.status === 204) {
        const telemetry = sanitizeTelemetry(request);
        ctx.waitUntil(
          recordDeviceOtaPoll(env.DB, roomId, role, telemetry, getMaxDevices(env))
            .then(() => addDeviceSyncEvents(env.DB, roomId, role, 1))
            .catch(() => {})
        );
      }
      return resp;
    }

    // Silent bare 404 for /, /robots.txt, /favicon.ico, and any unknown path
    return bareNotFound();
  },
} satisfies ExportedHandler<Env>;

// ---------- Hibernatable SQLite Durable Object (1 isolated room per room_hex) ----------

export class TrayRoomDO implements DurableObject {
  private readonly ctx: DurableObjectState;

  constructor(ctx: DurableObjectState, _env: Env) {
    this.ctx = ctx;
    this.ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
  }

  private peerRoleOf(role: DeviceRole): DeviceRole {
    return role === "A" ? "B" : "A";
  }

  private makePresenceFrame(peerRole: DeviceRole, online: boolean): Uint8Array {
    return new Uint8Array([FRAME_PEER_PRESENCE, peerRole.charCodeAt(0), online ? 0x01 : 0x00]);
  }

  private isValidEncryptedFrameForRole(bytes: Uint8Array, expectedSender: DeviceRole): boolean {
    return (
      bytes.byteLength === ENCRYPTED_STATE_LEN &&
      bytes[0] === FRAME_ENCRYPTED_STATE &&
      bytes[1] === expectedSender.charCodeAt(0)
    );
  }

  async fetch(request: Request): Promise<Response> {
    const url = new URL(request.url);

    // Internal-only admin triggers (never routed from public fetch)
    if (request.method === "POST" && url.pathname === "/internal/ota-push") {
      const roleParam = url.searchParams.get("role") ?? "all";
      const roomHex = url.searchParams.get("room") ?? "";
      const roomRaw = ROOM_HEX_RE.test(roomHex) ? hexToBytes(roomHex) : null;
      const frame = roomRaw ? new Uint8Array(17) : new Uint8Array([MUX_OP_OTA_CHECK]);
      if (roomRaw) {
        frame[0] = MUX_OP_OTA_CHECK;
        frame.set(roomRaw, 1);
      }

      const sockets =
        roleParam === "A" || roleParam === "B"
          ? this.ctx.getWebSockets(roleParam)
          : this.ctx.getWebSockets();
      let pushed = 0;
      for (const ws of sockets) {
        try {
          ws.send(frame);
          pushed += 1;
        } catch {}
      }
      return new Response(JSON.stringify({ pushed }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }

    if (request.method === "POST" && url.pathname === "/internal/disconnect") {
      for (const ws of this.ctx.getWebSockets()) {
        try { ws.close(1008, "Revoked"); } catch {}
      }
      return new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }

    const role: DeviceRole = url.searchParams.get("role") === "B" ? "B" : "A";
    const peerRole = this.peerRoleOf(role);

    if (request.headers.get("Upgrade")?.toLowerCase() === "websocket") {
      const pair = new WebSocketPair();
      const [clientWs, serverWs] = Object.values(pair);

      for (const oldWs of this.ctx.getWebSockets(role)) {
        try { oldWs.close(1000, "Superseded by newer session"); } catch {}
      }

      this.ctx.acceptWebSocket(serverWs, [role]);

      const peerSockets = this.ctx.getWebSockets(peerRole);
      const onlineNotice = this.makePresenceFrame(role, true);
      for (const pws of peerSockets) {
        try { pws.send(onlineNotice); } catch {}
      }

      serverWs.send(this.makePresenceFrame(peerRole, peerSockets.length > 0));
      const cachedPeerBlob = await this.ctx.storage.get<ArrayBuffer>(`state_${peerRole}`);
      if (cachedPeerBlob && cachedPeerBlob.byteLength === ENCRYPTED_STATE_LEN) {
        serverWs.send(cachedPeerBlob);
      }

      return new Response(null, { status: 101, webSocket: clientWs });
    }

    if (request.method === "PUT") {
      const buf = await request.arrayBuffer();
      const bytes = new Uint8Array(buf);
      if (!this.isValidEncryptedFrameForRole(bytes, role)) {
        return new Response("Invalid frame envelope", { status: 400 });
      }
      await this.ctx.storage.put(`state_${role}`, buf);
      for (const pws of this.ctx.getWebSockets(peerRole)) {
        try { pws.send(buf); } catch {}
      }
      return new Response(null, { status: 204 });
    }

    if (request.method === "GET") {
      const cachedPeerBlob = await this.ctx.storage.get<ArrayBuffer>(`state_${peerRole}`);
      if (!cachedPeerBlob) {
        return new Response(null, { status: 204 });
      }
      return new Response(cachedPeerBlob, {
        status: 200,
        headers: {
          "Content-Type": "application/octet-stream",
          "Cache-Control": "no-store",
          "X-Peer-Online": this.ctx.getWebSockets(peerRole).length > 0 ? "1" : "0",
        },
      });
    }

    return new Response("Method Not Allowed", { status: 405 });
  }

  async webSocketMessage(ws: WebSocket, message: ArrayBuffer | string): Promise<void> {
    if (typeof message === "string") return;

    const tags = this.ctx.getTags(ws);
    const role: DeviceRole | null = tags[0] === "B" ? "B" : tags[0] === "A" ? "A" : null;
    if (!role) {
      ws.close(1008, "Missing role tag");
      return;
    }

    const bytes = new Uint8Array(message);
    if (!this.isValidEncryptedFrameForRole(bytes, role)) return;

    await this.ctx.storage.put(`state_${role}`, message);
    const peerRole = this.peerRoleOf(role);
    for (const pws of this.ctx.getWebSockets(peerRole)) {
      try { pws.send(message); } catch {}
    }
  }

  async webSocketClose(ws: WebSocket, code: number, reason: string, _wasClean: boolean): Promise<void> {
    await this.notifyPeerOfflineIfLastSocket(ws);
    try { ws.close(code, reason); } catch {}
  }

  async webSocketError(ws: WebSocket, _error: unknown): Promise<void> {
    await this.notifyPeerOfflineIfLastSocket(ws);
    try { ws.close(1011, "Socket error"); } catch {}
  }

  private async notifyPeerOfflineIfLastSocket(closingWs: WebSocket): Promise<void> {
    const tags = this.ctx.getTags(closingWs);
    const role: DeviceRole | null = tags[0] === "B" ? "B" : tags[0] === "A" ? "A" : null;
    if (!role) return;

    const remainingSameRole = this.ctx.getWebSockets(role).filter((s) => s !== closingWs);
    if (remainingSameRole.length === 0) {
      const peerRole = this.peerRoleOf(role);
      const offlineNotice = this.makePresenceFrame(role, false);
      for (const pws of this.ctx.getWebSockets(peerRole)) {
        try { pws.send(offlineNotice); } catch {}
      }
    }
  }
}
