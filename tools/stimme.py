#!/usr/bin/env python3
"""Nimmt Artikel mit einer Frauenstimme auf und trägt die Aufnahme in articles.json ein.

Vorbereitung:  python3 -m venv /tmp/stimme && /tmp/stimme/bin/pip -q install supertonic==1.3.1 num2words espeakng-loader phonemizer-fork
Aufruf:        /tmp/stimme/bin/python tools/stimme.py [--neu] [--nur-artikel | --nur-tiefer] [id ...]
Jeder Artikel bekommt zwei Aufnahmen: Text und Vertiefung. Ohne id wird alles vertont, was noch keine Aufnahme hat, mit --neu auch schon vertonte.

Jeder Satz wird aufgenommen, abgehört und bei Aussprachefehlern bis zu fünfmal wiederholt. Die beste Fassung zählt.
Was trotzdem auffällig bleibt, steht am Schluss in der Ausgabe.
"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import numpy as np
from num2words import num2words

ROOT = Path(__file__).resolve().parent.parent
STIMME, SCHRITTE, TEMPO, VERSUCHE = "F1", 16, 1.0, 5
MONATE = "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
EINHEITEN = {"km/h": "Kilometer pro Stunde", "km": "Kilometer", "cm": "Zentimeter", "mm": "Millimeter", "kg": "Kilogramm", "°C": "Grad", "°": "Grad", "%": "Prozent", "CHF": "Franken", "Fr.": "Franken", "m": "Meter"}
KUERZEL = {"z. B.": "zum Beispiel", "z.B.": "zum Beispiel", "d. h.": "das heisst", "u. a.": "unter anderem", "ca.": "ungefähr", "v. Chr.": "vor Christus", "n. Chr.": "nach Christus", "Mio.": "Millionen", "Mrd.": "Milliarden", "St. ": "Sankt "}
# Wörter, die diese Stimme sonst immer falsch ausspricht. Links ein Suchmuster, rechts so geschrieben, dass sie es richtig sagt.
LAUTSCHRIFT = {r"(?<=[a-zäöü])tage\b": "tahge", r"(?<=[a-zäöü])tagen\b": "tahgen", r"\bMond": "Mohnd", r"(?<=[a-zäöü])mond": "mohnd", r"\bJuli": "Yuli", r"\bCäsar": "Zäsar"}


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


def vertiefung(a):
    """Der Text unter Tiefer gehen."""
    return [(b["h"], .5) if "h" in b else (b["p"], .65) for b in a["deep"]["body"]]


def saetze(s):
    return re.split(r"(?<=[.!?:])\s+(?=[A-ZÄÖÜ])", s)


def dehnen(wort):
    """Schreibweisen mit Dehnungs-h, falls ein langer Vokal zu kurz kommt: Mond, Mohnd."""
    return [wort[:m.end()] + "h" + wort[m.end():] for m in re.finditer(r"(?i)(?<![aeiouäöü])[aeouäöü](?=[bdfgklmnprst](?:[aeiouäöü]|$))", wort)]


def sprich(satz, ton, ohr, sr):
    """Bester von mehreren Versuchen: (Tonspur, auffällige Wörter)."""
    beste, immer = None, None
    for v in range(VERSUCHE if ohr else 1):
        text = satz
        for w in immer or () if v >= 2 else ():
            if d := dehnen(w): text = re.sub(rf"\b{w}\b", d[v % len(d)], text)
        gesprochen = text
        for a, b in LAUTSCHRIFT.items(): gesprochen = re.sub(a, b, gesprochen)
        ergebnis = ton(gesprochen)
        if not ohr: return ergebnis, []
        mass = ohr.pruefe(satz, ergebnis, sr)
        falsch = {w for w, m in mass if m >= 1 and m >= .2 * len(w)}
        immer = falsch if immer is None else immer & falsch
        note = sum(m for _, m in mass) + 2 * len(falsch)
        if beste is None or note < beste[0]: beste = note, ergebnis, sorted(falsch)
        if not falsch: break
    return beste[1], beste[2]


def main():
    arg = sys.argv[1:]
    neu, ids = "--neu" in arg, [x for x in arg if not x.startswith("--")]
    pfad = ROOT / "articles.json"
    A = json.loads(pfad.read_text())
    if fehlt := set(ids) - {a["id"] for a in A}: sys.exit(f"Unbekannte id: {fehlt}")
    # Pro Artikel zwei Aufnahmen: der Artikel selbst und die Vertiefung
    alle = [(a, a, abschnitte, f"audio/{a['id']}.m4a") for a in A] + [(a, a["deep"], vertiefung, f"audio/{a['id']}-tiefer.m4a") for a in A if "deep" in a]
    tun = [x for x in alle if (x[0]["id"] in ids or not ids) and (neu or not (ROOT / x[1].get("audio", {}).get("src", "-")).is_file()) and ("--nur-artikel" not in arg or x[0] is x[1]) and ("--nur-tiefer" not in arg or x[0] is not x[1])]
    if not tun: return print("Alle Aufnahmen sind vorhanden.")
    from supertonic import TTS
    tts = TTS(auto_download=True)
    try:
        from gehoer import Gehoer
        ohr = Gehoer()
    except Exception as e:
        ohr = None; print(f"Ohne Aussprachekontrolle: {e}", flush=True)
    stil, sr = tts.get_voice_style(voice_name=STIMME), tts.sample_rate
    (ROOT / "audio").mkdir(exist_ok=True)
    def ton(text):
        wav, _ = tts.synthesize(text, voice_style=stil, lang="de", total_steps=SCHRITTE, speed=TEMPO)
        w = np.asarray(wav, np.float32).reshape(-1)
        laut = np.flatnonzero(np.abs(w) > .008)  # Stille am Rand kürzen, damit die Pausen gleichmässig sind
        if not len(laut): return np.zeros(sr // 10, np.float32)
        w = w[max(0, laut[0] - int(.04 * sr)):laut[-1] + int(.09 * sr)].copy()
        r = min(int(.012 * sr), len(w) // 2); w[:r] *= np.linspace(0, 1, r); w[-r:] *= np.linspace(1, 0, r)
        return w
    for a, wohin, teiler, ziel in tun:
        teile, zeiten, pos, auffaellig = [], [], 0, []
        def dazu(x):
            nonlocal pos
            teile.append(x); pos += len(x)
        dazu(np.zeros(int(.25 * sr), np.float32))
        for text, pause in teiler(a):
            s = sprechtext(text, a.get("aussprache", {}))
            if s[-1] not in ".!?": s += "."
            zeiten.append(round(pos / sr, 2))
            teil = saetze(s)
            for n, satz in enumerate(teil):
                w, falsch = sprich(satz, ton, ohr, sr)
                if falsch: auffaellig.append(f"{', '.join(falsch)} in: {satz}")
                dazu(w); dazu(np.zeros(int((pause if n == len(teil) - 1 else .34) * sr), np.float32))
        spur = np.concatenate(teile)
        with tempfile.NamedTemporaryFile(suffix=".f32") as f:
            spur.tofile(f.name)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", f.name, "-af", "loudnorm=I=-17:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "56k", "-movflags", "+faststart", str(ROOT / ziel)], check=True)
        wohin["audio"] = {"src": ziel, "dur": round(len(spur) / sr, 1), "t": zeiten}
        print(f"{ziel}: {wohin['audio']['dur']} s, {(ROOT / ziel).stat().st_size // 1024} KB", *("  auffällig: " + x for x in auffaellig), sep="\n", flush=True)
    pfad.write_text(schreiben(A))


def schreiben(A):
    """Lesbares JSON: ein Feld pro Zeile, ein Absatz pro Zeile."""
    j = lambda x: json.dumps(x, ensure_ascii=False)
    feld = lambda v: "[\n" + ",\n".join(map(j, v)) + "]" if isinstance(v, list) else j(v)
    return "[\n" + ",\n\n".join("{" + ",\n".join(j(k) + ":" + feld(v) for k, v in a.items()) + "}" for a in A) + "\n]\n"


if __name__ == "__main__":
    main()
