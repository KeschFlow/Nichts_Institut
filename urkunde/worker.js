// Institut fürs Nichts – Amtliche Nichtstun-Urkunde (2,99 €)
// Cloudflare Worker (Free-Plan, 0 € Fixkosten). Keine Abhängigkeiten.
//
//   GET /kaufen?k=ig      → legt eine Stripe-Checkout-Session an und leitet dorthin weiter
//                           (jeder Aufruf = ein Kauf-Klick, in Stripe als Session zählbar)
//   GET /urkunde?session_id=cs_…
//                         → prüft serverseitig bei Stripe: Session complete + paid + eigenes Produkt
//                           erst dann wird die personalisierte PDF-Urkunde ausgeliefert
//
// Umgebung (im Cloudflare-Dashboard, nie im Code):
//   STRIPE_KEY  Secret. Eingeschränkter Stripe-Schlüssel, Recht: Checkout Sessions = Schreiben.
//               Testmodus: rk_test_…  Live: rk_live_…
//   ZURUECK     optional, Seite für "Abbrechen" (Standard: Institut-Seite)

const PREIS_CENT = 299;
const PRODUKT = "nichts-urkunde-v1";
const SEITE = "https://keschflow.github.io/Nichts_Institut/";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === "/kaufen") return await kaufen(url, env);
      if (url.pathname === "/urkunde") return await urkunde(url, env);
      if (url.pathname === "/") return Response.redirect(SEITE, 302);
      return text(404, "Nicht vorhanden. Wie fast alles hier.");
    } catch (e) {
      return text(502, "Die Verwaltung ist kurz eingeschlafen. Bitte Seite neu laden.");
    }
  },
};

async function stripe(env, method, pfad, body) {
  const r = await fetch("https://api.stripe.com/v1/" + pfad, {
    method,
    headers: {
      Authorization: "Bearer " + env.STRIPE_KEY,
      "Content-Type": "application/x-www-form-urlencoded",
      "Stripe-Version": "2024-06-20",
    },
    body: body ? new URLSearchParams(body).toString() : undefined,
  });
  const j = await r.json();
  if (!r.ok) throw new Error((j.error && j.error.message) || "stripe " + r.status);
  return j;
}

async function kaufen(url, env) {
  const ich = url.origin;
  const quelle = (url.searchParams.get("k") || "direkt").replace(/[^a-z0-9_-]/gi, "").slice(0, 20) || "direkt";
  const s = await stripe(env, "POST", "checkout/sessions", {
    mode: "payment",
    "line_items[0][quantity]": "1",
    "line_items[0][price_data][currency]": "eur",
    "line_items[0][price_data][unit_amount]": String(PREIS_CENT),
    "line_items[0][price_data][product_data][name]": "Amtliche Nichtstun-Urkunde (PDF)",
    "line_items[0][price_data][product_data][description]":
      "Personalisierte, druckfertige Satire-Urkunde des Instituts fürs Nichts. Sofort als PDF.",
    "custom_fields[0][key]": "name",
    "custom_fields[0][label][type]": "custom",
    "custom_fields[0][label][custom]": "Name auf der Urkunde",
    "custom_fields[0][type]": "text",
    "custom_fields[0][text][maximum_length]": "40",
    "custom_text[submit][message]":
      "Satire, kein amtliches Dokument. Die Urkunde wird sofort nach Zahlung als PDF bereitgestellt; " +
      "mit dem Kauf stimmst du der sofortigen Bereitstellung zu und weißt, dass dein Widerrufsrecht damit erlischt.",
    success_url: ich + "/urkunde?session_id={CHECKOUT_SESSION_ID}",
    cancel_url: env.ZURUECK || SEITE + "#bescheid",
    "metadata[produkt]": PRODUKT,
    "metadata[quelle]": quelle,
    "payment_intent_data[metadata][produkt]": PRODUKT,
    locale: "de",
  });
  return Response.redirect(s.url, 303);
}

async function urkunde(url, env) {
  const id = url.searchParams.get("session_id") || "";
  if (!/^cs_(test|live)_[A-Za-z0-9]{10,}$/.test(id)) return text(400, "Kein gültiger Vorgang.");
  const s = await stripe(env, "GET", "checkout/sessions/" + id);
  const bezahlt = s.status === "complete" && s.payment_status === "paid" &&
    s.metadata && s.metadata.produkt === PRODUKT && s.amount_total === PREIS_CENT && s.currency === "eur";
  if (!bezahlt) return text(402, "Für diesen Vorgang liegt keine abgeschlossene Zahlung vor. Die Urkunde wird nicht ausgestellt.");
  const feld = (s.custom_fields || []).find((f) => f.key === "name");
  const name = bereinigen((feld && feld.text && feld.text.value) || "") || "Unbekannte Antragsteller:in";
  const akte = "U-" + new Date(s.created * 1000).toISOString().slice(0, 10).replace(/-/g, "") + "-" + id.slice(-6).toUpperCase();
  const datum = new Date(s.created * 1000).toLocaleDateString("de-DE", { timeZone: "Europe/Berlin", day: "2-digit", month: "2-digit", year: "numeric" });
  const pdf = urkundePdf(name, akte, datum);
  return new Response(pdf, {
    headers: {
      "Content-Type": "application/pdf",
      "Content-Disposition": `inline; filename="Nichtstun-Urkunde-${akte}.pdf"`,
      "Cache-Control": "private, no-store",
      "X-Robots-Tag": "noindex",
    },
  });
}

function text(status, msg) {
  const html = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">` +
    `<title>Institut fürs Nichts</title><body style="font-family:Courier New,monospace;background:#d1cfc7;color:#24231f;padding:40px;max-width:640px;margin:auto">` +
    `<h1 style="font-size:22px">VEB Kombinat der LPG des Nichts</h1><p>${msg}</p><p><a href="${SEITE}">Zurück zum Institut</a></p></body>`;
  return new Response(html, { status, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

// Nur Zeichen, die die PDF-Standardschrift (WinAnsi) kann; Steuerzeichen raus.
export function bereinigen(s) {
  const ok = /[A-Za-z0-9 .,'\-ÄÖÜäöüßÀ-ÿ&]/;
  return [...String(s).normalize("NFC")].filter((c) => ok.test(c)).join("").replace(/\s+/g, " ").trim().slice(0, 40);
}

// ---------- Minimaler PDF-Erzeuger (A4, Standardschriften, keine Einbettung) ----------
const WIN = { "€": 0x80, "„": 0x84, "“": 0x93, "”": 0x94, "–": 0x96, "—": 0x97, "·": 0xb7 };
function bytes(str) {
  const out = [];
  for (const c of str) {
    const code = c.codePointAt(0);
    if (WIN[c]) out.push(WIN[c]);
    else if (code < 256) out.push(code);
    else out.push(0x3f);
  }
  return out;
}
const esc = (s) => s.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");

export function urkundePdf(name, akte, datum) {
  const W = 595.28, H = 841.89, C = W / 2;
  const ops = [];
  const mitte = (t, y, font, size, farbe = "0.141 0.137 0.122") => {
    const breite = [...t].length * 0.6 * size; // Courier: 600/1000 je Zeichen
    ops.push(`BT ${farbe} rg /${font} ${size} Tf ${(C - breite / 2).toFixed(2)} ${y} Td (${esc(t)}) Tj ET`);
  };
  const links = (t, x, y, font, size) => ops.push(`BT 0.141 0.137 0.122 rg /${font} ${size} Tf ${x} ${y} Td (${esc(t)}) Tj ET`);
  // Papier + Doppelrahmen
  ops.push("0.957 0.937 0.875 rg 0 0 595.28 841.89 re f");
  ops.push("0.141 0.137 0.122 RG 2.2 w 34 34 527.28 773.89 re S 0.8 w 42 42 511.28 757.89 re S");
  mitte("VEB KOMBINAT DER LPG DES NICHTS", 760, "F2", 15);
  mitte("INSTITUT FÜRS NICHTS · ABTEILUNG URKUNDEN", 740, "F1", 10);
  ops.push("0.141 0.137 0.122 RG 1 w 80 728 m 515.28 728 l S");
  mitte("URKUNDE", 650, "F2", 52);
  mitte("Amtliche Nichtstun-Urkunde", 618, "F1", 14);
  mitte("Hiermit wird", 548, "F1", 13);
  const gross = Math.min(30, 460 / (0.6 * Math.max([...name].length, 1)));
  mitte(name, 505, "F2", Number(gross.toFixed(1)));
  ops.push("0.141 0.137 0.122 RG 0.6 w 110 492 m 485.28 492 l S");
  mitte("amtlich bescheinigt, mit voller Hingabe", 455, "F1", 13);
  mitte("nachweislich nichts getan zu haben.", 436, "F1", 13);
  mitte("Die Leistung wurde geprüft, für vollständig befunden", 390, "F1", 10.5);
  mitte("und wird ausdrücklich nicht weiter bearbeitet.", 374, "F1", 10.5);
  mitte("Planerfüllung: 100 %. Planvorgabe: null.", 350, "F1", 10.5);
  // Stempel (rot, gedreht)
  const rot = "0.596 0.173 0.161";
  ops.push(`q 1 0 0 1 410 205 cm 0.9659 0.2588 -0.2588 0.9659 0 0 cm ${rot} RG 3 w -95 -32 190 64 re S 1 w -88 -25 176 50 re S`);
  ops.push(`BT ${rot} rg /F2 13 Tf -70.2 4 Td (AMTLICH BESTÄTIGT) Tj ET BT ${rot} rg /F2 11 Tf -49.5 -14 Td (NICHTS GETAN) Tj ET Q`);
  // Unterschrift, Akte, Datum
  ops.push("0.141 0.137 0.122 RG 0.6 w 80 170 m 260 170 l S");
  links("Der Vorsitzende", 80, 156, "F1", 10);
  links("(unterschreibt bei Gelegenheit)", 80, 143, "F1", 8);
  links("Aktenzeichen: " + akte, 80, 270, "F1", 10);
  links("Ausgestellt am: " + datum, 80, 254, "F1", 10);
  mitte("Satire. Kein amtliches Dokument. Keine Rechtswirkung, auch keine andere.", 80, "F1", 8);
  mitte("keschflow.github.io/Nichts_Institut", 66, "F1", 8);

  const inhalt = bytes(ops.join("\n"));
  const objekte = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${W} ${H}] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Bold /Encoding /WinAnsiEncoding >>",
    null, // Inhalt
    "<< /Title (Amtliche Nichtstun-Urkunde) /Producer (Institut fuers Nichts) >>",
  ];
  const out = [];
  const push = (s) => out.push(...(typeof s === "string" ? bytes(s) : s));
  push("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
  const offs = [];
  objekte.forEach((o, i) => {
    offs.push(out.length);
    push(`${i + 1} 0 obj\n`);
    if (o === null) { push(`<< /Length ${inhalt.length} >>\nstream\n`); push(inhalt); push("\nendstream"); }
    else push(o);
    push("\nendobj\n");
  });
  const xref = out.length;
  push(`xref\n0 ${objekte.length + 1}\n0000000000 65535 f \n`);
  offs.forEach((o) => push(String(o).padStart(10, "0") + " 00000 n \n"));
  push(`trailer\n<< /Size ${objekte.length + 1} /Root 1 0 R /Info 7 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
  return new Uint8Array(out);
}
