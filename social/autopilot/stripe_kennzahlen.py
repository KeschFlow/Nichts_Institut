"""Kauf-Klicks, Verkäufe und Unterstützungen des Instituts aus Stripe → STRIPE_AUSGABE

Die Klartextdatei liegt NUR im temporären Verzeichnis des Laufs ($RUNNER_TEMP), nie im Repo.
Der Workflow verschlüsselt sie anschließend mit verschluesseln.mjs nach daten/stripe.enc.json
und löscht den Klartext. Das Protokoll (öffentlich lesbar) enthält keine Zahlen.

Zählt ausschließlich Vorgänge des Instituts fürs Nichts (Markentrennung):
  - Urkunde:        Checkout Sessions mit metadata.produkt = nichts-urkunde-v1
                    (jede Session = ein Klick auf "Urkunde ausstellen lassen")
  - Unterstützung:  Checkout Sessions des Payment Links "Betrag selbst wählen"
Andere Produkte desselben Stripe-Kontos werden verworfen und nicht gespeichert.
Es werden keine Kundendaten gespeichert, nur Zähler, Beträge, Tage und Herkunft.

Umgebung: STRIPE_READ_KEY  eingeschränkter Schlüssel, einziges Recht: Checkout Sessions = Lesen
          STRIPE_AUSGABE   Zielpfad der Klartextdatei (Standard: $RUNNER_TEMP/stripe.json)
          STRIPE_BASIS     optional (Tests)
Exitcodes: 0 ok oder übersprungen (kein Schlüssel) · 1 Fehler
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
BASIS = os.environ.get("STRIPE_BASIS", "https://api.stripe.com").rstrip("/")
PRODUKT = "nichts-urkunde-v1"
UNTERSTUETZUNG_LINK = "plink_1UQHBDA2B4kHryh7VYOfxhlg"
AB = int(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc).timestamp())


def sessions(key, **filter_):
    params = {"limit": 100, "created[gte]": AB, **filter_}
    while True:
        url = f"{BASIS}/v1/checkout/sessions?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            seite = json.loads(r.read().decode())
        daten = seite.get("data", [])
        yield from daten
        if not seite.get("has_more") or not daten:
            return
        params["starting_after"] = daten[-1]["id"]


def tag(s):
    return dt.datetime.fromtimestamp(s["created"], dt.timezone.utc).date().isoformat()


def bezahlt(s):
    return s.get("status") == "complete" and s.get("payment_status") == "paid"


def auswerten(alle, unterstuetzung):
    urk = [s for s in alle if (s.get("metadata") or {}).get("produkt") == PRODUKT]
    quellen = {}
    for s in urk:
        q = (s.get("metadata") or {}).get("quelle") or "unbekannt"
        e = quellen.setdefault(q, {"klicks": 0, "verkaeufe": 0})
        e["klicks"] += 1
        e["verkaeufe"] += 1 if bezahlt(s) else 0
    verk = [s for s in urk if bezahlt(s)]
    unt_bez = [s for s in unterstuetzung if bezahlt(s)]
    return {
        "stand": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "zeitraum_ab": dt.date.fromtimestamp(AB).isoformat(),
        "urkunde": {
            "klicks": len(urk),
            "verkaeufe": len(verk),
            "umsatz_cent": sum(s.get("amount_total") or 0 for s in verk),
            "nach_quelle": quellen,
            "verkaufstage": sorted({tag(s) for s in verk}),
        },
        "unterstuetzung": {
            "aufrufe": len(unterstuetzung),
            "zahlungen": len(unt_bez),
            "umsatz_cent": sum(s.get("amount_total") or 0 for s in unt_bez),
            "zahlungstage": sorted({tag(s) for s in unt_bez}),
        },
    }


def main():
    key = os.environ.get("STRIPE_READ_KEY", "").strip()
    if not key:
        print("Übersprungen: STRIPE_READ_KEY nicht gesetzt (letzter Stand bleibt erhalten).")
        return 0
    try:
        alle = list(sessions(key))
        unt = list(sessions(key, payment_link=UNTERSTUETZUNG_LINK))
    except urllib.error.HTTPError as e:
        print(f"Stripe-Fehler {e.code}: {e.read().decode(errors='replace')[:300]}")
        return 1
    erg = auswerten(alle, unt)
    ziel = ausgabe()
    gesperrt = [HIER] + ([Path(os.environ["GITHUB_WORKSPACE"]).resolve()] if os.environ.get("GITHUB_WORKSPACE") else [])
    if any(g == ziel or g in ziel.parents for g in gesperrt):
        print("Abbruch: Klartext-Verkaufszahlen dürfen nicht ins Repo geschrieben werden.")
        return 1
    ziel.write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Stripe-Kennzahlen erfasst (Zahlen werden nicht protokolliert).")
    return 0


def ausgabe():
    standard = Path(os.environ.get("RUNNER_TEMP") or "/tmp") / "stripe.json"
    return Path(os.environ.get("STRIPE_AUSGABE") or standard).resolve()


if __name__ == "__main__":
    sys.exit(main())
