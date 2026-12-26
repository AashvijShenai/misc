export async function verifyTurnstile({ token, secretKey, remoteIp, env }, fetchImpl = fetch) {
  const isDev = env?.ENVIRONMENT === "development";

  // Fail closed in production if Turnstile secret is missing.
  if (!secretKey) {
    if (isDev) {
      return { ok: true, devBypass: true };
    }
    return {
      ok: false,
      status: 503,
      error: "Anti-bot verification is not configured on the server."
    };
  }

  // Official Cloudflare always-pass dummy secret for local/test environments.
  if (secretKey === "1x0000000000000000000000000000000AA" && isDev) {
    if (!token || typeof token !== "string") {
      return { ok: false, status: 400, error: "Please complete the verification check." };
    }
    return { ok: true, devDummy: true };
  }

  if (!token || typeof token !== "string" || token.length > 2048) {
    return { ok: false, status: 400, error: "Please complete the verification check." };
  }

  const form = new URLSearchParams();
  form.set("secret", secretKey);
  form.set("response", token);
  if (remoteIp) form.set("remoteip", remoteIp);

  try {
    const res = await fetchImpl("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form.toString()
    });
    if (!res.ok) {
      return { ok: false, status: 502, error: "Verification service temporarily unavailable." };
    }
    const outcome = await res.json();
    if (!outcome.success) {
      return { ok: false, status: 403, error: "Verification check failed. Please retry." };
    }
    return { ok: true };
  } catch (err) {
    console.error("Turnstile verification error:", err?.message || err);
    return { ok: false, status: 502, error: "Could not verify request. Please retry." };
  }
}
