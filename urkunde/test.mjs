// Lokaler Test des Workers mit nachgebildeter Stripe-API: node urkunde/test.mjs
import worker from "./worker.js";
import { writeFileSync } from "node:fs";

const sessions = {};
let zaehler = 0;
globalThis.fetch = async (u, opt) => {
  const p = new URL(u).pathname;
  if (opt.headers.Authorization !== "Bearer rk_test_dummy") return new Response('{"error":{"message":"key"}}', { status: 401 });
  if (opt.method === "POST" && p === "/v1/checkout/sessions") {
    const b = new URLSearchParams(opt.body);
    const id = "cs_test_" + "a".repeat(20) + ++zaehler;
    sessions[id] = { id, status: "open", payment_status: "unpaid", amount_total: +b.get("line_items[0][price_data][unit_amount]"),
      currency: b.get("line_items[0][price_data][currency]"), created: 1766102400,
      metadata: { produkt: b.get("metadata[produkt]"), quelle: b.get("metadata[quelle]") },
      success_url: b.get("success_url"), custom_fields: [{ key: "name", text: { value: null } }], url: "https://checkout.stripe.com/c/pay/" + id };
    return Response.json(sessions[id]);
  }
  const m = p.match(/^\/v1\/checkout\/sessions\/(.+)$/);
  if (m) return sessions[m[1]] ? Response.json(sessions[m[1]]) : new Response('{"error":{"message":"No such"}}', { status: 404 });
  return new Response("{}", { status: 404 });
};

const env = { STRIPE_KEY: "rk_test_dummy" };
const W = "https://nichts-urkunde.example.workers.dev";
const ok = (b, t) => { console.log((b ? "OK   " : "FEHL ") + t); if (!b) process.exitCode = 1; };

let r = await worker.fetch(new Request(W + "/kaufen?k=ig"), env);
ok(r.status === 303 && r.headers.get("location").startsWith("https://checkout.stripe.com/"), "Kaufen leitet zu Stripe Checkout");
const id = Object.keys(sessions)[0];
ok(sessions[id].metadata.quelle === "ig" && sessions[id].amount_total === 299, "Session: 2,99 €, Quelle ig");
ok(sessions[id].success_url === W + "/urkunde?session_id={CHECKOUT_SESSION_ID}", "Rückkehr-URL korrekt");

r = await worker.fetch(new Request(W + "/urkunde?session_id=" + id), env);
ok(r.status === 402, "Unbezahlte Session → keine Urkunde (402)");
r = await worker.fetch(new Request(W + "/urkunde?session_id=cs_test_gefaelscht12345"), env);
ok(r.status === 502 || r.status === 402, "Erfundene Session → keine Urkunde");
r = await worker.fetch(new Request(W + "/urkunde?session_id=<script>"), env);
ok(r.status === 400, "Ungültige ID → 400");

sessions[id].status = "complete"; sessions[id].payment_status = "paid";
sessions[id].custom_fields[0].text.value = "Jürgen Müßiggang (o)\\";
r = await worker.fetch(new Request(W + "/urkunde?session_id=" + id), env);
ok(r.status === 200 && r.headers.get("content-type") === "application/pdf", "Bezahlte Session → PDF");
writeFileSync(process.argv[2] || "urkunde_test.pdf", Buffer.from(await r.arrayBuffer()));

sessions[id].metadata.produkt = "anderes";
r = await worker.fetch(new Request(W + "/urkunde?session_id=" + id), env);
ok(r.status === 402, "Bezahlte Session eines anderen Produkts → keine Urkunde");
