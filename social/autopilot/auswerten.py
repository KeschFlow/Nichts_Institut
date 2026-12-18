"""Holt Kennzahlen aller veröffentlichten Beiträge und schreibt einen Bericht.

Schreibt:
  daten/kennzahlen.csv  – letzter Stand je Beitrag (Reichweite, Aufrufe, Likes …)
  daten/konto.csv       – Follower und Beitragszahl, eine Zeile pro Tag
  daten/BERICHT.md      – Übersicht: Reels vs. Bilder, Top 5, letzte 7 Tage
Umgebung: IG_TOKEN
"""
import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from veroeffentlichen import ApiFehler, api, lade_log

HIER = Path(__file__).resolve().parent
DATEN = HIER / "daten"
BERLIN = ZoneInfo("Europe/Berlin")
METRIKEN = ["reach", "views", "likes", "comments", "saved", "shares"]


def kennzahlen(token, media_id):
    werte = {}
    try:
        res = api("GET", f"{media_id}/insights", token, metric=",".join(METRIKEN))
        for m in res.get("data", []):
            werte[m["name"]] = (m.get("values") or [{}])[0].get("value", m.get("total_value", {}).get("value"))
    except ApiFehler:
        for name in METRIKEN:            # einzeln versuchen, falls eine Metrik nicht unterstützt wird
            try:
                res = api("GET", f"{media_id}/insights", token, metric=name)
                d = res.get("data", [{}])[0]
                werte[name] = (d.get("values") or [{}])[0].get("value")
            except ApiFehler:
                werte[name] = ""
    return werte


def main():
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("FEHLT: IG_TOKEN")
        return 2
    DATEN.mkdir(exist_ok=True)
    heute = dt.datetime.now(BERLIN).date().isoformat()
    log = lade_log()
    zeilen = []
    for akte, eintrag in sorted(log.items()):
        if not eintrag.get("media_id"):
            continue
        w = kennzahlen(token, eintrag["media_id"])
        zeilen.append({"akte": akte, "datum": eintrag.get("datum", ""), "typ": eintrag.get("typ", ""),
                       "permalink": eintrag.get("permalink", ""), "stand": heute,
                       **{m: w.get(m, "") for m in METRIKEN}})
    with (DATEN / "kennzahlen.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=["akte", "datum", "typ", "permalink", "stand", *METRIKEN])
        wr.writeheader()
        wr.writerows(zeilen)

    konto = api("GET", "me", token, fields="username,followers_count,media_count")
    kpfad = DATEN / "konto.csv"
    neu = not kpfad.exists()
    alt = kpfad.read_text(encoding="utf-8") if kpfad.exists() else ""
    if f"\n{heute}," not in "\n" + alt:
        with kpfad.open("a", newline="", encoding="utf-8") as fh:
            wr = csv.writer(fh)
            if neu:
                wr.writerow(["datum", "follower", "beitraege"])
            wr.writerow([heute, konto.get("followers_count", ""), konto.get("media_count", "")])

    def zahl(z, k):
        try:
            return int(z.get(k) or 0)
        except ValueError:
            return 0

    def schnitt(typ):
        r = [zahl(z, "reach") for z in zeilen if z["typ"] == typ]
        return (sum(r) / len(r), len(r)) if r else (0, 0)

    sr, nr = schnitt("REEL")
    sb, nb = schnitt("BILD")
    top = sorted(zeilen, key=lambda z: zahl(z, "reach"), reverse=True)[:5]
    grenze = (dt.date.fromisoformat(heute) - dt.timedelta(days=7)).isoformat()
    woche = [z for z in zeilen if z["datum"] >= grenze]
    bericht = [
        f"# Institut fürs Nichts – Instagram-Bericht ({heute})", "",
        f"Follower: **{konto.get('followers_count', '?')}** · Beiträge gesamt: {konto.get('media_count', '?')}", "",
        "| Format | Beiträge | Ø Reichweite |", "|---|---|---|",
        f"| Reel | {nr} | {sr:.0f} |", f"| Bild | {nb} | {sb:.0f} |", "",
        f"Letzte 7 Tage: {len(woche)} Beiträge, Reichweite gesamt {sum(zahl(z, 'reach') for z in woche)}", "",
        "## Top 5 nach Reichweite", "",
    ]
    bericht += [f"- {z['akte']} ({z['typ']}): Reichweite {z['reach']}, Likes {z['likes']}, Shares {z['shares']} – {z['permalink']}" for z in top]
    bericht += ["", "Hinweis: Reichweite ist Diagnose, kein Umsatz. Zahlungen stehen nur in Stripe."]
    (DATEN / "BERICHT.md").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print(f"{len(zeilen)} Beiträge ausgewertet, Follower {konto.get('followers_count')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
