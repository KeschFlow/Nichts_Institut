"""Veröffentlicht fällige Beiträge aus fahrplan.json auf Instagram.

Nutzt nur die offizielle, kostenlose Instagram-API (Instagram Login,
graph.instagram.com) und die Python-Standardbibliothek.

Doppelpost-Schutz: Vor jeder Veröffentlichung werden die letzten Beiträge
des Kontos gelesen. Steht das Aktenzeichen ("Akte IfN-…") schon in einer
Bildunterschrift, gilt der Beitrag als erledigt – egal ob er von hier, von
Supermetrics oder von Hand gepostet wurde.

Umgebung:  IG_TOKEN  (Pflicht)   IG_BASIS (optional, Standard graph.instagram.com)
Exitcodes: 0 ok · 1 Fehler beim Veröffentlichen · 2 Zugang fehlt/ungültig
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

HIER = Path(__file__).resolve().parent
DATEN = HIER / "daten"
LOG = DATEN / "veroeffentlicht.json"
BERLIN = ZoneInfo("Europe/Berlin")
BASIS = os.environ.get("IG_BASIS", "https://graph.instagram.com").rstrip("/")
KARENZ = dt.timedelta(minutes=45)      # Zeit für Supermetrics, bevor wir einspringen
NACHHOLEN = dt.timedelta(hours=6)      # ältere verpasste Plätze werden nicht nachgeholt
MAX_PRO_LAUF = 3


class ApiFehler(Exception):
    pass


def api(methode, pfad, token, **params):
    params["access_token"] = token
    url = f"{BASIS}/{pfad.lstrip('/')}"
    daten = None
    if methode == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        daten = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=daten, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")
        raise ApiFehler(f"{e.code} {pfad}: {text[:400]}") from None


def erreichbar(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def lade_log():
    if LOG.exists():
        return json.loads(LOG.read_text(encoding="utf-8"))
    return {}


def speichere_log(log):
    DATEN.mkdir(exist_ok=True)
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def letzte_beitraege(token, user_id):
    res = api("GET", f"{user_id}/media", token, fields="id,caption,timestamp,permalink,media_type", limit=50)
    return res.get("data", [])


def warte_auf_container(token, cid, max_sekunden=300):
    ende = time.time() + max_sekunden
    while time.time() < ende:
        st = api("GET", cid, token, fields="status_code,status").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise ApiFehler(f"Container {cid} Status {st}")
        time.sleep(10)
    raise ApiFehler(f"Container {cid} nach {max_sekunden}s nicht fertig")


def veroeffentliche(token, user_id, e):
    if e["typ"] == "REEL":
        c = api("POST", f"{user_id}/media", token, media_type="REELS", video_url=e["url"],
                caption=e["caption"], share_to_feed="true")
    else:
        c = api("POST", f"{user_id}/media", token, image_url=e["url"], caption=e["caption"])
    warte_auf_container(token, c["id"])
    p = api("POST", f"{user_id}/media_publish", token, creation_id=c["id"])
    info = api("GET", p["id"], token, fields="permalink,timestamp")
    return p["id"], info.get("permalink")


def faellig(plan, jetzt):
    for e in plan:
        zeitpunkt = dt.datetime.fromisoformat(f"{e['datum']}T{e['zeit']}").replace(tzinfo=BERLIN)
        if jetzt - NACHHOLEN <= zeitpunkt <= jetzt - KARENZ:
            yield e


def kennung(e):
    return e.get("erkennung") or f"Akte {e['akte']}"


def main():
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("FEHLT: IG_TOKEN ist nicht gesetzt. Siehe social/autopilot/EINRICHTUNG.md")
        return 2
    try:
        ich = api("GET", "me", token, fields="user_id,username")
    except ApiFehler as f:
        print(f"ZUGANG UNGÜLTIG: {f}")
        return 2
    user_id = ich.get("user_id") or ich.get("id")
    if ich.get("username") != "institutfursnichts":
        print(f"ABBRUCH: Token gehört zu @{ich.get('username')}, nicht zu @institutfursnichts.")
        return 2

    plan = json.loads((HIER / "fahrplan.json").read_text(encoding="utf-8"))["beitraege"]
    log = lade_log()
    jetzt = dt.datetime.now(BERLIN)
    offen = [e for e in faellig(plan, jetzt) if e["akte"] not in log]
    if not offen:
        print("Nichts fällig.")
        return 0

    online = letzte_beitraege(token, user_id)
    fehler, gepostet = [], 0
    for e in offen:
        treffer = next((m for m in online if kennung(e) in (m.get("caption") or "")), None)
        if treffer:
            log[e["akte"]] = {"media_id": treffer["id"], "permalink": treffer.get("permalink"),
                              "quelle": "bereits online", "geprueft": jetzt.isoformat(timespec="seconds"),
                              "typ": e["typ"], "datum": e["datum"]}
            print(f"{e['akte']}: schon online, übernommen")
            continue
        if gepostet >= MAX_PRO_LAUF:
            break
        if not erreichbar(e["url"]):
            fehler.append(f"{e['akte']}: Mediendatei nicht erreichbar ({e['url']})")
            continue
        try:
            mid, link = veroeffentliche(token, user_id, e)
        except ApiFehler as f:
            fehler.append(f"{e['akte']}: {f}")
            continue
        log[e["akte"]] = {"media_id": mid, "permalink": link, "quelle": "autopilot",
                          "zeit": dt.datetime.now(BERLIN).isoformat(timespec="seconds"),
                          "typ": e["typ"], "datum": e["datum"]}
        gepostet += 1
        print(f"{e['akte']}: veröffentlicht {link}")
        time.sleep(20)
    speichere_log(log)
    for f in fehler:
        print("FEHLER", f)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
