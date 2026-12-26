#!/usr/bin/env python3
"""Nimmt Artikel mit einer Frauenstimme auf und trägt die Aufnahme in articles.json ein.

Vorbereitung:  python3 -m venv /tmp/stimme && /tmp/stimme/bin/pip -q install qwen-tts num2words espeakng-loader phonemizer-fork faster-whisper
Aufruf:        /tmp/stimme/bin/python tools/stimme.py [--neu] [--nur-artikel | --nur-tiefer | --nur-kurz] [id ...]
Jeder Artikel bekommt drei Aufnahmen: Text, Vertiefung und Kurzfassung. Ohne id wird alles vertont, was noch keine Aufnahme hat, mit --neu auch schon vertonte.

Die Stimme kommt aus tools/stimme.wav (Patrics Wahl vom 26.12.2026), gesprochen wird mit Qwen3-TTS. Jedes Stück Text wird aufgenommen,
abgehört und wiederholt, bis Aussprache, Satzmelodie und Tempo stimmen, höchstens viermal. Die beste Fassung zählt.
Was trotzdem auffällig bleibt, steht am Schluss in der Ausgabe.
"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import numpy as np
from num2words import num2words

ROOT = Path(__file__).resolve().parent.parent
MODELL, VERSUCHE, STAPEL = "Qwen/Qwen3-TTS-12Hz-1.7B-Base", 4, 6
# Wortlaut von tools/stimme.wav, übliche Tonhöhe in Hertz, Sekunden pro Buchstabe, Note, ab der ein Stück gut genug ist
PROBE, GRUNDTON, TEMPO, GUT = "Im Louvre fehlt ein Bild. Und niemand merkt es! Aber warum ist ausgerechnet die Mona Lisa so berühmt?", 188, .068, 1.7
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
    """Gleiche Reihenfolge wie die markierten Absätze in der App: (Text, Pause danach). Vorgelesen wird nur der Artikel, nichts danach."""
    r = [(a["title"], .7), (a["short"], 1.0)]
    for b in a["body"]:
        if "h" in b: r.append((b["h"], .5))
        elif "p" in b: r.append((b["p"], .65))
    return r


def vertiefung(a):
    """Der Text unter Tiefer gehen."""
    return [(b["h"], .5) if "h" in b else (b["p"], .65) for b in a["deep"]["body"]]


def kurzfassung(a):
    """Titel, Antwort und die 30 Sekunden."""
    return [(a["title"], .7), (a["short"], .8), (a["kurz"]["p"], .4)]


def saetze(s):
    return re.split(r"(?<=[.!?:])\s+(?=[A-ZÄÖÜ])", s)


def stuecke(s, lang=230):
    """Zwei bis drei Sätze am Stück klingen natürlicher als einzelne. Fragen und Ausrufe bleiben im Zusammenhang."""
    r = [""]
    for x in saetze(s):
        if r[-1] and len(r[-1]) + len(x) > lang: r.append(x)
        else: r[-1] = (r[-1] + " " + x).strip()
    return r


def grundton(w, sr):
    """Tonhöhe alle 10 Millisekunden, 0 wo nichts klingt."""
    n, h, r = int(.04 * sr), int(.01 * sr), []
    laut = np.array([np.sqrt((w[i:i + n] ** 2).mean()) for i in range(0, len(w) - n, h)])
    grenze, a, b = .15 * np.percentile(laut, 95), int(sr / 420), int(sr / 110)
    for k, i in enumerate(range(0, len(w) - n, h)):
        if laut[k] < grenze: r.append(0); continue
        x = np.fft.irfft(np.abs(np.fft.rfft(w[i:i + n] * np.hanning(n), 2 * n)) ** 2)
        m = a + x[a:b].argmax()
        r.append(sr / m if x[m] > .45 * x[0] else 0)
    return np.array(r)


def note(text, w, sr, ohr, laute={}):
    """Je kleiner, desto besser: Aussprache, Satzende (Frage hoch, Aussage tief), Lebendigkeit, Tonhöhe, Tempo. Dazu die falschen Wörter."""
    f = grundton(w, sr); da = f[f > 0]
    if len(da) < 30: return 99, ["alles"]
    mitte = np.median(da); ton = lambda x: 12 * np.log2(x / mitte)
    n = .2 * max(0, 6 - np.ptp(np.percentile(ton(da), [8, 92]))) + .3 * max(0, abs(ton(GRUNDTON)) - 1.5)
    n += 8 * max(0, abs(np.log(len(w) / sr / len(text) / TEMPO)) - .25)
    if not ohr: return n, []
    falsch, saetze = ohr.mitschrift(text, w, sr, lambda t: sprechtext(t, {}), laute)
    mass = ohr.pruefe(text, w, sr, laute)
    n += 1.5 * len(falsch) + 3 * sum(m for _, m in mass) / max(1, len(mass))
    for zeichen, von, bis in saetze:
        x = f[int(von * 100):int(bis * 100) + 12]; x = x[x > 0]
        if len(x) < 25: continue
        ende = 12 * np.log2(np.median(x[-9:]) / np.median(x[:-12]))
        n += .3 * max(0, 3 - ende if zeichen == "?" else ende + 2)
    return n, falsch


def main():
    arg = sys.argv[1:]
    neu, ids = "--neu" in arg, [x for x in arg if not x.startswith("--")]
    pfad = ROOT / "articles.json"
    A = json.loads(pfad.read_text())
    if fehlt := set(ids) - {a["id"] for a in A}: sys.exit(f"Unbekannte id: {fehlt}")
    # Pro Artikel drei Aufnahmen: der Artikel selbst, die Vertiefung und die Kurzfassung
    alle = [(art, a, w, t, f"audio/{a['id']}{e}.m4a") for art, feld, t, e in (("artikel", None, abschnitte, ""), ("tiefer", "deep", vertiefung, "-tiefer"), ("kurz", "kurz", kurzfassung, "-kurz")) for a in A if (w := a.get(feld) if feld else a)]
    nur = [x[6:] for x in arg if x.startswith("--nur-")]
    tun = [x[1:] for x in alle if (x[1]["id"] in ids or not ids) and (neu or not (ROOT / x[2].get("audio", {}).get("src", "-")).is_file()) and (not nur or x[0] in nur)]
    if not tun: return print("Alle Aufnahmen sind vorhanden.")
    import torch
    from qwen_tts import Qwen3TTSModel
    netz = Qwen3TTSModel.from_pretrained(MODELL, device_map="cpu", dtype=torch.bfloat16)
    probe = netz.create_voice_clone_prompt(ref_audio=str(ROOT / "tools/stimme.wav"), ref_text=PROBE)
    try:
        from gehoer import Gehoer
        ohr = Gehoer()
    except Exception as e:
        ohr = None; print(f"Ohne Aussprachekontrolle: {e}", flush=True)
    (ROOT / "audio").mkdir(exist_ok=True)

    def ton(texte, saat):
        torch.manual_seed(saat)
        W, sr = netz.generate_voice_clone(text=texte, language=["German"] * len(texte), voice_clone_prompt=probe,
                                            max_new_tokens=int(40 + 12.5 * 1.7 * TEMPO * max(map(len, texte))))  # 12,5 Schritte pro Sekunde, sonst redet sie selten endlos weiter
        r = []
        for w in W:
            w = np.asarray(w, np.float32)
            laut = np.flatnonzero(np.abs(w) > .01)  # Stille am Rand kürzen, damit die Pausen stimmen
            if not len(laut): r.append(np.zeros(sr // 10, np.float32)); continue
            w = w[max(0, laut[0] - int(.04 * sr)):laut[-1] + int(.12 * sr)].copy()
            k = min(int(.012 * sr), len(w) // 2); w[:k] *= np.linspace(0, 1, k); w[-k:] *= np.linspace(1, 0, k)
            r.append(w)
        return r, sr
    for g in range(0, len(tun), 8):
        # Alle Stücke mehrerer Aufnahmen sammeln, ähnlich lange zusammen aufnehmen, schwache wiederholen und das beste behalten
        gruppe, alle_T = [], []
        for a, wohin, teiler, ziel in tun[g:g + 8]:
            T = []
            for nr, (text, pause) in enumerate(teiler(a)):
                soll, roh = sprechtext(text, a.get("aussprache", {})), sprechtext(text, {})
                if soll[-1] not in ".!?": soll += "."; roh += "."
                A1, B1 = stuecke(soll), stuecke(roh)
                if len(A1) != len(B1): B1 = A1
                for k, (x, y) in enumerate(zip(A1, B1)): T.append({"soll": x, "roh": y, "nr": nr, "pause": pause if k == len(A1) - 1 else .42, "note": 1e9})
            gruppe.append((wohin, ziel, T)); alle_T += T
        for v in range(VERSUCHE):
            offen = sorted((t for t in alle_T if t["note"] > GUT), key=lambda t: len(t["soll"]))
            for i in range(0, len(offen), STAPEL):
                q = offen[i:i + STAPEL]
                W, sr = ton([t["roh"] if v % 2 == 0 else t["soll"] for t in q], 1000 * v + i)
                for t, w in zip(q, W):
                    n, falsch = note(t["soll"], w, sr, ohr)
                    if n < t["note"]: t.update(note=n, w=w, falsch=falsch)
            print(f"Durchgang {v + 1}: {len(offen)} Stücke", flush=True)
        for wohin, ziel, T in gruppe:
            fertig(wohin, ziel, T, sr)
        pfad.write_text(schreiben(A))


def fertig(wohin, ziel, T, sr):
    """Setzt die Stücke mit Pausen zusammen und schreibt die Datei."""
    teile, zeiten, pos = [np.zeros(int(.25 * sr), np.float32)], [], int(.25 * sr)
    for t in T:
        if len(zeiten) == t["nr"]: zeiten.append(round(pos / sr, 2))
        for x in (t["w"], np.zeros(int(t["pause"] * sr), np.float32)): teile.append(x); pos += len(x)
    auffaellig = [f"{', '.join(t['falsch'])} in: {t['soll']}" for t in T if t["falsch"]]
    spur = np.concatenate(teile)
    with tempfile.NamedTemporaryFile(suffix=".f32") as f:
        spur.tofile(f.name)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", f.name, "-af", "loudnorm=I=-17:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "56k", "-movflags", "+faststart", str(ROOT / ziel)], check=True)
    wohin["audio"] = {"src": ziel, "dur": round(len(spur) / sr, 1), "t": zeiten}
    print(f"{ziel}: {wohin['audio']['dur']} s, {(ROOT / ziel).stat().st_size // 1024} KB", *("  auffällig: " + x for x in auffaellig), sep="\n", flush=True)


def schreiben(A):
    """Lesbares JSON: ein Feld pro Zeile, ein Absatz pro Zeile."""
    j = lambda x: json.dumps(x, ensure_ascii=False)
    feld = lambda v: "[\n" + ",\n".join(map(j, v)) + "]" if isinstance(v, list) else j(v)
    return "[\n" + ",\n\n".join("{" + ",\n".join(j(k) + ":" + feld(v) for k, v in a.items()) + "}" for a in A) + "\n]\n"


if __name__ == "__main__":
    main()
