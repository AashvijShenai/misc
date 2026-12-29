import type { DeviceRole, Env } from "./types.js";
import { getPairKey, isOpenRegistrationEnabled } from "./fleet.js";

export const ROOM_HEX_RE = /^[0-9a-f]{32}$/;
export const HEX64_RE = /^[0-9a-f]{64}$/;
export const MAX_CLOCK_SKEW_SEC = 120;

export const NOT_FOUND_HEADERS: Record<string, string> = {
  "Content-Type": "text/plain; charset=utf-8",
  "X-Robots-Tag": "noindex, nofollow",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
};

export const ADMIN_SECURITY_HEADERS: Record<string, string> = {
  "Content-Security-Policy":
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
  "X-Frame-Options": "DENY",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "Cache-Control": "no-store",
  "X-Robots-Tag": "noindex, nofollow",
  "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
};

export function bareNotFound(): Response {
  return new Response("Not Found", { status: 404, headers: NOT_FOUND_HEADERS });
}

export function bareUnauthorized(): Response {
  return new Response("Unauthorized", {
    status: 401,
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex, nofollow",
    },
  });
}

export function adminJson(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      ...ADMIN_SECURITY_HEADERS,
      "Content-Type": "application/json; charset=utf-8",
    },
  });
}

export function hexToBytes(hex: string): Uint8Array | null {
  if (hex.length % 2 !== 0 || !/^[0-9a-fA-F]+$/.test(hex)) return null;
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

export function bytesToLowerHex(bytes: Uint8Array): string {
  let out = "";
  for (let i = 0; i < bytes.length; i++) {
    out += bytes[i].toString(16).padStart(2, "0");
  }
  return out;
}

export async function sha256Bytes(data: Uint8Array): Promise<Uint8Array> {
  const digest = await crypto.subtle.digest("SHA-256", data);
  return new Uint8Array(digest);
}

export async function sha256Hex(data: Uint8Array): Promise<string> {
  return bytesToLowerHex(await sha256Bytes(data));
}

export async function deriveGateKeyBytes(secretRaw: string): Promise<Uint8Array | null> {
  const trimmed = secretRaw.trim();
  if (trimmed.length < 8) return null;
  return sha256Bytes(new TextEncoder().encode(trimmed));
}

export function isValidRole(value: string): value is DeviceRole {
  return value === "A" || value === "B";
}

export async function verifyHmacWithGateKey(
  gateKeyBytes: Uint8Array,
  roomId: string,
  role: DeviceRole,
  tsSec: number,
  sigBytes: Uint8Array
): Promise<boolean> {
  if (gateKeyBytes.byteLength !== 32 || sigBytes.byteLength !== 32) return false;
  const hmacKey = await crypto.subtle.importKey(
    "raw",
    gateKeyBytes,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["verify"]
  );
  const canonical = `MT1-GATE|${roomId}|${role}|${tsSec}`;
  return crypto.subtle.verify("HMAC", hmacKey, sigBytes, new TextEncoder().encode(canonical));
}

export interface DeviceAuthResult {
  ok: boolean;
  registered: boolean;
}

/**
 * Authenticates an ESP32-C3 device request against either:
 *   1. Its dedicated revocable per-pair key in `pair_keys` (if registered — never falls back to global secret), OR
 *   2. The global `WORKER_GATE_SECRET` ONLY when `allow_open_registration === '1'` in `settings`.
 *
 * Format and timestamp checks run BEFORE touching D1 so bogus traffic causes zero D1 reads.
 */
export async function authenticateDeviceBytes(
  env: Env,
  roomId: string,
  role: string,
  tsSec: number,
  sigBytes: Uint8Array
): Promise<DeviceAuthResult> {
  if (!ROOM_HEX_RE.test(roomId) || !isValidRole(role)) return { ok: false, registered: false };
  if (!Number.isInteger(tsSec) || sigBytes.byteLength !== 32) return { ok: false, registered: false };

  const nowSec = Math.floor(Date.now() / 1000);
  if (Math.abs(nowSec - tsSec) > MAX_CLOCK_SKEW_SEC) return { ok: false, registered: false };

  const pairKey = await getPairKey(env.DB, roomId);
  if (pairKey) {
    if (pairKey.revoked !== 0) return { ok: false, registered: true };
    const keyBytes = hexToBytes(pairKey.gate_key_hex);
    if (!keyBytes) return { ok: false, registered: true };
    const ok = await verifyHmacWithGateKey(keyBytes, roomId, role, tsSec, sigBytes);
    return { ok, registered: true };
  }

  const openReg = await isOpenRegistrationEnabled(env.DB);
  if (!openReg || !env.WORKER_GATE_SECRET) {
    return { ok: false, registered: false };
  }

  const globalKey = await deriveGateKeyBytes(env.WORKER_GATE_SECRET);
  if (!globalKey) return { ok: false, registered: false };
  const ok = await verifyHmacWithGateKey(globalKey, roomId, role, tsSec, sigBytes);
  return { ok, registered: false };
}

export async function authenticateDeviceHeaders(
  env: Env,
  roomId: string,
  role: string,
  request: Request
): Promise<DeviceAuthResult> {
  const tsHeader = request.headers.get("X-Tray-Timestamp");
  const sigHeader = request.headers.get("X-Tray-Auth");
  if (!tsHeader || !sigHeader || !/^\d{10}$/.test(tsHeader) || !HEX64_RE.test(sigHeader)) {
    return { ok: false, registered: false };
  }
  const sigBytes = hexToBytes(sigHeader);
  if (!sigBytes) return { ok: false, registered: false };
  return authenticateDeviceBytes(env, roomId, role, Number(tsHeader), sigBytes);
}

// ---------- Cloudflare Zero Trust Access JWT Verification (RS256, fail-closed) ----------

interface CachedJwks {
  fetchedAtMs: number;
  keys: Map<string, CryptoKey>;
}

const jwksCache = new Map<string, CachedJwks>();
const JWKS_TTL_MS = 5 * 60 * 1000;

function base64UrlToBytes(input: string): Uint8Array | null {
  if (!/^[A-Za-z0-9_-]+$/.test(input)) return null;
  const pad = input.length % 4 === 0 ? "" : "=".repeat(4 - (input.length % 4));
  const b64 = input.replace(/-/g, "+").replace(/_/g, "/") + pad;
  try {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  } catch {
    return null;
  }
}

async function fetchAccessKeys(teamDomain: string, forceRefresh = false): Promise<Map<string, CryptoKey>> {
  const now = Date.now();
  const cached = jwksCache.get(teamDomain);
  if (!forceRefresh && cached && now - cached.fetchedAtMs < JWKS_TTL_MS) {
    return cached.keys;
  }

  const res = await fetch(`https://${teamDomain}/cdn-cgi/access/certs`, {
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    throw new Error(`JWKS fetch failed (${res.status})`);
  }

  const body = (await res.json()) as { keys?: Array<JsonWebKey & { kid?: string }> };
  const map = new Map<string, CryptoKey>();
  for (const jwk of body.keys ?? []) {
    if (jwk.kty === "RSA" && jwk.kid) {
      const key = await crypto.subtle.importKey(
        "jwk",
        jwk,
        { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
        false,
        ["verify"]
      );
      map.set(jwk.kid, key);
    }
  }
  jwksCache.set(teamDomain, { fetchedAtMs: now, keys: map });
  return map;
}

function readCookie(header: string | null, name: string): string {
  if (!header) return "";
  for (const part of header.split(";")) {
    const idx = part.indexOf("=");
    if (idx < 0) continue;
    if (part.slice(0, idx).trim() === name) {
      return part.slice(idx + 1).trim();
    }
  }
  return "";
}

function isLocalDevBypass(request: Request, env: Env): boolean {
  if (env.ENVIRONMENT !== "development") return false;
  if (request.headers.get("CF-Ray")) return false;
  const expected = env.DEV_ADMIN_BYPASS_EMAIL?.trim().toLowerCase();
  if (!expected) return false;
  const ip = request.headers.get("CF-Connecting-IP");
  if (ip && ip !== "127.0.0.1" && ip !== "::1") return false;
  const provided = request.headers.get("X-Dev-Admin-Email")?.trim().toLowerCase();
  return Boolean(provided && provided === expected);
}

export async function verifyAdminRequest(
  request: Request,
  env: Env
): Promise<{ ok: true; email: string; isDevBypass: boolean } | { ok: false }> {
  if (isLocalDevBypass(request, env)) {
    return { ok: true, email: env.DEV_ADMIN_BYPASS_EMAIL!.trim().toLowerCase(), isDevBypass: true };
  }

  const teamDomain = env.CF_ACCESS_TEAM_DOMAIN?.trim().replace(/^https?:\/\//i, "").replace(/\/+$/, "");
  const expectedAud = env.CF_ACCESS_AUD?.trim();
  const ownerEmail = env.OWNER_EMAIL?.trim().toLowerCase();
  if (!teamDomain || !expectedAud || !ownerEmail) {
    // Fail closed if Access secrets are not configured.
    return { ok: false };
  }

  const token =
    request.headers.get("Cf-Access-Jwt-Assertion")?.trim() ||
    readCookie(request.headers.get("Cookie"), "CF_Authorization");
  if (!token) return { ok: false };

  const parts = token.split(".");
  if (parts.length !== 3) return { ok: false };

  const [hdrB64, payB64, sigB64] = parts;
  const hdrBytes = base64UrlToBytes(hdrB64);
  const payBytes = base64UrlToBytes(payB64);
  const sigBytes = base64UrlToBytes(sigB64);
  if (!hdrBytes || !payBytes || !sigBytes) return { ok: false };

  let header: { alg?: string; kid?: string };
  let payload: { aud?: string | string[]; iss?: string; exp?: number; nbf?: number; email?: string };
  try {
    header = JSON.parse(new TextDecoder().decode(hdrBytes));
    payload = JSON.parse(new TextDecoder().decode(payBytes));
  } catch {
    return { ok: false };
  }

  if (header.alg !== "RS256" || !header.kid) return { ok: false };

  const nowSec = Math.floor(Date.now() / 1000);
  if (typeof payload.exp !== "number" || payload.exp <= nowSec - 30) return { ok: false };
  if (typeof payload.nbf === "number" && payload.nbf > nowSec + 30) return { ok: false };
  if (payload.iss !== `https://${teamDomain}`) return { ok: false };

  const audOk = Array.isArray(payload.aud)
    ? payload.aud.includes(expectedAud)
    : payload.aud === expectedAud;
  if (!audOk) return { ok: false };

  const email = typeof payload.email === "string" ? payload.email.trim().toLowerCase() : "";
  if (!email || email !== ownerEmail) return { ok: false };

  try {
    let keys = await fetchAccessKeys(teamDomain, false);
    let key = keys.get(header.kid);
    if (!key) {
      keys = await fetchAccessKeys(teamDomain, true);
      key = keys.get(header.kid);
    }
    if (!key) return { ok: false };

    const signingInput = new TextEncoder().encode(`${hdrB64}.${payB64}`);
    const valid = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, sigBytes, signingInput);
    if (!valid) return { ok: false };
    return { ok: true, email, isDevBypass: false };
  } catch {
    return { ok: false };
  }
}

export function verifyAdminCsrf(request: Request, isDevBypass: boolean): boolean {
  const url = new URL(request.url);
  const origin = request.headers.get("Origin");
  const secFetchSite = request.headers.get("Sec-Fetch-Site");

  let originOk = origin === url.origin;
  if (!originOk && isDevBypass && origin) {
    try {
      const o = new URL(origin);
      originOk = o.hostname === "127.0.0.1" || o.hostname === "localhost";
    } catch {
      originOk = false;
    }
  }
  if (!originOk) return false;
  if (isDevBypass && !secFetchSite) return true;
  return secFetchSite === "same-origin";
}
