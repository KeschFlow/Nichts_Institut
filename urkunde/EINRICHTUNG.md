# Amtliche Nichtstun-Urkunde (2,99 €) – Einrichtung

Kosten: 0 € fix. Cloudflare Workers Free-Plan; Stripe nimmt nur die übliche Gebühr pro Verkauf.
Der Worker liefert die PDF-Urkunde **erst nach serverseitiger Prüfung bei Stripe** (Session
abgeschlossen + bezahlt + dieses Produkt + 2,99 € EUR). Eine bloße Weiterleitung reicht nicht.

Schlüssel gehören nur in die Dashboards von Stripe und Cloudflare – nie in Chat, Code oder Repo.

## A. Testmodus (zuerst)

1. **Stripe** → oben **Testmodus** einschalten → **Entwickler → API-Schlüssel →
   Eingeschränkten Schlüssel erstellen** → Name `Nichts-Urkunde` → bei **Checkout Sessions**
   „Schreiben“ wählen (alles andere „Keine“) → erstellen → Schlüssel (`rk_test_…`) kopieren.
2. **Cloudflare** → **Workers & Pages → Erstellen → Worker** → Name **`nichts-urkunde`** →
   **Deploy** → **Code bearbeiten** → alles löschen, Inhalt von
   <https://raw.githubusercontent.com/KeschFlow/Nichts_Institut/main/urkunde/worker.js> einfügen → **Deploy**.
3. Worker → **Einstellungen → Variablen und Geheimnisse → Hinzufügen** → Typ **Secret**,
   Name `STRIPE_KEY`, Wert = Schlüssel aus 1 → **Speichern/Deploy**.
4. Testkauf: `https://nichts-urkunde.keschflow.workers.dev/kaufen?k=test` öffnen →
   Name eintragen → Karte `4242 4242 4242 4242`, beliebiges Datum in der Zukunft, beliebige CVC →
   bezahlen → die PDF-Urkunde mit deinem Namen muss erscheinen.
5. Gegenprobe: dieselbe Adresse aus 4 mit am Ende verändertem `session_id` öffnen →
   es muss „keine abgeschlossene Zahlung“ erscheinen.

## B. Live schalten (erst nach erfolgreichem Test)

6. Stripe **Testmodus aus** → wie Schritt 1 einen Live-Schlüssel (`rk_live_…`) erstellen.
7. Cloudflare → Worker → `STRIPE_KEY` mit dem Live-Schlüssel **überschreiben** → speichern.
8. Claude Bescheid geben → Kauf-Button wird auf der Seite freigeschaltet (Branch `urkunde-button`).

## Messung (ohne Zusatzdienst)

- **Kauf-Klicks** = in Stripe angelegte Checkout Sessions mit `metadata.produkt = nichts-urkunde-v1`
  (jeder Klick auf den Button legt genau eine an; `metadata.quelle` = Herkunft, z. B. `ig`, `web`).
- **Verkäufe** = davon Sessions mit `payment_status = paid`.
- Abbruchkriterium bis 30.12.2026: ≥ 50 Link-Taps im Instagram-Profil und 0 Verkäufe → Produkt stoppen.

## Lokal testen

`node urkunde/test.mjs ausgabe.pdf` – prüft Kaufen, Zahlungsprüfung, Fälschungsschutz, PDF.
