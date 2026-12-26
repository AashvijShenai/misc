function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatInr(paise) {
  const rupees = Math.round((Number(paise) || 0) / 100);
  return `₹${rupees.toLocaleString("en-IN")}`;
}

async function sendResendEmail(env, payload, fetchImpl = fetch) {
  if (!env?.RESEND_API_KEY || !env?.ALERT_EMAIL_FROM) {
    console.log("[email-noop]", payload.subject, "->", payload.to);
    return { skipped: true };
  }

  const res = await fetchImpl("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.RESEND_API_KEY}`,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      from: env.ALERT_EMAIL_FROM,
      to: Array.isArray(payload.to) ? payload.to : [payload.to],
      reply_to: payload.replyTo || undefined,
      subject: payload.subject,
      html: payload.html,
      text: payload.text
    })
  });

  if (!res.ok) {
    const errText = await res.text().catch(() => "");
    console.error("Resend email failed:", res.status, errText);
  }
  return { ok: res.ok };
}

export async function sendOrderEmails(env, config, order, fetchImpl = fetch) {
  const items = Array.isArray(order.items) ? order.items : [];
  const addr = order.address || {};
  const studioEmail = env?.ALERT_EMAIL_TO || config.contact?.email;

  const itemLinesText = items
    .map(
      (i) =>
        `- ${i.name} × ${i.quantity}${i.swatch ? ` [${i.swatch}]` : ""}${
          i.personalization ? ` (Note: ${i.personalization})` : ""
        } — ${formatInr(i.unitPricePaise * i.quantity)}`
    )
    .join("\n");

  const itemRowsHtml = items
    .map(
      (i) => `
      <tr>
        <td style="padding:8px 0;border-bottom:1px solid #e5e2da;">
          <strong>${escapeHtml(i.name)}</strong> × ${escapeHtml(i.quantity)}
          ${i.swatch ? `<br><span style="color:#666;font-size:12px;">Color: ${escapeHtml(i.swatch)}</span>` : ""}
          ${
            i.personalization
              ? `<br><span style="color:#666;font-size:12px;">Personalization: ${escapeHtml(i.personalization)}</span>`
              : ""
          }
        </td>
        <td style="padding:8px 0;border-bottom:1px solid #e5e2da;text-align:right;font-family:monospace;">
          ${escapeHtml(formatInr(i.unitPricePaise * i.quantity))}
        </td>
      </tr>`
    )
    .join("");

  const statusLabel = order.status === "paid" ? "Order Confirmed" : "Order Request Received";

  // 1. Customer confirmation email
  if (order.customer?.email) {
    const customerHtml = `
      <div style="font-family:sans-serif;max-width:560px;margin:0 auto;color:#181817;line-height:1.5;">
        <p style="font-size:12px;letter-spacing:0.08em;text-transform:uppercase;color:#6b6860;">${escapeHtml(
          config.brandName
        )}</p>
        <h2 style="font-weight:500;margin:0 0 12px;">${escapeHtml(statusLabel)}</h2>
        <p>Hi ${escapeHtml(order.customer.name)}, thank you for your order. Reference: <strong>${escapeHtml(
          order.id
        )}</strong>.</p>
        <table style="width:100%;border-collapse:collapse;margin:16px 0;">
          ${itemRowsHtml}
          <tr>
            <td style="padding:8px 0;color:#666;">Shipping</td>
            <td style="padding:8px 0;text-align:right;font-family:monospace;">${
              order.shippingPaise === 0 ? "Free" : escapeHtml(formatInr(order.shippingPaise))
            }</td>
          </tr>
          <tr>
            <td style="padding:10px 0;font-weight:600;border-top:1px solid #181817;">Total</td>
            <td style="padding:10px 0;text-align:right;font-weight:600;border-top:1px solid #181817;font-family:monospace;">${escapeHtml(
              formatInr(order.totalPaise)
            )}</td>
          </tr>
        </table>
        <p style="font-size:13px;color:#4a4843;">
          <strong>Ship to:</strong> ${escapeHtml(addr.line1)}${addr.line2 ? `, ${escapeHtml(addr.line2)}` : ""}, ${escapeHtml(
            addr.city
          )}, ${escapeHtml(addr.stateCode)} ${escapeHtml(addr.pincode)}
        </p>
        <p style="font-size:13px;color:#4a4843;">Estimated dispatch: ${escapeHtml(
          config.shipping?.dispatchSlaDays || "4–7 business days"
        )}. Reply to this email if you need any changes.</p>
      </div>`;

    await sendResendEmail(
      env,
      {
        to: order.customer.email,
        replyTo: studioEmail || undefined,
        subject: `${config.brandName} — ${statusLabel} (${order.id})`,
        html: customerHtml,
        text: `${statusLabel} (${order.id})\n\n${itemLinesText}\n\nTotal: ${formatInr(order.totalPaise)}\nShip to: ${
          addr.line1
        }, ${addr.city}, ${addr.stateCode} ${addr.pincode}`
      },
      fetchImpl
    );
  }

  // 2. Owner alert email
  if (studioEmail) {
    const ownerText = [
      `New ${order.status.toUpperCase()} order: ${order.id}`,
      order.razorpayPaymentId ? `Razorpay Payment ID: ${order.razorpayPaymentId}` : "",
      `Total: ${formatInr(order.totalPaise)} (Shipping: ${formatInr(order.shippingPaise)})`,
      "",
      `Customer: ${order.customer?.name} | ${order.customer?.email} | ${order.customer?.phone}`,
      `Address: ${addr.line1}${addr.line2 ? `, ${addr.line2}` : ""}, ${addr.city}, ${addr.stateCode} - ${addr.pincode}`,
      order.notes ? `Notes: ${order.notes}` : "",
      "",
      "Items:",
      itemLinesText
    ]
      .filter(Boolean)
      .join("\n");

    await sendResendEmail(
      env,
      {
        to: studioEmail,
        replyTo: order.customer?.email || undefined,
        subject: `[${order.status.toUpperCase()}] ${formatInr(order.totalPaise)} — ${order.id}`,
        html: `<pre style="font-family:monospace;white-space:pre-wrap;line-height:1.5;">${escapeHtml(
          ownerText
        )}</pre>`,
        text: ownerText
      },
      fetchImpl
    );
  }
}

export async function sendInquiryAlert(env, config, inquiry, fetchImpl = fetch) {
  const studioEmail = env?.ALERT_EMAIL_TO || config.contact?.email;
  if (!studioEmail) return { skipped: true };

  const lines = [
    `New ${inquiry.type.toUpperCase()} Inquiry (${inquiry.id})`,
    `Name: ${inquiry.name}`,
    `Email: ${inquiry.email}`,
    inquiry.phone ? `Phone: ${inquiry.phone}` : "",
    inquiry.city || inquiry.state ? `Location: ${[inquiry.city, inquiry.state].filter(Boolean).join(", ")}` : "",
    inquiry.itemSlug
      ? `${inquiry.type === "workshop" ? "Workshop" : "Referenced Piece"}: ${inquiry.itemSlug}`
      : "",
    inquiry.quantityTier
      ? `${inquiry.type === "workshop" ? "Group Format" : "Quantity Tier"}: ${inquiry.quantityTier}`
      : "",
    inquiry.budgetRange ? `Budget Range: ${inquiry.budgetRange}` : "",
    inquiry.targetDate ? `Target Date: ${inquiry.targetDate}` : "",
    inquiry.referenceUrl ? `Reference Link: ${inquiry.referenceUrl}` : "",
    "",
    "Brief:",
    inquiry.brief
  ]
    .filter(Boolean)
    .join("\n");

  return sendResendEmail(
    env,
    {
      to: studioEmail,
      replyTo: inquiry.email,
      subject: `[${inquiry.type.toUpperCase()}] Inquiry from ${inquiry.name} (${inquiry.id})`,
      html: `<pre style="font-family:monospace;white-space:pre-wrap;line-height:1.5;">${escapeHtml(lines)}</pre>`,
      text: lines
    },
    fetchImpl
  );
}
