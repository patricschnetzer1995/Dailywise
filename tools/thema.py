#!/usr/bin/env python3
"""Sagt, worum es im nächsten Artikel geht. Teile einer Reihe (reihen.json) kommen verstreut: dazwischen erscheinen drei bis sechs einzelne Artikel. Eine begonnene Reihe geht zu Ende, bevor die nächste beginnt. Sonst entscheidet das Los: Die letzten fünf Themen sind gesperrt, seltene kommen eher dran.
Bei einigen Themen entscheidet das Los zusätzlich, ob es ein schwieriges Kapitel sein soll, siehe REDAKTION.md."""
import json, random, sys
from collections import Counter
from pathlib import Path
THEMEN = ["geschichte", "schweiz", "politik", "wirtschaft", "geografie", "persoenlichkeiten", "natur", "klima", "koerper", "essen", "psychologie", "religion", "technik", "ki", "wissenschaft", "weltall", "kunst", "musik", "sprache", "sport"]
R = Path(__file__).resolve().parent.parent
A = sorted((a for a in json.loads((R / "articles.json").read_text()) if "wunsch" not in a), key=lambda a: a["date"], reverse=True)
los = random.SystemRandom()
# So viele einzelne Artikel sind seit dem letzten Teil einer Reihe erschienen
abstand = next((i for i, a in enumerate(A) if "reihe" in a), 99)
if abstand >= 6 or abstand >= 3 and los.random() < .5:
    for r in json.loads((R / "reihen.json").read_text()):
        n = sum(a.get("reihe", {}).get("id") == r["id"] for a in A)
        if n < len(r["plan"]): sys.exit(print(f"Reihe {r['id']} ({r['title']}), Teil {n + 1} von {len(r['plan'])}: {r['plan'][n]}\nRoter Faden: {r['faden']}"))
zuletzt, anzahl = {a["topic"] for a in A[:5]}, Counter(a["topic"] for a in A)
frei = [t for t in THEMEN if t not in zuletzt]
tief = min(anzahl[t] for t in frei)
thema = los.choices(frei, [1 / (1 + anzahl[t] - tief) for t in frei])[0]
schwierig = thema in ("geschichte", "politik", "persoenlichkeiten", "schweiz", "religion") and los.random() < .6
print(thema + (" (schwieriges Kapitel)" if schwierig else ""))
