# KeschFlow Control Engine · Institut fürs Nichts – Aktivierung

Alles ist gebaut, getestet und läuft bereits (GitHub Actions, 0 €). Es fehlen nur Zugangsdaten.
Jeder Zugang wird **nur** im jeweiligen Dashboard bzw. als GitHub-Secret eingetragen – nie im Chat.
Nach jedem Eintrag wirkt er beim nächsten Lauf automatisch; nichts muss umgebaut werden.

Secrets eintragen: <https://github.com/KeschFlow/Nichts_Institut/settings/secrets/actions> → **New repository secret**

| # | Secret | Wozu | Einzige nötige Rechte | Ohne ihn |
|---|---|---|---|---|
| 1 | `IG_TOKEN` | Veröffentlichen + Instagram-Kennzahlen | `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights` – nur @institutfursnichts | Veröffentlichen übersprungen (kein Fehler), Handbetrieb über Kontrollseite |
| 2 | `GH_PAT` | Instagram-Zugang verlängert sich selbst (sonst nach 60 Tagen abgelaufen) | Fine-grained Token, **nur Repo Nichts_Institut**, Repository permissions → **Secrets: Read and write** | Zugang 1 muss alle 60 Tage neu eingetragen werden |
| 3 | `STRIPE_READ_KEY` | Kauf-Klicks, Verkäufe, Unterstützungen täglich | Stripe → Entwickler → API-Schlüssel → **Eingeschränkter Schlüssel**, nur **Checkout Sessions: Lesen** | keine Verkaufszahlen |
| 4 | `KONTROLL_SCHLUESSEL` | Verschlüsselt die Verkaufszahlen; dieselbe Passphrase entsperrt sie auf der Kontrollseite | selbst erzeugte Passphrase, **mind. 20 Zeichen**, im Passwortmanager erzeugen und dort aufbewahren – nirgends sonst notieren | Stripe wird gar nicht abgefragt (es entsteht nie Klartext) |

Schritt-für-Schritt für 1 und 2: `EINRICHTUNG.md`. Für die Urkunde (Cloudflare-Worker + eigener Stripe-Schlüssel): `../../urkunde/EINRICHTUNG.md`.

## Nach dem Eintragen

Repo → **Actions → Nichts-Autopilot → Run workflow → `beides`**. Ergebnis erscheint auf der
Kontrollseite <https://keschflow.github.io/Nichts_Institut/kontrolle/> (Systemstatus ✔/✖, letzter Lauf).

## Was automatisch passiert

| Wann | Was |
|---|---|
| stündlich :20 | fällige Beiträge prüfen; schon online (Supermetrics, von Hand)? → übernehmen statt doppelt posten; max. 3 pro Lauf |
| täglich 03:40 (MEZ) | Zugang verlängern, Instagram- und Stripe-Kennzahlen, Medien für 45 Tage rendern, Kontrollseite erneuern |
| bei Fehler | GitHub-Issue „Nichts-Autopilot: Störung“ (E-Mail), schließt sich selbst bei Erfolg |

## Geprüft

- `python social/autopilot/test_mock.py` – 16 Prüfungen gegen simulierte Instagram-/Stripe-API (alle bestanden):
  Veröffentlichen Bild/Reel, Doppelpost-Schutz (Aktenzeichen + Altplan), fremdes Konto → Abbruch,
  Fehlerbehandlung, Limit pro Lauf, Kennzahlen, Token-Verlängerung, Stripe mit Markentrennung, Status.
- `node urkunde/test.mjs` – Urkunde: Zahlungsprüfung, Fälschungsschutz, PDF.
- **Erst mit echten Zugängen prüfbar:** Instagram-Antworten im Echtbetrieb (Rechte, Reel-Verarbeitung,
  Insights-Felder), Stripe-Schlüsselrechte, Cloudflare-Worker live.

## Schutz der Verkaufszahlen

Repo und Kontrollseite sind öffentlich (kostenloses GitHub Pages). Deshalb:

- Verkaufszahlen entstehen nur im temporären Verzeichnis des Laufs und werden sofort mit AES-256-GCM verschlüsselt (`verschluesseln.mjs`, Schlüssel per PBKDF2-SHA256, 600 000 Runden) → `daten/stripe.enc.json`. Der Klartext wird am Ende des Schritts gelöscht.
- `status.json` und das öffentliche Actions-Protokoll enthalten keine Verkaufszahlen. `stripe_kennzahlen.py` verweigert das Schreiben in den Repo-Ordner.
- Die Kontrollseite entschlüsselt lokal im Browser; der Schlüssel wird nur für die Dauer des Tabs gemerkt.
- Grenze: Die Sicherheit hängt an der Länge der Passphrase (Datei ist öffentlich und offline angreifbar) → mind. 20 zufällige Zeichen.
- Altlast: Die Commits `75a331d` und `1c55c20` enthalten noch den Klartextstand vom 18.12. (Unterstützung 4 Aufrufe / 1 Zahlung / 1,00 €; Urkunde 0). Entfernen ginge nur durch Umschreiben der Git-Historie (Force-Push) – nicht durchgeführt, da Eingriff in Originaldaten; nur mit gesonderter Freigabe.
