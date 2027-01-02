#!/usr/bin/env python3
"""Sagt, worum es im nächsten Artikel geht. Nach je vier einzelnen Artikeln kommt ein Teil einer Reihe (reihen.json), eine begonnene Reihe geht zu Ende, bevor die nächste beginnt. Sonst ist die oberste Frage aus plan.json dran, deren Themengebiet in den letzten drei Artikeln nicht vorkam."""
import json, sys
from pathlib import Path
THEMEN = ["geschichte", "schweiz", "politik", "wirtschaft", "geografie", "persoenlichkeiten", "natur", "klima", "koerper", "essen", "psychologie", "religion", "technik", "ki", "wissenschaft", "weltall", "kunst", "musik", "sprache", "sport"]
if __name__ == "__main__":
    R = Path(__file__).resolve().parent.parent
    A = sorted((a for a in json.loads((R / "articles.json").read_text()) if "wunsch" not in a), key=lambda a: a["date"], reverse=True)
    # So viele einzelne Artikel sind seit dem letzten Teil einer Reihe erschienen
    if next((i for i, a in enumerate(A) if "reihe" in a), 99) >= 4:
        for r in json.loads((R / "reihen.json").read_text()):
            n = sum(a.get("reihe", {}).get("id") == r["id"] for a in A)
            if n < len(r["plan"]): sys.exit(print(f"Reihe {r['id']} ({r['title']}), Teil {n + 1} von {len(r['plan'])}: {r['plan'][n]}\nRoter Faden: {r['faden']}"))
    zuletzt, titel = {a["topic"] for a in A[:3]}, {a["title"] for a in A}
    P = [x for x in json.loads((R / "plan.json").read_text()) if x["title"] not in titel]
    if not P: sys.exit("plan.json ist leer, zuerst nach REDAKTION.md auffüllen")
    x = next((x for x in P if x["topic"] not in zuletzt), P[0])
    print(f"{x['topic']}: {x['title']}")
