// Abnahme der Kernfunktionen im echten Browser gegen die Live-Seite (oder --url=<adresse>).
// Einrichtung: cd pruefung && npm install && npx playwright install chromium
// Aufruf: node pruefung/abnahme.mjs <funktion> [--url=https://…]
// Ergebnis: pruefung/nachweise/<funktion>.json (+ Screenshots/Dateien), Exit-Code 0 nur bei Erfolg.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
const { chromium, devices } = createRequire(import.meta.url)("playwright");

const funktion = process.argv[2];
const URL_ = (process.argv.find((a) => a.startsWith("--url=")) || "").slice(6) || "https://keschflow.github.io/Nichts_Institut/";
const DIR = path.join(path.dirname(new URL(import.meta.url).pathname), "nachweise");
fs.mkdirSync(DIR, { recursive: true });
const proxy = process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: "localhost,127.0.0.1" } : undefined;
const ERG = { funktion, url: URL_, zeit: new Date().toISOString(), pruefungen: [] };
const ok = (bed, text, info) => { ERG.pruefungen.push({ ok: !!bed, text, ...(info !== undefined ? { info } : {}) }); console.log((bed ? "OK   " : "FEHL ") + text + (info !== undefined ? " · " + JSON.stringify(info).slice(0, 200) : "")); };

async function seite(browser, geraet = {}) {
  const ctx = await browser.newContext({ locale: "de-DE", acceptDownloads: true, ...geraet });
  const page = await ctx.newPage();
  const fehler = [];
  page.on("console", (m) => { if (m.type() === "error") fehler.push("console: " + m.text()); });
  page.on("pageerror", (e) => fehler.push("pageerror: " + e.message));
  page.on("requestfailed", (r) => fehler.push("request: " + r.url() + " " + (r.failure()?.errorText || "")));
  page.on("response", (r) => { if (r.status() >= 400) fehler.push("http " + r.status() + ": " + r.url()); });
  const antwort = await page.goto(URL_, { waitUntil: "networkidle", timeout: 60000 });
  return { ctx, page, fehler, antwort };
}

const PRUEF = {
  async oeffentliche_website(browser) {
    // Build: letzter GitHub-Pages-Lauf erfolgreich und Live-Seite = index.html auf main
    try {
      const lauf = JSON.parse(execFileSync("gh", ["api", "repos/KeschFlow/Nichts_Institut/actions/runs?branch=main&per_page=10", "--jq", '[.workflow_runs[]|select(.name=="pages build and deployment")][0]|{sha:.head_sha,status,conclusion}'], { encoding: "utf8" }));
      ok(lauf.status === "completed" && lauf.conclusion === "success", "Build: letzter Pages-Build auf main erfolgreich", lauf);
      const repo = execFileSync("gh", ["api", `repos/KeschFlow/Nichts_Institut/contents/index.html?ref=${lauf.sha}`, "--jq", ".content"], { encoding: "utf8" });
      const live = await (await fetch(URL_)).text();
      ok(Buffer.from(repo.replace(/\s/g, ""), "base64").toString("utf8") === live, "Build: Live-Seite entspricht exakt dem gebauten Stand", lauf.sha.slice(0, 7));
    } catch (e) { ok(false, "Build-Status nicht ermittelbar", e.message.slice(0, 200)); }
    for (const [name, geraet] of [["desktop", { viewport: { width: 1366, height: 900 } }], ["mobil", devices["iPhone 13"]]]) {
      const { ctx, page, fehler, antwort } = await seite(browser, geraet);
      ok(antwort.status() === 200, `${name}: Startseite lädt (HTTP 200)`, antwort.status());
      await page.screenshot({ path: path.join(DIR, `website_${name}.png`), fullPage: false });
      const h1 = page.locator("h1").first();
      ok(await h1.isVisible() && (await h1.innerText()).replace(/\s+/g, " ").includes("Wir machen nichts. Aber richtig."), `${name}: Überschrift „Wir machen nichts. Aber richtig.“ sichtbar`);
      const ueberlauf = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      ok(ueberlauf <= 1, `${name}: kein horizontales Überlaufen`, { ueberlauf });
      const ziele = await page.evaluate(() => [...document.querySelectorAll('a[href^="#"]')].map((a) => a.getAttribute("href")).filter((h) => h.length > 1));
      const ohneZiel = await page.evaluate((zs) => zs.filter((h) => !document.getElementById(decodeURIComponent(h.slice(1)))), [...new Set(ziele)]);
      ok(ziele.length > 0 && ohneZiel.length === 0, `${name}: alle ${new Set(ziele).size} Sprungziele der Navigation existieren`, { ohneZiel });
      for (const h of [...new Set(ziele)]) {
        const link = page.locator(`a[href="${h}"]:visible`).first();
        if (!(await link.count())) continue;
        await link.click();
        await page.waitForTimeout(700);
        const imBild = await page.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return r.top < window.innerHeight && r.bottom > 0; }, decodeURIComponent(h.slice(1)));
        ok(imBild && (await page.evaluate(() => location.hash)) === h, `${name}: Klick auf ${h} springt zum Abschnitt`);
      }
      const interneLinks = await page.evaluate(() => [...document.querySelectorAll("a[href]")].map((a) => a.href).filter((h) => h.startsWith(location.origin) && !h.includes("#")));
      for (const l of [...new Set(interneLinks)]) {
        const r = await ctx.request.get(l);
        ok(r.status() === 200, `${name}: interner Link erreichbar ${l.replace(URL_, "/")}`, r.status());
      }
      ok(fehler.length === 0, `${name}: keine Konsolen-, Seiten- oder Ladefehler`, fehler);
      await ctx.close();
    }
  },
  async kostenloser_bescheid(browser) {
    const { ctx, page, fehler } = await seite(browser, devices["iPhone 13"]);
    const heute = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Berlin" }).format(new Date()).replaceAll("-", "");
    ok(await page.locator("#topic").isVisible() && await page.locator("#issue").isVisible(), "Formular: Eingabefeld und Antrags-Knopf sichtbar");
    ok(await page.locator("#download-case").isDisabled() && await page.locator("#share-case").isDisabled(), "Vor dem Antrag: Teilen/Download gesperrt");
    await page.locator("#topic").fill("den Abwasch <b>sofort</b>");
    await page.locator("#issue").click();
    const nr = await page.locator("#case-number").textContent();
    ok(new RegExp(`^Aktenzeichen N-${heute}-0001$`).test(nr), "Generierung: Aktenzeichen mit heutigem Amtstag", nr);
    ok((await page.locator("#case-topic").innerText()) === "Heute vertage ich: den Abwasch <b>sofort</b>", "Anzeige: Eingabe erscheint im Bescheid (als Text, kein HTML)");
    const h = await page.locator("#case-heading").innerText(), body = await page.locator("#case-body").innerText();
    const paar = await page.evaluate(() => { const h = document.getElementById("case-heading").textContent, b = document.getElementById("case-body").textContent; return officialLines.some((l) => l[0] === h && l[1] === b); });
    ok(paar && body.length > 10, "Anzeige: Amtsspruch und Begründung sind ein Paar aus dem hinterlegten Katalog", h);
    ok((await page.locator("#case-stamp").innerText()) === "BEARBEITUNG ERFOLGREICH VERMIEDEN", "Anzeige: Stempel gesetzt");
    ok(await page.locator("#certificate").isVisible(), "Anzeige: Bescheid sichtbar");
    ok(await page.locator("#download-case").isEnabled() && await page.locator("#share-case").isEnabled(), "Nach dem Antrag: Teilen/Download freigegeben");
    ok((await page.locator("#level").innerText()).includes("1 Bescheide"), "Zähler auf diesem Gerät: 1", await page.locator("#level").innerText());
    await page.locator('.chip[data-topic="Sport machen"]').click();
    ok((await page.locator("#topic").inputValue()).includes("Sport machen"), "Schnellauswahl füllt die Eingabe", await page.locator("#topic").inputValue());
    await page.locator("#issue").click();
    ok((await page.locator("#case-number").textContent()).endsWith("-0002") && (await page.locator("#case-topic").innerText()).includes("Sport machen"), "Zweiter Antrag: neues Aktenzeichen, neue Eingabe");
    await page.locator("#topic").fill("");
    await page.locator("#issue").click();
    ok((await page.locator("#case-topic").innerText()) === "Heute vertage ich: einfach alles", "Leere Eingabe: Bescheid für „einfach alles“");
    await page.reload({ waitUntil: "networkidle" });
    ok((await page.locator("#level").innerText()).includes("3 Bescheide"), "Zähler bleibt nach Neuladen erhalten (lokal)");
    await page.locator("#issue").click();
    await page.locator("#certificate").screenshot({ path: path.join(DIR, "bescheid_anzeige.png") });
    ok(fehler.length === 0, "keine Konsolen-, Seiten- oder Ladefehler", fehler);
    await ctx.close();
  },
  async download(browser) {
    const { ctx, page, fehler } = await seite(browser, { viewport: { width: 1366, height: 900 } });
    // PNG prüfen: Signatur, Größe aus IHDR, nicht leer, Bildinhalt nicht einfarbig (im Browser dekodiert)
    async function pruefePng(datei, name, breite, hoehe) {
      const buf = fs.readFileSync(datei);
      ok(buf.length > 10000, `${name}: Datei nicht leer`, { bytes: buf.length });
      ok(buf.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])), `${name}: gültige PNG-Signatur`);
      const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
      ok(w === breite && h === hoehe, `${name}: Bildgröße ${breite}×${hoehe}`, { w, h });
      const farben = await page.evaluate(async (b64) => {
        const img = new Image(); img.src = "data:image/png;base64," + b64; await img.decode();
        const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
        const x = c.getContext("2d"); x.drawImage(img, 0, 0);
        const d = x.getImageData(0, 0, c.width, c.height).data, set = new Set();
        let dunkel = 0;
        for (let i = 0; i < d.length; i += 4 * 97) { set.add((d[i] >> 4) * 256 + (d[i + 1] >> 4) * 16 + (d[i + 2] >> 4)); if (d[i] + d[i + 1] + d[i + 2] < 200) dunkel++; }
        return { farben: set.size, dunkel };
      }, buf.toString("base64"));
      ok(farben.farben > 3 && farben.dunkel > 100, `${name}: Bild hat echten Inhalt (Schrift/Grafik, nicht leer)`, farben);
    }
    // 1. Bescheid als Bild
    await page.locator("#topic").fill("die Steuererklärung");
    await page.locator("#issue").click();
    const az = (await page.locator("#case-number").textContent()).replace("Aktenzeichen ", "");
    const [d1] = await Promise.all([page.waitForEvent("download", { timeout: 15000 }), page.locator("#download-case").click()]);
    const f1 = path.join(DIR, "download_bescheid.png");
    await d1.saveAs(f1);
    ok(d1.suggestedFilename() === az + ".png", "Bescheid: Dateiname = Aktenzeichen.png", d1.suggestedFilename());
    await pruefePng(f1, "Bescheid", 1080, 1080);
    // 2. Kontrollheft als Bild (mit heute vermerktem Ruhetag)
    await page.locator("#ruhe-tag").click();
    ok((await page.locator("#ruhe-stand").textContent()).startsWith("1 / 30"), "Kontrollheft: Ruhetag vermerkt");
    const [d2] = await Promise.all([page.waitForEvent("download", { timeout: 15000 }), page.locator("#ruhe-download").click()]);
    const f2 = path.join(DIR, "download_kontrollheft.png");
    await d2.saveAs(f2);
    ok(d2.suggestedFilename() === "Nichtstun-Kontrollheft.png", "Kontrollheft: Dateiname", d2.suggestedFilename());
    await pruefePng(f2, "Kontrollheft", 1080, 1350);
    ok(fehler.length === 0, "keine Konsolen-, Seiten- oder Ladefehler", fehler);
    await ctx.close();
  },
  async teilen_funktionen(browser) {
    const ZIEL = "https://keschflow.github.io/Nichts_Institut/";
    // A) System-Teilen (navigator.share) – aufgezeichnet, wie es ein Mobilgerät erhalten würde
    const ctxA = await browser.newContext({ locale: "de-DE", ...devices["iPhone 13"] });
    await ctxA.addInitScript(() => {
      window.__geteilt = [];
      navigator.share = async (d) => { window.__geteilt.push({ title: d.title, text: d.text, url: d.url, files: await Promise.all((d.files || []).map(async (f) => ({ name: f.name, type: f.type, size: f.size, kopf: [...new Uint8Array(await f.slice(0, 8).arrayBuffer())] }))) }); };
      navigator.canShare = () => true;
    });
    const page = await ctxA.newPage();
    const fehler = [];
    page.on("pageerror", (e) => fehler.push("pageerror: " + e.message));
    page.on("console", (m) => { if (m.type() === "error") fehler.push("console: " + m.text()); });
    await page.goto(URL_, { waitUntil: "networkidle", timeout: 60000 });
    const geteilt = () => page.evaluate(() => window.__geteilt);
    await page.locator("#share").click(); await page.waitForTimeout(300);
    let g = (await geteilt()).at(-1);
    ok(g && g.url === ZIEL + "#bescheid" && g.text.length > 20, "Seite teilen: Text + Link auf den Bescheid", g);
    await page.locator("#topic").fill("den Keller aufräumen");
    await page.locator("#issue").click();
    const az = (await page.locator("#case-number").textContent()).replace("Aktenzeichen ", "");
    await page.locator("#share-case").click(); await page.waitForTimeout(800);
    g = (await geteilt()).at(-1);
    const f = g?.files?.[0];
    ok(f && f.name === az + ".png" && f.type === "image/png" && f.size > 10000 && f.kopf.join() === "137,80,78,71,13,10,26,10", "Bescheid teilen: echtes PNG des Bescheids als Datei", f && { name: f.name, size: f.size });
    ok(g.text.includes("den Keller aufräumen") && g.text.includes(ZIEL + "#bescheid"), "Bescheid teilen: Text enthält Eingabe und Link");
    const meldung = await page.locator("#meldung-text").textContent();
    await page.locator("#meldung-teilen").click(); await page.waitForTimeout(300);
    g = (await geteilt()).at(-1);
    ok(g && g.text.includes(meldung) && g.text.includes(page.url()), "Meldung weiterleiten: Text der angezeigten Meldung + Link auf die geöffnete Seite", g?.text?.slice(0, 80));
    // C) WhatsApp-Links
    const wa = await page.locator("#share-whatsapp");
    const href = await wa.getAttribute("href");
    ok(href.startsWith("https://wa.me/?text=") && decodeURIComponent(href.slice(20)).includes(ZIEL) && (await wa.getAttribute("target")) === "_blank" && (await wa.getAttribute("rel")).includes("noopener"), "WhatsApp (Seite): wa.me-Link mit Seitenadresse, neues Fenster, noopener");
    const waCase = page.locator("#share-whatsapp-case");
    const caseText = decodeURIComponent((await waCase.getAttribute("href")).slice(20));
    ok(await waCase.isVisible() && caseText.includes(az) && caseText.includes("den Keller aufräumen") && caseText.includes(ZIEL), "WhatsApp (Bescheid): sichtbar nach Antrag, mit Aktenzeichen, Eingabe und Link");
    ok(fehler.length === 0, "System-Teilen: keine Konsolen- oder Seitenfehler", fehler);
    await ctxA.close();
    // B) Ohne System-Teilen: Fallback kopiert in die Zwischenablage
    const ctxB = await browser.newContext({ locale: "de-DE", viewport: { width: 1366, height: 900 }, permissions: ["clipboard-read", "clipboard-write"] });
    await ctxB.addInitScript(() => { delete Navigator.prototype.share; delete Navigator.prototype.canShare; });
    const pb = await ctxB.newPage();
    await pb.goto(URL_, { waitUntil: "networkidle", timeout: 60000 });
    await pb.locator("#share").click(); await pb.waitForTimeout(300);
    let ab = await pb.evaluate(() => navigator.clipboard.readText());
    ok(ab.includes(ZIEL + "#bescheid") && ab.length > 40, "Fallback Seite teilen: Text + Link in der Zwischenablage", ab.slice(-60));
    await pb.locator("#issue").click();
    await pb.locator("#share-case").click(); await pb.waitForTimeout(800);
    ab = await pb.evaluate(() => navigator.clipboard.readText());
    ok(ab.includes("Heute vertage ich: einfach alles") && ab.includes(ZIEL + "#bescheid"), "Fallback Bescheid teilen: Bescheidtext + Link in der Zwischenablage");
    const mb = await pb.locator("#meldung-text").textContent();
    await pb.locator("#meldung-teilen").click(); await pb.waitForTimeout(300);
    ab = await pb.evaluate(() => navigator.clipboard.readText());
    ok(ab.includes(mb) && ab.includes(pb.url()), "Fallback Meldung weiterleiten: Meldung + Link in der Zwischenablage");
    await ctxB.close();
    // D) Ziele erreichbar
    const r1 = await fetch(ZIEL);
    ok(r1.status === 200, "Ziel Seitenlink erreichbar (HTTP 200)", r1.status);
    const og = await fetch(ZIEL + "nichts-redaktion/assets/og.png");
    ok(og.status === 200 && (og.headers.get("content-type") || "").includes("image/png") && (await og.arrayBuffer()).byteLength > 10000, "Vorschaubild (og:image) erreichbar und gültig", og.status);
    const w = await fetch(href, { redirect: "follow" });
    ok(w.status === 200 && new URL(w.url).hostname.endsWith("whatsapp.com"), "WhatsApp-Ziel erreichbar (wa.me → WhatsApp)", { status: w.status, host: new URL(w.url).hostname });
  },
  // Testmodus über die Stripe-Sandbox des Connector Hubs. Der Agenten-Schlüssel wird vom Netzwerk-Proxy
  // dieser Umgebung eingesetzt (nie im Code). Bezahlt wird nur mit der Stripe-Testkarte → keine echte Abbuchung.
  async verkauf_personalisierte_urkunde(browser) {
    const HUB = "https://keschflow-connector-hub.keschflow.workers.dev";
    const r = await fetch(HUB + "/p/nichts-urkunde/testkauf", { method: "POST", headers: { authorization: "Bearer proxy-injected" } });
    const tk = await r.json().catch(() => ({}));
    ok(r.status === 200 && /^cs_test_/.test(tk.id || "") && (tk.url || "").startsWith("https://checkout.stripe.com/"), "Checkout im Testmodus (Sandbox) angelegt", tk.fehler || (tk.id || "").slice(0, 12));
    if (!tk.url) return;
    ok((await fetch(HUB + "/p/nichts-urkunde/fertig?session_id=" + tk.id)).status === 402, "Ohne Zahlung: keine Auslieferung (402)");
    ok((await fetch(HUB + "/p/nichts-urkunde/fertig", { method: "POST", body: new URLSearchParams({ session_id: tk.id, name: "Erzwungen" }) })).status === 402, "Erzwungene Auslieferung ohne Zahlung: abgelehnt (402)");
    const ctx = await browser.newContext({ locale: "de-DE", acceptDownloads: true });
    const page = await ctx.newPage();
    await page.goto(tk.url, { waitUntil: "load", timeout: 60000 });
    // Stripe Checkout rendert Formularfelder in eingebetteten Frames → Feld in allen Frames suchen.
    const feld = async (sel, ms = 60000) => {
      const ende = Date.now() + ms;
      while (Date.now() < ende) {
        for (const f of page.frames()) { const l = f.locator(sel); if (await l.count().catch(() => 0)) return l.first(); }
        await page.waitForTimeout(500);
      }
      throw new Error("Feld fehlt: " + sel);
    };
    // Stripe rechnet für Besucher außerhalb der Eurozone automatisch um (Testrechner steht in den USA) → in Euro bezahlen.
    await (await feld("text=/2,99\\s*€/")).click();
    await page.waitForTimeout(2500);
    const t = await page.locator("body").innerText();
    ok(/Nichtstun-Urkunde[\s\S]{0,200}2,99\s*€/.test(t), "Stripe-Bezahlseite: Produkt und 2,99 € (in Euro bezahlt)");
    await (await feld("input[name=email]")).fill("test@example.com");
    const karte = await feld("text=Karte");
    if (!(await (await feld("input[name=number]", 3000).catch(() => null))?.isVisible?.())) await karte.click();
    await (await feld("input[name=number]")).fill("4242424242424242");
    await (await feld("input[name=expiry]")).fill("12 / 34");
    await (await feld("input[name=cvc]")).fill("123");
    await (await feld("input[name=name]")).fill("Test Person");
    const plz = await feld("input[name=postalCode]", 3000).catch(() => null);
    if (plz && await plz.isVisible()) await plz.fill("10115");
    const link = await feld("input[name=linkOptIn]", 3000).catch(() => null);
    if (link && await link.isChecked()) await link.click({ force: true });
    await (await feld("button[type=submit], .SubmitButton")).click();
    await page.waitForURL(HUB + "/p/nichts-urkunde/fertig**", { timeout: 90000, waitUntil: "domcontentloaded" });
    // Rücksprung von Stripe erreicht. Die Stripe-Seite blockiert danach teils den Tab → Rücksprungadresse in frischem Tab öffnen.
    const ruecksprung = page.url();
    await page.close().catch(() => {});
    const seite = await ctx.newPage();
    await seite.goto(ruecksprung, { waitUntil: "load", timeout: 60000 });
    await seite.screenshot({ path: path.join(DIR, "testkauf_bestaetigung.png") });
    ok(ruecksprung.includes("session_id=" + tk.id) && (await seite.locator("body").innerText()).includes("Zahlung bestätigt"), "Nach Testzahlung: Rücksprung von Stripe, Zahlung serverseitig bestätigt");
    await seite.fill("input[name=name]", "Testperson Abnahme");
    // Headless-Chromium lädt PDFs herunter statt sie anzuzeigen (Hub sendet inline) → echten Browser-Download abfangen.
    const [dl] = await Promise.all([seite.waitForEvent("download", { timeout: 60000 }), seite.click("button")]);
    const ziel = path.join(DIR, "urkunde_testkauf.pdf");
    await dl.saveAs(ziel);
    const pdf = fs.readFileSync(ziel);
    ok(dl.url().startsWith(HUB + "/p/nichts-urkunde/fertig") && /\.pdf$/i.test(dl.suggestedFilename()) && pdf.subarray(0, 5).toString() === "%PDF-" && pdf.length > 1000, "Auslieferung: gültiges PDF per Download", { bytes: pdf.length, datei: dl.suggestedFilename(), url: dl.url().slice(0, 80) });
    ok(pdf.toString("latin1").includes("Testperson Abnahme"), "Personalisierung: Name steht in der Urkunde");
    const zweit = await ctx.request.post(HUB + "/p/nichts-urkunde/fertig", { form: { session_id: tk.id, name: "Jemand Anders" } });
    ok(zweit.status() === 403, "Zweite Urkunde auf anderen Namen verweigert (403)");
    await ctx.close();
  },
};

if (!PRUEF[funktion]) { console.error("Unbekannte Funktion. Verfügbar: " + Object.keys(PRUEF).join(", ")); process.exit(2); }
const browser = await chromium.launch({ proxy });
try { await PRUEF[funktion](browser); } catch (e) { ok(false, "Abbruch: " + e.message); }
await browser.close();
ERG.bestanden = ERG.pruefungen.length > 0 && ERG.pruefungen.every((p) => p.ok);
fs.writeFileSync(path.join(DIR, funktion + ".json"), JSON.stringify(ERG, null, 2) + "\n");
console.log(`\n${funktion}: ${ERG.pruefungen.filter((p) => p.ok).length}/${ERG.pruefungen.length} – ${ERG.bestanden ? "BESTANDEN" : "NICHT BESTANDEN"}`);
process.exit(ERG.bestanden ? 0 : 1);
