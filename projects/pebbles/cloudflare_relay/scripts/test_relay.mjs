#!/usr/bin/env node
/**
 * Integration & security verification suite for `pebble-relay`.
 * Run against a live local `wrangler dev` instance:
 *   LIVE_URL=http://127.0.0.1:8788 DEV_ADMIN_EMAIL=owner@example.com DEV_GATE_SECRET=... node scripts/test_relay.mjs
 */

import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DIST_DIR = path.resolve(__dirname, "../../firmware/dist");
const APP_BIN_PATH = path.join(DIST_DIR, "pebbles_v4_app.bin");
const MERGED_BIN_PATH = path.join(DIST_DIR, "pebbles_v4_merged.bin");

const LIVE_URL = (process.env.LIVE_URL || "").replace(/\/+$/, "");
const ADMIN_EMAIL = process.env.DEV_ADMIN_EMAIL || "owner@example.com";
const GLOBAL_SECRET = process.env.DEV_GATE_SECRET || "dev-only-change-me-at-least-16-chars";

function sha256(buf) {
  return crypto.createHash("sha256").update(buf).digest();
}

function sha256Hex(buf) {
  return crypto.createHash("sha256").update(buf).digest("hex");
}

function signDevice(secretRaw, roomHex, role, tsSec = Math.floor(Date.now() / 1000)) {
  const gateKey = sha256(Buffer.from(secretRaw.trim(), "utf8"));
  const canonical = `MT1-GATE|${roomHex}|${role}|${tsSec}`;
  const sig = crypto.createHmac("sha256", gateKey).update(canonical, "utf8").digest("hex");
  return { "X-Tray-Timestamp": String(tsSec), "X-Tray-Auth": sig };
}

function adminHeaders(extra = {}) {
  return {
    "X-Dev-Admin-Email": ADMIN_EMAIL,
    Origin: LIVE_URL,
    "Sec-Fetch-Site": "same-origin",
    ...extra,
  };
}

let passed = 0;
async function test(name, fn) {
  await fn();
  passed += 1;
  console.log(`  PASS  ${name}`);
}

if (!LIVE_URL) {
  console.error("Set LIVE_URL (e.g. http://127.0.0.1:8788) before running test_relay.mjs.");
  process.exit(1);
}

console.log(`\nRunning pebble-relay Security, Relay & OTA Tests against ${LIVE_URL}...\n`);

const ROOM_1 = "11111111111111111111111111111111";
const ROOM_2 = "22222222222222222222222222222222";
const ROOM_UNKNOWN = "99999999999999999999999999999999";
const PAIR_1_PASS = "pb-unit-test-pair-one-secret";
const PAIR_2_PASS = "pb-unit-test-pair-two-secret";

await test("1. Silent root, robots.txt, and unknown paths return bare 404 with noindex; /healthz returns 200 ok", async () => {
  for (const p of ["/", "/robots.txt", "/favicon.ico", "/nope"]) {
    const res = await fetch(`${LIVE_URL}${p}`, { redirect: "manual" });
    assert.equal(res.status, 404, `Expected 404 for ${p}`);
    assert.equal(res.headers.get("X-Robots-Tag"), "noindex, nofollow");
    assert.equal(await res.text(), "Not Found");
  }
  const hz = await fetch(`${LIVE_URL}/healthz`, { redirect: "manual" });
  assert.equal(hz.status, 200);
  assert.equal(await hz.text(), "ok");
});

await test("2. Admin plane fails closed with 403 without auth and enforces CSRF on mutations", async () => {
  for (const p of ["/admin", "/admin/app.js", "/api/admin/overview", "/api/admin/devices"]) {
    const res = await fetch(`${LIVE_URL}${p}`, { redirect: "manual" });
    assert.equal(res.status, 403, `Expected 403 unauthenticated for ${p}`);
    assert.equal(res.headers.get("Access-Control-Allow-Origin"), null);
    assert.equal(res.headers.get("X-Robots-Tag"), "noindex, nofollow");
  }

  // Wrong dev email still rejected
  const badEmail = await fetch(`${LIVE_URL}/api/admin/overview`, {
    headers: { "X-Dev-Admin-Email": "attacker@example.com" },
  });
  assert.equal(badEmail.status, 403);

  // Forged JWT still rejected
  const badJwt = await fetch(`${LIVE_URL}/api/admin/overview`, {
    headers: { "Cf-Access-Jwt-Assertion": "eyJhbGciOiJSUzI1NiIsImtpZCI6IngifQ.eyJlbWFpbCI6Im93bmVyQGV4YW1wbGUuY29tIn0.AAAA" },
  });
  assert.equal(badJwt.status, 403);

  // Admin HTML & JS serve with strict CSP
  const htmlRes = await fetch(`${LIVE_URL}/admin`, { headers: adminHeaders() });
  assert.equal(htmlRes.status, 200);
  assert.ok((htmlRes.headers.get("Content-Security-Policy") || "").includes("script-src 'self'"));
  const jsRes = await fetch(`${LIVE_URL}/admin/app.js`, { headers: adminHeaders() });
  assert.equal(jsRes.status, 200);

  // Missing Origin on mutation fails CSRF with 403
  const noOrigin = await fetch(`${LIVE_URL}/api/admin/settings`, {
    method: "PATCH",
    headers: { "X-Dev-Admin-Email": ADMIN_EMAIL, "Content-Type": "application/json" },
    body: JSON.stringify({ allow_open_registration: true }),
  });
  assert.equal(noOrigin.status, 403);

  // Cross-site Sec-Fetch-Site fails CSRF
  const crossSite = await fetch(`${LIVE_URL}/api/admin/settings`, {
    method: "PATCH",
    headers: {
      "X-Dev-Admin-Email": ADMIN_EMAIL,
      Origin: LIVE_URL,
      "Sec-Fetch-Site": "cross-site",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ allow_open_registration: true }),
  });
  assert.equal(crossSite.status, 403);
});

await test("3. Strict allowlist rejects unknown rooms even with valid global WORKER_GATE_SECRET & rejects MT1- uploads", async () => {
  const closedRes = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_UNKNOWN}&role=A&fw=4.2.0`, {
    headers: signDevice(GLOBAL_SECRET, ROOM_UNKNOWN, "A"),
    redirect: "manual",
  });
  assert.equal(closedRes.status, 401);

  // Ensure server refuses MT1- pairing tokens on pair-keys endpoint
  const mt1Res = await fetch(`${LIVE_URL}/api/admin/pair-keys`, {
    method: "POST",
    headers: adminHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ room_hex: ROOM_1, passphrase: "MT1-fake-token-must-never-be-stored" }),
  });
  assert.equal(mt1Res.status, 400);

  // Register dedicated keys for ROOM_1 and ROOM_2
  for (const [room, pass, label] of [
    [ROOM_1, PAIR_1_PASS, "Test Pair 1"],
    [ROOM_2, PAIR_2_PASS, "Test Pair 2"],
  ]) {
    const r = await fetch(`${LIVE_URL}/api/admin/pair-keys`, {
      method: "POST",
      headers: adminHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ room_hex: room, passphrase: pass, label }),
    });
    assert.equal(r.status, 201);
  }

  // Overview must NEVER expose gate_key_hex
  const ov = await (await fetch(`${LIVE_URL}/api/admin/overview`, { headers: adminHeaders() })).json();
  assert.equal(ov.pairKeys[0].gate_key_hex, undefined);
  assert.ok(!JSON.stringify(ov).includes(PAIR_1_PASS));
});

await test("4. Per-pair key scoping, clock skew, and /v1/room PUT/GET relay", async () => {
  // ROOM_1 with ROOM_2's passphrase must fail
  const wrongKey = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.2.0`, {
    headers: signDevice(PAIR_2_PASS, ROOM_1, "A"),
  });
  assert.equal(wrongKey.status, 401);

  // Expired timestamp (>120s skew) must fail
  const oldTs = Math.floor(Date.now() / 1000) - 300;
  const stale = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.2.0`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "A", oldTs),
  });
  assert.equal(stale.status, 401);

  // Valid ROOM_1 Role A manifest returns 204 when no release is uploaded yet
  const ok204 = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.2.0`, {
    headers: { ...signDevice(PAIR_1_PASS, ROOM_1, "A"), "X-Tray-FW": "4.2.0", "X-Tray-RSSI": "-57" },
    redirect: "manual",
  });
  assert.equal(ok204.status, 204);

  // Valid /v1/room PUT from Role A and GET from Role B (44-byte opaque frame)
  const frame = Buffer.alloc(44, 0x42);
  frame[0] = 0x01;
  frame[1] = "A".charCodeAt(0);
  const putRes = await fetch(`${LIVE_URL}/v1/room/${ROOM_1}?role=A`, {
    method: "PUT",
    headers: { ...signDevice(PAIR_1_PASS, ROOM_1, "A"), "Content-Type": "application/octet-stream" },
    body: frame,
  });
  assert.equal(putRes.status, 204);

  // Role spoofing (frame[1] == 'A' uploaded as role=B) must fail
  const spoofRes = await fetch(`${LIVE_URL}/v1/room/${ROOM_1}?role=B`, {
    method: "PUT",
    headers: { ...signDevice(PAIR_1_PASS, ROOM_1, "B"), "Content-Type": "application/octet-stream" },
    body: frame,
  });
  assert.equal(spoofRes.status, 400);

  const getRes = await fetch(`${LIVE_URL}/v1/room/${ROOM_1}?role=B`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "B"),
  });
  assert.equal(getRes.status, 200);
  assert.equal(getRes.headers.get("X-Peer-Online"), "0");
  const gotBuf = Buffer.from(await getRes.arrayBuffer());
  assert.deepEqual(gotBuf, frame);
});

await test("5. OTA rejects real pebbles_v4_merged.bin, accepts real pebbles_v4_app.bin, and streams exact SHA-256", async () => {
  assert.ok(fs.existsSync(APP_BIN_PATH), `Missing ${APP_BIN_PATH}`);
  assert.ok(fs.existsSync(MERGED_BIN_PATH), `Missing ${MERGED_BIN_PATH}`);

  const mergedBytes = fs.readFileSync(MERGED_BIN_PATH);
  const badFd = new FormData();
  badFd.set("version", "4.3.0");
  badFd.set("channel", "canary");
  badFd.set("file", new File([mergedBytes], "pebbles_v4_merged.bin", { type: "application/octet-stream" }));
  const mergedRes = await fetch(`${LIVE_URL}/api/admin/releases`, {
    method: "POST",
    headers: adminHeaders(),
    body: badFd,
  });
  assert.equal(mergedRes.status, 400, "Merged flash image must be rejected");
  const mergedErr = await mergedRes.json();
  assert.ok(/merged/i.test(mergedErr.error));

  // Upload real pebbles_v4_app.bin as canary 4.3.0
  const appBytes = fs.readFileSync(APP_BIN_PATH);
  const expectedSha = sha256Hex(appBytes);
  const okFd = new FormData();
  okFd.set("version", "4.3.0");
  okFd.set("channel", "canary");
  okFd.set("notes", "Test canary build");
  okFd.set("file", new File([appBytes], "pebbles_v4_app.bin", { type: "application/octet-stream" }));
  const upRes = await fetch(`${LIVE_URL}/api/admin/releases`, {
    method: "POST",
    headers: adminHeaders(),
    body: okFd,
  });
  assert.equal(upRes.status, 201);
  const upJson = await upRes.json();
  assert.equal(upJson.release.sha256, expectedSha);
  assert.equal(upJson.release.size, appBytes.byteLength);

  // Stable device (ROOM_1:A) must NOT see canary 4.3.0
  const stablePoll = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.2.0`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "A"),
  });
  assert.equal(stablePoll.status, 204);

  // Move ROOM_1:A to canary channel + label
  const patchDev = await fetch(`${LIVE_URL}/api/admin/devices/${ROOM_1}/A`, {
    method: "PATCH",
    headers: adminHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ ota_channel: "canary", label: "Desk Canary A" }),
  });
  assert.equal(patchDev.status, 200);

  // Canary device now gets manifest JSON with &room=...&role=A relative URL
  const canaryPoll = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.2.0`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "A"),
    redirect: "manual",
  });
  assert.equal(canaryPoll.status, 200);
  const manifest = await canaryPoll.json();
  assert.equal(manifest.version, "4.3.0");
  assert.equal(manifest.url, `/v2/ota/download?ver=4.3.0&room=${ROOM_1}&role=A`);
  assert.equal(manifest.sha256, expectedSha);
  assert.equal(manifest.size, appBytes.byteLength);
  assert.equal(manifest.force, false);

  // Stream the binary directly with zero redirects and exact Content-Length
  const dlRes = await fetch(`${LIVE_URL}${manifest.url}`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "A"),
    redirect: "manual",
  });
  assert.equal(dlRes.status, 200);
  assert.equal(Number(dlRes.headers.get("Content-Length")), appBytes.byteLength);
  const dlBuf = Buffer.from(await dlRes.arrayBuffer());
  assert.equal(dlBuf.byteLength, appBytes.byteLength);
  assert.equal(sha256Hex(dlBuf), expectedSha);

  // Already-on-4.3.0 device gets 204 (anti-loop)
  const sameVer = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.3.0`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "A"),
  });
  assert.equal(sameVer.status, 204);

  // Stable device ROOM_2:A must NOT be allowed to download canary binary directly
  const blockedDl = await fetch(`${LIVE_URL}/v2/ota/download?ver=4.3.0&room=${ROOM_2}&role=A`, {
    headers: signDevice(PAIR_2_PASS, ROOM_2, "A"),
  });
  assert.equal(blockedDl.status, 404);

  // Clean up test release
  const delRel = await fetch(`${LIVE_URL}/api/admin/releases/4.3.0`, {
    method: "DELETE",
    headers: adminHeaders(),
  });
  assert.equal(delRel.status, 200);
});

await test("6. Revoking ROOM_1 blocks ROOM_1 immediately without affecting ROOM_2", async () => {
  const rev = await fetch(`${LIVE_URL}/api/admin/pair-keys/${ROOM_1}`, {
    method: "PATCH",
    headers: adminHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ revoked: true }),
  });
  assert.equal(rev.status, 200);

  const r1 = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_1}&role=A&fw=4.2.0`, {
    headers: signDevice(PAIR_1_PASS, ROOM_1, "A"),
  });
  assert.equal(r1.status, 401);

  const r2 = await fetch(`${LIVE_URL}/v2/ota/manifest?room=${ROOM_2}&role=A&fw=4.2.0`, {
    headers: signDevice(PAIR_2_PASS, ROOM_2, "A"),
  });
  assert.equal(r2.status, 204);

  // Test OTA push endpoint executes cleanly (0 active sockets in REST test)
  const push = await fetch(`${LIVE_URL}/api/admin/ota/push`, {
    method: "POST",
    headers: adminHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ scope: "channel", channel: "stable" }),
  });
  assert.equal(push.status, 200);
  const pj = await push.json();
  assert.equal(pj.ok, true);
  assert.equal(pj.socketsPushed, 0);

  // Verify audit log recorded mutations
  const ov = await (await fetch(`${LIVE_URL}/api/admin/overview`, { headers: adminHeaders() })).json();
  const actions = new Set(ov.audit.map((a) => a.action));
  assert.ok(actions.has("pair_key_registered"));
  assert.ok(actions.has("pair_key_revoked"));
  assert.ok(actions.has("release_uploaded"));
  assert.ok(actions.has("release_deleted"));
  assert.ok(actions.has("ota_push_triggered"));
});

console.log(`\nAll ${passed} tests passed.\n`);
