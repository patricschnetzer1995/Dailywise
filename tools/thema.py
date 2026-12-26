#!/usr/bin/env python3
"""Sagt, worum es im nächsten Artikel geht. Läuft eine Reihe (reihen.json), ist deren nächster Teil dran. Sonst entscheidet das Los: Die letzten fünf Themen sind gesperrt, seltene kommen eher dran.
Bei einigen Themen entscheidet das Los zusätzlich, ob es ein schwieriges Kapitel sein soll, siehe REDAKTION.md."""
import json, random, sys
from collections import Counter
from datetime import date
from pathlib import Path
THEMEN = ["geschichte", "schweiz", "politik", "wirtschaft", "geografie", "persoenlichkeiten", "natur", "klima", "koerper", "essen", "psychologie", "religion", "technik", "ki", "wissenschaft", "weltall", "kunst", "musik", "sprache", "sport"]
R = Path(__file__).resolve().parent.parent
A = sorted((a for a in json.loads((R / "articles.json").read_text()) if "wunsch" not in a), key=lambda a: a["date"], reverse=True)
if reihen := json.loads((R / "reihen.json").read_text()):
    r = reihen[-1]
    teile = [a for a in A if a.get("reihe", {}).get("id") == r["id"]]
    if (n := len(teile)) < len(r["plan"]): sys.exit(print(f"Reihe {r['id']}, Teil {n + 1} von {len(r['plan'])}: {r['plan'][n]}"))
    if (date.fromisoformat(A[0]["date"]) - date.fromisoformat(teile[0]["date"])).days >= 21: sys.exit(print("Neue Reihe planen, siehe REDAKTION.md, Reihen"))
zuletzt, anzahl = {a["topic"] for a in A[:5]}, Counter(a["topic"] for a in A)
frei = [t for t in THEMEN if t not in zuletzt]
tief = min(anzahl[t] for t in frei)
los = random.SystemRandom()
thema = los.choices(frei, [1 / (1 + anzahl[t] - tief) for t in frei])[0]
schwierig = thema in ("geschichte", "politik", "persoenlichkeiten", "schweiz", "religion") and los.random() < .6
print(thema + (" (schwieriges Kapitel)" if schwierig else ""))
