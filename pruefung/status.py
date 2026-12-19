# Setzt den Status einer Backlog-Funktion: python3 pruefung/status.py <id> <passing|blocked|failing> "<notiz>" [nachweis ...]
import json, sys, datetime
fid, status, notiz, *nachweise = sys.argv[1:]
p = "nichts_backlog.json"
b = json.load(open(p))
f = next(x for x in b["funktionen"] if x["id"] == fid)
f["status"] = status
f["nachweise"] = nachweise
f["notiz"] = notiz
f["geprueft"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
json.dump(b, open(p, "w"), indent=2, ensure_ascii=False); open(p, "a").write("\n")
with open("claude-progress.txt", "a") as fp:
    fp.write(f"- {f['geprueft']} {fid}: {status} – {notiz}\n")
