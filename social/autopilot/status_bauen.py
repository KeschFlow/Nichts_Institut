"""Fasst alle Daten für die Kontrollseite zusammen → daten/status.json

Quellen (gemeinsame Datenbasis im Repo):
  fahrplan.json            Beitragsvorrat und Zeitplan
  daten/veroeffentlicht.json  was online ist (Autopilot, Supermetrics, von Hand)
  daten/kennzahlen.csv     Instagram-Kennzahlen je Beitrag
  daten/konto.csv          Follower-Verlauf
  daten/stripe.enc.json    Verkaufszahlen – NUR verschlüsselt; hier wird nur geprüft, ob vorhanden
  daten/laeufe.json        letzte Läufe des Autopiloten (von hier fortgeschrieben)
Umgebung (vom Workflow): HAT_IG_TOKEN, HAT_GH_PAT, HAT_STRIPE, HAT_KONTROLL, LAUF_ERGEBNIS, LAUF_URL
"""
import csv
import datetime as dt
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

HIER = Path(__file__).resolve().parent
DATEN = HIER / "daten"
BERLIN = ZoneInfo("Europe/Berlin")
SEITE = "https://keschflow.github.io/Nichts_Institut/"


def lies_json(pfad, leer):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return leer


def lies_csv(pfad):
    try:
        with pfad.open(encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def zahl(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return 0


def main(jetzt=None):
    jetzt = jetzt or dt.datetime.now(BERLIN)
    plan = lies_json(HIER / "fahrplan.json", {"beitraege": []})["beitraege"]
    log = lies_json(DATEN / "veroeffentlicht.json", {})
    kz = lies_csv(DATEN / "kennzahlen.csv")
    konto = lies_csv(DATEN / "konto.csv")
    stripe_enc = lies_json(DATEN / "stripe.enc.json", None)
    laeufe = lies_json(DATEN / "laeufe.json", [])

    ergebnis = os.environ.get("LAUF_ERGEBNIS")
    if ergebnis:
        laeufe.append({"zeit": jetzt.isoformat(timespec="minutes"), "ergebnis": ergebnis,
                       "url": os.environ.get("LAUF_URL", "")})
        laeufe = laeufe[-30:]
        DATEN.mkdir(exist_ok=True)
        (DATEN / "laeufe.json").write_text(json.dumps(laeufe, ensure_ascii=False, indent=1), encoding="utf-8")

    def zeitpunkt(e):
        return dt.datetime.fromisoformat(f"{e['datum']}T{e['zeit']}").replace(tzinfo=BERLIN)

    kommend = [e for e in plan if zeitpunkt(e) >= jetzt]
    vergangen = [e for e in plan if zeitpunkt(e) < jetzt]
    ohne_nachweis = [e["akte"] for e in vergangen if e["akte"] not in log]

    def pro_typ(typ):
        r = [zahl(z.get("reach")) for z in kz if z.get("typ") == typ]
        return {"beitraege": len(r), "reichweite_schnitt": round(sum(r) / len(r)) if r else 0}

    top = sorted(kz, key=lambda z: zahl(z.get("reach")), reverse=True)[:5]
    status = {
        "erzeugt": jetzt.isoformat(timespec="minutes"),
        "konto": "@institutfursnichts",
        "zugaenge": {
            "instagram": os.environ.get("HAT_IG_TOKEN") == "1",
            "selbstverlaengerung": os.environ.get("HAT_GH_PAT") == "1",
            "stripe": os.environ.get("HAT_STRIPE") == "1",
            "kontrollschluessel": os.environ.get("HAT_KONTROLL") == "1",
        },
        "laeufe": laeufe[-10:],
        "vorrat": {
            "gesamt": len(plan),
            "kommend": len(kommend),
            "reels_kommend": sum(e["typ"] == "REEL" for e in kommend),
            "bilder_kommend": sum(e["typ"] == "BILD" for e in kommend),
            "reicht_bis": plan[-1]["datum"] if plan else None,
            "online_nachgewiesen": len(log),
            "vergangen_ohne_nachweis": len(ohne_nachweis),
            "ohne_nachweis_letzte": ohne_nachweis[-5:],
        },
        "naechste": [{"akte": e["akte"], "datum": e["datum"], "zeit": e["zeit"], "typ": e["typ"],
                      "url": e["url"], "caption": e["caption"]} for e in kommend[:14]],
        "instagram": {
            "follower": zahl(konto[-1]["follower"]) if konto else None,
            "follower_verlauf": [{"datum": k["datum"], "follower": zahl(k["follower"])} for k in konto[-30:]],
            "reels": pro_typ("REEL"),
            "bilder": pro_typ("BILD"),
            "reichweite_gesamt": sum(zahl(z.get("reach")) for z in kz),
            "top": [{"akte": z["akte"], "typ": z.get("typ"), "reach": zahl(z.get("reach")),
                     "likes": zahl(z.get("likes")), "shares": zahl(z.get("shares")),
                     "permalink": z.get("permalink")} for z in top],
            "stand": kz[0]["stand"] if kz else None,
        },
        # Verkaufszahlen stehen bewusst NICHT hier (öffentlich lesbar), sondern verschlüsselt in stripe.enc.json
        "stripe": {"verschluesselt": bool(stripe_enc), "stand": (stripe_enc or {}).get("stand")},
        "links": {"seite": SEITE, "instagram": "https://www.instagram.com/institutfursnichts/"},
    }
    DATEN.mkdir(exist_ok=True)
    (DATEN / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"status.json: {len(kommend)} kommende Beiträge, {len(log)} online nachgewiesen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
