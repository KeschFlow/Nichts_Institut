"""Verlängert den Instagram-Zugang (60 Tage) und schreibt ihn nach neuer_token.txt.

Der Workflow speichert den neuen Wert danach als Repository-Secret IG_TOKEN.
Die Datei wird nie committet (.gitignore) und sofort wieder gelöscht.
"""
import os
import sys
import urllib.parse
import urllib.request
import json
from pathlib import Path

BASIS = os.environ.get("IG_BASIS", "https://graph.instagram.com").rstrip("/")


def main():
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("FEHLT: IG_TOKEN")
        return 2
    url = f"{BASIS}/refresh_access_token?" + urllib.parse.urlencode(
        {"grant_type": "ig_refresh_token", "access_token": token})
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            res = json.loads(r.read().decode())
    except Exception as e:
        print(f"Erneuerung fehlgeschlagen: {e}")
        return 1
    neu = res.get("access_token")
    if not neu:
        print("Keine neue Kennung erhalten")
        return 1
    Path(os.environ.get("RUNNER_TEMP", "."), "neuer_token.txt").write_text(neu, encoding="utf-8")
    print(f"Zugang verlängert, gültig für {int(res.get('expires_in', 0)) // 86400} Tage")
    return 0


if __name__ == "__main__":
    sys.exit(main())
