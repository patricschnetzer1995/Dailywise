#!/usr/bin/env python3
"""Lost das Thema für den nächsten Artikel aus. Die letzten fünf Themen sind gesperrt, seltene kommen eher dran.
Bei einigen Themen entscheidet das Los zusätzlich, ob es ein schwieriges Kapitel sein soll, siehe REDAKTION.md."""
import json, random
from collections import Counter
from pathlib import Path
THEMEN = ["geschichte", "schweiz", "politik", "wirtschaft", "geografie", "persoenlichkeiten", "natur", "klima", "koerper", "essen", "psychologie", "religion", "technik", "ki", "wissenschaft", "weltall", "kunst", "musik", "sprache", "sport"]
A = sorted(json.loads((Path(__file__).resolve().parent.parent / "articles.json").read_text()), key=lambda a: a["date"], reverse=True)
zuletzt, anzahl = {a["topic"] for a in A[:5]}, Counter(a["topic"] for a in A)
frei = [t for t in THEMEN if t not in zuletzt]
tief = min(anzahl[t] for t in frei)
los = random.SystemRandom()
thema = los.choices(frei, [1 / (1 + anzahl[t] - tief) for t in frei])[0]
schwierig = thema in ("geschichte", "politik", "persoenlichkeiten", "schweiz", "religion") and los.random() < .6
print(thema + (" (schwieriges Kapitel)" if schwierig else ""))
