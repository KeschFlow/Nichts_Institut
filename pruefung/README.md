# Abnahme der Kernfunktionen

Prüft die Funktionen aus `../nichts_backlog.json` im echten Chromium, standardmäßig gegen die Live-Seite.

```
cd pruefung
npm install
npx playwright install chromium
node abnahme.mjs oeffentliche_website            # oder: kostenloser_bescheid, download, teilen_funktionen, verkauf_personalisierte_urkunde
node abnahme.mjs download --url=http://localhost:8000/   # gegen eine lokale Kopie
```

Ergebnisse landen in `nachweise/<funktion>.json` (Exit-Code 0 nur bei Erfolg). `oeffentliche_website` nutzt zusätzlich die GitHub-CLI (`gh`) für den Pages-Build-Status. `verkauf_personalisierte_urkunde` braucht einen Agenten-Schlüssel des KeschFlow Connector Hubs (wird vom Netzwerk eingesetzt, nie im Code) und eine Stripe-Sandbox; siehe `../BLOCKERS.md`.
