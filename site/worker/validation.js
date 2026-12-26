export const INDIAN_STATES = [
  { code: "AN", name: "Andaman and Nicobar Islands" },
  { code: "AP", name: "Andhra Pradesh" },
  { code: "AR", name: "Arunachal Pradesh" },
  { code: "AS", name: "Assam" },
  { code: "BR", name: "Bihar" },
  { code: "CH", name: "Chandigarh" },
  { code: "CG", name: "Chhattisgarh" },
  { code: "DN", name: "Dadra and Nagar Haveli and Daman and Diu" },
  { code: "DL", name: "Delhi" },
  { code: "GA", name: "Goa" },
  { code: "GJ", name: "Gujarat" },
  { code: "HR", name: "Haryana" },
  { code: "HP", name: "Himachal Pradesh" },
  { code: "JK", name: "Jammu and Kashmir" },
  { code: "JH", name: "Jharkhand" },
  { code: "KA", name: "Karnataka" },
  { code: "KL", name: "Kerala" },
  { code: "LA", name: "Ladakh" },
  { code: "LD", name: "Lakshadweep" },
  { code: "MP", name: "Madhya Pradesh" },
  { code: "MH", name: "Maharashtra" },
  { code: "MN", name: "Manipur" },
  { code: "ML", name: "Meghalaya" },
  { code: "MZ", name: "Mizoram" },
  { code: "NL", name: "Nagaland" },
  { code: "OD", name: "Odisha" },
  { code: "PY", name: "Puducherry" },
  { code: "PB", name: "Punjab" },
  { code: "RJ", name: "Rajasthan" },
  { code: "SK", name: "Sikkim" },
  { code: "TN", name: "Tamil Nadu" },
  { code: "TS", name: "Telangana" },
  { code: "TR", name: "Tripura" },
  { code: "UP", name: "Uttar Pradesh" },
  { code: "UK", name: "Uttarakhand" },
  { code: "WB", name: "West Bengal" }
];

const STATE_CODE_SET = new Set(INDIAN_STATES.map((s) => s.code));

export const MAX_JSON_BODY_BYTES = 16 * 1024; // 16 KB hard ceiling

export async function parseJsonBody(request, maxBytes = MAX_JSON_BODY_BYTES) {
  const contentType = (request.headers.get("content-type") || "").toLowerCase();
  if (!contentType.includes("application/json")) {
    return { ok: false, status: 415, error: "Expected application/json body." };
  }

  const contentLengthHeader = request.headers.get("content-length");
  if (contentLengthHeader) {
    const declared = Number(contentLengthHeader);
    if (Number.isFinite(declared) && declared > maxBytes) {
      return { ok: false, status: 413, error: "Request payload too large." };
    }
  }

  let rawBytes;
  try {
    const reader = request.body?.getReader();
    if (!reader) {
      return { ok: false, status: 400, error: "Empty request body." };
    }
    const chunks = [];
    let total = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel().catch(() => {});
        return { ok: false, status: 413, error: "Request payload too large." };
      }
      chunks.push(value);
    }
    rawBytes = new Uint8Array(total);
    let offset = 0;
    for (const chunk of chunks) {
      rawBytes.set(chunk, offset);
      offset += chunk.byteLength;
    }
  } catch {
    return { ok: false, status: 400, error: "Failed to read request body." };
  }

  try {
    const text = new TextDecoder("utf-8", { fatal: true }).decode(rawBytes);
    const data = JSON.parse(text);
    if (!data || typeof data !== "object" || Array.isArray(data)) {
      return { ok: false, status: 400, error: "JSON body must be an object." };
    }
    return { ok: true, data };
  } catch {
    return { ok: false, status: 400, error: "Malformed JSON payload." };
  }
}

export function sanitizeText(value, maxLen = 200) {
  if (typeof value !== "string") return "";
  return value
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .trim()
    .slice(0, maxLen);
}

export function isValidEmail(email) {
  return typeof email === "string" && /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email) && email.length <= 160;
}

export function normalizeIndianPhone(phone) {
  const digits = String(phone || "").replace(/[^\d]/g, "");
  if (digits.length === 10 && /^[6-9]\d{9}$/.test(digits)) return `+91${digits}`;
  if (digits.length === 12 && digits.startsWith("91") && /^[6-9]\d{9}$/.test(digits.slice(2))) {
    return `+${digits}`;
  }
  return "";
}

export function isValidPincode(pin) {
  return /^[1-9]\d{5}$/.test(String(pin || "").trim());
}

export function isValidStateCode(code) {
  return STATE_CODE_SET.has(String(code || "").trim().toUpperCase());
}

export function isStateServiceable(stateCode, serviceableStates = ["ALL"]) {
  const normalized = String(stateCode || "").trim().toUpperCase();
  if (!STATE_CODE_SET.has(normalized)) return false;
  const list = Array.isArray(serviceableStates) ? serviceableStates : ["ALL"];
  if (list.some((s) => String(s).toUpperCase() === "ALL")) return true;
  return list.some((s) => String(s).toUpperCase() === normalized);
}

export function validateOptionalHttpsUrl(rawUrl) {
  const cleaned = sanitizeText(rawUrl, 500);
  if (!cleaned) return { ok: true, value: "" };

  let parsed;
  try {
    parsed = new URL(cleaned);
  } catch {
    return { ok: false, error: "Reference link must be a valid https:// URL." };
  }

  if (parsed.protocol !== "https:") {
    return { ok: false, error: "Reference link must start with https://." };
  }

  const host = parsed.hostname.toLowerCase();
  if (
    !host ||
    host === "localhost" ||
    host.endsWith(".local") ||
    host.endsWith(".internal") ||
    /^(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[0-1])\.|0\.0\.0\.0|\[::1\])/.test(host)
  ) {
    return { ok: false, error: "Reference link must point to a public web address." };
  }

  return { ok: true, value: parsed.toString() };
}

export function validateInquiryPayload(body) {
  // Honeypot field — bots often auto-fill hidden fields
  if (sanitizeText(body.website, 100)) {
    return { ok: false, status: 400, error: "Invalid submission." };
  }

  const type = sanitizeText(body.type, 24).toLowerCase();
  if (!["custom", "bulk", "workshop", "notify_state", "waitlist"].includes(type)) {
    return { ok: false, status: 400, error: "Invalid inquiry type." };
  }

  const name = sanitizeText(body.name, 100);
  const email = sanitizeText(body.email, 160).toLowerCase();
  const phoneRaw = sanitizeText(body.phone, 24);
  const phone = phoneRaw ? normalizeIndianPhone(phoneRaw) : "";
  const city = sanitizeText(body.city, 80);
  const state = sanitizeText(body.state, 40).toUpperCase();
  const itemSlug = sanitizeText(body.itemSlug, 80).toLowerCase().replace(/[^a-z0-9-]/g, "");
  const quantityTier = sanitizeText(body.quantityTier, 40);
  const budgetRange = sanitizeText(body.budgetRange, 40);
  const targetDate = sanitizeText(body.targetDate, 20);
  const brief = sanitizeText(body.brief, 2000);

  if (name.length < 2) {
    return { ok: false, status: 400, error: "Please enter your name." };
  }
  if (!isValidEmail(email)) {
    return { ok: false, status: 400, error: "Please enter a valid email address." };
  }
  if (phoneRaw && !phone) {
    return { ok: false, status: 400, error: "Please enter a valid 10-digit Indian mobile number." };
  }
  if ((type === "custom" || type === "bulk") && brief.length < 10) {
    return { ok: false, status: 400, error: "Please add a short brief (at least 10 characters)." };
  }
  if (type === "bulk" && !quantityTier) {
    return { ok: false, status: 400, error: "Please choose an approximate quantity range." };
  }
  if (type === "workshop" && !itemSlug) {
    return { ok: false, status: 400, error: "Please select a workshop." };
  }
  if (state && !isValidStateCode(state)) {
    return { ok: false, status: 400, error: "Invalid Indian state selection." };
  }

  const urlCheck = validateOptionalHttpsUrl(body.referenceUrl);
  if (!urlCheck.ok) {
    return { ok: false, status: 400, error: urlCheck.error };
  }

  return {
    ok: true,
    value: {
      type,
      itemSlug,
      name,
      email,
      phone,
      city,
      state,
      quantityTier,
      budgetRange,
      targetDate,
      brief: brief || `Requested ${type.replace("_", " ")} update`,
      referenceUrl: urlCheck.value
    }
  };
}

export function validateOrderPayload(body, catalogMap, config, remainingSlotsMap) {
  if (sanitizeText(body.website, 100)) {
    return { ok: false, status: 400, error: "Invalid submission." };
  }

  const customer = body.customer || {};
  const address = body.address || {};

  const customerName = sanitizeText(customer.name, 100);
  const customerEmail = sanitizeText(customer.email, 160).toLowerCase();
  const customerPhone = normalizeIndianPhone(customer.phone);

  if (customerName.length < 2) {
    return { ok: false, status: 400, error: "Please enter your full name." };
  }
  if (!isValidEmail(customerEmail)) {
    return { ok: false, status: 400, error: "Please enter a valid email address." };
  }
  if (!customerPhone) {
    return { ok: false, status: 400, error: "Please enter a valid 10-digit Indian mobile number." };
  }

  const line1 = sanitizeText(address.line1, 180);
  const line2 = sanitizeText(address.line2, 180);
  const city = sanitizeText(address.city, 80);
  const stateCode = sanitizeText(address.stateCode, 4).toUpperCase();
  const pincode = sanitizeText(address.pincode, 10);

  if (line1.length < 5) {
    return { ok: false, status: 400, error: "Please enter a complete street address." };
  }
  if (city.length < 2) {
    return { ok: false, status: 400, error: "Please enter your city." };
  }
  if (!isValidStateCode(stateCode)) {
    return { ok: false, status: 400, error: "Please select a valid state." };
  }
  if (!isStateServiceable(stateCode, config.serviceableStates)) {
    return {
      ok: false,
      status: 422,
      code: "STATE_UNSERVICEABLE",
      stateCode,
      error: "We do not currently ship to the selected state. Join the shipping notification list below."
    };
  }
  if (!isValidPincode(pincode)) {
    return { ok: false, status: 400, error: "Please enter a valid 6-digit Indian PIN code." };
  }

  if (!Array.isArray(body.items) || body.items.length === 0 || body.items.length > 20) {
    return { ok: false, status: 400, error: "Cart must contain between 1 and 20 line items." };
  }

  const normalizedItems = [];
  const requestedQtyBySlug = new Map();
  let totalQty = 0;
  let subtotalPaise = 0;

  for (const rawItem of body.items) {
    if (!rawItem || typeof rawItem !== "object") {
      return { ok: false, status: 400, error: "Invalid cart item." };
    }

    const slug = sanitizeText(rawItem.slug, 80).toLowerCase();
    const qty = Number(rawItem.quantity);
    if (!Number.isInteger(qty) || qty < 1 || qty > 20) {
      return { ok: false, status: 400, error: "Each item quantity must be between 1 and 20." };
    }

    const product = catalogMap.get(slug);
    if (!product) {
      return { ok: false, status: 400, error: `Unknown item in bag: ${slug || "missing"}` };
    }
    if (product.status === "sold_out") {
      return {
        ok: false,
        status: 409,
        code: "ITEM_SOLD_OUT",
        error: `${product.name} is currently sold out.`
      };
    }

    let swatch = sanitizeText(rawItem.swatch, 60);
    if (Array.isArray(product.swatches) && product.swatches.length > 0) {
      const allowed = product.swatches.map((s) => s.name);
      if (!swatch) {
        swatch = allowed[0];
      } else if (!allowed.includes(swatch)) {
        return { ok: false, status: 400, error: `Invalid colorway "${swatch}" for ${product.name}.` };
      }
    } else {
      swatch = "";
    }

    let personalization = "";
    let extraInr = 0;
    if (product.personalization?.enabled) {
      const maxLen = Math.min(Number(product.personalization.maxLength) || 24, 60);
      personalization = sanitizeText(rawItem.personalization, maxLen);
      if (personalization) {
        extraInr = Math.max(0, Math.round(Number(product.personalization.extraInr) || 0));
      }
    }

    // Authoritative server-side pricing — client-sent price fields are ignored completely.
    const unitPriceInr = Math.round(Number(product.priceInr)) + extraInr;
    if (!Number.isFinite(unitPriceInr) || unitPriceInr <= 0) {
      return { ok: false, status: 500, error: `Invalid server pricing configuration for ${product.name}.` };
    }

    const unitPricePaise = unitPriceInr * 100;
    subtotalPaise += unitPricePaise * qty;
    totalQty += qty;
    requestedQtyBySlug.set(slug, (requestedQtyBySlug.get(slug) || 0) + qty);

    normalizedItems.push({
      slug: product.slug,
      name: product.name,
      quantity: qty,
      unitPriceInr,
      unitPricePaise,
      swatch,
      personalization
    });
  }

  if (totalQty > 50) {
    return {
      ok: false,
      status: 400,
      error: "Orders above 50 total units should be submitted via Bulk Orders for batch scheduling."
    };
  }

  for (const [slug, reqQty] of requestedQtyBySlug.entries()) {
    const remaining = remainingSlotsMap.get(slug);
    if (remaining !== null && remaining !== undefined && reqQty > remaining) {
      const product = catalogMap.get(slug);
      return {
        ok: false,
        status: 409,
        code: "INSUFFICIENT_SLOTS",
        error:
          remaining <= 0
            ? `${product.name} has reached this week's print-queue capacity. Join the waitlist or request a batch quote.`
            : `Only ${remaining} slot(s) remain this week for ${product.name}.`
      };
    }
  }

  const flatRateInr = Math.max(0, Math.round(Number(config.shipping?.flatRateInr) || 0));
  const freeAboveInr = Math.max(0, Math.round(Number(config.shipping?.freeAboveInr) || 0));
  const subtotalInr = subtotalPaise / 100;
  const shippingPaise = freeAboveInr > 0 && subtotalInr >= freeAboveInr ? 0 : flatRateInr * 100;
  const totalPaise = subtotalPaise + shippingPaise;

  return {
    ok: true,
    value: {
      customer: {
        name: customerName,
        email: customerEmail,
        phone: customerPhone
      },
      address: {
        line1,
        line2,
        city,
        stateCode,
        pincode
      },
      notes: sanitizeText(body.notes, 400),
      items: normalizedItems,
      subtotalPaise,
      shippingPaise,
      totalPaise
    }
  };
}
