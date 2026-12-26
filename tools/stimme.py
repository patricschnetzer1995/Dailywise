#!/usr/bin/env python3
"""Nimmt Artikel mit einer Frauenstimme auf und trägt die Aufnahme in articles.json ein.

Vorbereitung:  python3 -m venv /tmp/stimme && /tmp/stimme/bin/pip -q install supertonic==1.3.1 num2words
Aufruf:        /tmp/stimme/bin/python tools/stimme.py [--neu] [id ...]
Ohne id werden alle Artikel ohne Aufnahme vertont, mit --neu auch schon vertonte.
"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import numpy as np
from num2words import num2words

ROOT = Path(__file__).resolve().parent.parent
STIMME, SCHRITTE, TEMPO = "F1", 16, 1.0
MONATE = "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
EINHEITEN = {"km/h": "Kilometer pro Stunde", "km": "Kilometer", "cm": "Zentimeter", "mm": "Millimeter", "kg": "Kilogramm", "°C": "Grad", "°": "Grad", "%": "Prozent", "CHF": "Franken", "Fr.": "Franken", "m": "Meter"}
KUERZEL = {"z. B.": "zum Beispiel", "z.B.": "zum Beispiel", "d. h.": "das heisst", "u. a.": "unter anderem", "ca.": "ungefähr", "v. Chr.": "vor Christus", "n. Chr.": "nach Christus", "Mio.": "Millionen", "Mrd.": "Milliarden", "St. ": "Sankt "}


def zahl(m):
    s = m.group(0).replace("'", "").replace("’", "")
    if "," in s:
        a, b = s.split(",")
        return num2words(int(a), lang="de") + " Komma " + " ".join(num2words(int(z), lang="de") for z in b)
    n = int(s)
    if s == m.group(0) and 1100 <= n <= 1999:
        return num2words(n, lang="de", to="year")
    return num2words(n, lang="de")


def sprechtext(t, aussprache):
    """Schreibweise in gesprochene Form: Quellennummern weg, Zahlen und Kürzel ausgeschrieben."""
    t = re.sub(r"\[\d+\]", "", t)
    for a, b in sorted(aussprache.items(), key=lambda x: -len(x[0])):
        t = t.replace(a, b)
    for a, b in KUERZEL.items():
        t = t.replace(a, b)
    # Ordnungszahlen vor Monat oder Jahrhundert: "am 1. August", "im 18. und 19. Jahrhundert"
    t = re.sub(rf"\b(\d{{1,2}})\.(?= (?:(?:und|bis|oder) \d{{1,2}}\. )?(?:{MONATE}|Jahrhundert|Jahrtausend|Stock|Platz|Geburtstag))", lambda m: num2words(int(m.group(1)), lang="de", to="ordinal") + "n", t)
    t = re.sub(r"(\d)\s?(km/h|km|cm|mm|kg|°C|°|%|CHF|Fr\.|m)(?![\wäöü])", lambda m: m.group(1) + " " + EINHEITEN[m.group(2)], t)
    t = re.sub(r"\b1 (?=Million\b|Milliarde\b|Person\b|Minute\b|Stunde\b)", "eine ", t)
    t = re.sub(r"\d+(?:['’]\d{3})*(?:,\d+)?", zahl, t)
    t = re.sub(r"[\"«»„“”]", "", t).replace("–", ",").replace("ß", "ss")
    return re.sub(r"\s+", " ", t).strip()


def abschnitte(a):
    """Gleiche Reihenfolge wie die markierten Absätze in der App: (Text, Pause danach)."""
    r = [(a["title"], .7), (a["short"], 1.0)]
    for b in a["body"]:
        if "h" in b: r.append((b["h"], .5))
        elif "p" in b: r.append((b["p"], .65))
    r.append((a["tell"], .4))
    return r


def main():
    arg = sys.argv[1:]
    neu, ids = "--neu" in arg, [x for x in arg if not x.startswith("--")]
    pfad = ROOT / "articles.json"
    A = json.loads(pfad.read_text())
    if fehlt := set(ids) - {a["id"] for a in A}: sys.exit(f"Unbekannte id: {fehlt}")
    tun = [a for a in A if (a["id"] in ids or not ids) and (neu or not (ROOT / a.get("audio", {}).get("src", "-")).is_file())]
    if not tun: return print("Alle Aufnahmen sind vorhanden.")
    from supertonic import TTS
    tts = TTS(auto_download=True)
    stil, sr = tts.get_voice_style(voice_name=STIMME), tts.sample_rate
    (ROOT / "audio").mkdir(exist_ok=True)
    for a in tun:
        teile, zeiten, pos = [], [], 0
        def dazu(x):
            nonlocal pos
            teile.append(x); pos += len(x)
        dazu(np.zeros(int(.25 * sr), np.float32))
        for text, pause in abschnitte(a):
            s = sprechtext(text, a.get("aussprache", {}))
            if s[-1] not in ".!?": s += "."
            wav, _ = tts.synthesize(s, voice_style=stil, lang="de", total_steps=SCHRITTE, speed=TEMPO)
            w = np.asarray(wav, np.float32).reshape(-1)
            laut = np.flatnonzero(np.abs(w) > .008)  # Stille am Rand kürzen, damit die Pausen gleichmässig sind
            if not len(laut): sys.exit(f"{a['id']}: leere Aufnahme bei: {s[:60]}")
            w = w[max(0, laut[0] - int(.04 * sr)):laut[-1] + int(.09 * sr)].copy()
            r = min(int(.012 * sr), len(w) // 2); w[:r] *= np.linspace(0, 1, r); w[-r:] *= np.linspace(1, 0, r)
            zeiten.append(round(pos / sr, 2)); dazu(w); dazu(np.zeros(int(pause * sr), np.float32))
        ton = np.concatenate(teile)
        ziel = f"audio/{a['id']}.m4a"
        with tempfile.NamedTemporaryFile(suffix=".f32") as f:
            ton.tofile(f.name)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", f.name, "-af", "loudnorm=I=-17:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "56k", "-movflags", "+faststart", str(ROOT / ziel)], check=True)
        a["audio"] = {"src": ziel, "dur": round(len(ton) / sr, 1), "t": zeiten}
        print(f"{ziel}: {a['audio']['dur']} s, {(ROOT / ziel).stat().st_size // 1024} KB", flush=True)
    pfad.write_text(schreiben(A))


def schreiben(A):
    """Lesbares JSON: ein Feld pro Zeile, ein Absatz pro Zeile."""
    j = lambda x: json.dumps(x, ensure_ascii=False)
    feld = lambda v: "[\n" + ",\n".join(map(j, v)) + "]" if isinstance(v, list) else j(v)
    return "[\n" + ",\n\n".join("{" + ",\n".join(j(k) + ":" + feld(v) for k, v in a.items()) + "}" for a in A) + "\n]\n"


if __name__ == "__main__":
    main()
