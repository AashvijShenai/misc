export const MIN_APP_BIN_SIZE = 4096;
export const MAX_APP_BIN_SIZE = 1_900_000;
export const RELEASE_CHUNK_SIZE = 65_536; // 64 KB (well under D1's 1 MB row ceiling)
const SEMVER_RE = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/;

export function parseSemver(version: string): [number, number, number] | null {
  const m = SEMVER_RE.exec(version.trim());
  if (!m) return null;
  return [Number(m[1]), Number(m[2]), Number(m[3])];
}

export function compareSemver(a: string, b: string): number {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  if (!pa || !pb) return 0;
  for (let i = 0; i < 3; i++) {
    if (pa[i] !== pb[i]) return pa[i] > pb[i] ? 1 : -1;
  }
  return 0;
}

export function validateEsp32C3AppBinary(bytes: Uint8Array): { ok: true } | { ok: false; error: string } {
  if (bytes.byteLength < MIN_APP_BIN_SIZE) {
    return { ok: false, error: `Binary too small (${bytes.byteLength} bytes; minimum ${MIN_APP_BIN_SIZE}).` };
  }
  if (bytes.byteLength > MAX_APP_BIN_SIZE) {
    return { ok: false, error: `Binary too large (${bytes.byteLength} bytes; maximum ${MAX_APP_BIN_SIZE}).` };
  }
  if (bytes[0] !== 0xe9) {
    return {
      ok: false,
      error: `Invalid ESP-IDF image header byte (expected 0xE9, got 0x${bytes[0].toString(16).padStart(2, "0")}).`,
    };
  }
  // ESP-IDF esp_image_header_t chip_id at bytes 12..13 (little-endian): 0x0005 = ESP32-C3
  const chipId = bytes[12] | (bytes[13] << 8);
  if (chipId !== 0x0005) {
    return {
      ok: false,
      error: `Unexpected chip ID 0x${chipId.toString(16).padStart(4, "0")} (expected 0x0005 for ESP32-C3).`,
    };
  }
  // Merged 0x0 USB images embed the ESP-IDF partition table (magic 0xAA 0x50) at offset 0x8000.
  if (bytes.byteLength > 0x8001 && bytes[0x8000] === 0xaa && bytes[0x8001] === 0x50) {
    return {
      ok: false,
      error: "Rejected merged flash image (partition table magic 0xAA 0x50 found at 0x8000). Upload pebbles_v4_app.bin only.",
    };
  }
  return { ok: true };
}

export async function storeReleaseChunks(db: D1Database, version: string, bytes: Uint8Array): Promise<number> {
  const chunkCount = Math.ceil(bytes.byteLength / RELEASE_CHUNK_SIZE);
  const stmts: D1PreparedStatement[] = [];

  for (let i = 0; i < chunkCount; i++) {
    const start = i * RELEASE_CHUNK_SIZE;
    const end = Math.min(start + RELEASE_CHUNK_SIZE, bytes.byteLength);
    const slice = bytes.slice(start, end);
    stmts.push(
      db
        .prepare("INSERT INTO release_chunks (version, chunk_index, data) VALUES (?, ?, ?)")
        .bind(version, i, slice)
    );
  }

  const BATCH = 6;
  for (let i = 0; i < stmts.length; i += BATCH) {
    await db.batch(stmts.slice(i, i + BATCH));
  }
  return chunkCount;
}

function toUint8Array(raw: unknown): Uint8Array | null {
  if (raw instanceof Uint8Array) return raw;
  if (raw instanceof ArrayBuffer) return new Uint8Array(raw);
  if (Array.isArray(raw)) return new Uint8Array(raw as number[]);
  if (ArrayBuffer.isView(raw)) {
    return new Uint8Array(raw.buffer, raw.byteOffset, raw.byteLength);
  }
  return null;
}

export async function loadReleaseBytes(
  db: D1Database,
  version: string,
  chunkCount: number,
  expectedSize: number
): Promise<Uint8Array | null> {
  const out = new Uint8Array(expectedSize);
  let offset = 0;
  for (let index = 0; index < chunkCount; index++) {
    const row = await db
      .prepare("SELECT data FROM release_chunks WHERE version = ? AND chunk_index = ?")
      .bind(version, index)
      .first<{ data: unknown }>();
    const bytes = row ? toUint8Array(row.data) : null;
    if (!bytes || offset + bytes.byteLength > expectedSize) {
      return null;
    }
    out.set(bytes, offset);
    offset += bytes.byteLength;
  }
  return offset === expectedSize ? out : null;
}
