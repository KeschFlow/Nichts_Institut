# KeschFlow Control Engine · Institut fürs Nichts – Aktivierung

Alles ist gebaut, getestet und läuft bereits (GitHub Actions, 0 €). Es fehlen nur Zugangsdaten.
Jeder Zugang wird **nur** im jeweiligen Dashboard bzw. als GitHub-Secret eingetragen – nie im Chat.
Nach jedem Eintrag wirkt er beim nächsten Lauf automatisch; nichts muss umgebaut werden.

Secrets eintragen: <https://github.com/KeschFlow/Nichts_Institut/settings/secrets/actions> → **New repository secret**

| # | Secret | Wozu | Einzige nötige Rechte | Ohne ihn |
|---|---|---|---|---|
| 1 | `IG_TOKEN` | Veröffentlichen + Instagram-Kennzahlen | `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights` – nur @institutfursnichts | Veröffentlichen übersprungen (kein Fehler), Handbetrieb über Kontrollseite |
| 2 | `GH_PAT` | Instagram-Zugang verlängert sich selbst (sonst nach 60 Tagen abgelaufen) | Fine-grained Token, **nur Repo Nichts_Institut**, Repository permissions → **Secrets: Read and write** | Zugang 1 muss alle 60 Tage neu eingetragen werden |
| 3 | `STRIPE_READ_KEY` | Kauf-Klicks, Verkäufe, Unterstützungen täglich | Stripe → Entwickler → API-Schlüssel → **Eingeschränkter Schlüssel**, nur **Checkout Sessions: Lesen** | Kontrollseite zeigt letzten bekannten Stand |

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
