# Blocker

## verkauf_personalisierte_urkunde – GELÖST 2026-12-19 (Sandbox-Schlüssel hinterlegt, Abnahme 8/8 bestanden)

Stand 2026-12-19 04:29 UTC. Geprüft über den KeschFlow Connector Hub (Agent claude, Stripe-Verbindung „EddieKeschflow“).

**Ursache (BELEGT):**
1. Die Stripe-OAuth-Freigabe des Hubs enthält **keine Berechtigung für Checkout Sessions**. Stripe antwortet auf `GetCheckoutSessions`, `GetCheckoutSessionsSession` (und Charges/PaymentIntents/Customers) mit HTTP 403; lesbar sind nur Kontostand, Konto, Produkte, Zahlungslinks. Ohne diese Berechtigung kann der Shop weder einen Checkout anlegen noch eine Zahlung prüfen (Live-Kauf-Klick → 502).
2. Die Freigabe enthält **keine Sandbox**. `POST /p/nichts-urkunde/testkauf` → 502 „Keine Stripe-Sandbox für den Hub freigegeben“. Ein Test ohne echte Abbuchung ist damit nicht möglich.

**Nicht umgehbar:** Berechtigungen und Sandbox-Auswahl legt laut Stripe-Doku ausschließlich der Kontoinhaber auf der Stripe-Freigabeseite fest (je Konto/Sandbox eigene Rechte). Ein Live-Test mit echter Zahlung ist ausgeschlossen (keine echten Abbuchungen).

**Benötigte Freigabe (einmal, dauerhaft, durch Kesch) – Stand 04:55 UTC:** Der Hub nutzt für Stripe jetzt Agent-API-Schlüssel statt der 14-Tage-OAuth-Freigabe (Hub-Commit 299eca5, live). Im Stripe-Dashboard zwei Agent-Schlüssel anlegen: (1) Live EddieKeschflow mit Checkout Sessions = Schreiben, Products = Lesen, Balance = Lesen; (2) Sandbox mit Checkout Sessions = Schreiben. Dann im Hub bei `stripe` und `stripe-sandbox` jeweils „Schlüssel hinterlegen“. Kein Ablauf, keine Wiederholung.

**Danach automatisch ausführbar (vorbereitet):** Sandbox-Testkauf mit Testkarte 4242 im echten Browser → unbezahlt 402 → bezahlt → Namensformular → PDF-Auslieferung (Signatur, Name enthalten) → Live-Kauf-Klick bis Stripe-Bezahlseite ohne Zahlung → erst dann Kauf-Button reaktivieren (Kommentar `KAUF-AKTIV` in index.html).

**Bereits belegt (Code-Ebene, ohne Stripe):** Hub-Shop-Tests 23/23 gegen simulierten Stripe-MCP (Checkout, 402 ohne Zahlung, fremde Vorgänge abgelehnt, PDF, ein Name pro Kauf, Testkäufe nie als Umsatz). Störungsmeldung live: Issue KeschFlow/keschflow-connector-hub#1.
