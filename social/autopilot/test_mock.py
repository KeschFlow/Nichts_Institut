"""Abnahmetest des Autopiloten mit simulierter Instagram- und Stripe-API.

Aufruf:  python social/autopilot/test_mock.py
Prüft ohne echte Zugänge: Veröffentlichen (Bild + Reel), Doppelpost-Schutz
(Aktenzeichen und Altplan-Erkennung), Kontoschutz (fremdes Konto → Abbruch),
Fehlerbehandlung, Lauf-Limit, Kennzahlen, Token-Verlängerung, Stripe-Auswertung
mit Markentrennung und den Statusbericht für die Kontrollseite.
Arbeitet in einem Temp-Ordner; das Repo bleibt unverändert.
"""
import contextlib
import datetime as dt
import io
import subprocess
import importlib
import json
import os
import shutil
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

QUELLE = Path(__file__).resolve().parent
BERLIN = ZoneInfo("Europe/Berlin")

S = {}  # Zustand der simulierten APIs


def reset(username="institutfursnichts"):
    S.clear()
    S.update(username=username, media=[], container={}, posts=[], fehler_bei=None, refresh=0)


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def antwort(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b)

    def params(self):
        q = parse_qs(urlparse(self.path).query)
        if self.command == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            q.update(parse_qs(self.rfile.read(n).decode()))
        return {k: v[0] for k, v in q.items()}

    def do_GET(self):
        self.route()

    def do_POST(self):
        self.route()

    def route(self):
        p, q = urlparse(self.path).path, self.params()
        if p.startswith("/v1/checkout/sessions"):
            if not self.headers.get("Authorization", "").startswith("Bearer rk_"):
                return self.antwort(401, {"error": {"message": "key"}})
            daten = S["stripe"]
            if "payment_link" in q:
                daten = [s for s in daten if s.get("payment_link") == q["payment_link"]]
            return self.antwort(200, {"data": daten, "has_more": False})
        if q.get("access_token") != "IGTOKEN":
            return self.antwort(400, {"error": {"message": "Invalid OAuth access token"}})
        if p == "/refresh_access_token":
            S["refresh"] += 1
            return self.antwort(200, {"access_token": "IGTOKEN_NEU", "expires_in": 5184000})
        if p == "/me":
            return self.antwort(200, {"user_id": "17841473111610872", "username": S["username"],
                                      "followers_count": 42, "media_count": len(S["media"])})
        if p.endswith("/media") and self.command == "GET":
            return self.antwort(200, {"data": S["media"]})
        if p.endswith("/media") and self.command == "POST":
            if S["fehler_bei"] and S["fehler_bei"] in q.get("caption", ""):
                return self.antwort(400, {"error": {"message": "Media upload failed"}})
            cid = f"C{len(S['container']) + 1}"
            S["container"][cid] = q
            return self.antwort(200, {"id": cid})
        if p.startswith("/C"):
            return self.antwort(200, {"status_code": "FINISHED"})
        if p.endswith("/media_publish"):
            c = S["container"][q["creation_id"]]
            mid = f"M{len(S['media']) + 1}"
            S["media"].insert(0, {"id": mid, "caption": c.get("caption"), "permalink": f"https://instagram.com/p/{mid}"})
            S["posts"].append(c)
            return self.antwort(200, {"id": mid})
        if p.startswith("/M") and p.endswith("/insights"):
            return self.antwort(200, {"data": [{"name": n, "values": [{"value": v}]} for n, v in
                                               zip(["reach", "views", "likes", "comments", "saved", "shares"], [120, 300, 9, 1, 2, 3])]})
        if p.startswith("/M"):
            return self.antwort(200, {"permalink": "https://instagram.com/p" + p, "timestamp": "x"})
        return self.antwort(404, {"error": {"message": "unbekannt " + p}})


ERGEBNISSE = []


def pruefe(bed, text):
    bed = bool(bed)
    ERGEBNISSE.append(bed)
    print(("OK   " if bed else "FEHL ") + text)


def main():
    srv = HTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    basis = f"http://127.0.0.1:{srv.server_port}"
    tmp = Path(tempfile.mkdtemp())
    for f in ["veroeffentlichen.py", "auswerten.py", "token_erneuern.py", "stripe_kennzahlen.py", "status_bauen.py"]:
        shutil.copy(QUELLE / f, tmp / f)
    os.environ.update(IG_BASIS=basis, STRIPE_BASIS=basis, RUNNER_TEMP=str(tmp))
    sys.path.insert(0, str(tmp))

    jetzt = dt.datetime.now(BERLIN)
    vor = lambda minuten: jetzt - dt.timedelta(minutes=minuten)
    def eintrag(akte, typ, t, **x):
        return {"akte": akte, "typ": typ, "datum": t.date().isoformat(), "zeit": t.strftime("%H:%M"),
                "url": f"https://example.org/{akte}", "caption": f"Text {akte}\n\nAkte {akte}", **x}
    plan = [
        eintrag("T-BILD", "BILD", vor(60)),
        eintrag("T-REEL", "REEL", vor(90)),
        eintrag("T-SCHON", "REEL", vor(70)),                                  # schon online (Supermetrics)
        eintrag("ALT-T", "BILD", vor(80), erkennung="Altplan erste Zeile", caption="Altplan erste Zeile\nmehr"),
        eintrag("T-ZUFRUEH", "BILD", vor(10)),                                # Karenz läuft noch
        eintrag("T-ZUALT", "BILD", vor(60 * 8)),                              # älter als Nachholfenster
        eintrag("T-ZUKUNFT", "REEL", jetzt + dt.timedelta(days=1)),
    ]
    (tmp / "fahrplan.json").write_text(json.dumps({"beitraege": plan}), encoding="utf-8")

    import veroeffentlichen as V
    V.erreichbar = lambda url: True
    V.time.sleep = lambda s: None

    # 1 kein Token
    reset(); os.environ.pop("IG_TOKEN", None)
    pruefe(V.main() == 2 and not S["posts"], "Ohne IG_TOKEN: nichts passiert, Exitcode 2")
    # 2 fremdes Konto (z. B. Eddie) → Abbruch
    reset("eddies_world"); os.environ["IG_TOKEN"] = "IGTOKEN"
    pruefe(V.main() == 2 and not S["posts"], "Token eines fremden Kontos: Abbruch, nichts gepostet")
    # 3 normaler Lauf mit Doppelpost-Schutz
    reset()
    S["media"] = [{"id": "M900", "caption": "irgendwas\nAkte T-SCHON", "permalink": "p1"},
                  {"id": "M901", "caption": "Altplan erste Zeile\nmehr", "permalink": "p2"}]
    rc = V.main()
    gepostet = sorted(c["caption"].split("Akte ")[-1] for c in S["posts"])
    log = json.loads((tmp / "daten" / "veroeffentlicht.json").read_text())
    pruefe(rc == 0 and gepostet == ["T-BILD", "T-REEL"], f"Fällige Beiträge veröffentlicht: {gepostet}")
    pruefe(log["T-SCHON"]["quelle"] == "bereits online" and log["ALT-T"]["quelle"] == "bereits online",
           "Bereits online (Aktenzeichen + Altplan-Erkennung): übernommen, nicht doppelt gepostet")
    pruefe("T-ZUFRUEH" not in log and "T-ZUALT" not in log and "T-ZUKUNFT" not in log,
           "Karenz, Nachholfenster und Zukunft werden respektiert")
    reel = next(c for c in S["posts"] if "T-REEL" in c["caption"])
    pruefe(reel.get("media_type") == "REELS" and reel.get("video_url"), "Reel wird als REELS mit video_url angelegt")
    # 4 zweiter Lauf: nichts doppelt
    n = len(S["posts"]); V.main()
    pruefe(len(S["posts"]) == n, "Wiederholter Lauf postet nichts doppelt")
    # 5 Fehlerbehandlung
    (tmp / "daten" / "veroeffentlicht.json").unlink(); reset(); S["fehler_bei"] = "Akte T-BILD"
    S["media"] = [{"id": "M900", "caption": "Akte T-SCHON"}, {"id": "M901", "caption": "Altplan erste Zeile"}]
    rc = V.main()
    pruefe(rc == 1 and [c["caption"].split("Akte ")[-1] for c in S["posts"]] == ["T-REEL"],
           "API-Fehler bei einem Beitrag: Exitcode 1, übrige werden trotzdem veröffentlicht")
    # 6 Limit pro Lauf
    (tmp / "daten" / "veroeffentlicht.json").unlink(); reset()
    viele = [eintrag(f"L{i}", "BILD", vor(50 + i)) for i in range(5)]
    (tmp / "fahrplan.json").write_text(json.dumps({"beitraege": viele}), encoding="utf-8")
    V.main()
    pruefe(len(S["posts"]) == V.MAX_PRO_LAUF, f"Höchstens {V.MAX_PRO_LAUF} Beiträge pro Lauf (Plattformlimits)")

    # 7 Kennzahlen
    import auswerten as A
    pruefe(A.main() == 0, "Kennzahlen abrufen")
    kz = (tmp / "daten" / "kennzahlen.csv").read_text()
    pruefe("120" in kz and (tmp / "daten" / "konto.csv").exists() and (tmp / "daten" / "BERICHT.md").exists(),
           "kennzahlen.csv, konto.csv, BERICHT.md geschrieben")
    # 8 Token verlängern
    import token_erneuern as T
    pruefe(T.main() == 0 and (tmp / "neuer_token.txt").read_text() == "IGTOKEN_NEU", "Token-Verlängerung liefert neuen Zugang")

    # 9 Stripe mit Markentrennung
    import stripe_kennzahlen as SK
    t0 = int(jetzt.timestamp())
    S["stripe"] = [
        {"id": "cs1", "created": t0, "status": "complete", "payment_status": "paid", "amount_total": 299,
         "metadata": {"produkt": "nichts-urkunde-v1", "quelle": "ig"}},
        {"id": "cs2", "created": t0, "status": "expired", "payment_status": "unpaid", "amount_total": 299,
         "metadata": {"produkt": "nichts-urkunde-v1", "quelle": "ig"}},
        {"id": "cs3", "created": t0, "status": "open", "payment_status": "unpaid", "amount_total": 299,
         "metadata": {"produkt": "nichts-urkunde-v1", "quelle": "web"}},
        {"id": "cs4", "created": t0, "status": "complete", "payment_status": "paid", "amount_total": 666,
         "metadata": {}, "payment_link": "plink_eddie_kalender"},                       # Eddie → verwerfen
        {"id": "cs5", "created": t0, "status": "complete", "payment_status": "paid", "amount_total": 100,
         "metadata": {}, "payment_link": SK.UNTERSTUETZUNG_LINK},
    ]
    os.environ.pop("STRIPE_READ_KEY", None)
    geheim = Path(tempfile.mkdtemp())                     # entspricht $RUNNER_TEMP, außerhalb des Repos
    os.environ["STRIPE_AUSGABE"] = str(geheim / "stripe.json")
    pruefe(SK.main() == 0 and not (geheim / "stripe.json").exists(), "Ohne Stripe-Schlüssel: übersprungen, kein Fehler")
    os.environ["STRIPE_READ_KEY"] = "rk_test_x"
    os.environ["STRIPE_AUSGABE"] = str(tmp / "daten" / "stripe.json")
    pruefe(SK.main() == 1 and not (tmp / "daten" / "stripe.json").exists(),
           "Schutz: Klartext-Verkaufszahlen werden NICHT ins Repo geschrieben")
    os.environ["STRIPE_AUSGABE"] = str(geheim / "stripe.json")
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer):
        SK.main()
    st = json.loads((geheim / "stripe.json").read_text())
    u, w = st["urkunde"], st["unterstuetzung"]
    pruefe(u["klicks"] == 3 and u["verkaeufe"] == 1 and u["umsatz_cent"] == 299 and u["nach_quelle"]["ig"] == {"klicks": 2, "verkaeufe": 1},
           "Urkunde: 3 Klicks, 1 Verkauf, 2,99 €, nach Herkunft getrennt")
    pruefe(w["zahlungen"] == 1 and w["umsatz_cent"] == 100 and "666" not in json.dumps(st),
           "Unterstützung gezählt, Eddie-Kalender NICHT erfasst (Markentrennung)")
    pruefe(not any(ch.isdigit() for ch in puffer.getvalue()), "Öffentliches Protokoll enthält keine Verkaufszahlen")

    # 9b Verschlüsselung (gleiches Verfahren wie die Kontrollseite)
    mjs = QUELLE / "verschluesseln.mjs"
    enc = tmp / "daten" / "stripe.enc.json"
    pw = {**os.environ, "KONTROLL_SCHLUESSEL": "test-schluessel-1234567890"}
    kurz = subprocess.run(["node", str(mjs), str(geheim / "stripe.json"), str(enc)],
                          env={**os.environ, "KONTROLL_SCHLUESSEL": "zu-kurz"}, capture_output=True)
    pruefe(kurz.returncode != 0 and not enc.exists(), "Zu kurzer Kontrollschlüssel: nichts geschrieben")
    subprocess.run(["node", str(mjs), str(geheim / "stripe.json"), str(enc)], env=pw, check=True, capture_output=True)
    roh = enc.read_text()
    pruefe('"verkaeufe"' not in roh and "299" not in roh and "nach_quelle" not in roh, "stripe.enc.json enthält keinen Klartext")
    auf = subprocess.run(["node", str(mjs), "--auf", str(enc)], env=pw, capture_output=True, text=True)
    pruefe(auf.returncode == 0 and json.loads(auf.stdout) == st, "Mit richtigem Schlüssel exakt entschlüsselbar")
    falsch = subprocess.run(["node", str(mjs), "--auf", str(enc)],
                            env={**os.environ, "KONTROLL_SCHLUESSEL": "falscher-schluessel-123456"}, capture_output=True)
    pruefe(falsch.returncode != 0, "Mit falschem Schlüssel nicht lesbar")
    shutil.rmtree(geheim)

    # 10 Statusbericht
    import status_bauen as SB
    (tmp / "fahrplan.json").write_text(json.dumps({"beitraege": plan}), encoding="utf-8")
    os.environ.update(HAT_IG_TOKEN="1", HAT_GH_PAT="0", HAT_STRIPE="1", HAT_KONTROLL="1", LAUF_ERGEBNIS="success")
    SB.main()
    sj = json.loads((tmp / "daten" / "status.json").read_text())
    pruefe(sj["zugaenge"] == {"instagram": True, "selbstverlaengerung": False, "stripe": True, "kontrollschluessel": True}
           and sj["stripe"]["verschluesselt"] is True and sj["instagram"]["follower"] == 42
           and sj["vorrat"]["kommend"] == 1 and sj["laeufe"][-1]["ergebnis"] == "success",
           "status.json enthält Zugänge, Läufe, Vorrat, Instagram und Stripe-Status")
    pruefe("umsatz" not in json.dumps(sj) and "verkaeufe" not in json.dumps(sj), "status.json (öffentlich) enthält keine Verkaufszahlen")

    srv.shutdown()
    shutil.rmtree(tmp)
    print(f"\n{sum(ERGEBNISSE)}/{len(ERGEBNISSE)} Prüfungen bestanden")
    return 0 if all(ERGEBNISSE) else 1


if __name__ == "__main__":
    sys.exit(main())
