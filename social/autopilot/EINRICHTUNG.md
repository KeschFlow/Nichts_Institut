# Nichts-Autopilot – Einrichtung (einmalig, ca. 10 Minuten)

Der Autopilot veröffentlicht täglich um 12:00 ein Reel und um 18:00 ein Bild auf
**@institutfursnichts**. Er läuft kostenlos auf GitHub Actions und nutzt nur die
offizielle Instagram-API. Er funktioniert ohne Claude, ohne Claude Code und ohne
Supermetrics.

Er braucht genau zwei Zugänge, die nur der Kontoinhaber selbst anlegen kann.

## 1. Instagram-Zugang (IG_TOKEN)

1. <https://developers.facebook.com/apps> öffnen und mit dem Facebook-Konto anmelden.
2. **App erstellen** → Anwendungsfall **„Nachrichten und Inhalte auf Instagram verwalten“**
   → Name z. B. `Nichts-Autopilot` → erstellen.
3. In der App links **Instagram → API-Einrichtung mit Instagram-Login**.
4. Bei **„Zugriffstoken generieren“** auf **Konto hinzufügen** → mit
   **@institutfursnichts** anmelden → zulassen → **Token generieren** → kopieren.
5. GitHub → Repo **Nichts_Institut** → **Settings → Secrets and variables → Actions
   → New repository secret** → Name `IG_TOKEN`, Wert einfügen → speichern.

## 2. Selbstverlängerung (GH_PAT)

Der Instagram-Zugang hält 60 Tage. Der Autopilot verlängert ihn jede Nacht selbst
und braucht dafür das Recht, das Secret zu überschreiben.

1. GitHub → Profilbild → **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. Repository access: **Only select repositories → Nichts_Institut**.
3. Permissions → Repository → **Secrets: Read and write**. Ablauf: so lang wie möglich.
4. Token kopieren → im Repo als Secret `GH_PAT` speichern (wie oben).

## 3. Test

Repo → **Actions → Nichts-Autopilot → Run workflow → beides**. Ein grüner Haken
heißt: Zugang ok, fällige Beiträge veröffentlicht oder als bereits online erkannt,
Kennzahlen geschrieben (`social/autopilot/daten/BERICHT.md`).

## Was automatisch passiert

| Wann | Was |
|---|---|
| stündlich :20 | fällige Beiträge prüfen; ist das Aktenzeichen schon online (z. B. über Supermetrics), wird nichts doppelt gepostet, sonst wird veröffentlicht |
| täglich 03:40 | Zugang verlängern, Kennzahlen holen, Bericht schreiben, fehlende Medien für die nächsten 45 Tage rendern |
| bei Fehlern | GitHub-Issue „Nichts-Autopilot: Störung“ (kommt als Benachrichtigung/E-Mail); schließt sich selbst, sobald es wieder läuft |

## Inhalte erweitern

- Texte: `social/vorrat/mitteilungen_*.txt` (Reels) und `bescheid_themen.txt` (Bilder), eine Zeile pro Beitrag.
- Danach `python fahrplan_bauen.py` – **Achtung:** nur für Tage ab 2028 anhängen, bereits veröffentlichte Plätze nicht umbauen.
- Medien rendert der Autopilot selbst (`rendern.py`).
