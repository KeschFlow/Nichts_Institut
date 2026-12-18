"""Rendert fehlende Medien aus fahrplan.json.

Reel: 8 s, 1080x1920, Mitteilung + Stempel-Schlag bei 3 s (ffmpeg nötig).
Bild: 1080x1350 JPEG im Bescheid-Stil.
Aufruf: python rendern.py [--bis JJJJ-MM-TT] [--ab JJJJ-MM-TT]
Bereits vorhandene Dateien werden übersprungen.
"""
import argparse
import datetime as dt
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
REPO = HIER.parent.parent
FONTS = HIER / "fonts"
INK, RED, PAPER = "#24231f", "#982c29", "#d1cfc7"
CREME, LIME = "#f3efe1", "#d9f25a"


def f(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def umbrechen(draw, text, font, breite):
    zeilen, zeile = [], ""
    for wort in text.split():
        probe = (zeile + " " + wort).strip()
        if draw.textbbox((0, 0), probe, font=font)[2] > breite and zeile:
            zeilen.append(zeile)
            zeile = wort
        else:
            zeile = probe
    if zeile:
        zeilen.append(zeile)
    return zeilen


# ---------- Reel ----------
def reel_grund(e):
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(img)
    m = 80
    d.text((m, 170), "VEB KOMBINAT DER LPG DES NICHTS", font=f("DejaVuSansMono-Bold.ttf", 40), fill=INK)
    d.line((m, 240, w - m, 240), fill=INK, width=3)
    d.text((m, 275), "ERSTER VORSITZENDER: GENOSSE ERICH", font=f("DejaVuSansMono.ttf", 27), fill=INK)
    d.text((m, 390), "AMTLICHE MITTEILUNG  /  " + e["nr"], font=f("DejaVuSansMono-Bold.ttf", 30), fill=RED)
    groesse = 50
    while True:
        body = f("DejaVuSansMono.ttf", groesse)
        zeilen = umbrechen(d, e["text"], body, w - 2 * m)
        if 540 + len(zeilen) * groesse * 1.68 < h - 640 or groesse <= 34:
            break
        groesse -= 2
    y = 540
    for z in zeilen:
        d.text((m, y), z, font=body, fill=INK)
        y += int(groesse * 1.68)
    d.line((m, h - 330, w - m, h - 330), fill=INK, width=2)
    d.text((m, h - 300), "Kostenloser Nichtstun-Bescheid:", font=f("DejaVuSansMono.ttf", 34), fill=INK)
    d.text((m, h - 250), "LINK IN BIO", font=f("DejaVuSansMono-Bold.ttf", 52), fill=INK)
    d.text((m, h - 160), "SATIRE  |  kein amtliches Dokument", font=f("DejaVuSansMono.ttf", 27), fill=INK)
    return img


def stempel_png(pfad):
    s = Image.new("RGBA", (620, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    d.rectangle((6, 6, 614, 184), outline=RED, width=10)
    font = f("DejaVuSansMono-Bold.ttf", 66)
    tw = d.textlength("ZUR KENNTNIS", font=font)
    d.text(((620 - tw) / 2, 52), "ZUR KENNTNIS", font=font, fill=RED)
    s.rotate(-9, expand=True, resample=Image.BICUBIC).save(pfad)


def reel(e, ziel, tmp):
    grund = tmp / "grund.png"
    reel_grund(e).save(grund)
    stempel = tmp / "stempel.png"
    if not stempel.exists():
        stempel_png(stempel)
    fc = (
        "[0:v]scale=1188:2112,zoompan=z='1+0.06*on/240':x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':d=240:s=1080x1920:fps=30[bg];"
        "[1:v]scale=w='if(lt(t,3.12),1.25,1)*iw':h=-1:eval=frame[st];"
        "[bg][st]overlay=x='(W-w)/2+40':y='H-h-430':enable='gte(t,3)'[v];"
        "[2:a]adelay=3000|3000,volume=2.5,apad[a]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-t", "8", "-i", str(grund),
        "-loop", "1", "-t", "8", "-i", str(stempel),
        "-f", "lavfi", "-t", "0.6", "-i",
        "aevalsrc='0.9*sin(2*PI*55*t)*exp(-9*t)+0.3*(random(0)-0.5)*exp(-25*t)':s=48000:c=stereo",
        "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", "8",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-tune", "stillimage",
        "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "96k", "-ar", "48000",
        "-movflags", "+faststart", str(ziel),
    ], check=True)


# ---------- Bild (Bescheid) ----------
def bescheid(e, ziel):
    w, h = 1080, 1350
    img = Image.new("RGB", (w, h), CREME)
    d = ImageDraw.Draw(img)
    m = 66
    d.rectangle((0, 0, w, 24), fill=LIME)
    d.text((m, 78), "VEB KOMBINAT DER LPG DES NICHTS", font=f("LiberationSans-Bold.ttf", 27), fill=INK)
    d.text((m, 135), "AKTENZEICHEN " + e["akte"], font=f("DejaVuSansMono.ttf", 23), fill=INK)
    groesse = 84
    while True:
        gross = f("LiberationSans-Bold.ttf", groesse)
        zeilen = umbrechen(d, e["urteil"], gross, w - 2 * m)
        if len(zeilen) <= 3 or groesse <= 60:
            break
        groesse -= 4
    y = 235
    for z in zeilen:
        d.text((m, y), z, font=gross, fill=INK)
        y += int(groesse * 1.08)
    y += 70
    normal = f("LiberationSans-Regular.ttf", 36)
    for z in umbrechen(d, "Heute vertage ich: " + e["thema"], normal, w - 2 * m):
        d.text((m, y), z, font=normal, fill=INK)
        y += 50
    y += 30
    for z in umbrechen(d, e["begruendung"], normal, w - 2 * m):
        d.text((m, y), z, font=normal, fill=INK)
        y += 50
    box_y = h - 300
    d.rectangle((m, box_y, w - m, box_y + 86), outline=INK, width=3)
    d.text((m + 28, box_y + 26), e["stempel"], font=f("LiberationSans-Bold.ttf", 30), fill=INK)
    d.text((m, h - 170), "Satire. Kein amtliches Dokument.", font=f("LiberationSans-Regular.ttf", 25), fill=INK)
    d.text((m, h - 128), "Kostenloser Bescheid: Link in der Bio", font=f("LiberationSans-Regular.ttf", 25), fill=INK)
    img.save(ziel, "JPEG", quality=88)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ab", default="2000-01-01")
    ap.add_argument("--bis", default="2100-01-01")
    a = ap.parse_args()
    ab, bis = dt.date.fromisoformat(a.ab), dt.date.fromisoformat(a.bis)
    plan = json.loads((HIER / "fahrplan.json").read_text(encoding="utf-8"))["beitraege"]
    neu = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for e in plan:
            if "datei" not in e or not (ab <= dt.date.fromisoformat(e["datum"]) <= bis):
                continue
            ziel = REPO / e["datei"]
            if ziel.exists():
                continue
            ziel.parent.mkdir(parents=True, exist_ok=True)
            if e["typ"] == "REEL":
                reel(e, ziel, tmp)
            else:
                bescheid(e, ziel)
            neu += 1
    print(f"{neu} neue Medien gerendert")


if __name__ == "__main__":
    main()
