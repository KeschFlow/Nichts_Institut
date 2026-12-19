// Verschlüsselt interne Verkaufszahlen, bevor sie ins öffentliche Repo gelangen.
// AES-256-GCM, Schlüssel aus Passphrase per PBKDF2-SHA256 (600 000 Runden).
// Dasselbe Verfahren entschlüsselt die Kontrollseite im Browser (WebCrypto).
//
//   KONTROLL_SCHLUESSEL=… node verschluesseln.mjs ein.json aus.enc.json      verschlüsseln
//   KONTROLL_SCHLUESSEL=… node verschluesseln.mjs --auf aus.enc.json         entschlüsseln (Tests)
import { readFileSync, writeFileSync } from "node:fs";

const RUNDEN = 600000;
const b64 = (u) => Buffer.from(u).toString("base64");
const ub64 = (s) => new Uint8Array(Buffer.from(s, "base64"));
const enc = new TextEncoder();

async function schluessel(pass, salz, runden) {
  const basis = await crypto.subtle.importKey("raw", enc.encode(pass), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: salz, iterations: runden },
    basis, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}

const pass = process.env.KONTROLL_SCHLUESSEL || "";
if (pass.length < 16) {
  console.error("KONTROLL_SCHLUESSEL fehlt oder ist kürzer als 16 Zeichen – nichts geschrieben.");
  process.exit(2);
}
const args = process.argv.slice(2);
if (args[0] === "--auf") {
  const h = JSON.parse(readFileSync(args[1], "utf8"));
  const k = await schluessel(pass, ub64(h.salz), h.runden);
  const klar = await crypto.subtle.decrypt({ name: "AES-GCM", iv: ub64(h.iv) }, k, ub64(h.daten));
  process.stdout.write(new TextDecoder().decode(klar));
} else {
  const [ein, aus] = args;
  const salz = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const k = await schluessel(pass, salz, RUNDEN);
  const geheim = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, k, readFileSync(ein));
  writeFileSync(aus, JSON.stringify({ v: 1, verfahren: "PBKDF2-SHA256/AES-256-GCM", runden: RUNDEN,
    salz: b64(salz), iv: b64(iv), daten: b64(geheim), stand: new Date().toISOString() }) + "\n");
  console.log("Verkaufszahlen verschlüsselt gespeichert.");
}
