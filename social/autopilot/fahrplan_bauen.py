"""Baut social/autopilot/fahrplan.json aus dem Textvorrat.

Jeder Tag hat zwei Plätze: Reel um 12:00 und Bild um 18:00 (Europe/Berlin).
Jeder Beitrag bekommt ein eindeutiges Aktenzeichen (z. B. IfN-20270104-R),
das am Ende der Bildunterschrift steht. Daran erkennt der Veröffentlicher,
ob ein Beitrag schon online ist – so gibt es keine Doppelposts.

Bildplätze, die schon im alten Plan (social/plan.json) belegt sind, werden
als "altplan" übernommen und nicht neu belegt.
"""
import datetime as dt
import json
from pathlib import Path

HIER = Path(__file__).resolve().parent
SOCIAL = HIER.parent
REPO = SOCIAL.parent
START = dt.date(2026, 12, 19)
ENDE = dt.date(2027, 12, 31)
BASIS_URL = "https://keschflow.github.io/Nichts_Institut/"

ALTE_MITTEILUNGEN_FREI = ["N-001", "N-002", "N-003", "N-004", "N-007", "N-011", "N-014"]

ABSCHLUSS = "🔗 Kostenloser Nichtstun-Bescheid: Link in der Bio.\nSatire. Kein amtliches Dokument."
HASHTAGS = [
    "#satire #nichtstun #bürokratie #institutfürsnichts",
    "#satire #humor #büroalltag #institutfürsnichts",
    "#nichtstun #prokrastination #satire #institutfürsnichts",
    "#behördenhumor #satire #deutschland #institutfürsnichts",
    "#humor #montagsgefühl #nichtstun #institutfürsnichts",
]

URTEILE = [
    "DRINGEND NICHT DRINGEND.", "IN ABLAGE P VERSENKT.", "FORTSCHRITT UNTERSAGT.",
    "FORMELL VOLLKOMMEN EGAL.", "AUF UNBESTIMMTE ZEIT VERTAGT.", "WIEDERVORLAGE: NIE.",
    "AMTLICH AUSGESESSEN.", "BIS AUF WEITERES NICHT.", "PLANMÄSSIG UNERLEDIGT.",
    "ERLEDIGUNG UNTERSAGT.", "SPÄTER IST AUCH NOCH ZEIT.", "BESCHLUSS: MORGEN.",
    "ZUSTÄNDIGKEIT UNGEKLÄRT. GUT SO.", "VORGANG RUHT. DU AUCH.",
    "ANTRAG AUF EILE ABGELEHNT.", "SACHSTAND: UNVERÄNDERT.",
]
BEGRUENDUNGEN = [
    "Dein Anliegen wurde an die Abteilung für später weitergeleitet. Später hat heute geschlossen.",
    "Nach eingehender Prüfung wurde festgestellt: Es läuft nicht weg.",
    "Der Vorgang wurde ordnungsgemäß auf den Stapel gelegt. Der Stapel ist stabil.",
    "Die zuständige Stelle ist nicht zuständig. Die nicht zuständige Stelle auch nicht.",
    "Eine Bearbeitung würde den Betriebsfrieden gefährden.",
    "Das Kombinat empfiehlt: erst mal drüber schlafen. Mehrmals.",
    "Die Frist wurde verlängert, bis niemand mehr daran denkt.",
    "Es wurde ein Arbeitskreis gegründet. Er tagt nicht.",
    "Der Antrag liegt beim Genossen Erich. Genosse Erich liegt auch.",
    "Ein Beginn ist nicht vorgesehen. Ein Ende daher auch nicht.",
    "Die Akte wurde geschlossen, bevor sie geöffnet werden konnte.",
    "Gemäß Hausordnung § 0: Was warten kann, wartet.",
    "Die Bearbeitung erfolgt in der Reihenfolge des Nichteingangs.",
    "Wir bitten um Verständnis. Und um Ruhe.",
    "Der Vorgang wurde zur Wiedervorlage im Jahr 2099 notiert.",
    "Dein Eifer wurde zur Kenntnis genommen und behutsam eingedämmt.",
    "Die Prüfung hat ergeben: Morgen ist auch ein Tag. Übermorgen ebenfalls.",
    "Es besteht keinerlei Handlungsbedarf. Es bestand auch nie welcher.",
    "Eine Rückfrage ist nicht nötig. Eine Antwort auch nicht.",
    "Das Kombinat übernimmt die Verantwortung fürs Nichtstun. Du darfst dich anschließen.",
]
STEMPEL = [
    "BEARBEITUNG ERFOLGREICH VERMIEDEN", "GEPRÜFT UND LIEGEN GELASSEN",
    "ZUR KENNTNIS GENOMMEN", "AMTLICH VERSCHOBEN", "GENEHMIGT: NICHTSTUN",
    "ABGELEGT UNTER „SPÄTER“", "VORGANG RUHT", "GENOSSE ERICH IST EINVERSTANDEN",
]
FRAGEN = [
    "Was schiebst du gerade vor dir her?",
    "Wer muss diesen Bescheid sehen? Markier ihn.",
    "Bescheid speichern und bei Bedarf vorzeigen.",
    "Schick das jemandem, der es heute braucht.",
    "Welcher Antrag liegt bei dir noch rum?",
    "Amtlich bestätigt. Du darfst jetzt aufhören.",
]

# Saisonale Texte bekommen ein festes Datum, Wochentags-Texte den passenden Wochentag.
REEL_DATUM = {
    "wünscht ein ereignisloses neues Jahr": "2026-12-31",
    "Jahresplanung ist abgeschlossen": "2027-01-02",
    "Neujahrsvorsätze werden ab sofort": "2027-01-03",
    "ersten Montag des Jahres": "2027-01-04",
    "Diät der Belegschaft": "2027-01-07",
    "Fitnessprogramm des Kombinats": "2027-01-09",
    "Januar wurde amtlich": "2027-01-12",
    "Frühling wurde beantragt": "2027-03-20",
    "Ostern wurde vorbereitet": "2027-03-27",
    "Uhren umgestellt": "2027-03-28",
    "Frühjahrsputz wurde": "2027-04-03",
    "Tag der Arbeit": "2027-05-01",
    "Der Mai ist gekommen": "2027-05-02",
    "Brückentag gebaut": "2027-05-07",
    "Gartenabteilung": "2027-05-15",
    "Steuerunterlagen liegen bereit": "2027-05-20",
    "Grill angeworfen": "2027-06-05",
    "Hitzewelle": "2027-07-15",
    "Sommerurlaub wurde": "2027-07-25",
    "Freibad meldet": "2027-08-07",
    "Der Herbst ist da": "2027-09-23",
    "Laubbeseitigung": "2027-10-16",
    "Heizung angestellt": "2027-10-23",
    "Zeitumstellung wurde ignoriert": "2027-10-31",
    "Advent wurde amtlich": "2027-11-28",
    "Weihnachtsfeier wurde auf Ostern": "2027-12-10",
    "Weihnachtsgeschenke werden dieses Jahr": "2027-12-20",
    "Silvester wird ohne Vorsätze": "2027-12-29",
    "zieht Bilanz": "2027-12-30",
    "letzte Tag des Jahres": "2027-12-31",
}
BILD_DATUM = {
    "den Weihnachtsbaum entsorgen": "2027-01-17",
    "die Lichterkette abhängen": "2027-01-20",
    "die Deko wegräumen": "2027-01-23",
    "die Heizungsablesung": "2027-01-27",
    "Schnee schippen": "2027-01-30",
    "die Urlaubsplanung": "2027-02-06",
    "den Valentinstag": "2027-02-14",
    "den Frühling": "2027-03-20",
    "den Osterhasen-Einkauf": "2027-03-24",
    "die Zeitumstellung": "2027-03-27",
    "die Ostereiersuche": "2027-03-28",
    "das Frühjahrsputzen": "2027-04-03",
    "die Gartensaison": "2027-04-10",
    "das Vatertagsprogramm": "2027-05-06",
    "den Brückentag": "2027-05-07",
    "den Muttertagsstrauß": "2027-05-09",
    "das lange Wochenende": "2027-05-15",
    "den Rasen mähen": "2027-05-22",
    "die Hecke schneiden": "2027-06-12",
    "den Sommer": "2027-06-21",
    "den Herbst": "2027-09-23",
    "die Winterreifen": "2027-10-16",
    "die Gartenmöbel einwintern": "2027-10-23",
    "das Laub harken": "2027-10-30",
    "den Adventskranz": "2027-11-27",
    "den Adventskalender befüllen": "2027-11-30",
    "das Plätzchenbacken": "2027-12-04",
    "die Weihnachtsfeier der Firma": "2027-12-08",
    "das Weihnachtsgeschenk-Shopping": "2027-12-11",
    "das Wichteln": "2027-12-15",
    "den Weihnachtsbrief": "2027-12-18",
    "den Winter": "2027-12-21",
    "die Silvesterplanung": "2027-12-27",
    "den Jahresrückblick": "2027-12-28",
    "das Kalenderaufhängen": "2027-12-29",
    "die Neujahrsgrüße": "2027-12-30",
    "das ganze Jahr": "2027-12-31",
}
WOCHENTAG_REEL = {
    "Der Montag wurde aus Rücksicht": 0, "Der Dienstag hat sich": 1, "Mittwoch: Bergfest": 2,
    "Donnerstag ist der kleine": 3, "Freitag. Das Kombinat": 4, "Samstag: Die Belegschaft": 5,
    "Sonntag: Arbeitsverbot": 6, "Sonntag wurde zum Vorbild": 6,
    "Montagsbesprechung wurde": 0, "empfiehlt zum Wochenende": 4,
}
WOCHENTAG_BILD = {
    "den Montag": 0, "den Dienstag": 1, "den Mittwoch": 2, "den Donnerstag": 3,
    "den Freitagnachmittag": 4, "den Samstagseinkauf": 5, "den Sonntagsspaziergang": 6,
    "das Wochenende": 4, "das Meeting um acht": 0, "die Präsentation für Montag": 4,
}


def tage():
    d = START
    while d <= ENDE:
        yield d
        d += dt.timedelta(days=1)


def verteilen(texte, plaetze, fest, wochentag, ab_wochentag=dt.date(2027, 2, 1)):
    """Ordnet Texte Plätzen zu: feste Daten, dann Wochentage, dann der Rest der Reihe nach."""
    belegt = {}
    rest = []
    for t in texte:
        schluessel = t if isinstance(t, str) else t["text"]
        ziel = next((d for k, d in fest.items() if k in schluessel), None)
        wt = next((w for k, w in wochentag.items() if k in schluessel), None)
        if ziel:
            d = dt.date.fromisoformat(ziel)
            while d not in plaetze or d in belegt:
                d += dt.timedelta(days=1)
            belegt[d] = t
        elif wt is not None:
            d = ab_wochentag
            while d.weekday() != wt or d not in plaetze or d in belegt:
                d += dt.timedelta(days=1)
            belegt[d] = t
        else:
            rest.append(t)
    frei = [d for d in plaetze if d not in belegt]
    if len(rest) > len(frei):
        rest = rest[: len(frei)]
    for d, t in zip(frei, rest):
        belegt[d] = t
    return belegt


def main():
    vorrat = SOCIAL / "vorrat"
    alt = json.loads((REPO / "nichts-redaktion" / "meldungen.json").read_text(encoding="utf-8"))["meldungen"]
    alt_frei = [{"nr": m["id"], "text": m["text"]} for m in alt if m["id"] in ALTE_MITTEILUNGEN_FREI]
    neu = []
    for datei in sorted(vorrat.glob("mitteilungen_*.txt")):
        neu += [z.strip() for z in datei.read_text(encoding="utf-8").splitlines() if z.strip()]
    mitteilungen = alt_frei + [{"nr": f"N-{i:03d}", "text": t} for i, t in enumerate(neu, start=16)]
    themen = [z.strip() for z in (vorrat / "bescheid_themen.txt").read_text(encoding="utf-8").splitlines() if z.strip()]

    altplan = json.loads((SOCIAL / "plan.json").read_text(encoding="utf-8"))
    alt_bild = {p["datum"]: p for p in altplan["posts"] if p["zeit"] == "18:00"}

    alle_tage = list(tage())
    reels = verteilen(mitteilungen, alle_tage, REEL_DATUM, WOCHENTAG_REEL)
    bild_tage = [d for d in alle_tage if d.isoformat() not in alt_bild]
    bilder = verteilen(themen, bild_tage, BILD_DATUM, WOCHENTAG_BILD)

    eintraege = []
    for i, d in enumerate(alle_tage):
        tag = d.strftime("%Y%m%d")
        jahr_monat = d.strftime("%Y/%m")
        m = reels.get(d)
        if m:
            akte = f"IfN-{tag}-R"
            eintraege.append({
                "akte": akte, "datum": d.isoformat(), "zeit": "12:00", "typ": "REEL",
                "nr": m["nr"], "text": m["text"],
                "datei": f"social/medien/{jahr_monat}/{akte}.mp4",
                "caption": f"Amtliche Mitteilung {m['nr']}: {m['text']}\n\n{ABSCHLUSS}\n\n"
                           f"{HASHTAGS[i % len(HASHTAGS)]}\n\nAkte {akte}",
            })
        if d.isoformat() in alt_bild:
            p = alt_bild[d.isoformat()]
            eintraege.append({
                "akte": f"ALT-{tag}-B", "datum": d.isoformat(), "zeit": "18:00", "typ": "BILD",
                "altplan": True, "url": p["bild"], "caption": p["caption"],
                "erkennung": p["caption"].split("\n")[0],
            })
            continue
        thema = bilder.get(d)
        if not thema:
            continue
        akte = f"IfN-{tag}-B"
        k = bild_tage.index(d)
        urteil = URTEILE[k % len(URTEILE)]
        begruendung = BEGRUENDUNGEN[(k * 7) % len(BEGRUENDUNGEN)]
        stempel = STEMPEL[(k * 3) % len(STEMPEL)]
        frage = FRAGEN[k % len(FRAGEN)]
        eintraege.append({
            "akte": akte, "datum": d.isoformat(), "zeit": "18:00", "typ": "BILD",
            "thema": thema, "urteil": urteil, "begruendung": begruendung, "stempel": stempel,
            "datei": f"social/medien/{jahr_monat}/{akte}.jpg",
            "caption": f"Heute vertage ich: {thema}.\nBescheid: {urteil}\n\n{frage}\n\n{ABSCHLUSS}\n\n"
                       f"{HASHTAGS[(i + 2) % len(HASHTAGS)]}\n\nAkte {akte}",
        })
    for e in eintraege:
        if "datei" in e:
            e["url"] = BASIS_URL + e["datei"]
    ziel = HIER / "fahrplan.json"
    ziel.write_text(json.dumps({
        "konto": "@institutfursnichts", "zeitzone": "Europe/Berlin",
        "hinweis": "Aktenzeichen am Captionende verhindert Doppelposts. Nicht von Hand umnummerieren.",
        "beitraege": eintraege,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    n_r = sum(e["typ"] == "REEL" for e in eintraege)
    n_b = sum(e["typ"] == "BILD" for e in eintraege)
    print(f"{len(eintraege)} Beiträge: {n_r} Reels, {n_b} Bilder, {START} bis {ENDE}")


if __name__ == "__main__":
    main()
